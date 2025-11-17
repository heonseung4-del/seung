"""
문제은행 시스템 메인 런처
PDF 문제/해설을 자동 파싱하여 문제은행 구축
"""

import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import sys
import os

# ttkbootstrap 스타일 상수 직접 정의 (import 안되는 경우 대비)
try:
    from ttkbootstrap.constants import INVERSE_PRIMARY, INVERSE_SECONDARY
except ImportError:
    INVERSE_PRIMARY = "inverse-primary"
    INVERSE_SECONDARY = "inverse-secondary"

# 경로 설정
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from new_killer.ui.tabs.bank_import_tab import BankImportTab
from new_killer.ui.tabs.bank_manager_tab import BankManagerTab
from new_killer.core.problem_bank_db import ProblemBankDB


class ProblemBankLauncher:
    """문제은행 시스템 메인 윈도우"""

    def __init__(self, root):
        self.root = root
        self.root.title("문제은행 시스템 - AI 기반 문제 자동 파싱")
        self.root.geometry("1400x800")

        # 데이터베이스 초기화
        self.initialize_database()

        # UI 생성
        self.create_ui()

    def initialize_database(self):
        """데이터베이스 초기화"""
        try:
            with ProblemBankDB() as db:
                db.initialize_database()
            print("[OK] Database initialized")
        except Exception as e:
            print(f"[ERROR] Database initialization failed: {e}")

    def create_ui(self):
        """UI 구성"""

        # 상단 타이틀
        title_frame = ttkb.Frame(self.root, bootstyle=PRIMARY)
        title_frame.pack(fill=X)

        title_label = ttkb.Label(
            title_frame,
            text="📚 문제은행 시스템",
            font=("", 16, "bold"),
            bootstyle=INVERSE_PRIMARY,
            padding=15
        )
        title_label.pack()

        subtitle_label = ttkb.Label(
            title_frame,
            text="PDF 문제/해설을 AI가 자동으로 분석하여 문제은행에 저장합니다",
            font=("", 10),
            bootstyle=INVERSE_PRIMARY,
            padding=(0, 0, 0, 10)
        )
        subtitle_label.pack()

        # 탭 컨트롤
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 탭 1: 문제 가져오기
        self.import_tab = BankImportTab(self.notebook)
        self.notebook.add(self.import_tab, text="📥 문제 가져오기")

        # 탭 2: 문제은행 관리
        self.manager_tab = BankManagerTab(self.notebook)
        self.notebook.add(self.manager_tab, text="📊 문제은행 관리")

        # 하단 상태바
        status_frame = ttkb.Frame(self.root, bootstyle=SECONDARY)
        status_frame.pack(fill=X, side=BOTTOM)

        self.status_label = ttkb.Label(
            status_frame,
            text="준비 완료",
            bootstyle=INVERSE_SECONDARY,
            padding=5
        )
        self.status_label.pack(side=LEFT)

        # 버전 정보
        version_label = ttkb.Label(
            status_frame,
            text="v1.0.0 | Powered by Claude Opus 4.1",
            bootstyle=INVERSE_SECONDARY,
            padding=5
        )
        version_label.pack(side=RIGHT)

    def run(self):
        """애플리케이션 실행"""
        self.root.mainloop()


def main():
    """메인 함수"""
    # ttkbootstrap 테마 적용
    root = ttkb.Window(themename="cosmo")

    app = ProblemBankLauncher(root)
    app.run()


if __name__ == "__main__":
    main()
