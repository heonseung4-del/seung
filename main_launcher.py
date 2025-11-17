# -*- coding: utf-8 -*-
"""
메인 런처 (런처의 런처)
모든 기능을 탭으로 통합
"""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.dialogs import Messagebox
from datetime import datetime
import os

# 각 런처 import
try:
    from omr_launcher import OMRLauncher

    OMR_AVAILABLE = True
except ImportError as e:
    OMR_AVAILABLE = False
    print(f"[WARNING] OMR 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from answer_note_launcher import AnswerNoteLauncher

    ANSWER_NOTE_AVAILABLE = True
except ImportError as e:
    ANSWER_NOTE_AVAILABLE = False
    print(f"[WARNING] 오답노트 런처 로딩 실패: {e}")  # 이모지 제거

# 학생관리 관련 런처들
try:
    from modules.student_manager_launcher import StudentManagerLauncher

    STUDENT_AVAILABLE = True
except ImportError as e:
    STUDENT_AVAILABLE = False
    print(f"[WARNING] 학생관리 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from modules.class_manager_launcher import ClassManagerLauncher

    CLASS_AVAILABLE = True
except ImportError as e:
    CLASS_AVAILABLE = False
    print(f"[WARNING] 반관리 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from modules.journal_manager_launcher import JournalManagerLauncher

    JOURNAL_AVAILABLE = True
except ImportError as e:
    JOURNAL_AVAILABLE = False
    print(f"[WARNING] 수업일지 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from modules.daily_report_launcher import DailyReportLauncher

    DAILY_AVAILABLE = True
except ImportError as e:
    DAILY_AVAILABLE = False
    print(f"[WARNING] 가정통신문 런처 로딩 실패: {e}")  # 이모지 제거

# 시험 관련 런처들
try:
    from modules.exam_grading_manager import ExamAnalysisLauncher

    EXAM_ANALYSIS_AVAILABLE = True
except ImportError as e:
    EXAM_ANALYSIS_AVAILABLE = False
    print(f"[WARNING] 시험지 분석 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from modules.exam_report_launcher import ExamReportLauncher

    EXAM_REPORT_AVAILABLE = True
except ImportError as e:
    EXAM_REPORT_AVAILABLE = False
    print(f"[WARNING] 성적 분석 런처 로딩 실패: {e}")  # 이모지 제거

try:
    from modules.student_report import StudentReportLauncher

    STUDENT_REPORT_AVAILABLE = True
except ImportError as e:
    STUDENT_REPORT_AVAILABLE = False
    print(f"[WARNING] 학생 보고서 런처 로딩 실패: {e}")  # 이모지 제거

# 모바일 웹 서버
try:
    from modules.mobile_journal_web import app as mobile_web_app

    MOBILE_WEB_AVAILABLE = True
except ImportError as e:
    MOBILE_WEB_AVAILABLE = False
    print(f"[WARNING] 모바일 웹 서버 로딩 실패: {e}")  # 이모지 제거

# 수학 문제 분석기 (new_killer)
try:
    from new_killer.ui.main_window import MathAnalyzerWindow

    MATH_ANALYZER_AVAILABLE = True
except ImportError as e:
    MATH_ANALYZER_AVAILABLE = False
    print(f"[WARNING] 수학 문제 분석기 로딩 실패: {e}")

import threading
import socket
import inspect
import json


# ============================================================
# 🎨 디자인 설정 - 모던 다크/라이트 듀얼 테마
# ============================================================

class ThemeConfig:
    """테마 및 색상 설정"""

    # 기본 테마 설정
    LIGHT_THEME = "cosmo"  # 깔끔하고 모던한 라이트 테마
    DARK_THEME = "darkly"   # 세련된 다크 테마

    # 라이트 모드 색상 팔레트
    LIGHT_COLORS = {
        "primary": "#2C3E50",      # Deep Blue - 신뢰감
        "accent": "#1ABC9C",       # Vibrant Teal - 활력
        "success": "#27AE60",      # Emerald Green
        "warning": "#F39C12",      # Warm Orange
        "danger": "#E74C3C",       # Coral Red
        "info": "#3498DB",         # Sky Blue
        "secondary": "#95A5A6",    # Cool Gray
        "bg": "#FFFFFF",           # White
        "text": "#2C3E50"          # Dark Gray
    }

    # 다크 모드 색상 팔레트
    DARK_COLORS = {
        "primary": "#1ABC9C",      # Vibrant Teal - 강조
        "accent": "#3498DB",       # Sky Blue
        "success": "#27AE60",      # Emerald Green
        "warning": "#F39C12",      # Warm Orange
        "danger": "#E74C3C",       # Coral Red
        "info": "#3498DB",         # Sky Blue
        "secondary": "#7F8C8D",    # Gray
        "bg": "#1E1E1E",           # Dark Gray
        "text": "#ECEFF1"          # Light Gray
    }

    @staticmethod
    def load_theme_preference():
        """저장된 테마 설정 불러오기"""
        try:
            settings_file = "config/theme_settings.json"
            if os.path.exists(settings_file):
                with open(settings_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get("theme", "light")
        except:
            pass
        return "light"  # 기본값: 라이트 모드

    @staticmethod
    def save_theme_preference(theme_mode):
        """테마 설정 저장"""
        try:
            settings_file = "config/theme_settings.json"
            os.makedirs(os.path.dirname(settings_file), exist_ok=True)
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump({"theme": theme_mode}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[WARNING] 테마 설정 저장 실패: {e}")


# ============================================================
# 🎨 버튼 스타일 가이드라인 (전체 프로젝트 통일)
# ============================================================

class ButtonStyle:
    """모든 런처에서 사용할 통일된 버튼 스타일 가이드"""

    # 주요 실행 버튼 (채점 시작, 생성 시작, 분석 시작 등)
    PRIMARY_ACTION = "success"       # 초록색 - 주요 실행 동작

    # 파일/폴더 선택 버튼
    FILE_SELECT = "primary"          # 파랑/청록색 - 파일 관련

    # 보조 기능 버튼 (미리보기, 새로고침, 불러오기 등)
    SECONDARY_ACTION = "info"        # 하늘색 - 보조 기능

    # 저장/확인 버튼
    SAVE_CONFIRM = "success"         # 초록색 - 저장/확인

    # 삭제/제거 버튼
    DELETE_REMOVE = "danger"         # 빨간색 - 위험한 동작

    # 취소/닫기 버튼
    CANCEL_CLOSE = "secondary"       # 회색 - 취소/닫기

    # 경고/중지 버튼
    WARNING_STOP = "warning"         # 주황색 - 경고/중지

    # 설정/편집 버튼
    SETTINGS_EDIT = "info"           # 하늘색 - 설정/편집

    # 추가/새로만들기 버튼
    ADD_NEW = "success"              # 초록색 - 추가

    # Outline 스타일 (덜 강조)
    OUTLINE_PRIMARY = "outline-primary"
    OUTLINE_SUCCESS = "outline-success"
    OUTLINE_INFO = "outline-info"
    OUTLINE_SECONDARY = "outline-secondary"


class MobileWebServerManager:
    """모바일 웹 서버 관리"""

    def __init__(self, parent):
        self.parent = parent
        self.server_thread = None
        self.is_running = False
        self.window = None

    def get_local_ip(self):
        """로컬 IP 주소 가져오기"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"

    def show_window(self):
        """서버 관리 창 표시"""
        if self.window and self.window.winfo_exists():
            self.window.lift()
            return

        self.window = tk.Toplevel(self.parent)
        self.window.title("📱 모바일 웹 서버")
        self.window.geometry("600x550")
        self.window.resizable(True, True)

        # 타이틀 - 깔끔한 디자인으로 통일
        title_frame = tb.Frame(self.window, bootstyle="primary")
        title_frame.pack(fill=tk.X, padx=0, pady=0)

        title_container = tb.Frame(title_frame, bootstyle="primary")
        title_container.pack(pady=20)

        tb.Label(
            title_container,
            text="📱 모바일 수업일지 웹 서버",
            font=("맑은 고딕", 18, "bold"),
            bootstyle="inverse-primary"
        ).pack()

        tb.Label(
            title_container,
            text="스마트폰으로 빠르게 출결과 과제를 입력하세요",
            font=("맑은 고딕", 10),
            bootstyle="inverse-primary"
        ).pack(pady=(5, 0))

        # 상태 표시
        self.status_frame = tb.Labelframe(
            self.window,
            text="📊 서버 상태",
            padding=20,
            bootstyle="info"
        )
        self.status_frame.pack(fill=tk.BOTH, padx=20, pady=(10, 10))

        self.status_label = tb.Label(
            self.status_frame,
            text="⚫ 서버 중지됨",
            font=("맑은 고딕", 14, "bold"),
            bootstyle="secondary"
        )
        self.status_label.pack(pady=10)

        self.url_label = tb.Label(
            self.status_frame,
            text="서버를 시작하면 접속 주소가 표시됩니다",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        )
        self.url_label.pack(pady=5)

        # 안내 텍스트
        info_frame = tb.Labelframe(
            self.window,
            text="💡 사용 방법",
            padding=15,
            bootstyle="secondary"
        )
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        info_text = tk.Text(
            info_frame,
            height=10,
            font=("맑은 고딕", 9),
            wrap=tk.WORD,
            relief=tk.FLAT,
            bg="#f8f9fa",
            padx=10,
            pady=10
        )
        info_text.pack(fill=tk.BOTH, expand=True)

        info_text.insert(1.0,
                         "1. 아래 '🚀 서버 시작' 버튼 클릭\n\n"
                         "2. 스마트폰과 컴퓨터를 같은 와이파이에 연결\n\n"
                         "3. 스마트폰 브라우저에서 표시된 주소로 접속\n\n"
                         "4. 터치로 빠르게 출결/과제 입력\n\n"
                         "💡 팁:\n"
                         "  • 스마트폰에서 '홈 화면에 추가'하면 앱처럼 사용 가능\n"
                         "  • 서버 실행 중에는 이 창을 닫지 마세요\n"
                         "  • 완전 종료는 프로그램 재시작이 필요합니다"
                         )
        info_text.config(state=tk.DISABLED)

        # 버튼 프레임
        button_frame = tb.Frame(self.window)
        button_frame.pack(fill=tk.X, padx=20, pady=20)

        button_container = tb.Frame(button_frame)
        button_container.pack(anchor=tk.CENTER)

        self.start_button = tb.Button(
            button_container,
            text="🚀 서버 시작",
            bootstyle="success",
            command=self.start_server,
            width=18
        )
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = tb.Button(
            button_container,
            text="⏹️ 서버 종료 안내",
            bootstyle="warning",
            command=self.stop_server_info,
            state=tk.DISABLED,
            width=18
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)

        tb.Button(
            button_container,
            text="❌ 닫기",
            bootstyle="secondary",
            command=self.close_window,
            width=12
        ).pack(side=tk.LEFT, padx=5)

        self.window.protocol("WM_DELETE_WINDOW", self.close_window)

    def start_server(self):
        """서버 시작"""
        if self.is_running:
            Messagebox.show_info("서버가 이미 실행 중입니다!", "안내")
            return

        if not MOBILE_WEB_AVAILABLE:
            Messagebox.show_error(
                "mobile_journal_web.py 파일을 찾을 수 없습니다!\n"
                "프로젝트 폴더에 파일이 있는지 확인해주세요.",
                "오류"
            )
            return

        try:
            self.is_running = True
            local_ip = self.get_local_ip()
            port = 5000

            self.status_label.config(
                text="🟢 서버 실행 중",
                bootstyle="success"
            )
            self.url_label.config(
                text=f"📱 스마트폰: http://{local_ip}:{port}\n"
                     f"💻 컴퓨터: http://localhost:{port}"
            )

            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)

            def run_app():
                mobile_web_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

            self.server_thread = threading.Thread(target=run_app, daemon=True)
            self.server_thread.start()

            Messagebox.show_info(
                f"서버가 시작되었습니다!\n\n"
                f"📱 스마트폰: http://{local_ip}:{port}\n"
                f"💻 컴퓨터: http://localhost:{port}",
                "서버 시작 완료"
            )

        except Exception as e:
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            Messagebox.show_error(f"서버 시작 실패: {str(e)}", "오류")

    def stop_server_info(self):
        """서버 종료 안내"""
        Messagebox.show_info(
            "Flask 서버는 실행 중에 완전히 종료하기 어렵습니다.\n\n"
            "서버를 완전히 종료하려면:\n"
            "1. 이 프로그램을 완전히 종료\n"
            "2. 프로그램을 다시 시작\n\n"
            "현재는 이 창만 닫고 서버는 계속 실행됩니다.",
            "서버 종료 안내"
        )

    def close_window(self):
        """창 닫기"""
        if self.is_running:
            result = Messagebox.yesno(
                "서버가 실행 중입니다.\n\n"
                "창을 닫으면 서버는 백그라운드에서 계속 실행됩니다.\n"
                "계속하시겠습니까?",
                "확인"
            )
            if result != "Yes":
                return

        if self.window:
            self.window.destroy()
            self.window = None


class MainLauncher:
    """통합 학급 관리 메인 런처"""

    def __init__(self, root):
        self.root = root
        self.root.title("🎓 통합 학급 관리 시스템")
        self.root.geometry("1200x900")

        # 모바일 웹 서버 매니저
        self.mobile_web_manager = None

        # 테마 설정 초기화
        self.current_theme = ThemeConfig.load_theme_preference()
        self.is_dark_mode = (self.current_theme == "dark")

        self.create_main_ui()

    def create_main_ui(self):
        """메인 UI 생성"""
        # === 타이틀 바 ===
        title_frame = tb.Frame(self.root, bootstyle="dark")
        title_frame.pack(fill=tk.X, padx=10, pady=(10, 0))

        # 타이틀과 버튼을 담을 컨테이너
        title_container = tb.Frame(title_frame, bootstyle="dark")
        title_container.pack(fill=tk.X, padx=10, pady=15)

        # 가운데: 타이틀 (중앙 정렬)
        center_frame = tb.Frame(title_container, bootstyle="dark")
        center_frame.pack(expand=True)  # expand=True로 가운데 배치

        title_label = tb.Label(
            center_frame,
            text="🎓 통합 학급 관리 시스템",
            font=("맑은 고딕", 20, "bold"),
            bootstyle="inverse-dark"
        )
        title_label.pack()

        subtitle_label = tb.Label(
            center_frame,
            text="OMR 채점 | 오답노트 | 학생관리 | 수업일지 | 시험분석 | 성적분석 | 수학문제분석",
            font=("맑은 고딕", 10),
            bootstyle="inverse-dark"
        )
        subtitle_label.pack(pady=(5, 0))

        # 왼쪽 상단: 다크/라이트 모드 토글 버튼
        theme_btn_frame = tb.Frame(title_frame, bootstyle="dark")
        theme_btn_frame.place(relx=0.0, rely=0.5, anchor=tk.W, x=20)

        # 테마 토글 버튼 (이모지로 다크/라이트 표시)
        theme_icon = "☀️" if self.is_dark_mode else "🌙"
        theme_text = "라이트 모드" if self.is_dark_mode else "다크 모드"

        self.theme_toggle_btn = tb.Button(
            theme_btn_frame,
            text=f"{theme_icon} {theme_text}",
            bootstyle="outline-light",
            command=self.toggle_theme,
            width=15
        )
        self.theme_toggle_btn.pack()

        theme_tip_label = tb.Label(
            theme_btn_frame,
            text="테마 전환",
            font=("맑은 고딕", 8),
            bootstyle="inverse-dark"
        )
        theme_tip_label.pack(pady=(2, 0))

        # 오른쪽 상단: 모바일 웹 서버 버튼 (절대 위치)
        if MOBILE_WEB_AVAILABLE:
            mobile_btn_frame = tb.Frame(title_frame, bootstyle="dark")
            mobile_btn_frame.place(relx=1.0, rely=0.5, anchor=tk.E, x=-20)

            mobile_btn = tb.Button(
                mobile_btn_frame,
                text="📱 모바일 웹 서버",
                bootstyle="info-outline",
                command=self.open_mobile_web,
                width=18
            )
            mobile_btn.pack()

            tip_label = tb.Label(
                mobile_btn_frame,
                text="스마트폰으로 빠른 입력",
                font=("맑은 고딕", 8),
                bootstyle="inverse-dark"
            )
            tip_label.pack(pady=(2, 0))

        # === 탭 노트북 ===
        self.notebook = tb.Notebook(self.root, bootstyle="primary")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 탭 생성
        if OMR_AVAILABLE:
            self.create_omr_tab()
        else:
            self.create_error_tab("📝 OMR 채점", "OMR 런처를 불러올 수 없습니다.")

        if ANSWER_NOTE_AVAILABLE:
            self.create_answer_note_tab()
        else:
            self.create_error_tab("📝 오답노트", "오답노트 런처를 불러올 수 없습니다.")

        # 학생 관리 탭
        if STUDENT_AVAILABLE:
            self.create_student_manager_tab()
        else:
            self.create_error_tab("👥 학생 관리", "학생관리 런처를 불러올 수 없습니다.")

        # 반 관리 탭
        if CLASS_AVAILABLE:
            self.create_class_manager_tab()
        else:
            self.create_error_tab("📋 반 관리", "반관리 런처를 불러올 수 없습니다.")

        # 수업일지 탭
        if JOURNAL_AVAILABLE:
            self.create_journal_manager_tab()
        else:
            self.create_error_tab("📝 수업일지", "수업일지 런처를 불러올 수 없습니다.")

        # 가정통신문 탭
        if DAILY_AVAILABLE:
            self.create_daily_report_tab()
        else:
            self.create_error_tab("📨 가정통신문", "가정통신문 런처를 불러올 수 없습니다.")

        # 시험지 분석 탭 (7번째) - ExamReportLauncher
        if EXAM_REPORT_AVAILABLE:
            self.create_exam_report_tab()
        else:
            self.create_error_tab("📝 시험지 분석", "시험지 분석 런처를 불러올 수 없습니다.")

        # 채점 확인 탭 (8번째) - ExamAnalysisLauncher
        if EXAM_ANALYSIS_AVAILABLE:
            self.create_exam_analysis_tab()
        else:
            self.create_error_tab("✅ 채점 확인", "채점 확인 런처를 불러올 수 없습니다.")

        # 성적 분석 탭 (9번째) - StudentReportLauncher
        if STUDENT_REPORT_AVAILABLE:
            self.create_student_report_tab()
        else:
            self.create_error_tab("📊 성적 분석", "성적 분석 런처를 불러올 수 없습니다.")

        # 수학 문제 분석기 탭 (10번째) - MathAnalyzerWindow
        if MATH_ANALYZER_AVAILABLE:
            self.create_math_analyzer_tab()
        else:
            self.create_error_tab("📐 수학 문제 분석", "수학 문제 분석기를 불러올 수 없습니다.")

        # 창 닫기 이벤트 설정
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_omr_tab(self):
        """OMR 채점 탭"""
        omr_frame = tb.Frame(self.notebook)
        self.notebook.add(omr_frame, text="📝 OMR 채점")

        # OMRLauncher를 탭에 임베드
        self.omr_launcher = OMRLauncher(omr_frame, as_tab=True, parent_launcher=self)

    def create_answer_note_tab(self):
        """오답노트 자동 생성 탭"""
        answer_note_frame = tb.Frame(self.notebook)
        self.notebook.add(answer_note_frame, text="📝 오답노트")

        # AnswerNoteLauncher를 탭에 임베드
        self.answer_note_launcher = AnswerNoteLauncher(answer_note_frame, standalone=False)

    def create_student_manager_tab(self):
        """학생 관리 탭"""
        student_frame = tb.Frame(self.notebook)
        self.notebook.add(student_frame, text="👥 학생 관리")

        try:
            student_sig = inspect.signature(StudentManagerLauncher.__init__)
            if 'standalone' in student_sig.parameters:
                StudentManagerLauncher(student_frame, standalone=False)
            else:
                StudentManagerLauncher(student_frame)
        except Exception as e:
            print(f"[ERROR] 학생 관리 탭 로딩 실패: {e}")  # 이모지 제거

    def create_class_manager_tab(self):
        """반 관리 탭"""
        class_frame = tb.Frame(self.notebook)
        self.notebook.add(class_frame, text="📋 반 관리")

        try:
            class_sig = inspect.signature(ClassManagerLauncher.__init__)
            if 'standalone' in class_sig.parameters:
                ClassManagerLauncher(class_frame, standalone=False)
            else:
                ClassManagerLauncher(class_frame)
        except Exception as e:
            print(f"[ERROR] 반 관리 탭 로딩 실패: {e}")  # 이모지 제거

    def create_journal_manager_tab(self):
        """수업일지 탭"""
        journal_frame = tb.Frame(self.notebook)
        self.notebook.add(journal_frame, text="📝 수업일지")

        try:
            journal_sig = inspect.signature(JournalManagerLauncher.__init__)
            if 'standalone' in journal_sig.parameters:
                JournalManagerLauncher(journal_frame, standalone=False)
            else:
                JournalManagerLauncher(journal_frame)
        except Exception as e:
            print(f"[ERROR] 수업일지 탭 로딩 실패: {e}")  # 이모지 제거

    def create_daily_report_tab(self):
        """가정통신문 탭"""
        daily_frame = tb.Frame(self.notebook)
        self.notebook.add(daily_frame, text="📨 가정통신문")

        try:
            daily_sig = inspect.signature(DailyReportLauncher.__init__)
            if 'standalone' in daily_sig.parameters:
                DailyReportLauncher(daily_frame, standalone=False)
            else:
                DailyReportLauncher(daily_frame)
        except Exception as e:
            print(f"[ERROR] 가정통신문 탭 로딩 실패: {e}")  # 이모지 제거

    def create_exam_report_tab(self):
        """시험지 분석 탭 (7번째)"""
        exam_report_frame = tb.Frame(self.notebook)
        self.notebook.add(exam_report_frame, text="📝 시험지 분석")

        try:
            # ExamReportLauncher를 parent로 초기화
            ExamReportLauncher(exam_report_frame)
        except Exception as e:
            print(f"[ERROR] 시험지 분석 탭 로딩 실패: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()

    def create_exam_analysis_tab(self):
        """채점 확인 탭 (8번째)"""
        exam_analysis_frame = tb.Frame(self.notebook)
        self.notebook.add(exam_analysis_frame, text="✅ 채점 확인")

        try:
            # ExamAnalysisLauncher는 parent 파라미터를 받음
            ExamAnalysisLauncher(parent=exam_analysis_frame)
        except Exception as e:
            print(f"[ERROR] 채점 확인 탭 로딩 실패: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()

    def create_student_report_tab(self):
        """성적 분석 탭 (9번째)"""
        student_report_frame = tb.Frame(self.notebook)
        self.notebook.add(student_report_frame, text="📊 성적 분석")

        try:
            # StudentReportLauncher를 parent로 초기화
            StudentReportLauncher(student_report_frame, standalone=False)
        except Exception as e:
            print(f"[ERROR] 성적 분석 탭 로딩 실패: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()

    def create_math_analyzer_tab(self):
        """수학 문제 분석기 탭 (10번째)"""
        math_analyzer_frame = tb.Frame(self.notebook)
        self.notebook.add(math_analyzer_frame, text="📐 수학 문제 분석")

        try:
            # MathAnalyzerWindow를 임베딩 모드로 초기화
            # API 키는 환경변수 또는 설정 파일에서 로드 가능
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            MathAnalyzerWindow(parent=math_analyzer_frame, standalone=False, api_key=api_key)
        except Exception as e:
            print(f"[ERROR] 수학 문제 분석기 탭 로딩 실패: {e}")
            import traceback
            traceback.print_exc()

    def toggle_theme(self):
        """다크/라이트 모드 토글"""
        # 현재 상태 반전
        self.is_dark_mode = not self.is_dark_mode
        new_theme = "dark" if self.is_dark_mode else "light"

        # 설정 저장
        ThemeConfig.save_theme_preference(new_theme)

        # 안내 메시지
        theme_name = "다크 모드" if self.is_dark_mode else "라이트 모드"
        Messagebox.show_info(
            f"{theme_name}로 변경됩니다.\n\n"
            f"프로그램을 다시 시작하면 새 테마가 적용됩니다.",
            "테마 변경"
        )

        # 버튼 텍스트 업데이트
        theme_icon = "☀️" if self.is_dark_mode else "🌙"
        theme_text = "라이트 모드" if self.is_dark_mode else "다크 모드"
        self.theme_toggle_btn.config(text=f"{theme_icon} {theme_text}")

    def on_closing(self):
        """프로그램 종료 처리"""
        try:
            print("[INFO] 프로그램 종료 중...")  # 이모지 제거

            # 모바일 웹 서버 종료 (실행 중이라면)
            if hasattr(self, 'mobile_web_manager') and self.mobile_web_manager:
                if self.mobile_web_manager.is_running:
                    print("[INFO] 모바일 웹 서버 종료 중...")  # 이모지 제거
                    # 서버 종료는 별도 스레드에서 실행 중이므로 플래그만 변경
                    self.mobile_web_manager.is_running = False

            # 모든 윈도우 종료
            self.root.quit()
            self.root.destroy()
            print("[INFO] 프로그램 종료 완료")  # 이모지 제거

        except Exception as e:
            print(f"[WARNING] 종료 중 오류: {e}")  # 이모지 제거
            # 오류가 발생해도 강제 종료
            import sys
            sys.exit(0)

    def open_mobile_web(self):
        """모바일 웹 서버 창 열기"""
        if not self.mobile_web_manager:
            self.mobile_web_manager = MobileWebServerManager(self.root)
        self.mobile_web_manager.show_window()

    def set_excel_path_from_omr(self, excel_path):
        """OMR 채점 결과 엑셀을 오답노트 탭에 자동 설정"""
        if not ANSWER_NOTE_AVAILABLE:
            return

        if excel_path and os.path.exists(excel_path):
            self.answer_note_launcher.an_excel_file.set(excel_path)

            # 로그 출력 (안전하게)
            try:
                if hasattr(self.answer_note_launcher, 'an_log'):
                    self.answer_note_launcher.an_log(
                        f"✅ OMR 채점 결과가 자동으로 연결되었습니다:\n{excel_path}"
                    )
            except:
                pass

            # 오답노트 탭으로 자동 전환
            self.notebook.select(1)  # 두 번째 탭

    def create_placeholder_tab(self, tab_name, description):
        """준비 중인 탭"""
        frame = tb.Frame(self.notebook)
        self.notebook.add(frame, text=tab_name)

        container = tb.Frame(frame)
        container.place(relx=0.5, rely=0.5, anchor="center")

        icon_label = tb.Label(
            container,
            text="🚧",
            font=("맑은 고딕", 48)
        )
        icon_label.pack(pady=(0, 20))

        title_label = tb.Label(
            container,
            text=description,
            font=("맑은 고딕", 16, "bold"),
            bootstyle="secondary"
        )
        title_label.pack()

        desc_label = tb.Label(
            container,
            text="곧 추가될 예정입니다",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        )
        desc_label.pack(pady=(10, 0))

    def create_error_tab(self, tab_name, error_message):
        """오류 탭"""
        frame = tb.Frame(self.notebook)
        self.notebook.add(frame, text=tab_name)

        container = tb.Frame(frame)
        container.place(relx=0.5, rely=0.5, anchor="center")

        icon_label = tb.Label(
            container,
            text="❌",
            font=("맑은 고딕", 48)
        )
        icon_label.pack(pady=(0, 20))

        error_label = tb.Label(
            container,
            text=error_message,
            font=("맑은 고딕", 14, "bold"),
            bootstyle="danger"
        )
        error_label.pack()


def main():
    """메인 함수 - 프로그램 실행"""
    try:
        # 저장된 테마 설정 불러오기
        theme_mode = ThemeConfig.load_theme_preference()
        theme_name = ThemeConfig.DARK_THEME if theme_mode == "dark" else ThemeConfig.LIGHT_THEME

        # 선택된 테마로 윈도우 생성
        root = tb.Window(themename=theme_name)

        app = MainLauncher(root)

        root.mainloop()

    except Exception as e:
        import traceback
        traceback.print_exc()
        input("Enter 키를 눌러 종료...")


if __name__ == "__main__":
    main()