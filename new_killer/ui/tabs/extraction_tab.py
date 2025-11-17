"""
Extraction Tab - Phase 1
PDF 업로드 및 3개 영역 선택 후 LaTeX 추출
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledText
import fitz  # PyMuPDF
from PIL import Image, ImageTk
import threading
import os
import sys

# 상위 디렉토리 import를 위한 경로 추가
new_killer_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)

# 절대 임포트 사용 (main_launcher 호환성)
try:
    from new_killer.ui.pdf_viewer import PdfViewerComponent
    from new_killer.modules.triple_area_selector import TripleAreaSelector, AreaType
    from new_killer.modules.latex_extractor import LaTeXExtractor
    from new_killer.core.database_handler import DatabaseHandler
    from new_killer.core.settings_manager import SettingsManager
except ImportError:
    # 독립 실행 시 상대 임포트
    from ui.pdf_viewer import PdfViewerComponent
    from modules.triple_area_selector import TripleAreaSelector, AreaType
    from modules.latex_extractor import LaTeXExtractor
    from core.database_handler import DatabaseHandler
    from core.settings_manager import SettingsManager


class ExtractionTab:
    """Phase 1: PDF 영역 선택 및 LaTeX 추출 탭"""

    def __init__(self, parent, api_key: str = None):
        """
        Args:
            parent: 부모 위젯
            api_key: Anthropic API 키
        """
        self.parent = parent

        # 설정 관리자
        self.settings = SettingsManager()

        # API 키 (환경변수 > 파라미터 > 저장된 설정 순)
        self.api_key = api_key or self.settings.get_api_key()

        # PDF 관련
        self.pdf_document = None
        self.pdf_path = None
        self.current_page = 0
        self.zoom_ratio = self.settings.get_zoom_ratio()
        self.current_image = None

        # 영역 선택기
        self.area_selector = None

        # 추출된 LaTeX
        self.extracted_data = None
        self.saved_problem_id = None

        # UI 생성
        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 좌측: PDF 뷰어
        left_frame = ttk.Frame(self.parent)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # PDF 뷰어 컴포넌트
        self.pdf_viewer = PdfViewerComponent(
            parent=left_frame,
            open_pdf_callback=self.open_pdf,
            prev_callback=self.prev_page,
            next_callback=self.next_page,
            zoom_in_callback=self.zoom_in,
            zoom_out_callback=self.zoom_out
        )

        # PDF 뷰어의 top_frame에 영역 선택 버튼 추가 (같은 줄에 배치)
        ttk.Separator(self.pdf_viewer.top_frame, orient=tk.VERTICAL).pack(
            side=tk.LEFT, padx=10, fill=tk.Y
        )

        ttk.Button(
            self.pdf_viewer.top_frame,
            text="🔴 문제 선택",
            command=self.start_problem_selection,
            bootstyle=DANGER,
            width=12
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            self.pdf_viewer.top_frame,
            text="🟢 그림 선택",
            command=self.start_diagram_selection,
            bootstyle=SUCCESS,
            width=12
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            self.pdf_viewer.top_frame,
            text="🔵 해설 선택",
            command=self.start_explanation_selection,
            bootstyle=PRIMARY,
            width=12
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            self.pdf_viewer.top_frame,
            text="🗑️ 모두 지우기",
            command=self.clear_all_areas,
            bootstyle=SECONDARY,
            width=12
        ).pack(side=tk.LEFT, padx=2)

        # 우측: 추출 결과
        right_frame = ttk.Frame(self.parent)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # API 설정
        api_frame = ttk.LabelFrame(right_frame, text="🔑 API 설정", padding=10)
        api_frame.pack(fill=tk.X, padx=5, pady=5)

        # API 키 입력 (저장된 값 자동 로드)
        key_row = ttk.Frame(api_frame)
        key_row.pack(fill=tk.X, pady=2)
        ttk.Label(key_row, text="API Key:", width=10).pack(side=tk.LEFT)
        self.api_key_var = tk.StringVar(value=self.api_key or "")
        api_entry = ttk.Entry(key_row, textvariable=self.api_key_var, show="*", width=30)
        api_entry.pack(side=tk.LEFT, padx=5)
        # API 키 변경 시 자동 저장
        self.api_key_var.trace_add("write", self._on_api_key_changed)

        # 저장 버튼
        ttk.Button(
            key_row,
            text="💾",
            command=self._save_api_settings,
            bootstyle=SUCCESS,
            width=3
        ).pack(side=tk.LEFT)

        # AI 모델 선택 (저장된 값 자동 로드)
        model_row = ttk.Frame(api_frame)
        model_row.pack(fill=tk.X, pady=2)
        ttk.Label(model_row, text="AI 모델:", width=10).pack(side=tk.LEFT)
        self.model_var = tk.StringVar(value=self.settings.get_model_name())
        model_combo = ttk.Combobox(
            model_row,
            textvariable=self.model_var,
            values=[
                "claude-sonnet-4-20250514",
                "claude-3-5-sonnet-20241022",
                "claude-3-5-sonnet-20240620",
                "claude-opus-4-20250514",
                "claude-3-opus-20240229"
            ],
            state="normal",
            width=32
        )
        model_combo.pack(side=tk.LEFT, padx=5)
        # 모델 변경 시 자동 저장
        self.model_var.trace_add("write", self._on_model_changed)

        # 추출 버튼
        extract_frame = ttk.Frame(right_frame)
        extract_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(
            extract_frame,
            text="🚀 LaTeX 추출 시작",
            command=self.extract_latex,
            bootstyle=SUCCESS,
            width=20
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            extract_frame,
            text="💾 DB 저장",
            command=self.save_to_database,
            bootstyle=PRIMARY,
            width=15
        ).pack(side=tk.LEFT, padx=2)

        # 추출 결과
        result_frame = ttk.LabelFrame(right_frame, text="📄 추출 결과", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 탭으로 구분
        self.result_notebook = ttk.Notebook(result_frame)
        self.result_notebook.pack(fill=tk.BOTH, expand=True)

        # 문제 탭
        self.problem_text = ScrolledText(self.result_notebook, height=10, wrap=tk.WORD)
        self.result_notebook.add(self.problem_text, text="🔴 문제")

        # 그림 탭
        self.diagram_text = ScrolledText(self.result_notebook, height=10, wrap=tk.WORD)
        self.result_notebook.add(self.diagram_text, text="🟢 그림")

        # 해설 탭
        self.explanation_text = ScrolledText(self.result_notebook, height=10, wrap=tk.WORD)
        self.result_notebook.add(self.explanation_text, text="🔵 해설")

    def open_pdf(self):
        """PDF 파일 열기"""
        file_path = filedialog.askopenfilename(
            title="PDF 파일 선택",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not file_path:
            return

        try:
            self.pdf_document = fitz.open(file_path)
            self.pdf_path = file_path
            self.current_page = 0
            self.zoom_ratio = 1.0

            # 영역 선택기 초기화
            canvas = self.pdf_viewer.get_canvas()
            self.area_selector = TripleAreaSelector(canvas, self.pdf_document)

            # PDF 표시
            self.render_page()
            self.pdf_viewer.update_pdf_label(os.path.basename(file_path))
            self.pdf_viewer.update_page_label(1, len(self.pdf_document))

        except Exception as e:
            messagebox.showerror("오류", f"PDF 열기 실패:\n{str(e)}")

    def render_page(self):
        """현재 페이지 렌더링"""
        if not self.pdf_document:
            return

        try:
            page = self.pdf_document[self.current_page]
            mat = fitz.Matrix(self.zoom_ratio * 2, self.zoom_ratio * 2)
            pix = page.get_pixmap(matrix=mat)

            # PIL Image로 변환
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            self.current_image = ImageTk.PhotoImage(img)

            # Canvas에 표시
            canvas = self.pdf_viewer.get_canvas()
            canvas.delete("all")
            canvas.create_image(0, 0, anchor="nw", image=self.current_image)
            canvas.config(scrollregion=canvas.bbox("all"))

            # 영역 다시 그리기
            if self.area_selector:
                self.area_selector.current_page = self.current_page
                self.area_selector.zoom_ratio = self.zoom_ratio
                self.area_selector.redraw_areas()

        except Exception as e:
            print(f"페이지 렌더링 실패: {e}")

    def prev_page(self):
        """이전 페이지"""
        if self.pdf_document and self.current_page > 0:
            self.current_page -= 1
            self.render_page()
            self.pdf_viewer.update_page_label(self.current_page + 1, len(self.pdf_document))

    def next_page(self):
        """다음 페이지"""
        if self.pdf_document and self.current_page < len(self.pdf_document) - 1:
            self.current_page += 1
            self.render_page()
            self.pdf_viewer.update_page_label(self.current_page + 1, len(self.pdf_document))

    def zoom_in(self):
        """확대"""
        self.zoom_ratio = min(self.zoom_ratio + 0.2, 3.0)
        self.render_page()
        self.pdf_viewer.update_zoom_label(int(self.zoom_ratio * 100))

    def zoom_out(self):
        """축소"""
        self.zoom_ratio = max(self.zoom_ratio - 0.2, 0.5)
        self.render_page()
        self.pdf_viewer.update_zoom_label(int(self.zoom_ratio * 100))

    def start_problem_selection(self):
        """문제 영역 선택 시작"""
        if not self.area_selector:
            messagebox.showwarning("경고", "먼저 PDF 파일을 열어주세요.")
            return
        self.area_selector.start_problem_selection(self.current_page, self.zoom_ratio)

    def start_diagram_selection(self):
        """그림 영역 선택 시작"""
        if not self.area_selector:
            messagebox.showwarning("경고", "먼저 PDF 파일을 열어주세요.")
            return
        self.area_selector.start_diagram_selection(self.current_page, self.zoom_ratio)

    def start_explanation_selection(self):
        """해설 영역 선택 시작"""
        if not self.area_selector:
            messagebox.showwarning("경고", "먼저 PDF 파일을 열어주세요.")
            return
        self.area_selector.start_explanation_selection(self.current_page, self.zoom_ratio)

    def clear_all_areas(self):
        """모든 영역 지우기"""
        if self.area_selector:
            self.area_selector.clear_all()

    def extract_latex(self):
        """LaTeX 추출"""
        if not self.area_selector:
            messagebox.showwarning("경고", "먼저 PDF를 열고 영역을 선택해주세요.")
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")
            return

        model_name = self.model_var.get()

        # 스레드로 실행
        thread = threading.Thread(target=self._extract_latex_thread, args=(api_key, model_name), daemon=True)
        thread.start()

    def _extract_latex_thread(self, api_key: str, model_name: str):
        """LaTeX 추출 스레드"""
        try:
            # 이미지 추출
            problem_img = self.area_selector.extract_image_from_area(AreaType.PROBLEM)
            diagram_img = self.area_selector.extract_image_from_area(AreaType.DIAGRAM)
            explanation_img = self.area_selector.extract_image_from_area(AreaType.EXPLANATION)

            if not problem_img and not diagram_img and not explanation_img:
                self.parent.after(0, lambda: messagebox.showwarning("경고", "선택된 영역이 없습니다."))
                return

            # LaTeX 추출 (선택한 모델 사용)
            print(f"🤖 사용 모델: {model_name}")
            extractor = LaTeXExtractor(api_key=api_key, model_name=model_name)
            self.extracted_data = extractor.extract_all_three(problem_img, diagram_img, explanation_img)

            # UI 업데이트
            self.parent.after(0, self._update_result_ui)

        except Exception as e:
            import traceback
            error_msg = f"LaTeX 추출 실패:\n{str(e)}\n\n{traceback.format_exc()}"
            self.parent.after(0, lambda: messagebox.showerror("오류", error_msg))

    def _update_result_ui(self):
        """결과 UI 업데이트"""
        if not self.extracted_data:
            return

        # 문제
        self.problem_text.delete("1.0", tk.END)
        if self.extracted_data.get("problem_latex"):
            self.problem_text.insert("1.0", self.extracted_data["problem_latex"])

        # 그림
        self.diagram_text.delete("1.0", tk.END)
        if self.extracted_data.get("diagram_tikz"):
            self.diagram_text.insert("1.0", self.extracted_data["diagram_tikz"])

        # 해설
        self.explanation_text.delete("1.0", tk.END)
        if self.extracted_data.get("explanation_latex"):
            self.explanation_text.insert("1.0", self.extracted_data["explanation_latex"])

        messagebox.showinfo("완료", "LaTeX 추출이 완료되었습니다!")

    def save_to_database(self):
        """데이터베이스에 저장"""
        if not self.extracted_data:
            messagebox.showwarning("경고", "먼저 LaTeX를 추출해주세요.")
            return

        try:
            with DatabaseHandler() as db:
                db.initialize_database()

                self.saved_problem_id = db.save_problem(
                    pdf_name=os.path.basename(self.pdf_path) if self.pdf_path else "unknown.pdf",
                    page_number=self.current_page + 1,
                    problem_latex=self.extracted_data.get("problem_latex", ""),
                    diagram_tikz=self.extracted_data.get("diagram_tikz", ""),
                    explanation_latex=self.extracted_data.get("explanation_latex", ""),
                    model_used=self.model_var.get()  # 선택한 모델 저장
                )

            messagebox.showinfo("완료", f"데이터베이스에 저장되었습니다!\nProblem ID: {self.saved_problem_id}")

        except Exception as e:
            import traceback
            messagebox.showerror("오류", f"저장 실패:\n{str(e)}\n\n{traceback.format_exc()}")

    def get_saved_problem_id(self):
        """저장된 문제 ID 반환"""
        return self.saved_problem_id

    def _on_api_key_changed(self, *args):
        """API 키 변경 시 호출"""
        # 실시간 저장은 하지 않음 (보안상 이유)
        pass

    def _on_model_changed(self, *args):
        """모델 선택 변경 시 자동 저장"""
        model_name = self.model_var.get()
        if model_name:
            self.settings.set_model_name(model_name)
            print(f"✅ 모델 설정 저장: {model_name}")

    def _save_api_settings(self):
        """API 설정 수동 저장"""
        api_key = self.api_key_var.get().strip()
        model_name = self.model_var.get()

        if api_key:
            self.settings.set_api_key(api_key)
            messagebox.showinfo("저장 완료", "API 설정이 저장되었습니다!")
        else:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")
