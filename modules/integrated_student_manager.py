# -*- coding: utf-8 -*-
"""
📚 학생관리 통합 런처
- 학생 관리, 반 관리, 수업일지, 가정통신문을 하나의 프로그램으로 통합
- 탭 형식으로 쉽게 전환
- 모바일 웹 서버 지원
"""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox
import sys
from pathlib import Path
import threading
import socket

# 현재 디렉토리를 경로에 추가
sys.path.insert(0, str(Path(__file__).parent))

# 각 런처 import
try:
    from student_manager_launcher import StudentManagerLauncher

    STUDENT_AVAILABLE = True
except ImportError:
    STUDENT_AVAILABLE = False
    print("[WARNING] student_manager_launcher.py를 찾을 수 없습니다!")  # 이모지 제거

try:
    from class_manager_launcher import ClassManagerLauncher

    CLASS_AVAILABLE = True
except ImportError:
    CLASS_AVAILABLE = False
    print("[WARNING] class_manager_launcher.py를 찾을 수 없습니다!")  # 이모지 제거

try:
    from journal_manager_launcher import JournalManagerLauncher

    JOURNAL_AVAILABLE = True
except ImportError:
    JOURNAL_AVAILABLE = False
    print("[WARNING] journal_manager_launcher.py를 찾을 수 없습니다!")  # 이모지 제거

try:
    from daily_report_launcher import DailyReportLauncher

    DAILY_AVAILABLE = True
except ImportError:
    DAILY_AVAILABLE = False
    print("[WARNING] daily_report_launcher.py를 찾을 수 없습니다!")  # 이모지 제거

try:
    import mobile_journal_web

    MOBILE_WEB_AVAILABLE = True
