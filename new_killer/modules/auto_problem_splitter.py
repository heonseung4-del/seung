"""
PDF 문제 자동 분할 모듈
PDF 페이지를 분석하여 개별 문제 영역을 자동으로 감지
"""

import fitz  # PyMuPDF
from PIL import Image
import base64
import io
from typing import List, Dict, Optional, Tuple
import re
import anthropic
import numpy as np
from .opencv_preprocessor import OpenCVPreprocessor, OpenCVDebugger
from .result_validator import ResultValidator
import sys
import os

# PDF 구조 추출기 import
try:
    from ..utils.pdf_structure_extractor import get_extractor
    STRUCTURE_EXTRACTOR_AVAILABLE = True
except ImportError:
    STRUCTURE_EXTRACTOR_AVAILABLE = False
    print("[WARNING] PDF Structure Extractor not available")


class AutoProblemSplitter:
    """PDF에서 문제 자동 분할"""

    def __init__(self, api_key: str, model_name: str = "claude-opus-4-1-20250805",
                 use_opencv_preprocess: bool = True, debug_mode: bool = False,
                 enable_validation: bool = True, strict_validation: bool = False,
                 use_opendataloader: bool = True):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
            use_opencv_preprocess: OpenCV 전처리 사용 여부 (정확도 향상)
            debug_mode: 디버그 이미지 저장 여부
            enable_validation: 결과 검증 활성화 (Phase 4.1)
            strict_validation: 엄격한 검증 모드 (경고를 에러로 처리)
            use_opendataloader: OpenDataLoader-PDF로 구조 힌트 추출 (경계 인식 향상)
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model_name = model_name
        self.use_opencv_preprocess = use_opencv_preprocess
        self.debug_mode = debug_mode
        self.enable_validation = enable_validation
        self.strict_validation = strict_validation
        self.use_opendataloader = use_opendataloader and STRUCTURE_EXTRACTOR_AVAILABLE

        # OpenCV 전처리기 초기화
        if self.use_opencv_preprocess:
            self.preprocessor = OpenCVPreprocessor(
                min_problem_area=10000,
                min_aspect_ratio=0.2,
                max_aspect_ratio=5.0,
                morph_kernel_h=(50, 3),
                morph_kernel_v=(3, 30),
                dilate_iterations=2
            )

        # 검증기 초기화
        if self.enable_validation:
            self.validator = ResultValidator(strict_mode=self.strict_validation)

        # OpenDataLoader 구조 추출기 초기화
        if self.use_opendataloader:
            self.structure_extractor = get_extractor()
            available, msg = self.structure_extractor.is_available()
            if not available:
                print(f"[WARNING] OpenDataLoader-PDF not available: {msg}")
                self.use_opendataloader = False
            else:
                print(f"[INFO] OpenDataLoader-PDF enabled for structure hints")

    def analyze_pdf_structure(self, pdf_path: str, max_pages: int = 10) -> List[Dict]:
        """
        PDF 전체 구조를 분석하여 문제 영역 자동 감지
        (OpenCV 전처리 + AI 검증)

        Args:
            pdf_path: PDF 파일 경로
            max_pages: 분석할 최대 페이지 수

        Returns:
            List[Dict]: 각 문제의 정보
            [
                {
                    "problem_number": "1",
                    "page": 0,
                    "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
                    "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
                    "has_diagram": True,
                    "confidence": 0.95
                },
                ...
            ]
        """
        doc = fitz.open(pdf_path)
        all_problems = []

        page_limit = min(max_pages, len(doc))

        for page_num in range(page_limit):
            print(f"[INFO] Analyzing page {page_num + 1}/{page_limit}...")
            page = doc[page_num]

            # 페이지를 이미지로 변환
            page_image = self._page_to_image(page, zoom=1.5)

            if self.use_opencv_preprocess:
                # **새로운 방식**: OpenCV 전처리로 후보 검출 → AI 검증
                print(f"[INFO] Using OpenCV preprocessing for page {page_num + 1}...")
                page_problems = self._analyze_with_opencv(page_image, page_num, pdf_path)
            else:
                # **기존 방식**: AI가 전체 페이지 분석
                print(f"[INFO] Using AI-only analysis for page {page_num + 1}...")
                page_problems = self._analyze_page_structure(page_image, page_num)

            all_problems.extend(page_problems)

        doc.close()
        print(f"[OK] Total {len(all_problems)} problems detected")

        # 검증 레이어 (Phase 4.1)
        if self.enable_validation and all_problems:
            print(f"\n[VALIDATION] Running sanity checks...")
            validation_result = self.validator.validate_problems(all_problems)

            if validation_result["warnings"]:
                print(f"[VALIDATION] {len(validation_result['warnings'])} warning(s):")
                for warning in validation_result["warnings"]:
                    print(f"  ⚠ {warning}")

            if validation_result["errors"]:
                print(f"[VALIDATION] {len(validation_result['errors'])} error(s):")
                for error in validation_result["errors"]:
                    print(f"  ✗ {error}")

                if self.strict_validation:
                    raise ValueError("Validation failed in strict mode. Please review the errors above.")

            if validation_result["valid"]:
                print(f"[VALIDATION] ✓ All checks passed")

        return all_problems

    def _analyze_page_context(self, page_image: Image.Image, page_num: int, structure_hint: str = "") -> Dict:
        """
        페이지 전체 컨텍스트 분석 (NEW - Phase 1.3)
        개별 후보 검증 전에 페이지 구조를 먼저 파악

        Args:
            page_image: 페이지 이미지
            page_num: 페이지 번호
            structure_hint: OpenDataLoader 구조 힌트 (선택)

        Returns:
            {
                "layout_type": str,  # "problems_only", "solutions_only", "mixed", "unknown"
                "expected_problem_count": int,
                "has_problem_solution_boundary": bool,
                "boundary_indicators": List[str],  # 감지된 구분 요소들
                "orientation": str,  # "vertical", "horizontal", "multi_column"
                "confidence": float
            }
        """
        img_base64 = self._image_to_base64(page_image)

        context_prompt = f"""이 수학 PDF 페이지의 전체 구조를 분석해주세요.
{structure_hint}

**분석 목표**:
이 페이지가 어떤 유형인지, 문제와 해설의 배치를 파악

**분석 항목**:

1. **페이지 유형 분류**:
   - "problems_only": 문제만 있음 (해설 없음)
   - "solutions_only": 해설/풀이만 있음 (문제 없음)
   - "mixed": 문제와 해설이 같은 페이지에 혼재
   - "answers_only": 정답만 나열
   - "unknown": 판단 불가

2. **예상 문제 개수**:
   - 페이지에 몇 개의 문제/해설이 있는가?
   - 문제 번호를 세어서 추정

3. **경계 구분자 탐지**:
   다음과 같은 요소가 있는지 찾기:
   - 텍스트 마커: "답:", "풀이:", "해설:", "정답:", "[답]" 등
   - 시각적 구분선: ━━━, ───, 실선, 점선
   - 배경색 변화: 회색 박스, 음영 영역
   - 큰 여백: 문제 사이 또는 문제-해설 사이 공백
   - 폰트 크기 변화: 제목과 본문 구분

4. **레이아웃 방향**:
   - "vertical": 세로 방향 (위에서 아래로)
   - "horizontal": 가로 방향 (왼쪽에서 오른쪽)
   - "multi_column": 다단 구성 (2단, 3단 등)

5. **문제-해설 경계 존재 여부**:
   - 한 페이지 안에 문제 영역과 해설 영역이 명확히 구분되는가?
   - 구분된다면 어떤 방식으로? (Y 좌표, 구분선, 마커 등)

**출력 형식** (JSON만):
```json
{{
  "layout_type": "mixed",
  "expected_problem_count": 3,
  "has_problem_solution_boundary": true,
  "boundary_indicators": [
    {{"type": "text_marker", "marker": "답:", "approximate_y": 850}},
    {{"type": "visual_line", "y": 845}},
    {{"type": "whitespace", "y_range": [840, 860]}}
  ],
  "orientation": "vertical",
  "confidence": 0.9,
  "notes": "3개 문제 후 구분선과 '답:' 마커로 해설 시작"
}}
```

**주의사항**:
- 이미지 크기: {page_image.size[0]}px x {page_image.size[1]}px
- 전체적인 구조만 파악 (세부 좌표는 다음 단계에서)
- JSON만 출력 (설명 금지)
"""

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=1024,
                temperature=0.3,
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
                                "text": context_prompt
                            }
                        ]
                    }
                ]
            )

            response_text = message.content[0].text.strip()
            response_text = re.sub(r'```json\s*', '', response_text)
            response_text = re.sub(r'```\s*$', '', response_text)

            import json
            context = json.loads(response_text)

            print(f"[PAGE CONTEXT] Page {page_num + 1}:")
            print(f"  - Layout: {context.get('layout_type', 'unknown')}")
            print(f"  - Expected problems: {context.get('expected_problem_count', '?')}")
            print(f"  - Has boundary: {context.get('has_problem_solution_boundary', False)}")
            if context.get('boundary_indicators'):
                print(f"  - Boundary indicators: {len(context['boundary_indicators'])} found")

            return context

        except Exception as e:
            print(f"[WARNING] Page context analysis failed: {e}")
            # Fallback: 빈 컨텍스트 반환
            return {
                "layout_type": "unknown",
                "expected_problem_count": 0,
                "has_problem_solution_boundary": False,
                "boundary_indicators": [],
                "orientation": "vertical",
                "confidence": 0.0
            }

    def _analyze_with_opencv(self, page_image: Image.Image, page_num: int, pdf_path: str) -> List[Dict]:
        """
        OpenCV 전처리로 후보 영역 검출 → AI로 검증
        (정확도 향상 + 비용 절감)

        Args:
            page_image: 페이지 이미지
            page_num: 페이지 번호
            pdf_path: PDF 파일 경로 (디버그용)

        Returns:
            검증된 문제 리스트
        """
        # 0-1. OpenDataLoader로 PDF 구조 추출 (NEW)
        pdf_structure = None
        if self.use_opendataloader:
            print(f"[INFO] Extracting PDF structure with OpenDataLoader...")
            pdf_structure = self.structure_extractor.extract_structure(pdf_path, page_num=page_num)

            if pdf_structure.get("success"):
                print(f"[STRUCTURE] Found {len(pdf_structure.get('headings', []))} headings, "
                      f"{len(pdf_structure.get('paragraphs', []))} paragraphs")

                # 문제 경계 추정
                page_height = page_image.size[1]
                boundaries = self.structure_extractor.find_problem_boundaries(pdf_structure, page_height)
                if boundaries:
                    print(f"[STRUCTURE] Estimated {len(boundaries)} problem boundaries:")
                    for b in boundaries[:5]:
                        print(f"  - {b['problem_number']}: Y={b['start_y']}~{b['end_y']}")
            else:
                print(f"[WARNING] Structure extraction failed: {pdf_structure.get('error', 'Unknown')}")
                pdf_structure = None

        # 0-2. 페이지 컨텍스트 분석 (기존)
        structure_hint = ""
        if pdf_structure and pdf_structure.get("success"):
            structure_hint = self.structure_extractor.create_structure_hint(pdf_structure, page_num)

        page_context = self._analyze_page_context(page_image, page_num, structure_hint)

        # 구조 정보를 컨텍스트에 추가
        if pdf_structure and pdf_structure.get("success"):
            page_context["pdf_structure"] = pdf_structure

        # 1. OpenCV로 후보 영역 검출
        # 디버그 모드면 단계별 이미지 저장
        if self.debug_mode:
            import os
            steps_dir = os.path.join(os.path.dirname(pdf_path), "debug_opencv", f"page_{page_num + 1}_steps")
            candidates = self.preprocessor.detect_problem_candidates(
                page_image,
                debug=False,
                save_steps=True,
                output_dir=steps_dir
            )
        else:
            candidates = self.preprocessor.detect_problem_candidates(page_image, debug=False)

        print(f"[INFO] OpenCV detected {len(candidates)} candidate regions")

        # Fallback: 후보가 0개면 파라미터 완화하여 재시도
        if len(candidates) == 0:
            print(f"[WARNING] No candidates detected with default parameters. Trying relaxed parameters...")

            # 완화된 파라미터로 재시도
            relaxed_preprocessor = OpenCVPreprocessor(
                min_problem_area=3000,
                min_aspect_ratio=0.1,
                max_aspect_ratio=10.0,
                morph_kernel_h=(70, 5),
                morph_kernel_v=(5, 50),
                dilate_iterations=3
            )

            if self.debug_mode:
                import os
                steps_dir = os.path.join(os.path.dirname(pdf_path), "debug_opencv", f"page_{page_num + 1}_steps_relaxed")
                candidates = relaxed_preprocessor.detect_problem_candidates(
                    page_image,
                    debug=False,
                    save_steps=True,
                    output_dir=steps_dir
                )
            else:
                candidates = relaxed_preprocessor.detect_problem_candidates(page_image, debug=False)

            print(f"[INFO] Relaxed parameters detected {len(candidates)} candidates")

            if len(candidates) > 0:
                # 성공! relaxed preprocessor 사용
                self.preprocessor = relaxed_preprocessor
            else:
                # 완화된 파라미터로도 0개면 AI 방식으로 전환
                print(f"[WARNING] Relaxed parameters also failed. Falling back to AI-only analysis...")
                return self._analyze_page_structure(page_image, page_num)

        # 2. 겹치는 영역 병합
        candidates = self.preprocessor.merge_overlapping_candidates(
            candidates,
            overlap_threshold=0.3,
            vertical_distance_threshold=50
        )
        print(f"[INFO] After merging: {len(candidates)} candidates")

        # 3. 디버그 이미지 저장 (선택적)
        if self.debug_mode:
            import os
            debug_dir = os.path.join(os.path.dirname(pdf_path), "debug_opencv")
            os.makedirs(debug_dir, exist_ok=True)
            debug_path = os.path.join(debug_dir, f"page_{page_num + 1}_candidates.png")
            OpenCVDebugger.save_debug_image(page_image, candidates, debug_path)

        # 4. AI로 각 후보 영역 검증 (페이지 컨텍스트 활용)
        verified_problems = []
        for idx, candidate in enumerate(candidates):
            print(f"[INFO] Verifying candidate {idx + 1}/{len(candidates)}...")

            # 후보 영역 이미지 추출
            roi_image = self.preprocessor.extract_roi(page_image, candidate["bbox"], padding=20)

            # AI에게 검증 요청 (페이지 컨텍스트 전달)
            verification = self._ai_verify_single_candidate(
                roi_image,
                idx + 1,
                candidate["bbox"],
                page_context=page_context  # NEW: 컨텍스트 전달
            )

            if verification.get("is_problem", False):
                # 좌표 보정: ROI 내 상대 좌표 → 페이지 전체 기준 절대 좌표
                problem_bbox = candidate["bbox"]
                solution_bbox = None  # 해설 영역 (있으면)
                diagram_bboxes = []

                # Mixed Content 감지 및 자동 분리 (NEW)
                solution_boundary = verification.get("solution_boundary", {})
                if solution_boundary.get("has_solution_in_image", False):
                    solution_y = solution_boundary.get("solution_starts_at_y")
                    if solution_y and solution_y > 0:
                        print(f"[MIXED] Candidate {idx + 1} contains both problem and solution")
                        print(f"[MIXED] Solution starts at Y={solution_y} (ROI coordinates)")

                        # Bbox 분리
                        problem_bbox, solution_bbox = self._split_mixed_bbox(problem_bbox, solution_y)

                if verification.get("has_diagram", False) and verification.get("diagram_bboxes"):
                    for diagram_rel in verification["diagram_bboxes"]:
                        diagram_abs = {
                            "x": problem_bbox["x"] + diagram_rel.get("x", 0),
                            "y": problem_bbox["y"] + diagram_rel.get("y", 0),
                            "w": diagram_rel.get("w", 0),
                            "h": diagram_rel.get("h", 0)
                        }
                        diagram_bboxes.append(diagram_abs)

                problem_data = {
                    "problem_number": verification.get("problem_number", str(idx + 1)),
                    "page": page_num,
                    "problem_bbox": problem_bbox,
                    "diagram_bboxes": diagram_bboxes,
                    "has_diagram": verification.get("has_diagram", False),
                    "confidence": verification.get("confidence", 0.5)
                }

                # 해설 bbox가 있으면 추가 (NEW)
                if solution_bbox:
                    problem_data["solution_bbox"] = solution_bbox
                    print(f"[OK] Candidate {idx + 1} verified and split: problem #{verification.get('problem_number')}")
                else:
                    print(f"[OK] Candidate {idx + 1} verified as problem #{verification.get('problem_number')}")

                verified_problems.append(problem_data)
            else:
                print(f"[SKIP] Candidate {idx + 1} rejected by AI")

        return verified_problems

    def _ai_verify_single_candidate(self, roi_image: Image.Image, candidate_num: int,
                                    original_bbox: Dict, page_context: Optional[Dict] = None) -> Dict:
        """
        AI로 단일 후보 영역 검증 (3단계 방식)

        Stage 1: 빠른 필터링 - 노이즈 제거
        Stage 2: 영역 분류 - "문제" / "해설" / "답안" / "기타" 분류
        Stage 3: 상세 분석 - 문제 번호, 그림, 경계 검증

        전체 페이지 대신 작은 ROI 이미지만 전송하므로:
        - 정확도 향상: AI가 문제에만 집중
        - 비용 절감: 이미지 크기 작음
        - 속도 향상: 토큰 수 감소

        Args:
            roi_image: 후보 영역 이미지 (잘라낸 이미지)
            candidate_num: 후보 번호
            original_bbox: 원본 페이지에서의 bbox (참고용)

        Returns:
            {
                "is_problem": bool,
                "content_type": str,  # "problem", "solution", "answer", "noise"
                "problem_number": str,
                "has_diagram": bool,
                "diagram_bboxes": List[Dict],  # ROI 내 상대 좌표
                "incomplete": bool,  # 문제가 잘린 경우
                "confidence": float,
                "boundary_markers": List[str]  # 감지된 경계 마커 (예: "답:", "풀이:")
            }
        """
        img_base64 = self._image_to_base64(roi_image)

        # Stage 1: 빠른 필터링 (더 엄격한 검증)
        quick_prompt = """이 이미지를 보고 의미있는 수학 컨텐츠가 있는지 빠르게 판단해주세요.

**YES 조건** (모두 충족해야 YES):
- 읽을 수 있는 텍스트나 수식이 최소 한 문장 이상 존재
- 단순 헤더/푸터/페이지번호가 아님

**NO 조건** (하나라도 해당하면 NO):
- 완전히 빈 영역 또는 배경만 있음
- 페이지 번호만 단독으로 있음 (예: "9", "- 5 -")
- 헤더/푸터만 있음 (예: "수학영역", "2024학년도")
- 출처 정보만 있음 (예: "- 교육청 제공")
- 의미없는 줄/박스/여백만 있음
- 수식이나 기호의 극히 작은 조각만 있음

**출력 형식** (JSON만):
```json
{"is_meaningful_content": true, "reason": "문제 본문과 수식 포함"}
```

JSON만 출력하세요."""

        try:
            # Stage 1 실행
            message1 = self.client.messages.create(
                model=self.model_name,
                max_tokens=256,
                temperature=0.3,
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
                                "text": quick_prompt
                            }
                        ]
                    }
                ]
            )

            response_text1 = message1.content[0].text.strip()
            response_text1 = re.sub(r'```json\s*', '', response_text1)
            response_text1 = re.sub(r'```\s*$', '', response_text1)

            import json
            quick_result = json.loads(response_text1)

            if not quick_result.get("is_meaningful_content", False):
                reason = quick_result.get("reason", "Unknown")
                print(f"[AI] Candidate {candidate_num}: Stage 1 rejected - {reason}")
                return {"is_problem": False, "confidence": 0.0}

            # Stage 2: 영역 분류 (페이지 컨텍스트 활용)
            # 컨텍스트 힌트 추가
            context_hint = ""
            if page_context:
                layout_type = page_context.get("layout_type", "unknown")
                expected_count = page_context.get("expected_problem_count", 0)
                context_hint = f"\n**페이지 컨텍스트 힌트**:\n- 이 페이지는 '{layout_type}' 유형입니다\n- 예상 문제 개수: {expected_count}개\n- 이 정보를 참고하여 더 정확하게 분류하세요\n"

            classification_prompt = f"""이 이미지의 컨텐츠 유형을 정확히 분류해주세요.
{context_hint}

**분류 기준**:

1. **"problem"** (문제) - 다음 조건 모두 충족:
   - 문제 번호 또는 문제 지시문이 있음 (예: "1.", "다음 함수의 극값을 구하시오")
   - "답:", "풀이:", "해설:", "정답:" 같은 해설 마커가 없음
   - 학생이 풀어야 할 문제가 제시됨

2. **"solution"** (해설/풀이) - 다음 중 하나 이상:
   - "답:", "풀이:", "해설:", "정답:", "Solution:" 같은 마커로 시작
   - 문제 풀이 과정이 단계별로 설명됨
   - 정답 값과 풀이 과정이 함께 있음

3. **"answer"** (답안만) - 다음 조건:
   - 정답 값만 나열 (예: "1. ③  2. 4  3. -2")
   - 풀이 과정 없이 답만 제시
   - 보통 "정답" 또는 "답" 헤더 아래 나열

4. **"mixed"** (문제+해설 혼재) - 중요!:
   - 한 영역에 문제와 해설이 모두 포함됨
   - 문제 후 바로 풀이가 이어지는 경우
   - 이 경우 경계를 찾아야 함

5. **"noise"** (기타):
   - 위 어느 것에도 해당 안 됨
   - 제목, 출처, 메타 정보만 있음

**경계 마커 탐지**:
다음 패턴들을 찾아서 보고해주세요:
- "답:", "답)", "답 :", "[답]"
- "풀이:", "풀이)", "[풀이]"
- "해설:", "해설)", "[해설]"
- "정답:", "정답)", "[정답]"
- "Solution:", "Sol)"
- 구분선 (━━━, ─── 등)
- 큰 여백이나 레이아웃 변화

**출력 형식** (JSON만):
```json
{{
  "content_type": "problem",
  "boundary_markers": ["답:", "구분선"],
  "has_mixed_content": false,
  "confidence": 0.95,
  "reasoning": "문제 번호와 지시문이 있고 해설 마커 없음"
}}
```

JSON만 출력하세요."""

            # Stage 2 실행
            message2 = self.client.messages.create(
                model=self.model_name,
                max_tokens=512,
                temperature=0.3,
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
                                "text": classification_prompt
                            }
                        ]
                    }
                ]
            )

            response_text2 = message2.content[0].text.strip()
            response_text2 = re.sub(r'```json\s*', '', response_text2)
            response_text2 = re.sub(r'```\s*$', '', response_text2)
            classification = json.loads(response_text2)

            content_type = classification.get("content_type", "noise")
            print(f"[AI] Candidate {candidate_num}: Stage 2 classified as '{content_type}'")

            # 문제가 아닌 경우 조기 종료
            if content_type in ["noise", "answer"]:
                return {
                    "is_problem": False,
                    "content_type": content_type,
                    "confidence": 0.0,
                    "boundary_markers": classification.get("boundary_markers", [])
                }

            # mixed인 경우 경고
            if content_type == "mixed" or classification.get("has_mixed_content", False):
                print(f"[WARNING] Candidate {candidate_num}: Mixed content detected - needs boundary separation")

            # solution인 경우 is_problem=False지만 정보는 기록
            if content_type == "solution":
                return {
                    "is_problem": False,
                    "content_type": "solution",
                    "confidence": classification.get("confidence", 0.8),
                    "boundary_markers": classification.get("boundary_markers", [])
                }

            # Stage 3: 상세 분석 및 경계 검증 (개선된 프롬프트)
            detailed_prompt = f"""이 이미지는 수학 {'문제' if content_type == 'problem' else '문제+해설 혼재 컨텐츠'}로 확인되었습니다.
정밀하게 분석하여 경계와 구성요소를 파악해주세요.

**필수 분석 항목**:

1. **문제 번호 추출**:
   - 다양한 형식 지원: 1., ①, (1), 1), ⑴, [1], 13-1, 01, 문1 등
   - 정확히 보이는 번호만 추출 (추측 금지)
   - 없으면 "unknown"

2. **경계 정밀 검증**:
   - 이미지의 상단/하단/좌측/우측 경계선이 문제 영역을 정확히 포함하는가?
   - 각 방향별로 평가:
     * "정확함": 경계가 컨텐츠를 딱 맞게 감쌈
     * "여유공간": 경계 밖에 불필요한 여백 포함
     * "잘림": 컨텐츠가 경계 밖으로 잘림

3. **컨텐츠 완전성**:
   - 문제가 완전한가, 일부만 잘렸는가?
   - 잘렸다면 어느 부분? (상단/하단/양쪽)
   - 다음 페이지로 이어지는 continuation 문제인가?

4. **그림/도표 탐지**:
   - 수학 그래프, 기하 도형, 표, 다이어그램 등
   - 각 그림의 위치를 상대 bbox로 표시
   - 좌표 정확도 중요: bbox가 그림을 정확히 감싸야 함

5. **해설 경계 탐지** (mixed 컨텐츠인 경우):
   - 문제 본문이 끝나고 해설이 시작되는 Y 좌표 찾기
   - 경계 마커 위치 (예: "답:"이 나타나는 Y 좌표)
   - 시각적 구분선이나 여백 위치

**출력 형식** (JSON만):
```json
{{
  "is_problem": true,
  "problem_number": "1",
  "incomplete": false,
  "continuation": false,

  "boundary_quality": {{
    "top": "정확함",
    "bottom": "잘림",
    "left": "정확함",
    "right": "여유공간"
  }},

  "has_diagram": true,
  "diagram_bboxes": [
    {{"x": 10, "y": 50, "w": 200, "h": 150, "type": "graph"}},
    {{"x": 220, "y": 60, "w": 100, "h": 100, "type": "geometry"}}
  ],

  "solution_boundary": {{
    "has_solution_in_image": {"true" if content_type == "mixed" else "false"},
    "solution_starts_at_y": 450,
    "boundary_marker": "답:",
    "boundary_marker_y": 445
  }},

  "confidence": 0.95,
  "issues": ["하단 잘림 - 다음 페이지 확인 필요"]
}}
```

**중요 주의사항**:
- 이미지 크기: {roi_image.size[0]}px (가로) x {roi_image.size[1]}px (세로)
- 모든 bbox 좌표는 이 이미지 기준 상대 좌표 (왼쪽 상단이 0,0)
- boundary_quality는 정확한 cropping을 위해 매우 중요
- 문제와 해설이 섞여있으면 solution_boundary를 정밀하게 찾아야 함
- JSON만 출력하세요 (설명 금지)"""

            # Stage 3 실행
            message3 = self.client.messages.create(
                model=self.model_name,
                max_tokens=1536,
                temperature=0.3,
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
                                "text": detailed_prompt
                            }
                        ]
                    }
                ]
            )

            response_text3 = message3.content[0].text.strip()
            response_text3 = re.sub(r'```json\s*', '', response_text3)
            response_text3 = re.sub(r'```\s*$', '', response_text3)
            result = json.loads(response_text3)

            # 결과에 분류 정보 추가
            result["content_type"] = content_type
            result["boundary_markers"] = classification.get("boundary_markers", [])

            # 경고 및 이슈 출력
            if result.get("incomplete"):
                print(f"[WARNING] Candidate {candidate_num}: Problem #{result.get('problem_number')} is incomplete")

            if result.get("issues"):
                for issue in result["issues"]:
                    print(f"  [ISSUE] {issue}")

            # boundary_quality 검증
            boundary_q = result.get("boundary_quality", {})
            if "잘림" in str(boundary_q.values()):
                print(f"  [BOUNDARY] Some edges are cut off: {boundary_q}")

            # mixed content 경계 정보
            if content_type == "mixed":
                sol_boundary = result.get("solution_boundary", {})
                if sol_boundary.get("has_solution_in_image"):
                    print(f"  [MIXED] Solution starts at Y={sol_boundary.get('solution_starts_at_y')} "
                          f"(marker: {sol_boundary.get('boundary_marker')})")

            return result

        except Exception as e:
            print(f"[ERROR] AI verification failed for candidate {candidate_num}: {e}")
            import traceback
            traceback.print_exc()
            return {"is_problem": False, "confidence": 0.0}

    def _page_to_image(self, page: fitz.Page, zoom: float = 1.5) -> Image.Image:
        """fitz.Page를 PIL Image로 변환"""
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return img

    def _analyze_page_structure(self, page_image: Image.Image, page_num: int) -> List[Dict]:
        """
        AI로 페이지 구조를 분석하여 문제 영역 감지

        Returns:
            해당 페이지의 문제 목록
        """
        # 이미지를 base64로 인코딩
        img_base64 = self._image_to_base64(page_image)

        prompt = """이 이미지는 수학 문제 PDF 페이지입니다.
페이지에 있는 모든 문제를 감지하고, 각 문제의 영역(bounding box)과 그림 영역을 찾아주세요.

**출력 형식** (JSON):
```json
{
  "problems": [
    {
      "problem_number": "1",
      "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
      "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
      "has_diagram": true
    },
    {
      "problem_number": "2",
      "problem_bbox": {"x": 50, "y": 450, "w": 500, "h": 350},
      "diagram_bboxes": [],
      "has_diagram": false
    }
  ]
}
```

**주의사항**:
1. 문제 번호는 정확히 추출 (1., 2., ①, ② 등 다양한 형식 가능)
2. bbox는 픽셀 좌표 (x, y는 왼쪽 상단 좌표, w는 너비, h는 높이)
3. 그림이 있으면 diagram_bboxes에 좌표 포함
4. 그림이 여러 개면 모두 포함 (배열로)
5. 이미지 크기: {image.size[0]} x {image.size[1]} 픽셀
6. JSON만 출력하고 다른 텍스트는 출력하지 마세요
"""

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=4096,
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
                                "text": prompt.replace("{image.size[0]}", str(page_image.size[0]))
                                              .replace("{image.size[1]}", str(page_image.size[1]))
                            }
                        ]
                    }
                ]
            )

            response_text = message.content[0].text.strip()

            # JSON 파싱
            import json

            # 코드 블록 제거 (```json ... ``` 형식)
            response_text = re.sub(r'```json\s*', '', response_text)
            response_text = re.sub(r'```\s*$', '', response_text)

            result = json.loads(response_text)

            # 페이지 번호 추가
            problems = result.get("problems", [])
            for prob in problems:
                prob["page"] = page_num

            return problems

        except Exception as e:
            print(f"[ERROR] Failed to analyze page {page_num}: {e}")
            return []

    def extract_problem_text(self, pdf_path: str, page_num: int, bbox: Dict) -> str:
        """
        특정 영역의 문제 텍스트를 LaTeX로 추출

        Args:
            pdf_path: PDF 파일 경로
            page_num: 페이지 번호
            bbox: 영역 좌표 {"x": int, "y": int, "w": int, "h": int}

        Returns:
            LaTeX 텍스트
        """
        doc = fitz.open(pdf_path)
        page = doc[page_num]

        # 영역 이미지 추출
        rect = fitz.Rect(bbox["x"], bbox["y"], bbox["x"] + bbox["w"], bbox["y"] + bbox["h"])
        mat = fitz.Matrix(2.0, 2.0)  # 2배 해상도
        pix = page.get_pixmap(matrix=mat, clip=rect)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        doc.close()

        # LaTeX 추출
        latex = self._extract_latex_from_image(img, content_type="problem")
        return latex

    def extract_diagram_image(self, pdf_path: str, page_num: int, bbox: Dict, zoom: float = 2.0) -> Image.Image:
        """
        특정 영역의 그림을 이미지로 추출

        Args:
            pdf_path: PDF 파일 경로
            page_num: 페이지 번호
            bbox: 영역 좌표
            zoom: 확대 비율

        Returns:
            PIL Image
        """
        doc = fitz.open(pdf_path)
        page = doc[page_num]

        rect = fitz.Rect(bbox["x"], bbox["y"], bbox["x"] + bbox["w"], bbox["y"] + bbox["h"])
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, clip=rect)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        doc.close()
        return img

    def _extract_latex_from_image(self, image: Image.Image, content_type: str = "problem") -> str:
        """
        이미지에서 LaTeX 텍스트 추출

        Args:
            image: PIL Image
            content_type: "problem" 또는 "solution"

        Returns:
            LaTeX 문자열
        """
        img_base64 = self._image_to_base64(image)

        if content_type == "problem":
            prompt = """이 이미지는 수학 문제입니다. 순수한 문제 본문만 LaTeX 형식으로 변환해주세요.

**변환 규칙**:
1. 인라인 수식: $...$
2. 디스플레이 수식: $$...$$
3. 분수: \\frac{분자}{분모}
4. 제곱근: \\sqrt{내용} 또는 \\sqrt[n]{내용}
5. 극한: \\lim_{{x \\to a}}
6. 적분: \\int_a^b
7. 그리스 문자: \\alpha, \\beta, \\theta 등
8. 부등호: \\leq, \\geq
9. 곱셈: \\times

**제외 사항**:
- 문제 번호는 제외
- 헤더, 푸터, 페이지 번호 제외
- 출처 정보나 메타 정보 제외

**출력**: 문제 본문만 LaTeX 텍스트로 출력하고 다른 설명은 하지 마세요.
"""
        else:  # solution
            prompt = """이 이미지는 수학 문제 해설입니다. 순수한 풀이 과정만 LaTeX 형식으로 변환해주세요.

**변환 규칙**:
1. 인라인 수식: $...$
2. 디스플레이 수식: $$...$$
3. 분수, 제곱근, 극한, 적분 등 모든 수식은 LaTeX로 변환
4. 단계별 풀이 과정은 그대로 유지

**제외 사항**:
- 문제 번호나 해설 번호 제외
- 헤더, 푸터, 페이지 번호 제외
- "정답:", "풀이:", "해설:" 같은 라벨 제외
- 출처나 메타 정보 제외

**출력**: 핵심 풀이 과정만 LaTeX 텍스트로 출력하고 다른 설명은 하지 마세요.
"""

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=4096,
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

            latex = message.content[0].text.strip()
            return latex

        except Exception as e:
            print(f"[ERROR] Failed to extract LaTeX: {e}")
            return ""

    def _split_mixed_bbox(self, problem_bbox: Dict, solution_boundary_y: int) -> Tuple[Dict, Dict]:
        """
        Mixed Content를 문제 bbox와 해설 bbox로 분리

        Args:
            problem_bbox: 원본 bbox {"x": int, "y": int, "w": int, "h": int}
            solution_boundary_y: 해설이 시작하는 Y 좌표 (bbox 내부 좌표)

        Returns:
            (problem_bbox, solution_bbox)
        """
        # 원본 bbox 정보
        x = problem_bbox["x"]
        y = problem_bbox["y"]
        w = problem_bbox["w"]
        h = problem_bbox["h"]

        # solution_boundary_y는 ROI 내부 좌표이므로 페이지 절대 좌표로 변환
        absolute_boundary_y = y + solution_boundary_y

        # 문제 영역 (시작 ~ 경계)
        problem_only_bbox = {
            "x": x,
            "y": y,
            "w": w,
            "h": solution_boundary_y  # 경계까지만
        }

        # 해설 영역 (경계 ~ 끝)
        solution_only_bbox = {
            "x": x,
            "y": absolute_boundary_y,
            "w": w,
            "h": h - solution_boundary_y  # 나머지 부분
        }

        print(f"[SPLIT] Mixed content split:")
        print(f"  - Problem: Y={problem_only_bbox['y']}~{problem_only_bbox['y'] + problem_only_bbox['h']}")
        print(f"  - Solution: Y={solution_only_bbox['y']}~{solution_only_bbox['y'] + solution_only_bbox['h']}")

        return problem_only_bbox, solution_only_bbox

    def _image_to_base64(self, image: Image.Image) -> str:
        """PIL Image를 base64 문자열로 변환"""
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_bytes = buffered.getvalue()
        return base64.b64encode(img_bytes).decode('utf-8')


# 사용 예시
if __name__ == "__main__":
    from new_killer.core.settings_manager import SettingsManager

    # API 키 로드
    settings = SettingsManager()
    api_key = settings.get_api_key()

    if not api_key:
        print("[ERROR] API key not found. Please set it in settings.json")
        exit(1)

    # 테스트 PDF 경로 (실제 파일로 교체 필요)
    test_pdf = r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_papers\test\test.pdf"

    import os
    if not os.path.exists(test_pdf):
        print(f"[ERROR] Test PDF not found: {test_pdf}")
        print("[INFO] Please provide a real PDF path for testing")
        exit(1)

    # AutoProblemSplitter 사용
    splitter = AutoProblemSplitter(api_key, model_name="claude-opus-4-1-20250805")

    # PDF 구조 분석
    problems = splitter.analyze_pdf_structure(test_pdf, max_pages=1)

    print(f"\n[OK] Detected {len(problems)} problems:")
    for prob in problems:
        print(f"  - Problem #{prob['problem_number']} on page {prob['page'] + 1}")
        print(f"    bbox: {prob['problem_bbox']}")
        print(f"    has_diagram: {prob['has_diagram']}")
