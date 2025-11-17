"""
문제은행 관리 탭
저장된 문제를 검색/필터링하고 시험지로 출력
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import threading
import os

from new_killer.core.problem_bank_db import ProblemBankDB
from new_killer.utils.hwp_exporter import HwpExporter
from new_killer.utils.math_renderer import MathRenderer


class BankManagerTab(ttk.Frame):
    """문제은행 검색/관리 UI"""

    def __init__(self, parent):
        super().__init__(parent)

        # 검색 필터
        self.topic_filter = tk.StringVar(value="")
        self.difficulty_min = tk.IntVar(value=1)
        self.difficulty_max = tk.IntVar(value=10)
        self.source_filter = tk.StringVar(value="")
        self.keyword_filter = tk.StringVar(value="")

        # 선택된 문제들
        self.selected_problems = []

        # 미리보기용 변수
        self.preview_problem_id = None

        self.create_ui()
        self.load_problems()

    def create_ui(self):
        """UI 구성"""

        # 좌측: 검색/필터 + 문제 목록
        left_frame = ttk.Frame(self)
        left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(10, 5), pady=10)

        # 1. 검색/필터 영역
        filter_frame = ttkb.Labelframe(left_frame, text="검색 필터", padding=10)
        filter_frame.pack(fill=X, pady=(0, 10))

        # 단원 필터
        topic_frame = ttk.Frame(filter_frame)
        topic_frame.pack(fill=X, pady=3)
        ttk.Label(topic_frame, text="단원:", width=10).pack(side=LEFT)
        topics = ["", "미분", "적분", "함수", "기하", "확률", "통계", "수열", "극한", "방정식", "부등식"]
        ttkb.Combobox(topic_frame, textvariable=self.topic_filter, values=topics, state="readonly").pack(side=LEFT, fill=X, expand=True)

        # 난이도 필터
        diff_frame = ttk.Frame(filter_frame)
        diff_frame.pack(fill=X, pady=3)
        ttk.Label(diff_frame, text="난이도:", width=10).pack(side=LEFT)
        ttk.Spinbox(diff_frame, from_=1, to=10, textvariable=self.difficulty_min, width=5).pack(side=LEFT, padx=2)
        ttk.Label(diff_frame, text="~").pack(side=LEFT)
        ttk.Spinbox(diff_frame, from_=1, to=10, textvariable=self.difficulty_max, width=5).pack(side=LEFT, padx=2)

        # 출처 필터
        source_frame = ttk.Frame(filter_frame)
        source_frame.pack(fill=X, pady=3)
        ttk.Label(source_frame, text="출처:", width=10).pack(side=LEFT)
        ttk.Entry(source_frame, textvariable=self.source_filter).pack(side=LEFT, fill=X, expand=True)

        # 키워드 검색
        keyword_frame = ttk.Frame(filter_frame)
        keyword_frame.pack(fill=X, pady=3)
        ttk.Label(keyword_frame, text="키워드:", width=10).pack(side=LEFT)
        ttk.Entry(keyword_frame, textvariable=self.keyword_filter).pack(side=LEFT, fill=X, expand=True)

        # 검색 버튼
        button_frame = ttk.Frame(filter_frame)
        button_frame.pack(fill=X, pady=(10, 0))
        ttkb.Button(button_frame, text="🔍 검색", command=self.load_problems, bootstyle=PRIMARY).pack(side=LEFT, padx=2)
        ttkb.Button(button_frame, text="🔄 전체 보기", command=self.reset_filters, bootstyle=SECONDARY).pack(side=LEFT, padx=2)

        # 2. 문제 목록 (Treeview with 체크박스)
        list_frame = ttkb.Labelframe(left_frame, text="문제 목록", padding=10)
        list_frame.pack(fill=BOTH, expand=True)

        # Treeview
        tree_scroll = ttk.Scrollbar(list_frame)
        tree_scroll.pack(side=RIGHT, fill=Y)

        columns = ("ID", "번호", "출처", "단원", "난이도", "그림", "등록일")
        self.problem_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="tree headings",
            yscrollcommand=tree_scroll.set,
            selectmode=EXTENDED
        )
        self.problem_tree.pack(side=LEFT, fill=BOTH, expand=True)
        tree_scroll.config(command=self.problem_tree.yview)

        # 컬럼 설정
        self.problem_tree.column("#0", width=30, stretch=False)  # 체크박스
        self.problem_tree.column("ID", width=50, anchor=CENTER)
        self.problem_tree.column("번호", width=50, anchor=CENTER)
        self.problem_tree.column("출처", width=150)
        self.problem_tree.column("단원", width=80, anchor=CENTER)
        self.problem_tree.column("난이도", width=60, anchor=CENTER)
        self.problem_tree.column("그림", width=80, anchor=CENTER)
        self.problem_tree.column("등록일", width=100, anchor=CENTER)

        # 헤더
        for col in columns:
            self.problem_tree.heading(col, text=col, anchor=CENTER)
        self.problem_tree.heading("#0", text="☐", anchor=CENTER)

        # 이벤트: 클릭으로 체크박스 토글
        self.problem_tree.bind("<Button-1>", self.on_tree_click)
        self.problem_tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # 하단 버튼
        bottom_button_frame = ttk.Frame(left_frame)
        bottom_button_frame.pack(fill=X, pady=(10, 0))

        ttkb.Button(bottom_button_frame, text="✓ 전체 선택", command=self.select_all, bootstyle=INFO).pack(side=LEFT, padx=2)
        ttkb.Button(bottom_button_frame, text="✗ 선택 해제", command=self.deselect_all, bootstyle=INFO).pack(side=LEFT, padx=2)
        ttkb.Button(bottom_button_frame, text="🗑 삭제", command=self.delete_selected, bootstyle=DANGER).pack(side=LEFT, padx=2)

        # 우측: 미리보기 + 시험지 생성
        right_frame = ttk.Frame(self)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(5, 10), pady=10)

        # 3. 미리보기 영역
        preview_frame = ttkb.Labelframe(right_frame, text="문제 미리보기", padding=10)
        preview_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        # 미리보기 텍스트
        preview_scroll = ttk.Scrollbar(preview_frame)
        preview_scroll.pack(side=RIGHT, fill=Y)

        self.preview_text = tk.Text(preview_frame, wrap=WORD, yscrollcommand=preview_scroll.set, height=15)
        self.preview_text.pack(side=LEFT, fill=BOTH, expand=True)
        preview_scroll.config(command=self.preview_text.yview)

        # 4. 시험지 생성 영역
        exam_frame = ttkb.Labelframe(right_frame, text="시험지 생성", padding=10)
        exam_frame.pack(fill=X)

        # 선택된 문제 수
        self.selected_count_var = tk.StringVar(value="선택된 문제: 0개")
        ttk.Label(exam_frame, textvariable=self.selected_count_var, font=("", 10, "bold")).pack(anchor=W, pady=5)

        # 포함 옵션
        ttk.Label(exam_frame, text="포함 항목:", font=("", 9)).pack(anchor=W, pady=(10, 5))

        self.include_problem = tk.BooleanVar(value=True)
        self.include_diagram = tk.BooleanVar(value=True)
        self.include_solution = tk.BooleanVar(value=False)

        ttk.Checkbutton(exam_frame, text="문제 본문", variable=self.include_problem).pack(anchor=W, padx=20)
        ttk.Checkbutton(exam_frame, text="그림", variable=self.include_diagram).pack(anchor=W, padx=20)
        ttk.Checkbutton(exam_frame, text="해설", variable=self.include_solution).pack(anchor=W, padx=20)

        # 생성 버튼
        ttkb.Button(
            exam_frame,
            text="📄 HWP 시험지 생성",
            command=self.generate_exam,
            bootstyle=SUCCESS,
            width=25
        ).pack(pady=(15, 5))

        # 통계
        stats_frame = ttkb.Labelframe(right_frame, text="문제은행 통계", padding=10)
        stats_frame.pack(fill=X, pady=(10, 0))

        self.stats_text = tk.Text(stats_frame, height=6, wrap=WORD, state=DISABLED)
        self.stats_text.pack(fill=X)

        self.update_statistics()

    def on_tree_click(self, event):
        """트리 클릭 이벤트 (체크박스 토글)"""
        region = self.problem_tree.identify("region", event.x, event.y)
        if region == "tree":
            item = self.problem_tree.identify_row(event.y)
            if item:
                # 체크박스 토글
                if item in self.selected_problems:
                    self.selected_problems.remove(item)
                    self.problem_tree.item(item, tags=())
                else:
                    self.selected_problems.append(item)
                    self.problem_tree.item(item, tags=("checked",))

                # 태그 설정
                self.problem_tree.tag_configure("checked", foreground="blue")

                self.update_selected_count()

    def on_tree_select(self, event):
        """트리 선택 이벤트 (미리보기 업데이트)"""
        selection = self.problem_tree.selection()
        if selection:
            item = selection[0]
            problem_id = self.problem_tree.item(item, "values")[0]
            self.show_preview(problem_id)

    def show_preview(self, problem_id: int):
        """문제 미리보기"""
        try:
            with ProblemBankDB() as db:
                problem = db.get_problem(int(problem_id))

            if not problem:
                self.preview_text.delete(1.0, END)
                self.preview_text.insert(1.0, "문제를 불러올 수 없습니다.")
                return

            # 미리보기 텍스트 구성
            preview = f"[문제 #{problem['problem_number']}]\n"
            preview += f"출처: {problem['source'] or 'N/A'}\n"
            preview += f"단원: {problem['topic'] or 'N/A'}\n"
            preview += f"난이도: {problem['difficulty']}/10\n"
            preview += f"그림: {problem['diagram_type']}\n"
            preview += f"\n[문제 본문]\n{problem['problem_latex'] or 'N/A'}\n"

            if problem['solution_latex']:
                preview += f"\n[해설]\n{problem['solution_latex']}\n"

            if problem['difficulty_reasoning']:
                preview += f"\n[난이도 판단 이유]\n{problem['difficulty_reasoning']}\n"

            self.preview_text.delete(1.0, END)
            self.preview_text.insert(1.0, preview)

        except Exception as e:
            self.preview_text.delete(1.0, END)
            self.preview_text.insert(1.0, f"오류: {e}")

    def load_problems(self):
        """문제 목록 로드 (필터 적용)"""
        # 기존 항목 삭제
        for item in self.problem_tree.get_children():
            self.problem_tree.delete(item)

        # DB에서 검색
        try:
            with ProblemBankDB() as db:
                filters = {}

                if self.topic_filter.get():
                    filters["topic"] = self.topic_filter.get()

                filters["difficulty_min"] = self.difficulty_min.get()
                filters["difficulty_max"] = self.difficulty_max.get()

                if self.source_filter.get():
                    filters["source"] = self.source_filter.get()

                if self.keyword_filter.get():
                    filters["keyword"] = self.keyword_filter.get()

                problems = db.search_problems(filters)

                # Treeview에 추가
                for prob in problems:
                    values = (
                        prob["id"],
                        prob["problem_number"],
                        prob["source"] or "",
                        prob["topic"] or "",
                        f"{prob['difficulty']}/10",
                        prob["diagram_type"],
                        prob["created_at"][:10] if prob["created_at"] else ""
                    )
                    self.problem_tree.insert("", END, iid=str(prob["id"]), text="☐", values=values)

                messagebox.showinfo("완료", f"{len(problems)}개의 문제를 찾았습니다.")

        except Exception as e:
            messagebox.showerror("오류", f"문제 로드 실패:\n{e}")

        self.update_statistics()

    def reset_filters(self):
        """필터 초기화"""
        self.topic_filter.set("")
        self.difficulty_min.set(1)
        self.difficulty_max.set(10)
        self.source_filter.set("")
        self.keyword_filter.set("")
        self.load_problems()

    def select_all(self):
        """전체 선택"""
        self.selected_problems.clear()
        for item in self.problem_tree.get_children():
            self.selected_problems.append(item)
            self.problem_tree.item(item, tags=("checked",))
        self.problem_tree.tag_configure("checked", foreground="blue")
        self.update_selected_count()

    def deselect_all(self):
        """선택 해제"""
        for item in self.selected_problems:
            self.problem_tree.item(item, tags=())
        self.selected_problems.clear()
        self.update_selected_count()

    def delete_selected(self):
        """선택된 문제 삭제"""
        if not self.selected_problems:
            messagebox.showwarning("경고", "삭제할 문제를 선택해주세요.")
            return

        if not messagebox.askyesno("확인", f"{len(self.selected_problems)}개의 문제를 삭제하시겠습니까?"):
            return

        try:
            with ProblemBankDB() as db:
                for item in self.selected_problems:
                    problem_id = int(item)
                    db.delete_problem(problem_id, soft_delete=True)

            messagebox.showinfo("완료", f"{len(self.selected_problems)}개의 문제를 삭제했습니다.")
            self.selected_problems.clear()
            self.load_problems()

        except Exception as e:
            messagebox.showerror("오류", f"삭제 실패:\n{e}")

    def update_selected_count(self):
        """선택된 문제 수 업데이트"""
        count = len(self.selected_problems)
        self.selected_count_var.set(f"선택된 문제: {count}개")

    def update_statistics(self):
        """통계 업데이트"""
        try:
            with ProblemBankDB() as db:
                stats = db.get_statistics()

            stats_text = f"전체 문제 수: {stats['total_count']}개\n\n"

            if stats['topic_distribution']:
                stats_text += "단원별 분포:\n"
                for topic, count in sorted(stats['topic_distribution'].items()):
                    stats_text += f"  - {topic}: {count}개\n"

            if stats['difficulty_distribution']:
                stats_text += "\n난이도별 분포:\n"
                for diff, count in sorted(stats['difficulty_distribution'].items()):
                    stats_text += f"  - 난이도 {diff}: {count}개\n"

            self.stats_text.config(state=NORMAL)
            self.stats_text.delete(1.0, END)
            self.stats_text.insert(1.0, stats_text)
            self.stats_text.config(state=DISABLED)

        except Exception as e:
            print(f"[ERROR] Failed to update statistics: {e}")

    def generate_exam(self):
        """선택된 문제로 HWP 시험지 생성"""
        if not self.selected_problems:
            messagebox.showwarning("경고", "시험지에 포함할 문제를 선택해주세요.")
            return

        # 저장 경로 선택
        output_path = filedialog.asksaveasfilename(
            title="시험지 저장",
            defaultextension=".hwp",
            filetypes=[("한글 파일", "*.hwp"), ("모든 파일", "*.*")]
        )

        if not output_path:
            return

        # 백그라운드 스레드에서 생성
        thread = threading.Thread(target=self._generate_exam_worker, args=(output_path,), daemon=True)
        thread.start()

    def _generate_exam_worker(self, output_path: str):
        """시험지 생성 작업"""
        try:
            messagebox.showinfo("알림", "시험지 생성 중입니다. 잠시만 기다려주세요...")

            # 문제 데이터 로드
            problems_data = []
            with ProblemBankDB() as db:
                for item in self.selected_problems:
                    problem_id = int(item)
                    problem = db.get_problem(problem_id)
                    if problem:
                        problems_data.append(problem)

            # HWP 파일 생성 (HwpExporter 사용 - 미주 방식)
            exporter = HwpExporter()
            include_options = {
                'original_problem': self.include_problem.get(),
                'original_solution': self.include_solution.get(),  # 미주로 삽입됨
                'source_info': True  # 출처 정보 포함
            }

            # 미주 방식으로 생성 (해설이 미주로 삽입됨)
            success = exporter.export_multiple_problems_with_endnotes(
                problems_data,
                output_path,
                include_options=include_options
            )

            if success:
                messagebox.showinfo("완료", f"시험지가 생성되었습니다:\n{output_path}")
            else:
                messagebox.showerror("오류", "HWP 파일 생성에 실패했습니다.\npyhwpx 라이브러리를 확인해주세요.")

        except Exception as e:
            messagebox.showerror("오류", f"시험지 생성 실패:\n{e}")


# 독립 실행 테스트
if __name__ == "__main__":
    root = ttkb.Window(themename="cosmo")
    root.title("Problem Bank Manager Test")
    root.geometry("1200x700")

    tab = BankManagerTab(root)
    tab.pack(fill=BOTH, expand=True)

    root.mainloop()
