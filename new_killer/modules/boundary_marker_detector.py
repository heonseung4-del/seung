"""
경계 마커 탐지 모듈 (Phase 2.2)
문제-해설 경계를 나타내는 텍스트 마커를 정규식으로 탐지
"""

import re
from typing import List, Dict, Tuple, Optional
from PIL import Image
import anthropic


class BoundaryMarkerDetector:
    """문제-해설 경계 마커 탐지기"""

    # 경계 마커 패턴 (우선순위 순)
    BOUNDARY_PATTERNS = [
        # 답 관련
        (r'^답\s*[:):\]]', '답', 10),  # 답:, 답), 답]
        (r'^\[답\]', '[답]', 10),
        (r'^【답】', '【답】', 10),

        # 풀이 관련
        (r'^풀이\s*[:):\]]', '풀이', 9),
        (r'^\[풀이\]', '[풀이]', 9),
        (r'^【풀이】', '【풀이】', 9),

        # 해설 관련
        (r'^해설\s*[:):\]]', '해설', 9),
        (r'^\[해설\]', '[해설]', 9),
        (r'^【해설】', '【해설】', 9),

        # 정답 관련
        (r'^정답\s*[:):\]]', '정답', 8),
        (r'^\[정답\]', '[정답]', 8),

        # 영문
        (r'^Solution\s*[:)]', 'Solution', 7),
        (r'^Answer\s*[:)]', 'Answer', 7),
        (r'^Sol[\.:]', 'Sol', 6),

        # 기타 변형
        (r'^<답>', '<답>', 5),
        (r'^「답」', '「답」', 5),
    ]

    # 구분선 패턴
    SEPARATOR_PATTERNS = [
        (r'^[━─]{3,}$', '수평선', 8),  # ━━━ 또는 ───
        (r'^[-=]{5,}$', '대시선', 7),  # ----- 또는 =====
        (r'^[·•]{3,}$', '점선', 6),   # ···
    ]

    def __init__(self, api_key: Optional[str] = None, model_name: str = "claude-opus-4-1-20250805"):
        """
        Args:
            api_key: Anthropic API 키 (OCR용, 선택사항)
            model_name: Claude 모델
        """
        self.api_key = api_key
        self.model_name = model_name
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            self.client = None

    def detect_markers_in_text(self, text: str, return_positions: bool = True) -> List[Dict]:
        """
        텍스트에서 경계 마커 탐지

        Args:
            text: 검색할 텍스트
            return_positions: 라인 번호와 위치 정보 포함 여부

        Returns:
            [
                {
                    "marker": "답:",
                    "pattern_type": "답",
                    "priority": 10,
                    "line_number": 15,
                    "char_position": 0,
                    "matched_text": "답: "
                },
                ...
            ]
        """
        markers = []
        lines = text.split('\n')

        for line_num, line in enumerate(lines):
            stripped = line.strip()

            # 경계 마커 검사
            for pattern, marker_type, priority in self.BOUNDARY_PATTERNS:
                match = re.search(pattern, stripped, re.UNICODE)
                if match:
                    marker_info = {
                        "marker": marker_type,
                        "pattern_type": "text_marker",
                        "priority": priority,
                        "matched_text": match.group(0)
                    }

                    if return_positions:
                        marker_info["line_number"] = line_num
                        marker_info["char_position"] = line.find(match.group(0))

                    markers.append(marker_info)
                    break  # 한 라인에 하나의 마커만

            # 구분선 검사
            for pattern, separator_type, priority in self.SEPARATOR_PATTERNS:
                if re.match(pattern, stripped, re.UNICODE):
                    marker_info = {
                        "marker": separator_type,
                        "pattern_type": "separator_line",
                        "priority": priority,
                        "matched_text": stripped
                    }

                    if return_positions:
                        marker_info["line_number"] = line_num
                        marker_info["char_position"] = 0

                    markers.append(marker_info)
                    break

        # 우선순위로 정렬
        markers.sort(key=lambda x: (-x["priority"], x.get("line_number", 0)))

        return markers

    def extract_text_from_image_roi(self, image: Image.Image, y_start: int = 0, y_end: Optional[int] = None) -> str:
        """
        이미지에서 특정 Y 범위의 텍스트 추출 (OCR via Claude API)

        Args:
            image: PIL Image
            y_start: 시작 Y 좌표
            y_end: 종료 Y 좌표 (None이면 이미지 끝까지)

        Returns:
            추출된 텍스트
        """
        if not self.client:
            raise ValueError("API key required for OCR functionality")

        # ROI 자르기
        if y_end is None:
            y_end = image.size[1]

        roi = image.crop((0, y_start, image.size[0], y_end))

        # Claude API로 텍스트 추출
        import base64
        import io

        buffered = io.BytesIO()
        roi.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        prompt = """이 이미지에서 모든 텍스트를 추출해주세요.

**요구사항**:
- 텍스트를 정확히 있는 그대로 추출
- 줄바꿈 유지
- 특히 "답:", "풀이:", "해설:", "정답:" 같은 마커를 정확히 추출
- 구분선(━━━, ───)도 그대로 표시

텍스트만 출력하세요 (설명 금지):"""

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=2048,
                temperature=0,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": img_base64
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ]
            )

            extracted_text = message.content[0].text.strip()
            return extracted_text

        except Exception as e:
            print(f"[ERROR] OCR failed: {e}")
            return ""

    def find_problem_solution_boundary(self, image: Image.Image, scan_region: Optional[Tuple[int, int]] = None) -> Optional[Dict]:
        """
        이미지에서 문제-해설 경계 찾기 (OCR + 마커 탐지)

        Args:
            image: PIL Image
            scan_region: (y_start, y_end) 스캔할 Y 범위 (None이면 전체)

        Returns:
            {
                "boundary_y": int,  # 경계 Y 좌표
                "marker": str,  # 감지된 마커
                "marker_type": str,  # "text_marker" or "separator_line"
                "confidence": float,  # 신뢰도 0~1
                "context": str  # 경계 주변 텍스트
            }
            또는 None (경계 없음)
        """
        if scan_region:
            y_start, y_end = scan_region
        else:
            y_start, y_end = 0, image.size[1]

        # OCR로 텍스트 추출
        text = self.extract_text_from_image_roi(image, y_start, y_end)

        if not text:
            return None

        # 마커 탐지
        markers = self.detect_markers_in_text(text, return_positions=True)

        if not markers:
            return None

        # 가장 우선순위 높은 마커 선택
        best_marker = markers[0]

        # Y 좌표 추정 (라인 번호 기반)
        line_num = best_marker.get("line_number", 0)
        lines = text.split('\n')

        # 간단한 추정: 전체 높이를 라인 수로 나눔
        estimated_y = y_start + int((y_end - y_start) * line_num / max(len(lines), 1))

        # 컨텍스트 추출 (경계 전후 2줄)
        context_lines = lines[max(0, line_num - 2):min(len(lines), line_num + 3)]
        context = '\n'.join(context_lines)

        return {
            "boundary_y": estimated_y,
            "marker": best_marker["marker"],
            "marker_type": best_marker["pattern_type"],
            "confidence": best_marker["priority"] / 10.0,  # 0~1 스케일
            "context": context,
            "matched_text": best_marker.get("matched_text", "")
        }

    def validate_boundary(self, image: Image.Image, boundary_y: int, tolerance: int = 50) -> bool:
        """
        경계 위치가 타당한지 검증

        Args:
            image: PIL Image
            boundary_y: 경계 Y 좌표
            tolerance: 허용 오차 (픽셀)

        Returns:
            True if valid
        """
        # 경계가 이미지 범위 내에 있는지
        if boundary_y < tolerance or boundary_y > image.size[1] - tolerance:
            return False

        # 경계가 이미지의 중간쯤에 있는지 (너무 위나 아래면 의심)
        min_y = int(image.size[1] * 0.2)  # 최소 20% 위치
        max_y = int(image.size[1] * 0.9)  # 최대 90% 위치

        if boundary_y < min_y or boundary_y > max_y:
            print(f"[WARNING] Boundary at Y={boundary_y} is outside reasonable range ({min_y}~{max_y})")
            return False

        return True


# 사용 예시 및 테스트
if __name__ == "__main__":
    detector = BoundaryMarkerDetector()

    # 테스트 텍스트
    test_text = """
1. 다음 함수의 극값을 구하시오.
   f(x) = x³ - 3x² + 2

답:
f'(x) = 3x² - 6x = 3x(x - 2)
따라서 x=0에서 극대, x=2에서 극소
━━━━━━━━━━━━━━━

2. 다음 적분을 계산하시오.

풀이:
치환적분법을 사용하면...
"""

    print("[TEST] Detecting boundary markers in text:")
    markers = detector.detect_markers_in_text(test_text)

    for marker in markers:
        print(f"  - {marker['marker']} (type: {marker['pattern_type']}, priority: {marker['priority']})")
        print(f"    Line {marker.get('line_number', '?')}: '{marker['matched_text']}'")

    print(f"\n[OK] Found {len(markers)} boundary markers")
