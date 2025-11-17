"""
Triple Area Selector Module
3개 영역 선택 모듈 - PDF에서 문제/그림/해설 영역을 별도로 선택

이 모듈은 다음 기능을 제공합니다:
1. 문제 영역 선택 (빨간색 테두리)
2. 그림 영역 선택 (초록색 테두리)
3. 해설 영역 선택 (파란색 테두리)
4. 선택한 영역에서 이미지 추출
5. Vision API를 통한 LaTeX 추출
"""

import fitz  # PyMuPDF
import tkinter as tk
from tkinter import Canvas
from PIL import Image
import io
import base64
from typing import Optional, Tuple, Dict
import anthropic


class AreaType:
    """영역 유형 상수"""
    PROBLEM = "problem"       # 문제 영역
    DIAGRAM = "diagram"       # 그림 영역
    EXPLANATION = "explanation"  # 해설 영역


class TripleAreaSelector:
    """PDF에서 문제/그림/해설 영역을 별도로 선택하는 클래스"""

    def __init__(self, canvas: Canvas, pdf_document: fitz.Document):
        """
        Args:
            canvas: tkinter Canvas 위젯 (PDF 표시용)
            pdf_document: PyMuPDF Document 객체
        """
        self.canvas = canvas
        self.pdf_document = pdf_document

        # 선택 상태
        self.current_area_type = None
        self.is_selecting = False

        # 영역 정보
        self.problem_area = None     # {"page": int, "rect": fitz.Rect, "display_rect": tuple}
        self.diagram_area = None
        self.explanation_area = None

        # 드래그 중인 임시 좌표
        self.drag_start_x = 0
        self.drag_start_y = 0

        # Canvas에 그려진 사각형 ID
        self.problem_rect_id = None
        self.diagram_rect_id = None
        self.explanation_rect_id = None
        self.temp_rect_id = None

        # 현재 페이지 정보
        self.current_page = 0
        self.zoom_ratio = 1.0

        # 마우스 이벤트 바인딩
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)

    def start_problem_selection(self, page_num: int, zoom_ratio: float):
        """문제 영역 선택 시작"""
        self.current_area_type = AreaType.PROBLEM
        self.is_selecting = True
        self.current_page = page_num
        self.zoom_ratio = zoom_ratio

        if self.problem_rect_id:
            self.canvas.delete(self.problem_rect_id)
            self.problem_rect_id = None

        self.canvas.config(cursor="cross")

    def start_diagram_selection(self, page_num: int, zoom_ratio: float):
        """그림 영역 선택 시작"""
        self.current_area_type = AreaType.DIAGRAM
        self.is_selecting = True
        self.current_page = page_num
        self.zoom_ratio = zoom_ratio

        if self.diagram_rect_id:
            self.canvas.delete(self.diagram_rect_id)
            self.diagram_rect_id = None

        self.canvas.config(cursor="cross")

    def start_explanation_selection(self, page_num: int, zoom_ratio: float):
        """해설 영역 선택 시작"""
        self.current_area_type = AreaType.EXPLANATION
        self.is_selecting = True
        self.current_page = page_num
        self.zoom_ratio = zoom_ratio

        if self.explanation_rect_id:
            self.canvas.delete(self.explanation_rect_id)
            self.explanation_rect_id = None

        self.canvas.config(cursor="cross")

    def cancel_selection(self):
        """영역 선택 취소"""
        self.is_selecting = False
        self.current_area_type = None
        self.canvas.config(cursor="")

        if self.temp_rect_id:
            self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = None

    def clear_problem_area(self):
        """문제 영역 지우기"""
        if self.problem_rect_id:
            self.canvas.delete(self.problem_rect_id)
            self.problem_rect_id = None
        self.problem_area = None

    def clear_diagram_area(self):
        """그림 영역 지우기"""
        if self.diagram_rect_id:
            self.canvas.delete(self.diagram_rect_id)
            self.diagram_rect_id = None
        self.diagram_area = None

    def clear_explanation_area(self):
        """해설 영역 지우기"""
        if self.explanation_rect_id:
            self.canvas.delete(self.explanation_rect_id)
            self.explanation_rect_id = None
        self.explanation_area = None

    def clear_all(self):
        """모든 영역 지우기"""
        self.clear_problem_area()
        self.clear_diagram_area()
        self.clear_explanation_area()

    def _on_mouse_press(self, event):
        """마우스 클릭 시작"""
        if not self.is_selecting:
            return

        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _on_mouse_drag(self, event):
        """마우스 드래그 중"""
        if not self.is_selecting:
            return

        # 임시 사각형 제거
        if self.temp_rect_id:
            self.canvas.delete(self.temp_rect_id)

        # 색상 선택
        if self.current_area_type == AreaType.PROBLEM:
            color = "red"
        elif self.current_area_type == AreaType.DIAGRAM:
            color = "green"
        else:  # EXPLANATION
            color = "blue"

        # 새 임시 사각형 그리기
        self.temp_rect_id = self.canvas.create_rectangle(
            self.drag_start_x, self.drag_start_y,
            event.x, event.y,
            outline=color, width=2, dash=(5, 5)
        )

    def _on_mouse_release(self, event):
        """마우스 클릭 종료"""
        if not self.is_selecting:
            return

        # 임시 사각형 제거
        if self.temp_rect_id:
            self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = None

        # 최종 좌표
        x1 = min(self.drag_start_x, event.x)
        y1 = min(self.drag_start_y, event.y)
        x2 = max(self.drag_start_x, event.x)
        y2 = max(self.drag_start_y, event.y)

        # 너무 작은 영역은 무시
        if abs(x2 - x1) < 10 or abs(y2 - y1) < 10:
            self.cancel_selection()
            return

        # PDF 좌표로 변환 (렌더링 시 zoom_ratio * 2를 사용하므로 동일하게 적용)
        actual_zoom = self.zoom_ratio * 2
        pdf_rect = fitz.Rect(
            x1 / actual_zoom,
            y1 / actual_zoom,
            x2 / actual_zoom,
            y2 / actual_zoom
        )

        # 색상 선택
        if self.current_area_type == AreaType.PROBLEM:
            color = "red"
        elif self.current_area_type == AreaType.DIAGRAM:
            color = "green"
        else:  # EXPLANATION
            color = "blue"

        # 최종 사각형 그리기
        rect_id = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline=color, width=3
        )

        # 영역 정보 저장
        area_info = {
            "page": self.current_page,
            "rect": pdf_rect,
            "display_rect": (x1, y1, x2, y2)
        }

        if self.current_area_type == AreaType.PROBLEM:
            self.problem_area = area_info
            self.problem_rect_id = rect_id
        elif self.current_area_type == AreaType.DIAGRAM:
            self.diagram_area = area_info
            self.diagram_rect_id = rect_id
        else:  # EXPLANATION
            self.explanation_area = area_info
            self.explanation_rect_id = rect_id

        # 선택 모드 종료
        self.cancel_selection()

    def extract_image_from_area(self, area_type: str) -> Optional[Image.Image]:
        """
        선택한 영역을 이미지로 추출

        Args:
            area_type: "problem", "diagram", or "explanation"

        Returns:
            PIL Image 객체, 실패 시 None
        """
        if area_type == AreaType.PROBLEM:
            area_info = self.problem_area
        elif area_type == AreaType.DIAGRAM:
            area_info = self.diagram_area
        else:
            area_info = self.explanation_area

        if not area_info:
            print(f"⚠️ {area_type} 영역 정보가 없습니다.")
            return None

        try:
            page = self.pdf_document[area_info["page"]]
            rect = area_info["rect"]

            print(f"🖼️ 이미지 추출 중: 페이지 {area_info['page']}, 영역 {rect}")

            # 고해상도로 이미지 렌더링
            mat = fitz.Matrix(3.0, 3.0)  # 3배 확대
            pix = page.get_pixmap(matrix=mat, clip=rect)

            # 픽셀맵 유효성 검사
            if pix.width <= 0 or pix.height <= 0:
                print(f"❌ 유효하지 않은 이미지 크기: {pix.width}x{pix.height}")
                return None

            # PIL Image로 변환
            try:
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            except Exception as e1:
                try:
                    img_data = pix.tobytes("png")
                    img = Image.open(io.BytesIO(img_data))
                except Exception as e2:
                    try:
                        img_data = pix.tobytes("jpeg")
                        img = Image.open(io.BytesIO(img_data))
                    except Exception as e3:
                        print(f"❌ 모든 변환 방법 실패")
                        return None

            # 최종 이미지 유효성 검사
            if img.size[0] <= 0 or img.size[1] <= 0:
                print(f"❌ 변환된 이미지 크기가 유효하지 않음: {img.size}")
                return None

            print(f"✅ 이미지 추출 성공: {img.size[0]}x{img.size[1]} pixels")
            return img

        except Exception as e:
            import traceback
            print(f"❌ 이미지 추출 실패 ({area_type})")
            print(f"에러: {str(e)}")
            print(f"상세:\n{traceback.format_exc()}")
            return None

    def has_problem_area(self) -> bool:
        """문제 영역이 선택되었는지 확인"""
        return self.problem_area is not None

    def has_diagram_area(self) -> bool:
        """그림 영역이 선택되었는지 확인"""
        return self.diagram_area is not None

    def has_explanation_area(self) -> bool:
        """해설 영역이 선택되었는지 확인"""
        return self.explanation_area is not None

    def get_area_info(self, area_type: str) -> Optional[Dict]:
        """영역 정보 반환"""
        if area_type == AreaType.PROBLEM:
            return self.problem_area
        elif area_type == AreaType.DIAGRAM:
            return self.diagram_area
        else:
            return self.explanation_area

    def redraw_areas(self):
        """저장된 영역들을 다시 그리기 (페이지 전환 후 복원용)"""
        # 기존 사각형 제거
        if self.problem_rect_id:
            self.canvas.delete(self.problem_rect_id)
            self.problem_rect_id = None

        if self.diagram_rect_id:
            self.canvas.delete(self.diagram_rect_id)
            self.diagram_rect_id = None

        if self.explanation_rect_id:
            self.canvas.delete(self.explanation_rect_id)
            self.explanation_rect_id = None

        # 문제 영역 다시 그리기
        if self.problem_area and self.problem_area["page"] == self.current_page:
            x1, y1, x2, y2 = self.problem_area["display_rect"]
            self.problem_rect_id = self.canvas.create_rectangle(
                x1, y1, x2, y2,
                outline="red", width=3
            )

        # 그림 영역 다시 그리기
        if self.diagram_area and self.diagram_area["page"] == self.current_page:
            x1, y1, x2, y2 = self.diagram_area["display_rect"]
            self.diagram_rect_id = self.canvas.create_rectangle(
                x1, y1, x2, y2,
                outline="green", width=3
            )

        # 해설 영역 다시 그리기
        if self.explanation_area and self.explanation_area["page"] == self.current_page:
            x1, y1, x2, y2 = self.explanation_area["display_rect"]
            self.explanation_rect_id = self.canvas.create_rectangle(
                x1, y1, x2, y2,
                outline="blue", width=3
            )
