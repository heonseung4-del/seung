"""
AI 문제 인식 경계(bounding box) 시각화 유틸리티

PDF에서 AI가 인식한 문제 영역, 그림 영역을 원본 이미지 위에 시각화하여
AI의 문제 인식 정확도를 검증할 수 있는 이미지를 생성합니다.
"""

import os
import io
import json
from typing import List, Dict, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import fitz  # PyMuPDF


class BBoxVisualizer:
    """Bounding Box 시각화 클래스"""

    # 색상 정의 (RGB)
    COLOR_PROBLEM = (255, 0, 0)      # 빨간색: 문제 영역
    COLOR_DIAGRAM = (0, 0, 255)      # 파란색: 그림 영역
    COLOR_SOLUTION = (0, 255, 0)     # 녹색: 해설 영역

    # 투명도 및 선 굵기
    LINE_WIDTH = 3
    LABEL_FONT_SIZE = 24

    def __init__(self, output_dir: str = None):
        """
        초기화

        Args:
            output_dir: 검증 이미지를 저장할 디렉토리 (기본값: new_killer/data/verification_images/)
        """
        if output_dir is None:
            # 기본 출력 디렉토리
            script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            output_dir = os.path.join(script_dir, "data", "verification_images")

        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        # 폰트 설정 (시스템 폰트 사용)
        self.font = self._get_font()

    def _get_font(self) -> ImageFont.FreeTypeFont:
        """시스템 폰트 가져오기"""
        try:
            # Windows 한글 폰트
            font_paths = [
                "C:\\Windows\\Fonts\\malgun.ttf",  # 맑은 고딕
                "C:\\Windows\\Fonts\\gulim.ttc",   # 굴림
                "C:\\Windows\\Fonts\\arial.ttf",   # Arial (영문)
            ]

            for font_path in font_paths:
                if os.path.exists(font_path):
                    return ImageFont.truetype(font_path, self.LABEL_FONT_SIZE)

            # 폰트를 찾지 못한 경우 기본 폰트
            return ImageFont.load_default()
        except Exception:
            return ImageFont.load_default()

    def pdf_page_to_image(self, pdf_path: str, page_num: int, zoom: float = 2.0) -> Image.Image:
        """
        PDF 페이지를 고해상도 이미지로 변환

        Args:
            pdf_path: PDF 파일 경로
            page_num: 페이지 번호 (0부터 시작)
            zoom: 확대 배율 (기본값: 2.0)

        Returns:
            PIL Image 객체
        """
        doc = fitz.open(pdf_path)
        page = doc[page_num]

        # 고해상도 변환
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        # PIL Image로 변환
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))

        doc.close()
        return img

    def draw_bbox(
        self,
        img: Image.Image,
        bbox: Dict[str, int],
        color: Tuple[int, int, int],
        label: str = None,
        zoom: float = 2.0
    ) -> Image.Image:
        """
        이미지에 bounding box 그리기

        Args:
            img: PIL Image 객체
            bbox: {"x": int, "y": int, "w": int, "h": int} 형식의 bbox
            color: RGB 색상 튜플 (r, g, b)
            label: bbox 위에 표시할 라벨 (예: "문제 1")
            zoom: PDF 변환 시 사용한 확대 배율 (좌표 스케일링용)

        Returns:
            bbox가 그려진 PIL Image 객체
        """
        draw = ImageDraw.Draw(img)

        # bbox 좌표 (zoom에 맞춰 스케일링)
        x = int(bbox["x"] * zoom)
        y = int(bbox["y"] * zoom)
        w = int(bbox["w"] * zoom)
        h = int(bbox["h"] * zoom)

        # 사각형 그리기
        draw.rectangle(
            [(x, y), (x + w, y + h)],
            outline=color,
            width=self.LINE_WIDTH
        )

        # 라벨 그리기
        if label:
            # 라벨 배경 사각형
            label_bbox = draw.textbbox((x, y - 30), label, font=self.font)
            draw.rectangle(label_bbox, fill=color)

            # 라벨 텍스트 (흰색)
            draw.text((x, y - 30), label, fill=(255, 255, 255), font=self.font)

        return img

    def visualize_problem_structure(
        self,
        pdf_path: str,
        page_num: int,
        problem_structures: List[Dict],
        zoom: float = 2.0,
        save_filename: str = None
    ) -> str:
        """
        문제 구조(problem_structures)를 시각화한 이미지 생성

        Args:
            pdf_path: PDF 파일 경로
            page_num: 페이지 번호 (0부터 시작)
            problem_structures: AutoProblemSplitter.analyze_pdf_structure() 결과
                [
                    {
                        "problem_number": "1",
                        "page": 0,
                        "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
                        "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
                        "has_diagram": True
                    },
                    ...
                ]
            zoom: PDF 변환 시 확대 배율
            save_filename: 저장할 파일명 (없으면 자동 생성)

        Returns:
            저장된 이미지 파일 경로
        """
        # PDF 페이지를 이미지로 변환
        img = self.pdf_page_to_image(pdf_path, page_num, zoom)

        # 해당 페이지의 문제만 필터링
        page_problems = [p for p in problem_structures if p.get("page") == page_num]

        # 각 문제의 bbox 그리기
        for problem in page_problems:
            problem_number = problem.get("problem_number", "?")

            # 문제 영역 그리기 (빨간색)
            if "problem_bbox" in problem:
                img = self.draw_bbox(
                    img,
                    problem["problem_bbox"],
                    self.COLOR_PROBLEM,
                    label=f"문제 {problem_number}",
                    zoom=zoom
                )

            # 그림 영역 그리기 (파란색)
            if problem.get("has_diagram") and "diagram_bboxes" in problem:
                for idx, diagram_bbox in enumerate(problem["diagram_bboxes"]):
                    img = self.draw_bbox(
                        img,
                        diagram_bbox,
                        self.COLOR_DIAGRAM,
                        label=f"그림 {problem_number}-{idx+1}" if len(problem["diagram_bboxes"]) > 1 else f"그림 {problem_number}",
                        zoom=zoom
                    )

        # 파일명 생성
        if save_filename is None:
            pdf_basename = os.path.splitext(os.path.basename(pdf_path))[0]
            save_filename = f"{pdf_basename}_page_{page_num}_verification.png"

        # 이미지 저장
        save_path = os.path.join(self.output_dir, save_filename)
        img.save(save_path, "PNG", quality=95)

        return save_path

    def visualize_db_problem(
        self,
        pdf_path: str,
        page_num: int,
        db_problems: List[Dict],
        zoom: float = 2.0,
        save_filename: str = None
    ) -> str:
        """
        데이터베이스에 저장된 문제 정보를 시각화

        Args:
            pdf_path: PDF 파일 경로
            page_num: 페이지 번호
            db_problems: 데이터베이스에서 조회한 문제 리스트
                [
                    {
                        "problem_number": "1",
                        "problem_bbox": '{"x": 50, "y": 100, "w": 500, "h": 300}',  # JSON 문자열
                        "diagram_bbox": '{"x": 50, "y": 150, "w": 200, "h": 200}',
                        "solution_bbox": '{"x": 50, "y": 500, "w": 500, "h": 200}',
                        ...
                    },
                    ...
                ]
            zoom: PDF 변환 시 확대 배율
            save_filename: 저장할 파일명

        Returns:
            저장된 이미지 파일 경로
        """
        # PDF 페이지를 이미지로 변환
        img = self.pdf_page_to_image(pdf_path, page_num, zoom)

        # 각 문제의 bbox 그리기
        for problem in db_problems:
            problem_number = problem.get("problem_number", "?")

            # JSON 문자열을 딕셔너리로 변환
            problem_bbox = self._parse_bbox(problem.get("problem_bbox"))
            diagram_bbox = self._parse_bbox(problem.get("diagram_bbox"))
            solution_bbox = self._parse_bbox(problem.get("solution_bbox"))

            # 문제 영역 그리기 (빨간색)
            if problem_bbox:
                img = self.draw_bbox(
                    img,
                    problem_bbox,
                    self.COLOR_PROBLEM,
                    label=f"문제 {problem_number}",
                    zoom=zoom
                )

            # 그림 영역 그리기 (파란색)
            if diagram_bbox:
                img = self.draw_bbox(
                    img,
                    diagram_bbox,
                    self.COLOR_DIAGRAM,
                    label=f"그림 {problem_number}",
                    zoom=zoom
                )

            # 해설 영역 그리기 (녹색)
            if solution_bbox:
                img = self.draw_bbox(
                    img,
                    solution_bbox,
                    self.COLOR_SOLUTION,
                    label=f"해설 {problem_number}",
                    zoom=zoom
                )

        # 파일명 생성
        if save_filename is None:
            pdf_basename = os.path.splitext(os.path.basename(pdf_path))[0]
            save_filename = f"{pdf_basename}_page_{page_num}_db_verification.png"

        # 이미지 저장
        save_path = os.path.join(self.output_dir, save_filename)
        img.save(save_path, "PNG", quality=95)

        return save_path

    def _parse_bbox(self, bbox_json: Optional[str]) -> Optional[Dict[str, int]]:
        """
        JSON 문자열을 bbox 딕셔너리로 변환

        Args:
            bbox_json: JSON 문자열 또는 None

        Returns:
            bbox 딕셔너리 또는 None
        """
        if not bbox_json:
            return None

        try:
            if isinstance(bbox_json, str):
                return json.loads(bbox_json)
            elif isinstance(bbox_json, dict):
                return bbox_json
        except (json.JSONDecodeError, TypeError):
            return None

        return None

    def visualize_all_pages(
        self,
        pdf_path: str,
        problem_structures: List[Dict],
        zoom: float = 2.0,
        max_pages: int = None
    ) -> List[str]:
        """
        PDF의 모든 페이지에 대해 검증 이미지 생성

        Args:
            pdf_path: PDF 파일 경로
            problem_structures: 모든 페이지의 문제 구조 리스트
            zoom: PDF 변환 시 확대 배율
            max_pages: 최대 페이지 수 (None이면 전체)

        Returns:
            생성된 이미지 파일 경로 리스트
        """
        # 페이지 번호 추출
        pages = set(p.get("page", 0) for p in problem_structures)
        pages = sorted(pages)

        if max_pages:
            pages = pages[:max_pages]

        # 각 페이지별로 이미지 생성
        image_paths = []
        for page_num in pages:
            try:
                image_path = self.visualize_problem_structure(
                    pdf_path,
                    page_num,
                    problem_structures,
                    zoom
                )
                image_paths.append(image_path)
            except Exception as e:
                print(f"페이지 {page_num} 시각화 실패: {e}")

        return image_paths