except ImportError:
    MOBILE_WEB_AVAILABLE = False
    print("[WARNING] mobile_journal_web.py를 찾을 수 없습니다!")  # 이모지 제거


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
        self.window.resizable(True, True)  # 크기 조절 가능

        # 타이틀
        title_frame = tb.Frame(self.window, bootstyle="light")
        title_frame.pack(fill=X, padx=0, pady=0)

        title_container = tb.Frame(title_frame)
        title_container.pack(pady=20)

        tb.Label(
            title_container,
            text="📱 모바일 수업일지 웹 서버",
            font=("맑은 고딕", 18, "bold"),
            bootstyle="primary"
        ).pack()

        tb.Label(
            title_container,
            text="스마트폰으로 빠르게 출결과 과제를 입력하세요",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(pady=(5, 0))

        # 상태 표시
        self.status_frame = tb.LabelFrame(
            self.window,
            text="📊 서버 상태",
            padding=20,
            bootstyle="info"
        )
        self.status_frame.pack(fill=BOTH, padx=20, pady=(10, 10))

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
        info_frame = tb.LabelFrame(
            self.window,
            text="💡 사용 방법",
            padding=15,
            bootstyle="secondary"
        )
        info_frame.pack(fill=BOTH, expand=True, padx=20, pady=(0, 10))

        # 스크롤바를 위한 컨테이너
        text_container = tb.Frame(info_frame)
        text_container.pack(fill=BOTH, expand=True)

        # 스크롤바 생성
        scrollbar = tb.Scrollbar(text_container, bootstyle="secondary-round")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        info_text = tk.Text(
            text_container,
            height=10,
            font=("맑은 고딕", 9),
            wrap=tk.WORD,
            relief=FLAT,
            bg="#f8f9fa",
            padx=10,
            pady=10,
            yscrollcommand=scrollbar.set
        )
        info_text.pack(side=tk.LEFT, fill=BOTH, expand=True)

        # 스크롤바와 텍스트 연결
        scrollbar.config(command=info_text.yview)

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
        button_frame.pack(fill=X, padx=20, pady=20)

        # 버튼들을 중앙 정렬로 배치
        button_container = tb.Frame(button_frame)
        button_container.pack(anchor=CENTER)

        self.start_button = tb.Button(
            button_container,
            text="🚀 서버 시작",
            bootstyle="success",
            command=self.start_server,
            width=18
        )
        self.start_button.pack(side=LEFT, padx=5)

        self.stop_button = tb.Button(
            button_container,
            text="⏹️ 서버 종료 안내",
            bootstyle="warning",
            command=self.stop_server_info,
            state=DISABLED,
            width=18
        )
        self.stop_button.pack(side=LEFT, padx=5)

        tb.Button(
            button_container,
            text="❌ 닫기",
            bootstyle="secondary",
            command=self.close_window,
            width=12
        ).pack(side=LEFT, padx=5)

        # 창 닫기 이벤트
        self.window.protocol("WM_DELETE_WINDOW", self.close_window)

    def start_server(self):
        """서버 시작"""
        if self.is_running:
            messagebox.showinfo("안내", "서버가 이미 실행 중입니다!")
            return

        if not MOBILE_WEB_AVAILABLE:
            messagebox.showerror(
                "오류",
                "mobile_journal_web.py 파일을 찾을 수 없습니다!\n"
                "프로젝트 폴더에 파일이 있는지 확인해주세요."
            )
            return

        try:
            self.is_running = True

            # 상태 업데이트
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

            # 버튼 상태 변경
            self.start_button.config(state=DISABLED)
            self.stop_button.config(state=NORMAL)

            # start_server 함수가 있는지 확인
            if hasattr(mobile_journal_web, 'start_server'):
                # 별도 스레드로 서버 실행
                self.server_thread = threading.Thread(
                    target=mobile_journal_web.start_server,
                    args=('0.0.0.0', port),
                    daemon=True
                )
            elif hasattr(mobile_journal_web, 'app'):
                # app 객체를 직접 실행
                def run_app():
                    mobile_journal_web.app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

                self.server_thread = threading.Thread(
                    target=run_app,
                    daemon=True
                )
            else:
                raise Exception("mobile_journal_web 모듈에서 서버 실행 방법을 찾을 수 없습니다.")

            self.server_thread.start()

            print(f"\n{'=' * 60}")
            print(f"[OK] 모바일 웹 서버 시작!")  # 이모지 제거
            print(f"[MOBILE] 스마트폰에서 접속: http://{local_ip}:{port}")  # 이모지 제거
            print(f"[PC] 컴퓨터에서 접속: http://localhost:{port}")  # 이모지 제거
            print(f"{'=' * 60}\n")

            messagebox.showinfo(
                "성공",
                f"✅ 모바일 웹 서버가 시작되었습니다!\n\n"
                f"📱 스마트폰에서 접속:\n"
                f"http://{local_ip}:{port}\n\n"
                f"스마트폰과 컴퓨터를 같은 와이파이에 연결하세요!"
            )

        except Exception as e:
            messagebox.showerror("오류", f"서버 시작 실패:\n{e}\n\nmobile_journal_web.py 파일이 최신 버전인지 확인해주세요.")
            self.is_running = False
            self.status_label.config(
                text="⚫ 서버 중지됨",
                bootstyle="secondary"
            )
            self.url_label.config(text="서버를 시작하면 접속 주소가 표시됩니다")
            self.start_button.config(state=NORMAL)
            self.stop_button.config(state=DISABLED)

    def stop_server_info(self):
        """서버 종료 안내"""
        messagebox.showinfo(
            "서버 종료 안내",
            "Flask 서버는 실행 중에 완전히 종료하기 어렵습니다.\n\n"
            "서버를 완전히 종료하려면:\n"
            "1. 이 프로그램을 완전히 종료\n"
            "2. 프로그램을 다시 시작\n\n"
            "현재는 이 창만 닫고 서버는 계속 실행됩니다."
        )

    def close_window(self):
        """창 닫기"""
        if self.is_running:
            result = messagebox.askyesno(
                "확인",
                "서버가 실행 중입니다.\n\n"
                "창을 닫으면 서버는 백그라운드에서 계속 실행됩니다.\n"
                "계속하시겠습니까?"
            )
            if not result:
                return

        if self.window:
            self.window.destroy()
            self.window = None


class IntegratedStudentManager:
    """학생관리 통합 런처"""

    def __init__(self, root, standalone=True):
        self.root = root
        self.standalone = standalone

        # standalone 모드일 때만 윈도우 설정
        if self.standalone:
            self.root.title("📚 학생관리 통합 시스템")
            self.root.geometry("1400x850")

        # 모바일 웹 서버 매니저
        self.mobile_web_manager = None

        self.create_widgets()

    def create_widgets(self):
        """UI 생성"""
        # 상단 헤더
        header_frame = tb.Frame(self.root, bootstyle="dark")
        header_frame.pack(fill=X, padx=0, pady=0)

        # 타이틀과 버튼을 담을 컨테이너
        header_container = tb.Frame(header_frame, bootstyle="dark")
        header_container.pack(fill=X, padx=20, pady=20)

        # 왼쪽: 타이틀
        title_frame = tb.Frame(header_container, bootstyle="dark")
        title_frame.pack(side=LEFT, fill=Y)

        title_label = tb.Label(
            title_frame,
            text="📚 학생관리 통합 시스템",
            font=("맑은 고딕", 18, "bold"),
            bootstyle="inverse-dark"
        )
        title_label.pack(anchor=W, pady=(0, 3))

        subtitle_label = tb.Label(
            title_frame,
            text="학생 정보부터 수업일지, 가정통신문까지 한 곳에서",
            font=("맑은 고딕", 9),
            bootstyle="inverse-dark"
        )
        subtitle_label.pack(anchor=W)

        # 오른쪽: 모바일 웹 서버 버튼
        if MOBILE_WEB_AVAILABLE:
            button_frame = tb.Frame(header_container, bootstyle="dark")
            button_frame.pack(side=RIGHT, padx=(20, 0))

            mobile_btn = tb.Button(
                button_frame,
                text="📱 모바일 웹 서버",
                bootstyle="info",  # 파란색 버튼으로 명확하게
                command=self.open_mobile_web,
                width=18
            )
            mobile_btn.pack(pady=2)

            tip_label = tb.Label(
                button_frame,
                text="스마트폰으로 빠른 입력",
                font=("맑은 고딕", 9),
                bootstyle="inverse-dark"  # 흰색 글씨로 명확하게
            )
            tip_label.pack(pady=(2, 0))

        # 메인 컨테이너
        main_container = tb.Frame(self.root)
        main_container.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 탭 생성
        self.notebook = tb.Notebook(main_container, bootstyle="primary")
        self.notebook.pack(fill=BOTH, expand=True)

        # 각 탭 추가
        self.create_tabs()

        # 하단 상태바
        status_frame = tb.Frame(self.root, bootstyle="secondary")
        status_frame.pack(fill=X, side=BOTTOM)

        tb.Label(
            status_frame,
            text="💡 Tip: 탭을 전환하여 다양한 기능을 사용하세요",
            font=("맑은 고딕", 9),
            bootstyle="inverse-secondary"
        ).pack(side=LEFT, padx=10, pady=8)

        current_time = tb.Label(
            status_frame,
            text="",
            font=("맑은 고딕", 9),
            bootstyle="inverse-secondary"
        )
        current_time.pack(side=RIGHT, padx=10, pady=8)

        # 시간 업데이트
        self.update_time(current_time)

    def update_time(self, label):
        """현재 시간 업데이트"""
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        label.config(text=now)
        self.root.after(1000, lambda: self.update_time(label))

    def create_tabs(self):
        """각 탭 생성"""

        import inspect

        # 1. 학생 관리 탭
        if STUDENT_AVAILABLE:
            student_frame = tb.Frame(self.notebook)
            self.notebook.add(student_frame, text="  👥 학생 관리  ")
            try:
                student_sig = inspect.signature(StudentManagerLauncher.__init__)
                if 'standalone' in student_sig.parameters:
                    StudentManagerLauncher(student_frame, standalone=False)
                else:
                    StudentManagerLauncher(student_frame)
            except Exception as e:
                self.show_tab_error(student_frame, "학생 관리", e)
        else:
            self.add_unavailable_tab("👥 학생 관리", "student_manager_launcher.py")

        # 2. 반 관리 탭
        if CLASS_AVAILABLE:
            class_frame = tb.Frame(self.notebook)
            self.notebook.add(class_frame, text="  📋 반 관리  ")
            try:
                class_sig = inspect.signature(ClassManagerLauncher.__init__)
                if 'standalone' in class_sig.parameters:
                    ClassManagerLauncher(class_frame, standalone=False)
                else:
                    ClassManagerLauncher(class_frame)
            except Exception as e:
                self.show_tab_error(class_frame, "반 관리", e)
        else:
            self.add_unavailable_tab("📋 반 관리", "class_manager_launcher.py")

        # 3. 수업일지 탭
        if JOURNAL_AVAILABLE:
            journal_frame = tb.Frame(self.notebook)
            self.notebook.add(journal_frame, text="  📝 수업일지  ")
            try:
                journal_sig = inspect.signature(JournalManagerLauncher.__init__)
                if 'standalone' in journal_sig.parameters:
                    JournalManagerLauncher(journal_frame, standalone=False)
                else:
                    JournalManagerLauncher(journal_frame)
            except Exception as e:
                self.show_tab_error(journal_frame, "수업일지", e)
        else:
            self.add_unavailable_tab("📝 수업일지", "journal_manager_launcher.py")

        # 4. 가정통신문 탭
        if DAILY_AVAILABLE:
            daily_frame = tb.Frame(self.notebook)
            self.notebook.add(daily_frame, text="  📨 가정통신문  ")
            try:
                daily_sig = inspect.signature(DailyReportLauncher.__init__)
                if 'standalone' in daily_sig.parameters:
                    DailyReportLauncher(daily_frame, standalone=False)
                else:
                    DailyReportLauncher(daily_frame)
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.show_tab_error(daily_frame, "가정통신문", e)
        else:
            self.add_unavailable_tab("📨 가정통신문", "daily_report_launcher.py")

    def show_tab_error(self, parent, tab_name, error):
        """탭 로딩 오류 표시"""
        error_frame = tb.Frame(parent)
        error_frame.pack(fill=BOTH, expand=True)

        tb.Label(
            error_frame,
            text=f"❌ {tab_name} 로딩 실패",
            font=("맑은 고딕", 16, "bold"),
            bootstyle="danger"
        ).pack(pady=(100, 20))

        tb.Label(
            error_frame,
            text=f"오류: {str(error)}",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(pady=10)

    def add_unavailable_tab(self, tab_name, filename):
        """사용 불가 탭 추가"""
        unavailable_frame = tb.Frame(self.notebook)
        self.notebook.add(unavailable_frame, text=f"  {tab_name}  ")

        content_frame = tb.Frame(unavailable_frame)
        content_frame.pack(expand=True)

        tb.Label(
            content_frame,
            text="⚠️ 모듈을 찾을 수 없습니다",
            font=("맑은 고딕", 16, "bold"),
            bootstyle="warning"
        ).pack(pady=(0, 20))

        tb.Label(
            content_frame,
            text=f"{filename} 파일이 필요합니다.",
            font=("맑은 고딕", 11)
        ).pack(pady=5)

        tb.Label(
            content_frame,
            text="프로젝트 폴더에 파일이 있는지 확인해주세요.",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(pady=5)

    def open_mobile_web(self):
        """모바일 웹 서버 창 열기"""
        if not self.mobile_web_manager:
            self.mobile_web_manager = MobileWebServerManager(self.root)
        self.mobile_web_manager.show_window()


def main():
    """메인 실행"""
    root = tb.Window(themename="minty")
    app = IntegratedStudentManager(root)
    root.mainloop()


if __name__ == "__main__":
    main()