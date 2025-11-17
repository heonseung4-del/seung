"""
Main Window for Math Problem Analyzer
독립 실행 및 탭 임베딩 모두 지원
"""

import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import os
import sys

# 경로 설정
new_killer_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)

# 절대 임포트 사용 (main_launcher 호환성)
try:
    from new_killer.ui.tabs.extraction_tab import ExtractionTab
    from new_killer.ui.tabs.analysis_tab import AnalysisTab
    from new_killer.ui.tabs.export_tab import ExportTab
    from new_killer.core.database_handler import DatabaseHandler
except ImportError:
    # 독립 실행 시 상대 임포트
    from ui.tabs.extraction_tab import ExtractionTab
    from ui.tabs.analysis_tab import AnalysisTab
    from ui.tabs.export_tab import ExportTab
    from core.database_handler import DatabaseHandler


class MathAnalyzerWindow:
    """수학 문제 분석기 메인 윈도우"""

    def __init__(self, parent=None, standalone=True, api_key=None):
        """
        Args:
            parent: 부모 위젯 (임베딩 모드일 때)
            standalone: True면 독립 실행, False면 탭 임베딩
            api_key: Anthropic API 키 (선택)
        """
        self.standalone = standalone
        self.api_key = api_key

        if standalone:
            # 독립 실행 모드
            self.root = ttkb.Window(themename="cosmo")
            self.root.title("수학 문제 분석기 - Math Analyzer")
            self.root.geometry("1400x900")
            self.parent = self.root
        else:
            # 탭 임베딩 모드
            self.root = None
            self.parent = parent

        self._create_ui()

    def _create_ui(self):
        """UI 생성"""
        # 메인 프레임
        if self.standalone:
            main_frame = ttk.Frame(self.parent)
            main_frame.pack(fill=tk.BOTH, expand=True)
        else:
            main_frame = self.parent

        # 헤더
        header = ttk.Frame(main_frame)
        header.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(
            header,
            text="📐 수학 문제 분석기",
            font=("", 16, "bold")
        ).pack(side=tk.LEFT)

        ttk.Label(
            header,
            text="AI 기반 LaTeX 추출 + 단계별 분석 + 연습문제/쌍둥이 문제 생성",
            font=("", 10)
        ).pack(side=tk.LEFT, padx=20)

        # 탭 노트북
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Phase 1: 추출 탭
        extraction_frame = ttk.Frame(self.notebook)
        self.notebook.add(extraction_frame, text="📄 Phase 1: LaTeX 추출")
        self.extraction_tab = ExtractionTab(extraction_frame, api_key=self.api_key)

        # Phase 2: 분석 탭
        analysis_frame = ttk.Frame(self.notebook)
        self.notebook.add(analysis_frame, text="🔍 Phase 2: 문항 분석")
        self.analysis_tab = AnalysisTab(analysis_frame, api_key=self.api_key)

        # Phase 3: HWP 내보내기 탭
        export_frame = ttk.Frame(self.notebook)
        self.notebook.add(export_frame, text="📥 HWP 내보내기")

        # DatabaseHandler 컨텍스트 매니저 생성
        self.db = DatabaseHandler()
        self.db.connect()
        self.db.initialize_database()

        self.export_tab = ExportTab(export_frame, self.db)

        # analysis_tab에 export_tab으로 이동할 수 있도록 설정
        self.analysis_tab.main_notebook = self.notebook
        self.analysis_tab.export_tab_index = 2  # export_tab의 인덱스

        # 하단 상태바
        if self.standalone:
            statusbar = ttk.Frame(main_frame, relief=tk.SUNKEN)
            statusbar.pack(fill=tk.X, side=tk.BOTTOM)

            ttk.Label(
                statusbar,
                text="v1.0 | Powered by Claude API",
                font=("", 8)
            ).pack(side=tk.LEFT, padx=10, pady=2)

    def run(self):
        """독립 실행 모드로 실행"""
        if self.standalone and self.root:
            # 종료 시 DB 연결 정리
            self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
            self.root.mainloop()

    def _on_closing(self):
        """윈도우 종료 시"""
        if hasattr(self, 'db') and self.db:
            self.db.close()
        if self.root:
            self.root.destroy()

    def get_main_frame(self):
        """메인 프레임 반환 (임베딩 모드용)"""
        return self.parent


# 독립 실행
if __name__ == "__main__":
    app = MathAnalyzerWindow(standalone=True)
    app.run()
