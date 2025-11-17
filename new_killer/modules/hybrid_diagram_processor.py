"""
하이브리드 그림 처리 모듈
그림을 분석하여 graph_spec으로 재생성할지, 이미지로 저장할지 결정
"""

from PIL import Image
from typing import Dict, Optional
import anthropic
import io
import base64
import json
import re
from new_killer.modules.latex_extractor import LaTeXExtractor
from new_killer.utils.image_storage import ImageStorage


class HybridDiagramProcessor:
    """그림을 타입별로 처리 (graph_spec vs 이미지)"""

    def __init__(self, api_key: str, model_name: str = "claude-opus-4-1-20250805",
                 auto_regenerate_graphs: bool = True,
                 auto_regenerate_geometry: bool = True,
                 force_regenerate_all: bool = False):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
            auto_regenerate_graphs: 함수 그래프 자동 재생성 여부
            auto_regenerate_geometry: 기하 도형 자동 재생성 여부
            force_regenerate_all: 모든 그림 재생성 시도 (느림, 비용 높음)
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model_name = model_name
        self.auto_regenerate_graphs = auto_regenerate_graphs
        self.auto_regenerate_geometry = auto_regenerate_geometry
        self.force_regenerate_all = force_regenerate_all

        # LaTeX 추출기 (graph_spec 생성용)
        self.latex_extractor = LaTeXExtractor(api_key, model_name)

        # 이미지 저장소
        self.image_storage = ImageStorage()

    def process_diagram(self, image: Image.Image, problem_id: int,
                       problem_context: str = "", image_index: int = 0) -> Dict:
        """
        그림을 분석하고 적절한 방식으로 처리

        Args:
            image: 그림 이미지
            problem_id: 문제 ID
            problem_context: 문제 본문 (힌트로 사용)
            image_index: 이미지 인덱스

        Returns:
            {
                "type": "graph_spec" | "image",
                "graph_spec": {...} | None,
                "image_path": "..." | None,
                "diagram_type": "function_graph" | "geometry" | "photo" | ...
            }
        """
        print(f"[INFO] Processing diagram for problem {problem_id}...")

        # 1단계: 그림 타입 분류
        diagram_type = self._classify_diagram_type(image, problem_context)
        print(f"[INFO] Diagram classified as: {diagram_type}")

        # 2단계: 타입별 처리 결정
        should_regenerate = self._should_regenerate(diagram_type)

        if should_regenerate:
            # graph_spec 생성 시도
            try:
                graph_spec = self._extract_graph_spec(image)
                if graph_spec:
                    print(f"[OK] Graph spec generated successfully")
                    return {
                        "type": "graph_spec",
                        "graph_spec": graph_spec,
                        "image_path": None,
                        "diagram_type": diagram_type
                    }
                else:
                    # 실패 시 이미지로 저장
                    print(f"[WARN] Graph spec generation failed, falling back to image")
                    return self._save_as_image(image, problem_id, diagram_type, image_index)
            except Exception as e:
                print(f"[ERROR] Graph spec generation error: {e}")
                return self._save_as_image(image, problem_id, diagram_type, image_index)
        else:
            # 이미지로 직접 저장
            return self._save_as_image(image, problem_id, diagram_type, image_index)

    def _classify_diagram_type(self, image: Image.Image, problem_context: str = "") -> str:
        """
        AI로 그림 타입 분류

        Returns:
            "function_graph" | "geometry" | "number_line" | "coordinate" |
            "photo" | "chart" | "table" | "complex"
        """
        img_base64 = self._image_to_base64(image)

        prompt = f"""이 이미지의 타입을 분류해주세요.

**문제 맥락**: {problem_context if problem_context else "없음"}

**분류 기준**:
1. **function_graph**: 함수 그래프 (y=f(x), y=g(x) 등)
2. **geometry**: 기하 도형 (삼각형, 원, 사각형 등)
3. **number_line**: 수직선 (부등식, 구간 표시)
4. **coordinate**: 좌표평면 (점, 벡터, 선분)
5. **photo**: 사진 (실험 결과, 실제 사물)
6. **chart**: 차트 (막대그래프, 파이차트, 통계 자료)
7. **table**: 표 (데이터 테이블)
8. **complex**: 복잡한 도형 (3D, 입체도형, 복잡한 기하)

**출력**: 위 8가지 중 하나만 출력하세요. 추가 설명 없이."""

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=100,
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

            diagram_type = message.content[0].text.strip().lower()

            # 유효성 검사
            valid_types = ["function_graph", "geometry", "number_line", "coordinate",
                          "photo", "chart", "table", "complex"]

            if diagram_type not in valid_types:
                print(f"[WARN] Invalid diagram type: {diagram_type}, defaulting to 'complex'")
                return "complex"

            return diagram_type

        except Exception as e:
            print(f"[ERROR] Failed to classify diagram: {e}")
            return "complex"

    def _should_regenerate(self, diagram_type: str) -> bool:
        """타입에 따라 재생성 여부 결정"""

        if self.force_regenerate_all:
            return True

        # 재생성 가능한 타입
        if diagram_type == "function_graph" and self.auto_regenerate_graphs:
            return True

        if diagram_type in ["geometry", "number_line", "coordinate"] and self.auto_regenerate_geometry:
            return True

        # 나머지는 이미지로 저장
        return False

    def _extract_graph_spec(self, image: Image.Image) -> Optional[Dict]:
        """
        graph_spec 생성 (기존 LaTeXExtractor 재사용)

        Returns:
            graph_spec dict 또는 None
        """
        try:
            graph_spec = self.latex_extractor.extract_diagram_graph_spec(image)
            return graph_spec
        except Exception as e:
            print(f"[ERROR] Graph spec extraction failed: {e}")
            return None

    def _save_as_image(self, image: Image.Image, problem_id: int,
                      diagram_type: str, image_index: int) -> Dict:
        """
        이미지로 저장 (ImageStorage 사용)

        Returns:
            {
                "type": "image",
                "graph_spec": None,
                "image_path": "...",
                "diagram_type": "..."
            }
        """
        try:
            # 이미지 저장
            rel_path = self.image_storage.save_diagram_image(
                problem_id, image, "diagram", image_index
            )

            print(f"[OK] Image saved: {rel_path}")

            return {
                "type": "image",
                "graph_spec": None,
                "image_path": rel_path,
                "diagram_type": diagram_type
            }

        except Exception as e:
            print(f"[ERROR] Failed to save image: {e}")
            return {
                "type": "image",
                "graph_spec": None,
                "image_path": None,
                "diagram_type": diagram_type
            }

    def _image_to_base64(self, image: Image.Image) -> str:
        """PIL Image를 base64 문자열로 변환"""
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_bytes = buffered.getvalue()
        return base64.b64encode(img_bytes).decode('utf-8')


