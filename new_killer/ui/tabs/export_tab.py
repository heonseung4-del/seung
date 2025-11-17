"""
Export Tab for Math Analyzer
Allows users to select problems and export them to HWP format
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from typing import Set, Dict, Any

# 경로 설정
new_killer_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)

try:
    import ttkbootstrap as ttk_boot
    from ttkbootstrap.scrolled import ScrolledText
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False


class ExportTab:
    """HWP 내보내기 탭"""

    def __init__(self, parent, db_handler):
        """
        Args:
            parent: 부모 위젯
            db_handler: DatabaseHandler 인스턴스
        """
        self.parent = parent
        self.db = db_handler

        # 체크된 문제 ID 추적
        self.checked_problems: Set[int] = set()

        # 포함 옵션
        self.include_options = {
            'original_problem': tk.BooleanVar(value=True),
            'original_solution': tk.BooleanVar(value=True),
            'diagram': tk.BooleanVar(value=True),
            'step_analysis': tk.BooleanVar(value=True),
            'practice_problems': tk.BooleanVar(value=True),
            'twin_problem': tk.BooleanVar(value=True),
            'use_endnotes': tk.BooleanVar(value=False)  # 미주 방식 사용
        }

        # 내보내기 모드
        self.export_mode = tk.StringVar(value="single")  # single, combined

        self.create_ui()
        self.load_problems()

    def create_ui(self):
        """UI 생성"""
        # 메인 프레임
        main_frame = ttk.Frame(self.parent, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 제목
        title_label = ttk.Label(main_frame, text="📤 HWP 내보내기",
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 10))

        # 상단: 문제 목록 + 체크박스
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # 문제 목록 레이블
        list_label = ttk.Label(top_frame, text="문제 목록 (체크박스로 선택)",
                              font=("Arial", 10, "bold"))
        list_label.pack(anchor=tk.W, pady=(0, 5))

        # 트리뷰 프레임
        tree_frame = ttk.Frame(top_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        # 트리뷰 생성
        columns = ("id", "pdf", "page", "date", "has_analysis", "has_exercises", "has_twin")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", height=10)

        # 컬럼 설정
        self.tree.heading("#0", text="☐")
        self.tree.column("#0", width=30, stretch=False)

        self.tree.heading("id", text="ID")
        self.tree.column("id", width=50, stretch=False)

        self.tree.heading("pdf", text="PDF 파일명")
        self.tree.column("pdf", width=200)

        self.tree.heading("page", text="페이지")
        self.tree.column("page", width=60, stretch=False)

        self.tree.heading("date", text="생성일")
        self.tree.column("date", width=150)

        self.tree.heading("has_analysis", text="분석")
        self.tree.column("has_analysis", width=50, stretch=False)

        self.tree.heading("has_exercises", text="연습문제")
        self.tree.column("has_exercises", width=70, stretch=False)

        self.tree.heading("has_twin", text="쌍둥이")
        self.tree.column("has_twin", width=60, stretch=False)

        # 스크롤바
        scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # 배치
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # 트리뷰 클릭 이벤트
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<space>", self._on_space_press)

        # 중간: 옵션 선택
        options_frame = ttk.LabelFrame(main_frame, text="포함할 내용 선택", padding=10)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        # 2열 레이아웃
        options_inner = ttk.Frame(options_frame)
        options_inner.pack(fill=tk.X)

        # 왼쪽 컬럼
        left_col = ttk.Frame(options_inner)
        left_col.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Checkbutton(left_col, text="원본 문제",
                       variable=self.include_options['original_problem']).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(left_col, text="원본 해설",
                       variable=self.include_options['original_solution']).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(left_col, text="도식/그림",
                       variable=self.include_options['diagram']).pack(anchor=tk.W, pady=2)

        # 오른쪽 컬럼
        right_col = ttk.Frame(options_inner)
        right_col.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Checkbutton(right_col, text="단계별 분석",
                       variable=self.include_options['step_analysis']).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(right_col, text="연습문제",
                       variable=self.include_options['practice_problems']).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(right_col, text="쌍둥이 문제",
                       variable=self.include_options['twin_problem']).pack(anchor=tk.W, pady=2)

        # 미주 방식 옵션 (별도 행)
        endnote_frame = ttk.Frame(options_frame)
        endnote_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Checkbutton(endnote_frame, text="📌 미주 방식 사용 (해설을 문서 끝에 모아서 표시)",
                       variable=self.include_options['use_endnotes']).pack(anchor=tk.W)

        # 내보내기 모드 선택
        mode_frame = ttk.Frame(options_frame)
        mode_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(mode_frame, text="내보내기 모드:").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(mode_frame, text="개별 파일", variable=self.export_mode,
                       value="single").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="하나로 합치기", variable=self.export_mode,
                       value="combined").pack(side=tk.LEFT, padx=5)

        # 하단: 버튼 영역
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))

        # 버튼들
        ttk.Button(button_frame, text="🔄 목록 새로고침",
                  command=self.load_problems).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="✅ 전체 선택",
                  command=self.select_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❌ 전체 해제",
                  command=self.deselect_all).pack(side=tk.LEFT, padx=5)

        # 내보내기 버튼 (오른쪽)
        ttk.Button(button_frame, text="📥 HWP로 내보내기",
                  command=self.export_to_hwp,
                  style="success.TButton" if TTKBOOTSTRAP_AVAILABLE else "TButton").pack(side=tk.RIGHT, padx=5)

        # 로그 영역
        log_frame = ttk.LabelFrame(main_frame, text="로그", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True)

        if TTKBOOTSTRAP_AVAILABLE:
            self.log_text = ScrolledText(log_frame, height=8, autohide=True)
        else:
            log_container = ttk.Frame(log_frame)
            log_container.pack(fill=tk.BOTH, expand=True)
            self.log_text = tk.Text(log_container, height=8, wrap=tk.WORD)
            log_scroll = ttk.Scrollbar(log_container, orient=tk.VERTICAL,
                                      command=self.log_text.yview)
            self.log_text.configure(yscrollcommand=log_scroll.set)
            self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log("내보내기 탭이 준비되었습니다.")

    def load_problems(self):
        """데이터베이스에서 문제 목록 로드"""
        try:
            # 기존 항목 삭제
            for item in self.tree.get_children():
                self.tree.delete(item)

            # DB에서 문제 로드
            problems = self.db.get_all_problems()

            if not problems:
                self.log("저장된 문제가 없습니다.")
                return

            # 각 문제를 트리에 추가
            for problem in problems:
                problem_id = problem['id']

                # 관련 데이터 확인
                analysis = self.db.get_analysis(problem_id)
                practice_problems = self.db.get_practice_problems(problem_id)
                twin_problems = self.db.get_twin_problems(problem_id)

                # 체크 마크
                has_analysis = "✓" if analysis else "✗"
                has_exercises = f"{len(practice_problems)}개" if practice_problems else "✗"
                has_twin = f"{len(twin_problems)}개" if twin_problems else "✗"

                # 날짜 포맷
                date_str = problem.get('created_at', '')[:16]  # YYYY-MM-DD HH:MM

                # 체크박스 상태
                checkbox = "☑" if problem_id in self.checked_problems else "☐"

                # 트리에 삽입
                self.tree.insert("", tk.END, iid=str(problem_id), text=checkbox,
                               values=(problem_id,
                                      problem.get('pdf_name', 'Unknown'),
                                      problem.get('page_number', '?'),
                                      date_str,
                                      has_analysis,
                                      has_exercises,
                                      has_twin))

            self.log(f"{len(problems)}개의 문제를 불러왔습니다.")

        except Exception as e:
            self.log(f"❌ 문제 로드 실패: {e}")
            import traceback
            traceback.print_exc()

    def _on_tree_click(self, event):
        """트리뷰 클릭 이벤트"""
        region = self.tree.identify("region", event.x, event.y)

        if region == "tree":  # 체크박스 영역 클릭
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self._toggle_check(item_id)
        elif region == "cell":  # 셀 영역 클릭 - 전체 행 클릭 시 토글
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self._toggle_check(item_id)

    def _on_space_press(self, event):
        """스페이스바로 체크 토글"""
        selected = self.tree.selection()
        if selected:
            self._toggle_check(selected[0])

    def _toggle_check(self, item_id: str):
        """체크 상태 토글"""
        try:
            problem_id = int(item_id)

            if problem_id in self.checked_problems:
                self.checked_problems.remove(problem_id)
                checkbox = "☐"
            else:
                self.checked_problems.add(problem_id)
                checkbox = "☑"

            # 트리 업데이트
            self.tree.item(item_id, text=checkbox)

        except ValueError:
            pass

    def select_all(self):
        """전체 선택"""
        for item_id in self.tree.get_children():
            problem_id = int(item_id)
            self.checked_problems.add(problem_id)
            self.tree.item(item_id, text="☑")

        self.log(f"전체 {len(self.checked_problems)}개 문제 선택됨")

    def deselect_all(self):
        """전체 해제"""
        for item_id in self.tree.get_children():
            self.tree.item(item_id, text="☐")

        self.checked_problems.clear()
        self.log("전체 선택 해제됨")

    def export_to_hwp(self):
        """선택된 문제를 HWP로 내보내기"""
        if not self.checked_problems:
            messagebox.showwarning("경고", "내보낼 문제를 선택해주세요.")
            return

        # 내보내기 모드 확인
        mode = self.export_mode.get()

        if mode == "single":
            self._export_single_files()
        else:
            self._export_combined_file()

    def _export_single_files(self):
        """개별 파일로 내보내기"""
        # 저장 폴더 선택
        folder = filedialog.askdirectory(title="HWP 파일을 저장할 폴더 선택")
        if not folder:
            return

        self.log(f"\n{'='*60}")
        self.log(f"개별 파일 내보내기 시작 ({len(self.checked_problems)}개 문제)")
        self.log(f"저장 폴더: {folder}")
        self.log(f"{'='*60}\n")

        # 별도 스레드에서 실행
        thread = threading.Thread(target=self._export_single_thread,
                                 args=(folder,), daemon=True)
        thread.start()

    def _export_single_thread(self, folder: str):
        """개별 파일 내보내기 (스레드)"""
        try:
            from new_killer.utils.hwp_exporter import HwpExporter
            from new_killer.core.database_handler import DatabaseHandler
        except ImportError:
            from utils.hwp_exporter import HwpExporter
            from core.database_handler import DatabaseHandler

        exporter = HwpExporter()
        success_count = 0
        fail_count = 0

        # 포함 옵션 (use_endnotes 제외)
        include_opts = {k: v.get() for k, v in self.include_options.items() if k != 'use_endnotes'}
        use_endnotes = self.include_options['use_endnotes'].get()

        # 스레드 내에서 새로운 DB 연결 생성
        with DatabaseHandler() as thread_db:
            for idx, problem_id in enumerate(sorted(self.checked_problems), 1):
                try:
                    # 문제 데이터 로드
                    problem_data = thread_db.get_problem_with_all_data(problem_id)
                    if not problem_data:
                        self.log(f"❌ [{idx}/{len(self.checked_problems)}] 문제 ID {problem_id}: 데이터 로드 실패")
                        fail_count += 1
                        continue

                    # 파일명 생성
                    pdf_name = problem_data.get('pdf_name', 'unknown')
                    page_num = problem_data.get('page_number', 0)
                    endnote_suffix = "_미주" if use_endnotes else ""
                    filename = f"{os.path.splitext(pdf_name)[0]}_p{page_num}_문제{problem_id}{endnote_suffix}.hwp"
                    output_path = os.path.join(folder, filename)

                    self.log(f"🔄 [{idx}/{len(self.checked_problems)}] {filename} 생성 중...")

                    # HWP 내보내기 (미주 방식 또는 일반 방식)
                    if use_endnotes:
                        success = exporter.export_analysis_with_endnotes(problem_data, output_path, include_opts)
                    else:
                        success = exporter.export_analysis(problem_data, output_path, include_opts)

                    if success:
                        self.log(f"✅ [{idx}/{len(self.checked_problems)}] {filename} 완료")
                        success_count += 1
                    else:
                        self.log(f"❌ [{idx}/{len(self.checked_problems)}] {filename} 실패")
                        fail_count += 1

                except Exception as e:
                    self.log(f"❌ [{idx}/{len(self.checked_problems)}] 문제 ID {problem_id} 오류: {e}")
                    fail_count += 1

            # 완료 메시지
            self.log(f"\n{'='*60}")
            self.log(f"내보내기 완료: 성공 {success_count}개, 실패 {fail_count}개")
            self.log(f"{'='*60}\n")

            messagebox.showinfo("완료", f"HWP 내보내기 완료\n\n성공: {success_count}개\n실패: {fail_count}개")

    def _export_combined_file(self):
        """하나의 파일로 합쳐서 내보내기"""
        # 저장 파일 선택
        file_path = filedialog.asksaveasfilename(
            title="HWP 파일 저장",
            defaultextension=".hwp",
            filetypes=[("한글 문서", "*.hwp"), ("모든 파일", "*.*")]
        )
        if not file_path:
            return

        self.log(f"\n{'='*60}")
        self.log(f"통합 파일 내보내기 시작 ({len(self.checked_problems)}개 문제)")
        self.log(f"저장 파일: {file_path}")
        self.log(f"{'='*60}\n")

        # 별도 스레드에서 실행
        thread = threading.Thread(target=self._export_combined_thread,
                                 args=(file_path,), daemon=True)
        thread.start()

    def _export_combined_thread(self, file_path: str):
        """통합 파일 내보내기 (스레드)"""
        try:
            from new_killer.utils.hwp_exporter import HwpExporter
            from new_killer.core.database_handler import DatabaseHandler
        except ImportError:
            from utils.hwp_exporter import HwpExporter
            from core.database_handler import DatabaseHandler

        exporter = HwpExporter()

        # 포함 옵션 (use_endnotes 제외)
        include_opts = {k: v.get() for k, v in self.include_options.items() if k != 'use_endnotes'}

        try:
            # 스레드 내에서 새로운 DB 연결 생성
            with DatabaseHandler() as thread_db:
                # 모든 문제 데이터 로드
                problems_data = []
                for problem_id in sorted(self.checked_problems):
                    problem_data = thread_db.get_problem_with_all_data(problem_id)
                    if problem_data:
                        problems_data.append(problem_data)
                    else:
                        self.log(f"⚠️ 문제 ID {problem_id} 데이터 로드 실패 (건너뜀)")

                if not problems_data:
                    self.log("❌ 내보낼 데이터가 없습니다.")
                    messagebox.showerror("오류", "내보낼 데이터가 없습니다.")
                    return

                self.log(f"🔄 {len(problems_data)}개 문제를 하나의 파일로 생성 중...")

                # HWP 내보내기
                success = exporter.export_multiple_problems(problems_data, file_path, include_opts)

                if success:
                    self.log(f"✅ 파일 생성 완료: {file_path}")
                    messagebox.showinfo("완료", f"HWP 파일이 생성되었습니다.\n\n{file_path}")
                else:
                    self.log(f"❌ 파일 생성 실패")
                    messagebox.showerror("오류", "HWP 파일 생성에 실패했습니다.")

        except Exception as e:
            self.log(f"❌ 오류 발생: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("오류", f"내보내기 실패:\n{e}")

    def log(self, message: str):
        """로그 메시지 출력"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.update()


# 독립 실행 테스트
if __name__ == "__main__":
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from core.database_handler import DatabaseHandler

    root = tk.Tk()
    root.title("Export Tab Test")
    root.geometry("900x700")

    with DatabaseHandler() as db:
        db.initialize_database()

        tab = ExportTab(root, db)

    root.mainloop()
