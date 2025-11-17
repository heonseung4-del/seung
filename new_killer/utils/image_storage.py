"""
문제은행 이미지 저장 관리 유틸리티
그림을 파일 시스템에 저장하고 불러오는 기능
"""

import os
from PIL import Image
from typing import Optional
import shutil


class ImageStorage:
    """문제 이미지 파일 저장/관리"""

    def __init__(self, base_dir: str = None):
        """
        Args:
            base_dir: 이미지 저장 기본 경로 (기본값: new_killer/data/problem_images/)
        """
        if base_dir is None:
            # 기본 경로: new_killer/data/problem_images/
            module_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            base_dir = os.path.join(module_dir, "data", "problem_images")

        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def save_diagram_image(self, problem_id: int, image: Image.Image,
                          image_type: str = "diagram", image_index: int = 0) -> str:
        """
        문제 그림 이미지를 파일로 저장

        Args:
            problem_id: 문제 ID
            image: PIL Image 객체
            image_type: 이미지 타입 ("diagram", "problem_capture", "solution_capture")
            image_index: 이미지 인덱스 (문제당 여러 그림이 있는 경우)

        Returns:
            str: 저장된 파일의 상대 경로
        """
        # 문제별 폴더 생성: data/problem_images/{problem_id}/
        problem_dir = os.path.join(self.base_dir, str(problem_id))
        os.makedirs(problem_dir, exist_ok=True)

        # 파일명: diagram_000.png, diagram_001.png, ...
        filename = f"{image_type}_{image_index:03d}.png"
        file_path = os.path.join(problem_dir, filename)

        # PNG로 저장 (고품질)
        image.save(file_path, "PNG", optimize=True)

        # 상대 경로 반환 (DB에 저장용)
        relative_path = os.path.relpath(file_path, start=self.base_dir)
        return relative_path

    def get_diagram_image(self, relative_path: str) -> Optional[Image.Image]:
        """
        저장된 이미지 불러오기

        Args:
            relative_path: DB에 저장된 상대 경로

        Returns:
            PIL Image 객체 (없으면 None)
        """
        if not relative_path:
            return None

        full_path = os.path.join(self.base_dir, relative_path)

        if not os.path.exists(full_path):
            return None

        try:
            return Image.open(full_path)
        except Exception as e:
            print(f"[ERROR] Failed to load image: {full_path}, {e}")
            return None

    def get_diagram_image_path(self, relative_path: str) -> Optional[str]:
        """
        상대 경로를 절대 경로로 변환

        Args:
            relative_path: DB에 저장된 상대 경로

        Returns:
            절대 경로 (없으면 None)
        """
        if not relative_path:
            return None

        full_path = os.path.join(self.base_dir, relative_path)

        if os.path.exists(full_path):
            return full_path
        else:
            return None

    def delete_problem_images(self, problem_id: int) -> bool:
        """
        문제 삭제 시 관련 이미지 파일도 모두 삭제

        Args:
            problem_id: 문제 ID

        Returns:
            성공 여부
        """
        problem_dir = os.path.join(self.base_dir, str(problem_id))

        if not os.path.exists(problem_dir):
            return True  # 이미 없으면 성공으로 간주

        try:
            shutil.rmtree(problem_dir)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to delete images for problem {problem_id}: {e}")
            return False

    def get_all_images_for_problem(self, problem_id: int) -> list:
        """
        문제의 모든 이미지 파일 목록 반환

        Args:
            problem_id: 문제 ID

        Returns:
            파일 경로 리스트
        """
        problem_dir = os.path.join(self.base_dir, str(problem_id))

        if not os.path.exists(problem_dir):
            return []

        try:
            files = os.listdir(problem_dir)
            # PNG 파일만 필터링
            image_files = [f for f in files if f.lower().endswith('.png')]
            # 절대 경로로 변환
            full_paths = [os.path.join(problem_dir, f) for f in image_files]
            return sorted(full_paths)
        except Exception as e:
            print(f"[ERROR] Failed to list images for problem {problem_id}: {e}")
            return []

    def save_from_pdf_crop(self, problem_id: int, pdf_page, bbox: dict,
                          image_type: str = "diagram", zoom: float = 2.0) -> str:
        """
        PDF 페이지의 특정 영역을 크롭하여 이미지로 저장

        Args:
            problem_id: 문제 ID
            pdf_page: fitz.Page 객체
            bbox: {"x": int, "y": int, "w": int, "h": int}
            image_type: 이미지 타입
            zoom: 확대 비율 (2.0 = 2배 해상도)

        Returns:
            저장된 파일의 상대 경로
        """
        import fitz  # PyMuPDF

        # bbox를 fitz.Rect로 변환
        rect = fitz.Rect(bbox["x"], bbox["y"],
                        bbox["x"] + bbox["w"],
                        bbox["y"] + bbox["h"])

        # 고해상도 이미지 추출
        mat = fitz.Matrix(zoom, zoom)
        pix = pdf_page.get_pixmap(matrix=mat, clip=rect)

        # PIL Image로 변환
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        # 저장
        return self.save_diagram_image(problem_id, img, image_type)


# 사용 예시
if __name__ == "__main__":
    from PIL import Image, ImageDraw

    # 테스트용 이미지 생성
    img = Image.new("RGB", (300, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((50, 80), "Test Diagram", fill="black")

    # ImageStorage 사용
    storage = ImageStorage()

    # 이미지 저장
    problem_id = 999  # 테스트용
    rel_path = storage.save_diagram_image(problem_id, img, "diagram", 0)
    print(f"[OK] Image saved: {rel_path}")

    # 이미지 불러오기
    loaded_img = storage.get_diagram_image(rel_path)
    if loaded_img:
        print(f"[OK] Image loaded: {loaded_img.size}")
        loaded_img.close()  # 파일 핸들 닫기

    # 모든 이미지 목록
    all_images = storage.get_all_images_for_problem(problem_id)
    print(f"[OK] All images for problem {problem_id}: {all_images}")

    # 삭제
    success = storage.delete_problem_images(problem_id)
    print(f"[OK] Images deleted: {success}")
