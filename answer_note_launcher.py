# -*- coding: utf-8 -*-
"""
오답노트 자동 생성 런처 (5단계 통합 버전)
독립 실행 & 탭 모드 지원
✨ 경로 저장 기능 추가

1단계: 템플릿 생성 (학생명 치환)
2단계: 오답 문제 삽입 (시험지에서 추출)
3단계: 빠른정답 생성
4단계: 미주 레이아웃 조정
5단계: PDF 변환
"""

import sys
from pathlib import Path
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox
import threading
import os
import tkinter as tk
import json  # ✨ 설정 저장용

# ScrolledFrame import 시도
try:
    from ttkbootstrap.scrolled import ScrolledFrame

    SCROLLED_AVAILABLE = True
except ImportError:
    try:
        from ttkbootstrap import ScrolledFrame

        SCROLLED_AVAILABLE = True
    except ImportError:
        SCROLLED_AVAILABLE = False

# 모듈 경로 추가
sys.path.insert(0, str(Path(__file__).parent))

try:
    from modules.template_creator import TemplateCreator
    from modules.answer_inserter import AnswerInserter
    from modules.quick_answer_creator import QuickAnswerCreator
    from modules.endnote_layout_processor import EndnoteLayoutProcessor
    from modules.pdf_converter import PdfConverter

    MODULES_AVAILABLE = True
except ImportError as e:
    MODULES_AVAILABLE = False
    print(f"[WARNING] 오답노트 모듈 로딩 실패: {e}")  # 이모지 제거


