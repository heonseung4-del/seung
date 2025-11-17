"""
PDF 뷰어 UI 컴포넌트
PDF 파일 표시를 위한 UI 요소
"""

import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *


class PdfViewerComponent:
    """PDF 뷰어 UI 컴포넌트"""

    def __init__(self, parent, open_pdf_callback, prev_callback, next_callback,
                 zoom_in_callback, zoom_out_callback):
        """
        Args:
            parent: 부모 위젯
            open_pdf_callback: PDF 열기 콜백
            prev_callback: 이전 페이지 콜백
            next_callback: 다음 페이지 콜백
            zoom_in_callback: 확대 콜백
            zoom_out_callback: 축소 콜백
        """
        self.parent = parent
        self.open_pdf_callback = open_pdf_callback
        self.prev_callback = prev_callback
        self.next_callback = next_callback
        self.zoom_in_callback = zoom_in_callback
        self.zoom_out_callback = zoom_out_callback

        # UI 생성
        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 상단: 파일 열기 버튼
        self.top_frame = ttk.Frame(self.parent)
        self.top_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(
            self.top_frame,
            text="📂 PDF 열기",
            command=self.open_pdf_callback,
            bootstyle=PRIMARY
        ).pack(side=tk.LEFT, padx=2)

        self.pdf_label = ttk.Label(self.top_frame, text="PDF 파일을 열어주세요")
        self.pdf_label.pack(side=tk.LEFT, padx=10)

        # 중앙: Canvas
        canvas_frame = ttk.Frame(self.parent)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.pdf_canvas = tk.Canvas(canvas_frame, bg="white", width=600, height=800)
        self.pdf_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 스크롤바
        scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient=tk.VERTICAL,
            command=self.pdf_canvas.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.pdf_canvas.configure(yscrollcommand=scrollbar.set)

        # 하단: 네비게이션
        nav_frame = ttk.Frame(self.parent)
        nav_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(
            nav_frame,
            text="◀ 이전",
            command=self.prev_callback
        ).pack(side=tk.LEFT, padx=2)

        self.page_label = ttk.Label(nav_frame, text="0 / 0")
        self.page_label.pack(side=tk.LEFT, padx=10)

        ttk.Button(
            nav_frame,
            text="다음 ▶",
            command=self.next_callback
        ).pack(side=tk.LEFT, padx=2)

        ttk.Separator(nav_frame, orient=tk.VERTICAL).pack(
            side=tk.LEFT, padx=10, fill=tk.Y
        )

        ttk.Button(
            nav_frame,
            text="🔍+",
            command=self.zoom_in_callback
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            nav_frame,
            text="🔍-",
            command=self.zoom_out_callback
        ).pack(side=tk.LEFT, padx=2)

        self.zoom_label = ttk.Label(nav_frame, text="100%")
        self.zoom_label.pack(side=tk.LEFT, padx=10)

    def update_pdf_label(self, text):
        """PDF 파일명 라벨 업데이트"""
        self.pdf_label.config(text=text)

    def set_pdf_label(self, text):
        """update_pdf_label의 별칭"""
        self.update_pdf_label(text)

    def update_page_label(self, current, total):
        """페이지 라벨 업데이트"""
        self.page_label.config(text=f"{current} / {total}")

    def set_page_label(self, text):
        """페이지 라벨 직접 설정"""
        self.page_label.config(text=text)

    def update_zoom_label(self, zoom_percent):
        """줌 라벨 업데이트"""
        self.zoom_label.config(text=f"{zoom_percent}%")

    def set_zoom_label(self, text):
        """줌 라벨 직접 설정"""
        self.zoom_label.config(text=text)

    def get_canvas(self):
        """캔버스 위젯 반환"""
        return self.pdf_canvas