# 편의 함수들

def visualize_import_result(
    pdf_path: str,
    problem_structures: List[Dict],
    output_dir: str = None,
    zoom: float = 2.0
) -> List[str]:
    """
    문제 가져오기 결과를 시각화 (간편 함수)

    Args:
        pdf_path: PDF 파일 경로
        problem_structures: AutoProblemSplitter.analyze_pdf_structure() 결과
        output_dir: 출력 디렉토리
        zoom: 확대 배율

    Returns:
        생성된 이미지 파일 경로 리스트
    """
    visualizer = BBoxVisualizer(output_dir)
    return visualizer.visualize_all_pages(pdf_path, problem_structures, zoom)


def visualize_single_page(
    pdf_path: str,
    page_num: int,
    problem_structures: List[Dict],
    output_dir: str = None,
    zoom: float = 2.0
) -> str:
    """
    단일 페이지만 시각화 (간편 함수)

    Args:
        pdf_path: PDF 파일 경로
        page_num: 페이지 번호
        problem_structures: 문제 구조 리스트
        output_dir: 출력 디렉토리
        zoom: 확대 배율

    Returns:
        생성된 이미지 파일 경로
    """
    visualizer = BBoxVisualizer(output_dir)
    return visualizer.visualize_problem_structure(pdf_path, page_num, problem_structures, zoom)


# 테스트 코드
if __name__ == "__main__":
    import io

    # 임시 테스트용 문제 구조
    test_structures = [
        {
            "problem_number": "1",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
            "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
            "has_diagram": True
        },
        {
            "problem_number": "2",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 450, "w": 500, "h": 250},
            "diagram_bboxes": [],
            "has_diagram": False
        }
    ]

    # 사용 예시
    # visualizer = BBoxVisualizer()
    # image_path = visualizer.visualize_problem_structure(
    #     "test.pdf",
    #     0,
    #     test_structures,
    #     zoom=2.0
    # )
    # print(f"검증 이미지 생성됨: {image_path}")