# 사용 예시
if __name__ == "__main__":
    from new_killer.core.settings_manager import SettingsManager
    from PIL import ImageDraw

    # API 키 로드
    settings = SettingsManager()
    api_key = settings.get_api_key()

    if not api_key:
        print("[ERROR] API key not found. Please set it in settings.json")
        exit(1)

    # 테스트용 이미지 생성 (함수 그래프처럼 보이게)
    img = Image.new("RGB", (400, 300), color="white")
    draw = ImageDraw.Draw(img)

    # 축 그리기
    draw.line([(50, 250), (350, 250)], fill="black", width=2)  # x축
    draw.line([(50, 50), (50, 250)], fill="black", width=2)    # y축

    # 곡선 (간단한 포물선)
    for x in range(50, 350):
        y = 250 - int(((x - 50) / 300) ** 2 * 200)
        draw.point((x, y), fill="blue")

    # HybridDiagramProcessor 사용
    processor = HybridDiagramProcessor(
        api_key,
        model_name="claude-opus-4-1-20250805",
        auto_regenerate_graphs=True,
        auto_regenerate_geometry=True,
        force_regenerate_all=False
    )

    # 그림 처리
    problem_id = 1001  # 테스트용
    result = processor.process_diagram(
        img,
        problem_id,
        problem_context="함수 f(x)=x^2의 그래프를 그리시오.",
        image_index=0
    )

    print(f"\n[RESULT]")
    print(f"  Type: {result['type']}")
    print(f"  Diagram Type: {result['diagram_type']}")
    if result['type'] == 'graph_spec':
        print(f"  Graph Spec: {result['graph_spec']}")
    else:
        print(f"  Image Path: {result['image_path']}")