class AnswerNoteLauncher:
    """오답노트 자동 생성 런처 (5단계)"""

    def __init__(self, root, standalone=True):
        """
        Args:
            root: 부모 위젯
            standalone: 독립 실행 여부 (True: 독립 실행, False: 탭 모드)
        """
        self.root = root
        self.standalone = standalone

        # 독립 실행 모드일 때만 창 설정
        if standalone:
            self.root.title("📝 오답노트 자동 생성 시스템")
            self.root.geometry("1000x900")

        # ✨ 설정 파일 경로
        self.settings_file = os.path.join("config", "answer_note_settings.json")

        # ✨ 설정 로드
        self.settings = self.load_settings()

        # 변수 (✨ 저장된 값으로 초기화)
        self.an_excel_file = tb.StringVar(value=self.settings.get('excel_file', ''))
        self.an_sample_file = tb.StringVar(value=self.settings.get('sample_file', ''))
        self.an_output_folder = tb.StringVar(value=self.settings.get('output_folder', ''))
        self.an_workbook_file = tb.StringVar(value=self.settings.get('workbook_file', ''))

        self.an_find_text = tb.StringVar(value=self.settings.get('find_text', '000'))
        self.an_spacing = tb.IntVar(value=self.settings.get('spacing', 15))

        # 체크박스
        self.an_enable_step1 = tb.BooleanVar(value=True)
        self.an_enable_step2 = tb.BooleanVar(value=True)
        self.an_enable_step3 = tb.BooleanVar(value=True)
        self.an_enable_step4 = tb.BooleanVar(value=True)
        self.an_enable_step5 = tb.BooleanVar(value=True)

        self.an_is_running = False

        self.create_widgets()

    # ========== ✨ 설정 저장/불러오기 메서드 ==========

    def load_settings(self):
        """설정 파일 로드"""
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                # 기본값 설정
                default_settings = {
                    'excel_file': '',
                    'sample_file': '',
                    'output_folder': '',
                    'workbook_file': '',
                    'find_text': '000',
                    'spacing': 15
                }
                # 누락된 키가 있으면 기본값 추가
                for key, value in default_settings.items():
                    if key not in settings:
                        settings[key] = value
                return settings
        except (FileNotFoundError, json.JSONDecodeError):
            # 기본 설정 반환
            return {
                'excel_file': '',
                'sample_file': '',
                'output_folder': '',
                'workbook_file': '',
                'find_text': '000',
                'spacing': 15
            }

    def save_settings(self):
        """설정 파일 저장"""
        self.settings['excel_file'] = self.an_excel_file.get()
        self.settings['sample_file'] = self.an_sample_file.get()
        self.settings['output_folder'] = self.an_output_folder.get()
        self.settings['workbook_file'] = self.an_workbook_file.get()
        self.settings['find_text'] = self.an_find_text.get()
        self.settings['spacing'] = self.an_spacing.get()

        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

    def reset_settings(self):
        """설정 초기화"""
        result = messagebox.askyesno(
            "설정 초기화",
            "모든 경로 설정을 초기화하시겠습니까?"
        )

        if result:
            self.an_excel_file.set('')
            self.an_sample_file.set('')
            self.an_output_folder.set('')
            self.an_workbook_file.set('')
            self.an_find_text.set('000')
            self.an_spacing.set(15)
            self.save_settings()
            messagebox.showinfo("완료", "설정이 초기화되었습니다.")

    # =================================================

    def create_widgets(self):
        """UI 생성"""
        # 전체 컨테이너
        main_container = tb.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True)

        # 왼쪽: 설정 영역
        left_frame = tb.Frame(main_container, padding=20)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # === 헤더 ===
        header_frame = tb.Frame(left_frame, bootstyle="success")
        header_frame.pack(fill=tk.X, pady=(0, 20))

        title = tb.Label(
            header_frame,
            text="📝 오답노트 자동 생성",
            font=("맑은 고딕", 20, "bold"),
            bootstyle="inverse-success"
        )
        title.pack(pady=15)

        # === 공통 입력 섹션 ===
        common_card = tb.Labelframe(
            left_frame,
            text="📂 기본 설정",
            padding=15,
            bootstyle="secondary"
        )
        common_card.pack(fill=tk.X, pady=(0, 15))

        # Excel 파일
        self._create_file_input(
            common_card,
            "학생 명단 Excel:",
            self.an_excel_file,
            self.browse_excel,
            "Excel 파일 (학생 이름 목록)"
        )

        # Sample 파일
        self._create_file_input(
            common_card,
            "Sample 한글 파일:",
            self.an_sample_file,
            self.browse_sample,
            "템플릿 한글 파일"
        )

        # 시험지 파일
        self._create_file_input(
            common_card,
            "시험지 한글 파일:",
            self.an_workbook_file,
            self.browse_workbook,
            "원본 시험지 한글 파일"
        )

        # 출력 폴더
        self._create_file_input(
            common_card,
            "출력 폴더:",
            self.an_output_folder,
            self.browse_output,
            "생성된 파일 저장 위치",
            is_folder=True
        )

        # ✨ 설정 초기화 버튼 추가
        reset_btn_frame = tb.Frame(common_card)
        reset_btn_frame.pack(fill=tk.X, pady=(10, 0))

        tb.Button(
            reset_btn_frame,
            text="🔄 경로 설정 초기화",
            command=self.reset_settings,
            bootstyle="info",
            width=20
        ).pack(side=tk.RIGHT)

        # === 단계별 설정 (스크롤 가능) ===
        if SCROLLED_AVAILABLE:
            step_scroll = ScrolledFrame(left_frame, autohide=True, height=250)
            step_scroll.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
            step_container = step_scroll
        else:
            step_container = tb.Frame(left_frame)
            step_container.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        # 1단계
        self._create_step_section(
            step_container,
            "1️⃣ 템플릿 생성",
            self.an_enable_step1,
            [
                ("치환 텍스트:", self.an_find_text, "Excel의 학생명과 치환할 텍스트 (예: 000)")
            ],
            bootstyle="info"
        )

        # 2단계
        self._create_step_section(
            step_container,
            "2️⃣ 오답 문제 삽입",
            self.an_enable_step2,
            [],
            bootstyle="warning"
        )

        # 3단계
        self._create_step_section(
            step_container,
            "3️⃣ 빠른정답 생성",
            self.an_enable_step3,
            [],
            bootstyle="success"
        )

        # 4단계
        self._create_step_section(
            step_container,
            "4️⃣ 미주 레이아웃 조정",
            self.an_enable_step4,
            [
                ("미주 간격 (줄):", self.an_spacing, "미주 사이 간격 (기본: 15줄)")
            ],
            bootstyle="primary"
        )

        # 5단계
        self._create_step_section(
            step_container,
            "5️⃣ PDF 변환",
            self.an_enable_step5,
            [],
            bootstyle="danger"
        )

        # === 실행 버튼 ===
        button_frame = tb.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))

        self.an_run_button = tb.Button(
            button_frame,
            text="🚀 전체 프로세스 실행",
            command=self.an_start_process,
            bootstyle="success",
            width=30
        )
        self.an_run_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5), ipady=15)

        self.an_stop_button = tb.Button(
            button_frame,
            text="⏹ 중지",
            command=self.an_stop_process,
            bootstyle="secondary",
            width=15,
            state=tk.DISABLED
        )
        self.an_stop_button.pack(side=tk.LEFT, padx=(5, 0), ipady=15)

        # === 오른쪽: 로그 및 진행률 ===
        right_frame = tb.Frame(main_container, padding=20)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 진행률
        progress_frame = tb.Labelframe(
            right_frame,
            text="📊 진행률",
            padding=15,
            bootstyle="success"
        )
        progress_frame.pack(fill=tk.X, pady=(0, 15))

        self.an_progress = tb.Progressbar(
            progress_frame,
            mode="determinate",
            bootstyle="info-striped",
            maximum=100
        )
        self.an_progress.pack(fill=tk.X, pady=(0, 10))

        self.an_progress_label = tb.Label(
            progress_frame,
            text="0.0%",
            font=("맑은 고딕", 14, "bold")
        )
        self.an_progress_label.pack()

        # 로그
        log_frame = tb.Labelframe(
            right_frame,
            text="📝 작업 로그",
            padding=15,
            bootstyle="info"
        )
        log_frame.pack(fill=tk.BOTH, expand=True)

        log_scroll = tb.Scrollbar(log_frame, bootstyle="info-round")
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.an_log_text = tk.Text(
            log_frame,
            height=20,
            font=("맑은 고딕", 9),
            yscrollcommand=log_scroll.set,
            wrap=tk.WORD,
            state=tk.DISABLED
        )
        self.an_log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.config(command=self.an_log_text.yview)

        # 로그 태그
        self.an_log_text.tag_config("success", foreground="#2ecc71")
        self.an_log_text.tag_config("error", foreground="#e74c3c")
        self.an_log_text.tag_config("warning", foreground="#f39c12")
        self.an_log_text.tag_config("info", foreground="#3498db")

    def _create_file_input(self, parent, label_text, var, command, tooltip="", is_folder=False):
        """파일/폴더 입력 위젯 생성 헬퍼"""
        frame = tb.Frame(parent)
        frame.pack(fill=tk.X, pady=5)

        label = tb.Label(frame, text=label_text, width=18, anchor="w")
        label.pack(side=tk.LEFT)

        entry = tb.Entry(frame, textvariable=var, state="readonly")
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        icon = "📁" if is_folder else "📄"
        btn = tb.Button(frame, text=icon, command=command, width=3, bootstyle="primary")
        btn.pack(side=tk.LEFT)

        if tooltip:
            self._create_tooltip(entry, tooltip)

    def _create_step_section(self, parent, title, enable_var, fields, bootstyle="primary"):
        """단계별 설정 섹션 생성"""
        card = tb.Labelframe(
            parent,
            text=title,
            padding=10,
            bootstyle=bootstyle
        )
        card.pack(fill=tk.X, pady=(0, 10))

        # 활성화 체크박스 (카드 색상과 동일)
        check = tb.Checkbutton(
            card,
            text="활성화",
            variable=enable_var,
            bootstyle=f"{bootstyle}-round-toggle"
        )
        check.pack(anchor="w", pady=(0, 5))

        # 추가 필드
        for field_label, field_var, field_tooltip in fields:
            field_frame = tb.Frame(card)
            field_frame.pack(fill=tk.X, pady=2)

            tb.Label(
                field_frame,
                text=field_label,
                width=15,
                anchor="w"
            ).pack(side=tk.LEFT)

            if isinstance(field_var, tb.IntVar):
                entry = tb.Spinbox(
                    field_frame,
                    from_=5,
                    to=50,
                    textvariable=field_var,
                    width=10
                )
            else:
                entry = tb.Entry(field_frame, textvariable=field_var, width=15)

            entry.pack(side=tk.LEFT, padx=(0, 5))

            if field_tooltip:
                self._create_tooltip(entry, field_tooltip)

    def _create_tooltip(self, widget, text):
        """툴팁 생성 (간단 버전)"""

        def on_enter(event):
            pass  # 실제 구현 시 Tooltip 위젯 사용

        def on_leave(event):
            pass

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    # === 파일 선택 ===

    def browse_excel(self):
        filename = filedialog.askopenfilename(
            title="Excel 파일 선택",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
            initialdir=os.path.dirname(self.an_excel_file.get()) if self.an_excel_file.get() else None
        )
        if filename:
            self.an_excel_file.set(filename)
            self.save_settings()  # ✨ 자동 저장

    def browse_sample(self):
        filename = filedialog.askopenfilename(
            title="Sample 한글 파일 선택",
            filetypes=[("Hangul files", "*.hwp *.hwpx *.hml"), ("All files", "*.*")],
            initialdir=os.path.dirname(self.an_sample_file.get()) if self.an_sample_file.get() else None
        )
        if filename:
            self.an_sample_file.set(filename)
            self.save_settings()  # ✨ 자동 저장

    def browse_output(self):
        foldername = filedialog.askdirectory(
            title="출력 폴더 선택",
            initialdir=self.an_output_folder.get() if self.an_output_folder.get() else None
        )
        if foldername:
            self.an_output_folder.set(foldername)
            self.save_settings()  # ✨ 자동 저장

    def browse_workbook(self):
        filename = filedialog.askopenfilename(
            title="시험지 한글 파일 선택",
            filetypes=[("Hangul files", "*.hwp *.hwpx *.hml"), ("All files", "*.*")],
            initialdir=os.path.dirname(self.an_workbook_file.get()) if self.an_workbook_file.get() else None
        )
        if filename:
            self.an_workbook_file.set(filename)
            self.save_settings()  # ✨ 자동 저장

    # === 로그 및 진행률 ===

    def an_log(self, message):
        """로그 출력"""
        self.an_log_text.configure(state=tk.NORMAL)

        # 태그 결정
        tag = "normal"
        if "✅" in message or "성공" in message or "완료" in message:
            tag = "success"
        elif "❌" in message or "실패" in message or "오류" in message:
            tag = "error"
        elif "⚠️" in message or "경고" in message:
            tag = "warning"
        elif "🚀" in message or "시작" in message:
            tag = "info"

        self.an_log_text.insert("end", message + "\n", tag)
        self.an_log_text.see("end")
        self.an_log_text.configure(state=tk.DISABLED)
        self.root.update()

    def an_update_progress(self, current, total):
        """진행률 업데이트"""
        progress_value = (current / total) * 100
        self.an_progress["value"] = progress_value
        self.an_progress_label.configure(text=f"{progress_value:.1f}%")
        self.root.update()

    # === 실행 및 중지 ===

    def an_start_process(self):
        """프로세스 시작 (스레드)"""
        thread = threading.Thread(target=self.an_run_process, daemon=True)
        thread.start()

    def an_run_process(self):
        """오답노트 생성 프로세스 실행 (스레드)"""

        def run():
            if self.an_is_running:
                messagebox.showwarning("⚠️ 경고", "이미 실행 중입니다!")
                return

            # 입력 검증
            if not self.an_excel_file.get() or not self.an_sample_file.get() or not self.an_output_folder.get():
                messagebox.showerror("❌ 오류", "기본 설정: Excel, Sample, 출력 폴더를 모두 선택하세요!")
                return

            if self.an_enable_step2.get():
                if not self.an_workbook_file.get():
                    messagebox.showerror("❌ 오류", "2단계 활성화 시: 시험지 파일이 필요합니다!")
                    return

            # ✨ 실행 전 설정 저장
            self.save_settings()

            self.an_is_running = True
            self.an_run_button.config(state=tk.DISABLED)
            self.an_stop_button.config(state=tk.NORMAL)

            try:
                self.an_log("=" * 70)
                self.an_log("🚀 오답노트 자동 생성 프로세스 시작")
                self.an_log("=" * 70)

                student_folder = os.path.join(self.an_output_folder.get(), "학생별파일")
                os.makedirs(student_folder, exist_ok=True)

                total_steps = sum([
                    self.an_enable_step1.get(),
                    self.an_enable_step2.get(),
                    self.an_enable_step3.get(),
                    self.an_enable_step4.get(),
                    self.an_enable_step5.get()
                ])
                current_step = 0

                # ==================== 1단계: 템플릿 생성 ====================
                if self.an_enable_step1.get():
                    current_step += 1
                    self.an_log(f"\n[{current_step}/{total_steps}] 1단계: 템플릿 생성")
                    creator = TemplateCreator(log_callback=self.an_log)

                    # ✅ 수정: create_templates → create_answer_notes
                    result = creator.create_answer_notes(
                        excel_file=self.an_excel_file.get(),
                        sample_file=self.an_sample_file.get(),
                        output_folder=student_folder,
                        find_text=self.an_find_text.get(),
                        progress_callback=lambda current, total: self.an_update_progress(
                            (current_step - 1) + (current / total), total_steps
                        )
                    )

                    # 결과 로깅
                    if result:
                        self.an_log(f"✅ 성공: {result['success']}개")
                        self.an_log(f"⏭️ 건너뜀: {result['skip']}개")
                        self.an_log(f"❌ 실패: {result['fail']}개")

                        if result.get('error_students'):
                            self.an_log(f"⚠️ 실패한 학생: {', '.join(result['error_students'])}")

                    self.an_update_progress(current_step, total_steps)

                # ==================== 2단계: 오답 문제 삽입 ====================
                if self.an_enable_step2.get():
                    current_step += 1
                    self.an_log(f"\n[{current_step}/{total_steps}] 2단계: 오답 문제 삽입")
                    inserter = AnswerInserter(log_callback=self.an_log)

                    # ✅ 수정: 파라미터 순서 변경 (excel_file 추가)
                    result = inserter.insert_answers(
                        excel_file=self.an_excel_file.get(),  # ✨ 추가됨
                        workbook_file=self.an_workbook_file.get(),
                        student_folder=student_folder,
                        progress_callback=lambda current, total: self.an_update_progress(
                            (current_step - 1) + (current / total), total_steps
                        )
                    )

                    # 결과 로깅
                    if result:
                        self.an_log(f"✅ 성공: {result['success']}개")
                        self.an_log(f"⏭️ 건너뜀: {result['skip']}개")
                        self.an_log(f"❌ 실패: {result['fail']}개")

                        if result.get('error_students'):
                            self.an_log(f"⚠️ 실패한 학생: {', '.join(result['error_students'])}")

                    self.an_update_progress(current_step, total_steps)

                # ==================== 3단계: 빠른정답 생성 ====================
                if self.an_enable_step3.get():
                    current_step += 1
                    self.an_log(f"\n[{current_step}/{total_steps}] 3단계: 빠른정답 생성")
                    quick = QuickAnswerCreator(log_callback=self.an_log)

                    # ✅ 수정: progress_callback 추가 및 결과 처리
                    result = quick.create_quick_answers(
                        student_folder=student_folder,
                        progress_callback=lambda current, total: self.an_update_progress(
                            (current_step - 1) + (current / total), total_steps
                        )
                    )

                    # 결과 로깅
                    if result:
                        self.an_log(f"✅ 성공: {result['success']}개")
                        self.an_log(f"⏭️ 건너뜀: {result['skip']}개")
                        self.an_log(f"❌ 실패: {result['fail']}개")

                        if result.get('error_files'):
                            self.an_log(f"⚠️ 실패한 파일: {', '.join(result['error_files'])}")

                    self.an_update_progress(current_step, total_steps)

                # ==================== 4단계: 미주 레이아웃 조정 ====================
                if self.an_enable_step4.get():
                    current_step += 1
                    self.an_log(f"\n[{current_step}/{total_steps}] 4단계: 미주 레이아웃 조정")
                    layout = EndnoteLayoutProcessor(log_callback=self.an_log)

                    # ✅ 수정: progress_callback 추가 및 결과 처리
                    result = layout.process_layouts(
                        student_folder=student_folder,
                        spacing=self.an_spacing.get(),
                        progress_callback=lambda current, total: self.an_update_progress(
                            (current_step - 1) + (current / total), total_steps
                        )
                    )

                    # 결과 로깅
                    if result:
                        self.an_log(f"✅ 성공: {result['success']}개")
                        self.an_log(f"⏭️ 건너뜀: {result['skip']}개")
                        self.an_log(f"❌ 실패: {result['fail']}개")

                        if result.get('error_files'):
                            self.an_log(f"⚠️ 실패한 파일: {', '.join(result['error_files'])}")

                    self.an_update_progress(current_step, total_steps)

                # ==================== 5단계: PDF 변환 ====================
                if self.an_enable_step5.get():
                    current_step += 1
                    self.an_log(f"\n[{current_step}/{total_steps}] 5단계: PDF 변환")
                    converter = PdfConverter(log_callback=self.an_log)

                    # ✅ 수정: progress_callback 추가 및 결과 처리
                    pdf_output_folder = os.path.join(student_folder, "PDF")
                    result = converter.convert_to_pdf(
                        input_folder=student_folder,
                        output_folder=pdf_output_folder,
                        progress_callback=lambda current, total: self.an_update_progress(
                            (current_step - 1) + (current / total), total_steps
                        )
                    )

                    # 결과 로깅
                    if result:
                        self.an_log(f"✅ 성공: {result['success']}개")
                        self.an_log(f"⏭️ 건너뜀: {result['skip']}개")
                        self.an_log(f"❌ 실패: {result['fail']}개")
                        self.an_log(f"📁 PDF 저장 위치: {result['pdf_folder']}")

                        if result.get('error_files'):
                            self.an_log(f"⚠️ 실패한 파일: {', '.join(result['error_files'])}")

                    self.an_update_progress(current_step, total_steps)

                self.an_log("\n" + "=" * 70)
                self.an_log("✅ 모든 프로세스 완료!")
                self.an_log("=" * 70)

                messagebox.showinfo("완료", "오답노트 생성이 완료되었습니다!")

            except Exception as e:
                import traceback
                error_detail = traceback.format_exc()
                self.an_log(f"\n❌ 오류 발생: {e}")
                self.an_log(f"\n상세 오류:\n{error_detail}")
                messagebox.showerror("오류", f"프로세스 실행 중 오류가 발생했습니다:\n{e}")

            finally:
                self.an_is_running = False
                self.an_run_button.config(state=tk.NORMAL)
                self.an_stop_button.config(state=tk.DISABLED)

        # 스레드 실행
        threading.Thread(target=run, daemon=True).start()

    def an_stop_process(self):
        """프로세스 중지 (추후 구현)"""
        self.an_log("\n⏹ 중지 요청됨 (구현 예정)")
        messagebox.showinfo("중지", "중지 기능은 추후 구현 예정입니다.")


# 독립 실행
if __name__ == "__main__":
    root = tb.Window(themename="minty")
    app = AnswerNoteLauncher(root, standalone=True)
    root.mainloop()