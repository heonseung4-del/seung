# -*- coding: utf-8 -*-
"""
통합 학급 관리 런처
OMR 채점 및 기타 모듈들을 탭으로 통합
시험지 검색/삭제/편집 기능 추가
결과 저장 위치 선택 기능 추가
✨ OMR 이미지 폴더 경로 저장 기능 추가
"""

import sys
import os

# ✨ 현재 파일의 디렉토리를 Python 경로에 추가 (어디서든 import 가능)
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import tkinter as tk
from tkinter import filedialog
import ttkbootstrap as tb
from ttkbootstrap.dialogs import Messagebox
import json
from datetime import datetime
from modules import omr_grader


class OMRLauncher:
    """OMR 채점 런처 (탭 모드 지원)"""

    def __init__(self, root, as_tab=False, parent_launcher=None):
        self.root = root
        self.as_tab = as_tab
        self.parent_launcher = parent_launcher  # ✨ 메인 런처 참조 저장

        if not as_tab:
            self.root.title("OMR 채점 런처")
            self.root.geometry("700x950")

        self.config_file = os.path.join("config", "exam_config.json")
        self.settings_file = os.path.join("config", "omr_settings.json")

        self.saved_exams = self.load_exam_configs()
        self.settings = self.load_settings()

        # ✨ 저장된 폴더 경로 불러오기
        self.folder_path = self.settings.get('folder_path', None)

        self.answer_key = {}
        self.subjective_answers = {}

        # ✨ 시험지 ID 저장 (DB 연결용)
        self.exam_id = None

        # ✨ 최근 채점 결과 저장
        self.last_result_path = None
        self.last_results = None  # ✨ 채점 결과 데이터 (DB 저장용)

        self.create_widgets()

        # ✨ 저장된 경로가 있으면 UI에 표시
        if self.folder_path:
            self.folder_label.config(text=f"선택된 폴더: {self.folder_path}")
            self.check_ready()

    def load_exam_configs(self):
        """저장된 시험지 설정 불러오기"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)

                # ✨ JSON에서 불러온 문자열 키를 정수로 변환
                for exam_name, exam_data in raw_data.items():
                    if 'answer_key' in exam_data:
                        # 객관식 정답의 키를 int로 변환
                        exam_data['answer_key'] = {
                            int(k): v for k, v in exam_data['answer_key'].items()
                        }
                    if 'subjective_answers' in exam_data:
                        # 주관식 정답의 키를 int로 변환
                        exam_data['subjective_answers'] = {
                            int(k): v for k, v in exam_data['subjective_answers'].items()
                        }

                return raw_data
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_exam_configs(self):
        """시험지 설정 저장"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.saved_exams, f, ensure_ascii=False, indent=2)

    def load_settings(self):
        """설정 파일 로드"""
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                # 기본값 설정
                if 'output_folder' not in settings:
                    settings['output_folder'] = os.path.join(os.getcwd(), "data", "results")
                if 'auto_open_folder' not in settings:
                    settings['auto_open_folder'] = True
                # ✨ folder_path 기본값 추가
                if 'folder_path' not in settings:
                    settings['folder_path'] = None
                # ✨ API 키 기본값 추가
                if 'anthropic_api_key' not in settings:
                    settings['anthropic_api_key'] = None
                # ✨ 모델명 기본값 추가
                if 'ai_model' not in settings:
                    settings['ai_model'] = "claude-sonnet-4-20250514"
                return settings
        except (FileNotFoundError, json.JSONDecodeError):
            # 기본 설정
            return {
                'output_folder': os.path.join(os.getcwd(), "data", "results"),
                'auto_open_folder': True,
                'folder_path': None,
                'anthropic_api_key': None,
                'ai_model': "claude-sonnet-4-20250514"
            }

    def save_settings(self):
        """설정 파일 저장"""
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

    def create_widgets(self):
        """UI 생성"""
        # 타이틀 (독립 모드일 때만)
        if not self.as_tab:
            title_frame = tb.Frame(self.root, bootstyle="dark")
            title_frame.pack(fill=tk.X, padx=10, pady=(10, 0))

            title_label = tb.Label(
                title_frame,
                text="OMR 자동 채점 런처",
                font=("맑은 고딕", 20, "bold"),
                bootstyle="inverse-dark"
            )
            title_label.pack(pady=20)

        # 메인 컨테이너
        main_container = tb.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # 1. 이미지 폴더 선택
        folder_frame = tb.Labelframe(
            main_container,
            text="1. OMR 이미지 폴더 선택",
            bootstyle="info"
        )
        folder_frame.pack(fill=tk.X, pady=(0, 15))

        self.folder_label = tb.Label(
            folder_frame,
            text="선택된 폴더: 없음",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        )
        self.folder_label.pack(anchor=tk.W, pady=(5, 5), padx=10)

        folder_btn = tb.Button(
            folder_frame,
            text="📁 폴더 선택",
            command=self.select_folder,
            bootstyle="primary",
            width=20
        )
        folder_btn.pack(fill=tk.X, padx=10, pady=(0, 10))

        # 2. 결과 저장 위치
        output_frame = tb.Labelframe(
            main_container,
            text="2. 결과 저장 위치",
            bootstyle="success"
        )
        output_frame.pack(fill=tk.X, pady=(0, 15))

        self.output_label = tb.Label(
            output_frame,
            text=f"저장 위치: {self.settings['output_folder']}",
            font=("맑은 고딕", 9),
            bootstyle="secondary",
            wraplength=600
        )
        self.output_label.pack(anchor=tk.W, pady=(5, 5), padx=10)

        output_btn_frame = tb.Frame(output_frame)
        output_btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        output_btn_frame.columnconfigure((0, 1), weight=1)

        select_output_btn = tb.Button(
            output_btn_frame,
            text="📁 저장 위치 선택",
            command=self.select_output_folder,
            bootstyle="primary"
        )
        select_output_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        reset_output_btn = tb.Button(
            output_btn_frame,
            text="🔄 기본 위치",
            command=self.reset_output_folder,
            bootstyle="info"
        )
        reset_output_btn.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # 자동 열기 체크박스
        self.auto_open_var = tb.BooleanVar(value=self.settings.get('auto_open_folder', True))
        auto_open_check = tb.Checkbutton(
            output_frame,
            text="채점 완료 후 자동으로 결과 폴더 열기",
            variable=self.auto_open_var,
            command=self.save_settings_auto_open,
            bootstyle="success-round-toggle"
        )
        auto_open_check.pack(anchor=tk.W, padx=10, pady=(5, 10))

        # 2-2. API 키 설정
        api_frame = tb.Labelframe(
            main_container,
            text="2-2. AI 분석 API 키 설정",
            bootstyle="primary"
        )
        api_frame.pack(fill=tk.X, pady=(0, 15))

        # API 키 상태 표시
        api_key_status = self.settings.get('anthropic_api_key')
        if api_key_status:
            status_text = f"✅ API 키 저장됨 (끝 4자리: ...{api_key_status[-4:]})"
            status_color = "success"
        else:
            status_text = "❌ API 키 미설정 (AI 분석 불가)"
            status_color = "danger"

        self.api_status_label = tb.Label(
            api_frame,
            text=status_text,
            font=("맑은 고딕", 9),
            bootstyle=status_color
        )
        self.api_status_label.pack(anchor=tk.W, pady=(5, 5), padx=10)

        api_btn_frame = tb.Frame(api_frame)
        api_btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        set_api_btn = tb.Button(
            api_btn_frame,
            text="🔑 API 키 입력",
            command=self.open_api_key_dialog,
            bootstyle="info"
        )
        set_api_btn.pack(side=tk.LEFT, padx=(0, 5))

        help_api_btn = tb.Button(
            api_btn_frame,
            text="❓ API 키 발급 방법",
            command=self.show_api_key_help,
            bootstyle="info"
        )
        help_api_btn.pack(side=tk.LEFT)

        # 모델명 입력
        model_input_frame = tb.Frame(api_frame)
        model_input_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

        tb.Label(
            model_input_frame,
            text="🤖 모델명:",
            font=("맑은 고딕", 9)
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.model_var = tb.StringVar(value=self.settings.get('ai_model', "claude-sonnet-4-20250514"))

        model_entry = tb.Entry(
            model_input_frame,
            textvariable=self.model_var,
            font=("맑은 고딕", 9),
            width=35
        )
        model_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        def save_model_name():
            """모델명 저장"""
            model_name = self.model_var.get().strip()
            if model_name:
                self.settings['ai_model'] = model_name
                self.save_settings()
                Messagebox.show_info(f"모델명이 저장되었습니다:\n{model_name}", "저장 완료")
            else:
                Messagebox.show_warning("모델명을 입력해주세요.", "경고")

        save_model_btn = tb.Button(
            model_input_frame,
            text="💾 저장",
            command=save_model_name,
            bootstyle="success",
            width=8
        )
        save_model_btn.pack(side=tk.LEFT)

        # 모델명 안내
        model_info_label = tb.Label(
            api_frame,
            text="💡 예시: claude-sonnet-4-20250514, claude-opus-4-20250514, claude-3-5-haiku-20241022",
            font=("맑은 고딕", 8),
            bootstyle="secondary"
        )
        model_info_label.pack(anchor=tk.W, padx=10, pady=(0, 10))

        # 3. 시험지 관리
        exam_frame = tb.Labelframe(
            main_container,
            text="3. 시험지 관리",
            bootstyle="warning"
        )
        exam_frame.pack(fill=tk.X, pady=(0, 15))

        search_frame = tb.Frame(exam_frame)
        search_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

        tb.Label(
            search_frame,
            text="🔍 검색:",
            font=("맑은 고딕", 9)
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.search_entry = tb.Entry(
            search_frame,
            font=("맑은 고딕", 9),
            width=20
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.search_entry.bind("<KeyRelease>", self.on_search)

        clear_search_btn = tb.Button(
            search_frame,
            text="✖",
            command=self.clear_search,
            bootstyle="secondary",
            width=3
        )
        clear_search_btn.pack(side=tk.LEFT)

        exam_select_frame = tb.Frame(exam_frame)
        exam_select_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.exam_combo = tb.Combobox(
            exam_select_frame,
            state="readonly",
            font=("맑은 고딕", 9),
            width=30
        )
        self.exam_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.update_exam_combo()

        self.exam_count_label = tb.Label(
            exam_select_frame,
            text=f"총 {len(self.saved_exams)}개의 시험지",
            font=("맑은 고딕", 8),
            bootstyle="secondary"
        )
        self.exam_count_label.pack(side=tk.LEFT)

        exam_btn_frame = tb.Frame(exam_frame)
        exam_btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        exam_btn_frame.columnconfigure((0, 1, 2, 3), weight=1)

        tb.Button(
            exam_btn_frame,
            text="📂 불러오기",
            command=self.load_exam_config,
            bootstyle="primary"
        ).grid(row=0, column=0, padx=2, sticky="ew")

        tb.Button(
            exam_btn_frame,
            text="➕ 새로 만들기",
            command=lambda: self.open_exam_editor(edit_mode=False),
            bootstyle="success"
        ).grid(row=0, column=1, padx=2, sticky="ew")

        tb.Button(
            exam_btn_frame,
            text="✏️ 수정",
            command=self.edit_exam,
            bootstyle="info"
        ).grid(row=0, column=2, padx=2, sticky="ew")

        tb.Button(
            exam_btn_frame,
            text="🗑️ 삭제",
            command=self.delete_exam,
            bootstyle="danger"
        ).grid(row=0, column=3, padx=2, sticky="ew")

        # 4. 현재 설정 표시
        config_frame = tb.Labelframe(
            main_container,
            text="4. 현재 설정 확인",
            bootstyle="secondary"
        )
        config_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        config_scroll = tb.Scrollbar(config_frame)
        config_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.config_text = tk.Text(
            config_frame,
            height=8,
            font=("맑은 고딕", 9),
            wrap=tk.WORD,
            yscrollcommand=config_scroll.set,
            state=tk.NORMAL
        )
        self.config_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        config_scroll.config(command=self.config_text.yview)

        self.update_config_display()

        # 5. 채점 시작 버튼
        self.start_btn = tb.Button(
            main_container,
            text="🚀 채점 시작",
            command=self.start_grading,
            bootstyle="success",
            state=tk.DISABLED
        )
        self.start_btn.pack(fill=tk.X, pady=(0, 10), ipady=15)

        # 6. Test Report 버튼 (채점 완료 후 활성화)
        self.report_btn = tb.Button(
            main_container,
            text="📊 Test Report 보기",
            command=self.open_test_report,
            bootstyle="info",
            state=tk.DISABLED
        )
        self.report_btn.pack(fill=tk.X, pady=(0, 10), ipady=12)

    def select_folder(self):
        """이미지 폴더 선택"""
        folder = filedialog.askdirectory(title="OMR 이미지 폴더 선택")
        if folder:
            self.folder_path = folder
            self.folder_label.config(text=f"선택된 폴더: {folder}")

            # ✨ 폴더 경로 저장
            self.settings['folder_path'] = folder
            self.save_settings()

            self.check_ready()

    def select_output_folder(self):
        """결과 저장 위치 선택"""
        folder = filedialog.askdirectory(
            title="결과 저장 위치 선택",
            initialdir=self.settings['output_folder']
        )
        if folder:
            self.settings['output_folder'] = folder
            self.save_settings()
            self.output_label.config(text=f"저장 위치: {folder}")

    def reset_output_folder(self):
        """저장 위치를 기본값으로 재설정"""
        default_folder = os.path.join(os.getcwd(), "채점결과")
        self.settings['output_folder'] = default_folder
        self.save_settings()
        self.output_label.config(text=f"저장 위치: {default_folder}")
        Messagebox.show_info("저장 위치가 기본값으로 재설정되었습니다.", "완료")

    def save_settings_auto_open(self):
        """자동 열기 설정 저장"""
        self.settings['auto_open_folder'] = self.auto_open_var.get()
        self.save_settings()

    def open_api_key_dialog(self):
        """API 키 입력 다이얼로그"""
        dialog = tb.Toplevel(self.root)
        dialog.title("Anthropic API 키 설정")
        dialog.geometry("500x300")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"500x300+{x}+{y}")

        # 설명
        info_frame = tb.Frame(dialog, padding=20)
        info_frame.pack(fill=tk.BOTH, expand=True)

        tb.Label(
            info_frame,
            text="🔑 Anthropic API 키 입력",
            font=("맑은 고딕", 14, "bold")
        ).pack(pady=(0, 10))

        tb.Label(
            info_frame,
            text="AI 시험지 분석 기능을 사용하려면 Anthropic API 키가 필요합니다.\n"
                 "API 키는 암호화되어 안전하게 저장됩니다.",
            font=("맑은 고딕", 9),
            justify=tk.LEFT
        ).pack(anchor=tk.W, pady=(0, 15))

        # API 키 입력
        tb.Label(
            info_frame,
            text="API 키:",
            font=("맑은 고딕", 9)
        ).pack(anchor=tk.W, pady=(0, 5))

        api_key_var = tb.StringVar()
        # 기존 API 키가 있으면 표시
        existing_key = self.settings.get('anthropic_api_key')
        if existing_key:
            api_key_var.set(existing_key)

        api_entry = tb.Entry(
            info_frame,
            textvariable=api_key_var,
            font=("맑은 고딕", 9),
            show="*"
        )
        api_entry.pack(fill=tk.X, pady=(0, 5))

        # 표시/숨기기 체크박스
        show_var = tb.BooleanVar(value=False)

        def toggle_show():
            if show_var.get():
                api_entry.config(show="")
            else:
                api_entry.config(show="*")

        show_check = tb.Checkbutton(
            info_frame,
            text="API 키 표시",
            variable=show_var,
            command=toggle_show,
            bootstyle="primary-round-toggle"
        )
        show_check.pack(anchor=tk.W, pady=(0, 15))

        # 버튼
        def save_api_key():
            api_key = api_key_var.get().strip()
            if not api_key:
                Messagebox.show_warning("API 키를 입력해주세요.", "경고")
                return

            # sk-ant- 로 시작하는지 검증
            if not api_key.startswith("sk-ant-"):
                result = Messagebox.show_question(
                    "입력한 API 키가 올바른 형식이 아닙니다.\n"
                    "(정상적인 키는 'sk-ant-'로 시작합니다)\n\n"
                    "그래도 저장하시겠습니까?",
                    "확인"
                )
                if result != "Yes":
                    return

            # 저장
            self.settings['anthropic_api_key'] = api_key
            self.save_settings()

            # 상태 레이블 업데이트
            self.api_status_label.config(
                text=f"✅ API 키 저장됨 (끝 4자리: ...{api_key[-4:]})",
                bootstyle="success"
            )

            dialog.destroy()
            Messagebox.show_info("API 키가 저장되었습니다.", "완료")

        def clear_api_key():
            result = Messagebox.show_question(
                "저장된 API 키를 삭제하시겠습니까?",
                "확인"
            )
            if result == "Yes":
                self.settings['anthropic_api_key'] = None
                self.save_settings()
                self.api_status_label.config(
                    text="❌ API 키 미설정 (AI 분석 불가)",
                    bootstyle="danger"
                )
                dialog.destroy()
                Messagebox.show_info("API 키가 삭제되었습니다.", "완료")

        btn_frame = tb.Frame(info_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        tb.Button(
            btn_frame,
            text="💾 저장",
            command=save_api_key,
            bootstyle="success",
            width=12
        ).pack(side=tk.LEFT, padx=(0, 5))

        tb.Button(
            btn_frame,
            text="🗑️ 삭제",
            command=clear_api_key,
            bootstyle="danger",
            width=12
        ).pack(side=tk.LEFT, padx=(0, 5))

        tb.Button(
            btn_frame,
            text="❌ 취소",
            command=dialog.destroy,
            bootstyle="secondary",
            width=12
        ).pack(side=tk.LEFT)

    def show_api_key_help(self):
        """API 키 발급 방법 안내"""
        help_text = """
🔑 Anthropic API 키 발급 방법

1. Anthropic 콘솔 접속
   https://console.anthropic.com

2. 회원가입 및 로그인

3. Settings > API Keys 메뉴 클릭

4. "Create Key" 버튼 클릭

5. 생성된 키 복사
   (sk-ant-로 시작하는 긴 문자열)

6. 이 창에서 "🔑 API 키 입력" 버튼 클릭하여 저장

💡 참고사항:
- API 키는 한 번만 표시되므로 안전하게 보관하세요
- 초기 크레딧이 제공되며, 이후 유료 결제 필요
- 비용: 시험지 1회 분석당 약 13~40원

❓ 더 자세한 정보가 필요하신가요?
"""
        result = Messagebox.show_question(help_text, "API 키 발급 안내")
        if result == "Yes":
            import webbrowser
            webbrowser.open("https://console.anthropic.com/settings/keys")

    def update_exam_combo(self, search_term=""):
        """시험지 콤보박스 업데이트"""
        if search_term:
            filtered_exams = [name for name in self.saved_exams.keys() if search_term.lower() in name.lower()]
        else:
            filtered_exams = list(self.saved_exams.keys())

        self.exam_combo['values'] = filtered_exams

        if filtered_exams:
            self.exam_combo.current(0)

    def update_exam_count(self):
        """시험지 개수 업데이트"""
        self.exam_count_label.config(text=f"총 {len(self.saved_exams)}개의 시험지")

    def on_search(self, event=None):
        """검색어 입력 시 콤보박스 필터링"""
        search_term = self.search_entry.get()
        self.update_exam_combo(search_term)

    def clear_search(self):
        """검색어 초기화"""
        self.search_entry.delete(0, tk.END)
        self.update_exam_combo()

    def load_exam_config(self):
        """시험지 설정 불러오기"""
        if not self.saved_exams:
            Messagebox.show_warning("저장된 시험지가 없습니다.", "경고")
            return

        selected = self.exam_combo.get()
        if selected in self.saved_exams:
            config = self.saved_exams[selected]
            self.answer_key = config['answer_key']
            self.subjective_answers = config.get('subjective_answers', {})

            self.update_config_display()
            self.check_ready()

            Messagebox.show_info(f"'{selected}' 시험지를 불러왔습니다.", "완료")
        else:
            Messagebox.show_warning("시험지를 선택해주세요.", "경고")

    def delete_exam(self):
        """시험지 삭제"""
        if not self.saved_exams:
            Messagebox.show_warning("저장된 시험지가 없습니다.", "경고")
            return

        selected = self.exam_combo.get()
        if not selected:
            Messagebox.show_warning("삭제할 시험지를 선택해주세요.", "경고")
            return

        result = Messagebox.yesno(
            f"'{selected}' 시험지를 삭제하시겠습니까?",
            "확인"
        )

        if result == "Yes":
            del self.saved_exams[selected]
            self.save_exam_configs()
            self.update_exam_combo()
            self.update_exam_count()

            # 현재 사용 중이던 설정이면 초기화
            if self.answer_key == self.saved_exams.get(selected, {}).get('answer_key'):
                self.answer_key = {}
                self.subjective_answers = {}
                self.update_config_display()
                self.check_ready()

            Messagebox.show_info(f"'{selected}' 시험지가 삭제되었습니다.", "완료")

    def edit_exam(self):
        """시험지 수정"""
        if not self.saved_exams:
            Messagebox.show_warning("저장된 시험지가 없습니다.", "경고")
            return

        selected = self.exam_combo.get()
        if not selected:
            Messagebox.show_warning("수정할 시험지를 선택해주세요.", "경고")
            return

        self.open_exam_editor(edit_mode=True, exam_name=selected)

    def open_exam_editor(self, edit_mode=False, exam_name=None):
        """시험지 편집 창 열기"""
        edit_window = tb.Toplevel(self.root)
        edit_window.title("시험지 수정" if edit_mode else "새 시험지 만들기")
        edit_window.geometry("600x700")

        # 시험지 이름
        name_frame = tb.Labelframe(
            edit_window,
            text="시험지 이름",
            padding=15
        )
        name_frame.pack(fill=tk.X, padx=20, pady=(20, 10))

        name_entry = tb.Entry(
            name_frame,
            font=("맑은 고딕", 10)
        )
        name_entry.pack(fill=tk.X)

        # 편집 모드일 때 기존 이름 불러오기
        if edit_mode and exam_name:
            name_entry.insert(0, exam_name)

        # 객관식 정답 입력
        answer_frame = tb.Labelframe(
            edit_window,
            text="객관식 정답 입력",
            padding=15
        )
        answer_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        tb.Label(
            answer_frame,
            text="형식:\n"
                 "• 띄어쓰기로 문항 구분\n"
                 "• 붙여쓰면 복수 정답 (예: 12 = 1,2번 모두 정답)\n"
                 "• 예시: 1 23 4 5 (1번=1, 2번=2+3, 3번=4, 4번=5)",
            font=("맑은 고딕", 8),
            bootstyle="secondary",
            justify=tk.LEFT
        ).pack(anchor=tk.W, pady=(0, 5))

        answer_text = tk.Text(
            answer_frame,
            height=8,
            font=("맑은 고딕", 9),
            wrap=tk.WORD
        )
        answer_text.pack(fill=tk.BOTH, expand=True)

        # 편집 모드일 때 기존 정답 불러오기
        if edit_mode and exam_name and exam_name in self.saved_exams:
            config = self.saved_exams[exam_name]
            self.answer_key = config['answer_key']
            self.subjective_answers = config.get('subjective_answers', {})

            # {1: [1,2], 2: [3]} → "12 3" 형태로 변환
            answer_parts = []
            for q_num in sorted(self.answer_key.keys()):
                answers = self.answer_key[q_num]
                if isinstance(answers, list):
                    answer_parts.append(''.join(map(str, answers)))
                else:
                    answer_parts.append(str(answers))
            answer_str = ' '.join(answer_parts)
            answer_text.insert("1.0", answer_str)

        # 주관식 정답 입력
        subjective_frame = tb.Labelframe(
            edit_window,
            text="주관식 정답 입력 (선택)",
            padding=15
        )
        subjective_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        tb.Label(
            subjective_frame,
            text="형식: 답1 답2 답3 (띄어쓰기로 구분)\n순서: 객관식 다음 번호부터 자동 부여",
            font=("맑은 고딕", 8),
            bootstyle="secondary"
        ).pack(anchor=tk.W, pady=(0, 5))

        subjective_text = tk.Text(
            subjective_frame,
            height=5,
            font=("맑은 고딕", 9),
            wrap=tk.WORD
        )
        subjective_text.pack(fill=tk.BOTH, expand=True)

        # 편집 모드일 때 기존 주관식 정답 불러오기
        if edit_mode and self.subjective_answers:
            # {16: "광합성", 17: "서울"} → "광합성 서울" 형태로 변환
            subj_str = ' '.join([self.subjective_answers[q] for q in sorted(self.subjective_answers.keys())])
            subjective_text.insert("1.0", subj_str)

        # ==================== ✨ AI 분석 기능 추가 ====================
        from modules.exam_analyzer import create_ai_analysis_frame

        ai_frame, question_metadata = create_ai_analysis_frame(
            parent_window=edit_window,
            settings=self.settings,
            saved_exams=self.saved_exams,
            answer_text=answer_text,
            subjective_text=subjective_text,
            edit_mode=edit_mode,
            exam_name=exam_name,
            on_api_key_dialog_open=self.open_api_key_dialog
        )
        ai_frame.pack(fill=tk.X, padx=20, pady=(0, 10))

        # ==================== AI 분석 기능 끝 ====================

        # 저장 버튼
        def save_exam():
            exam_name_input = name_entry.get().strip()
            if not exam_name_input:
                Messagebox.show_warning("시험지 이름을 입력해주세요.", "경고")
                return

            # 정답 파싱 - 이전 방식 (띄어쓰기 구분, 붙여쓰기는 복수정답)
            answer_input = answer_text.get("1.0", "end-1c").strip()
            try:
                parsed_answers = {}
                # 띄어쓰기나 엔터로 분리
                answer_groups = answer_input.replace('\n', ' ').split()

                for q_num, answer_group in enumerate(answer_groups, start=1):
                    # 각 숫자를 개별로 분리 (복수 정답 지원)
                    answer_list = [int(ch) for ch in answer_group if ch.isdigit()]
                    parsed_answers[q_num] = answer_list

            except ValueError:
                Messagebox.show_error(
                    "정답 형식이 올바르지 않습니다.\n\n"
                    "예시:\n"
                    "• 단일 정답: 1 2 3 4 5\n"
                    "• 복수 정답: 12 3 45 (1번은 1,2 / 2번은 3 / 3번은 4,5)",
                    "오류"
                )
                return

            # 주관식 정답 파싱 - 띄어쓰기 구분
            subjective_input = subjective_text.get("1.0", "end-1c").strip()
            parsed_subjective = {}
            if subjective_input:
                try:
                    # 띄어쓰기나 엔터로 분리
                    subjective_answers = subjective_input.replace('\n', ' ').split()

                    # 객관식 다음 번호부터 시작
                    start_num = len(parsed_answers) + 1

                    for idx, answer in enumerate(subjective_answers):
                        parsed_subjective[start_num + idx] = answer.strip()

                except Exception as e:
                    Messagebox.show_error(f"주관식 정답 형식이 올바르지 않습니다.\n{str(e)}", "오류")
                    return

            # 저장
            exam_data = {
                'answer_key': parsed_answers,
                'subjective_answers': parsed_subjective,
                'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # ✨ AI 분석 결과가 있으면 추가
            if question_metadata[0]:
                exam_data['question_metadata'] = question_metadata[0]

            self.saved_exams[exam_name_input] = exam_data
            self.save_exam_configs()

            # ✨ 데이터베이스에도 저장
            try:
                # import 경로 시도 (여러 경로 지원)
                try:
                    from database_manager import DatabaseManager
                except ImportError:
                    try:
                        from modules.database_manager import DatabaseManager
                    except ImportError:
                        from module.database_manager import DatabaseManager

                with DatabaseManager() as db:
                    db.initialize_database()

                    # 시험지 정보 저장
                    exam_id = db.save_exam(
                        exam_name=exam_name_input,
                        exam_date=datetime.now().strftime("%Y-%m-%d"),
                        total_questions=len(parsed_answers) + len(parsed_subjective),
                        objective_questions=len(parsed_answers),
                        subjective_questions=len(parsed_subjective)
                    )

                    # ✨ exam_id를 클래스 변수에 저장 (채점 시 사용)
                    self.exam_id = exam_id

                    # AI 분석 결과가 있으면 문제 정보도 저장
                    if question_metadata[0]:
                        db.save_exam_questions(exam_id, question_metadata[0])
                        print(f"[OK] 시험지 DB 저장 완료 (ID: {exam_id}, 문제 메타데이터 포함)")  # 이모지 제거
                    else:
                        print(f"[OK] 시험지 DB 저장 완료 (ID: {exam_id})")  # 이모지 제거

            except Exception as e:
                print(f"[WARNING] 데이터베이스 저장 중 오류 (JSON 저장은 완료됨): {e}")  # 이모지 제거

            # 편집 모드이고 이름이 변경된 경우 이전 항목 삭제
            if edit_mode and exam_name and exam_name != exam_name_input:
                if exam_name in self.saved_exams:
                    del self.saved_exams[exam_name]
                    self.save_exam_configs()

            self.update_exam_combo()
            self.update_exam_count()

            # 자동으로 불러오기
            self.answer_key = parsed_answers
            self.subjective_answers = parsed_subjective
            self.update_config_display()
            self.check_ready()

            edit_window.destroy()
            Messagebox.show_info(f"'{exam_name_input}' 시험지가 저장되었습니다.", "저장 완료")

        btn_frame = tb.Frame(edit_window)
        btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        tb.Button(
            btn_frame,
            text="💾 저장",
            command=save_exam,
            bootstyle="success",
            width=15
        ).pack(side=tk.LEFT, padx=(0, 5))

        tb.Button(
            btn_frame,
            text="❌ 취소",
            command=edit_window.destroy,
            bootstyle="secondary",
            width=15
        ).pack(side=tk.LEFT)

    def update_config_display(self):
        """현재 설정 표시 업데이트"""
        self.config_text.delete("1.0", "end")

        if not self.answer_key:
            self.config_text.insert("1.0", "설정된 정답이 없습니다.\n시험지를 불러오거나 새로 만들어주세요.")
            return

        # 객관식 정답
        self.config_text.insert("end", "📋 객관식 정답:\n")
        for q_num in sorted(self.answer_key.keys()):
            answers = self.answer_key[q_num]
            if isinstance(answers, list):
                answer_str = ','.join(map(str, answers))
            else:
                answer_str = str(answers)
            self.config_text.insert("end", f"  {q_num}번 → {answer_str}번\n")

        # 주관식 정답
        if self.subjective_answers:
            self.config_text.insert("end", "\n✏️ 주관식 정답:\n")
            for q_num in sorted(self.subjective_answers.keys()):
                self.config_text.insert("end", f"  {q_num}번 → {self.subjective_answers[q_num]}\n")

        self.config_text.insert("end", f"\n총 {len(self.answer_key)}문항")

    def check_ready(self):
        """채점 준비 상태 확인"""
        if self.folder_path and self.answer_key:
            self.start_btn.config(state=tk.NORMAL)
        else:
            self.start_btn.config(state=tk.DISABLED)

    def start_grading(self):
        """채점 시작"""
        if not self.folder_path or not self.answer_key:
            Messagebox.show_warning("폴더와 정답을 모두 설정해주세요.", "경고")
            return

        self.start_btn.config(state=tk.DISABLED, text="⏳ 채점 중...")

        try:
            # 출력 폴더 생성
            output_folder = self.settings['output_folder']
            os.makedirs(output_folder, exist_ok=True)

            # 시험지 이름 찾기
            exam_name = None
            for name, config in self.saved_exams.items():
                if config['answer_key'] == self.answer_key:
                    exam_name = name
                    break

            # ✨ 수정: grade_multiple_omr가 (excel_path, all_results) 튜플 반환
            result_path, all_results = omr_grader.grade_multiple_omr(
                folder_path=self.folder_path,
                answer_key=self.answer_key,
                subjective_answers=self.subjective_answers,
                output_folder=output_folder,
                exam_name=exam_name
            )

            self.start_btn.config(state=tk.NORMAL, text="🚀 채점 시작")

            # ✨ 최근 결과 파일 경로 및 데이터 저장
            self.last_result_path = result_path
            self.last_results = all_results  # ✨ 채점 결과 데이터 저장 (DB 저장용)
            self.report_btn.config(state=tk.NORMAL)

            # ✨ 데이터베이스에 자동 저장
            try:
                # import 경로 시도 (여러 경로 지원)
                try:
                    from database_manager import DatabaseManager
                except ImportError:
                    try:
                        from modules.database_manager import DatabaseManager
                    except ImportError:
                        from module.database_manager import DatabaseManager

                with DatabaseManager() as db:
                    db.initialize_database()

                    # ✨ 시험지 ID 사용 (저장된 값 우선, 없으면 이름으로 검색)
                    exam_id = self.exam_id  # 저장된 exam_id 사용

                    # 저장된 exam_id가 없으면 이름으로 검색 (하위 호환성)
                    if exam_id is None and exam_name:
                        exam_info = db.get_exam_by_name(exam_name)
                        if exam_info:
                            exam_id = exam_info["id"]

                    # OMR 채점 세션 생성
                    valid_results = [r for r in all_results if "error" not in r]
                    session_id = db.save_omr_grading_session(
                        session_name=f"{exam_name} 채점" if exam_name else "OMR 채점",
                        grading_date=datetime.now().strftime("%Y-%m-%d"),
                        exam_id=exam_id,
                        total_students=len(valid_results),
                        objective_questions=len(self.answer_key),
                        subjective_questions=len(self.subjective_answers),
                        excel_file_path=result_path
                    )

                    # 학생별 결과 일괄 저장
                    db.save_omr_results_batch(
                        session_id=session_id,
                        results=all_results,
                        answer_key=self.answer_key,
                        subjective_answers=self.subjective_answers
                    )

                    print(f"[OK] 채점 결과 DB 저장 완료 (세션 ID: {session_id})")  # 이모지 제거

            except Exception as e:
                print(f"[WARNING] 데이터베이스 저장 중 오류 (엑셀 저장은 완료됨): {e}")  # 이모지 제거
                import traceback
                traceback.print_exc()

            # 결과 메시지
            valid_results = [r for r in all_results if "error" not in r]
            msg = f"✅ 채점이 완료되었습니다!\n\n"
            msg += f"📊 채점 결과: {len(valid_results)}명\n"
            msg += f"📁 결과 저장 위치:\n{result_path}"

            Messagebox.show_info(msg, "완료")

            # 자동 열기 옵션 확인
            if self.settings.get('auto_open_folder', True):
                self.open_result_folder(result_path)
            else:
                result = Messagebox.yesno("결과 파일이 있는 폴더를 여시겠습니까?", "완료")
                if result == "Yes":
                    self.open_result_folder(result_path)

        except Exception as e:
            self.start_btn.config(state=tk.NORMAL, text="🚀 채점 시작")
            Messagebox.show_error(f"채점 중 오류가 발생했습니다:\n{str(e)}", "오류")

    def open_result_folder(self, result_path):
        """결과 파일 폴더 열기"""
        import subprocess
        import platform

        folder = os.path.dirname(os.path.abspath(result_path))

        try:
            if platform.system() == "Windows":
                os.startfile(folder)
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", folder])
            else:  # Linux
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            Messagebox.show_error(f"폴더 열기 실패:\n{e}", "오류")

    def open_test_report(self):
        """Test Report 창 열기"""
        if not self.last_result_path:
            Messagebox.show_warning("먼저 채점을 완료해주세요.", "경고")
            return

        if not os.path.exists(self.last_result_path):
            Messagebox.show_warning(
                f"결과 파일을 찾을 수 없습니다:\n{self.last_result_path}",
                "오류"
            )
            return

        try:
            from test_report import create_gui_report
            create_gui_report(self.last_result_path, parent_window=self.root)
        except ImportError:
            Messagebox.show_error(
                "test_report.py 모듈을 찾을 수 없습니다.\n"
                "파일이 같은 폴더에 있는지 확인하세요.",
                "오류"
            )
        except Exception as e:
            Messagebox.show_error(
                f"리포트 생성 중 오류 발생:\n{str(e)}",
                "오류"
            )


# 독립 실행
if __name__ == "__main__":
    root = tb.Window(themename="minty")
    app = OMRLauncher(root, as_tab=False)
    root.mainloop()