"""
Analysis Tab - Phase 2
문항 분석: 강사 가이드 기반 단계별 분석 + 연습문제 + 쌍둥이 문제 생성
"""

import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledText
import threading
import os
import sys

new_killer_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)

# 절대 임포트 사용 (main_launcher 호환성)
try:
    from new_killer.core.database_handler import DatabaseHandler
    from new_killer.core.settings_manager import SettingsManager
    from new_killer.modules.problem_analyzer import ProblemAnalyzer
    from new_killer.modules.exercise_generator import ExerciseGenerator
    from new_killer.modules.twin_problem_generator import TwinProblemGenerator
except ImportError:
    # 독립 실행 시 상대 임포트
    from core.database_handler import DatabaseHandler
    from core.settings_manager import SettingsManager
    from modules.problem_analyzer import ProblemAnalyzer
    from modules.exercise_generator import ExerciseGenerator
    from modules.twin_problem_generator import TwinProblemGenerator


class AnalysisTab:
    """Phase 2: 문항 분석 탭"""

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

        # 선택된 문제
        self.selected_problem_id = None
        self.selected_problem = None

        # 분석 결과
        self.analysis_steps = None
        self.exercises = []
        self.twins = []

        # UI 생성
        self._create_ui()
        self.load_problems()

    def _create_ui(self):
        """UI 생성"""
        # 좌측: 문제 목록
        left_frame = ttk.Frame(self.parent, width=300)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=5, pady=5)
        left_frame.pack_propagate(False)

        ttk.Label(left_frame, text="📚 저장된 문제 목록", font=("", 12, "bold")).pack(pady=5)

        # 문제 리스트
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.problem_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        self.problem_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.problem_listbox.yview)
        self.problem_listbox.bind("<<ListboxSelect>>", self.on_problem_select)

        ttk.Button(
            left_frame,
            text="🔄 새로고침",
            command=self.load_problems,
            bootstyle=SECONDARY
        ).pack(fill=tk.X, pady=5)

        # 우측: 분석 인터페이스
        right_frame = ttk.Frame(self.parent)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # API 설정
        api_frame = ttk.LabelFrame(right_frame, text="🔑 API 설정", padding=10)
        api_frame.pack(fill=tk.X, pady=5)

        # API 키 (저장된 값 자동 로드)
        key_row = ttk.Frame(api_frame)
        key_row.pack(fill=tk.X, pady=2)
        ttk.Label(key_row, text="API Key:", width=10).pack(side=tk.LEFT)
        self.api_key_var = tk.StringVar(value=self.api_key or "")
        ttk.Entry(key_row, textvariable=self.api_key_var, show="*", width=30).pack(side=tk.LEFT, padx=5)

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

        # 강사 가이드 입력
        guide_frame = ttk.LabelFrame(right_frame, text="📝 강사 풀이 가이드", padding=10)
        guide_frame.pack(fill=tk.X, pady=5)

        ttk.Label(guide_frame, text="예: 1단계: 식 정리, 2단계: 대입, 3단계: 계산").pack(anchor=tk.W)
        self.guide_text = tk.Text(guide_frame, height=4, wrap=tk.WORD)
        self.guide_text.pack(fill=tk.X, pady=5)

        # 분석 버튼
        btn_frame = ttk.Frame(guide_frame)
        btn_frame.pack(fill=tk.X)

        ttk.Button(
            btn_frame,
            text="🔍 단계별 분석",
            command=self.analyze_problem,
            bootstyle=PRIMARY,
            width=15
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            btn_frame,
            text="📝 연습문제 생성",
            command=self.generate_exercises,
            bootstyle=SUCCESS,
            width=15
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            btn_frame,
            text="👯 쌍둥이 문제",
            command=self.generate_twins,
            bootstyle=INFO,
            width=15
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            btn_frame,
            text="📥 HWP 내보내기",
            command=self.go_to_export_tab,
            bootstyle=WARNING,
            width=15
        ).pack(side=tk.LEFT, padx=2)

        # 결과 노트북
        self.result_notebook = ttk.Notebook(right_frame)
        self.result_notebook.pack(fill=tk.BOTH, expand=True, pady=5)

        # 탭 1: 문제 정보
        self.info_text = ScrolledText(self.result_notebook, height=15)
        self.result_notebook.add(self.info_text, text="📄 문제 정보")

        # 탭 2: 단계별 분석
        self.steps_text = ScrolledText(self.result_notebook, height=15)
        self.result_notebook.add(self.steps_text, text="🔍 단계별 분석")

        # 탭 3: 연습문제
        self.exercises_text = ScrolledText(self.result_notebook, height=15)
        self.result_notebook.add(self.exercises_text, text="📝 연습문제")

        # 탭 4: 쌍둥이 문제
        self.twins_text = ScrolledText(self.result_notebook, height=15)
        self.result_notebook.add(self.twins_text, text="👯 쌍둥이 문제")

    def load_problems(self):
        """저장된 문제 목록 로드"""
        try:
            with DatabaseHandler() as db:
                db.initialize_database()
                problems = db.get_all_problems()

            self.problem_listbox.delete(0, tk.END)
            self.problems = problems

            for prob in problems:
                display_text = f"[{prob['id']}] {prob['pdf_name']} - p.{prob['page_number']}"
                self.problem_listbox.insert(tk.END, display_text)

        except Exception as e:
            messagebox.showerror("오류", f"문제 목록 로드 실패:\n{str(e)}")

    def on_problem_select(self, event):
        """문제 선택 시"""
        selection = self.problem_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        self.selected_problem = self.problems[index]
        self.selected_problem_id = self.selected_problem['id']

        # 문제 정보 표시
        self.display_problem_info()

    def display_problem_info(self):
        """문제 정보 표시"""
        if not self.selected_problem:
            return

        self.info_text.delete("1.0", tk.END)
        info = f"""PDF: {self.selected_problem['pdf_name']}
페이지: {self.selected_problem['page_number']}
생성일: {self.selected_problem['created_at']}

[문제]
{self.selected_problem['problem_latex']}

[그림 (TikZ)]
{self.selected_problem['diagram_tikz'] or '(없음)'}

[해설]
{self.selected_problem['explanation_latex']}
"""
        self.info_text.insert("1.0", info)

    def analyze_problem(self):
        """단계별 분석 실행"""
        if not self.selected_problem:
            messagebox.showwarning("경고", "먼저 문제를 선택해주세요.")
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")
            return

        guide = self.guide_text.get("1.0", tk.END).strip()
        if not guide:
            messagebox.showwarning("경고", "강사 풀이 가이드를 입력해주세요.")
            return

        model_name = self.model_var.get()

        # 스레드 실행
        thread = threading.Thread(
            target=self._analyze_thread,
            args=(api_key, guide, model_name),
            daemon=True
        )
        thread.start()

    def _analyze_thread(self, api_key: str, guide: str, model_name: str):
        """분석 스레드"""
        try:
            print(f"🤖 사용 모델: {model_name}")
            analyzer = ProblemAnalyzer(api_key=api_key, model_name=model_name)
            self.analysis_steps = analyzer.analyze_problem_with_guide(
                problem_latex=self.selected_problem['problem_latex'],
                explanation_latex=self.selected_problem['explanation_latex'],
                instructor_guide=guide
            )

            if self.analysis_steps:
                # DB 저장
                with DatabaseHandler() as db:
                    db.save_analysis(
                        problem_id=self.selected_problem_id,
                        instructor_guide=guide,
                        steps=self.analysis_steps
                    )

                self.parent.after(0, self._display_analysis_result)
            else:
                self.parent.after(0, lambda: messagebox.showerror("오류", "분석 실패"))

        except Exception as e:
            import traceback
            error_msg = f"분석 실패:\n{str(e)}\n\n{traceback.format_exc()}"
            self.parent.after(0, lambda: messagebox.showerror("오류", error_msg))

    def _display_analysis_result(self):
        """분석 결과 표시"""
        self.steps_text.delete("1.0", tk.END)

        for step in self.analysis_steps:
            text = f"""{'='*60}
단계 {step['step']}: {step['title']}
{'='*60}

{step['content']}

"""
            self.steps_text.insert(tk.END, text)

        messagebox.showinfo("완료", f"{len(self.analysis_steps)}단계 분석 완료!")
        self.result_notebook.select(1)  # 분석 탭으로 이동

    def generate_exercises(self):
        """연습문제 생성"""
        if not self.analysis_steps:
            messagebox.showwarning("경고", "먼저 단계별 분석을 실행해주세요.")
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")
            return

        model_name = self.model_var.get()
        thread = threading.Thread(target=self._generate_exercises_thread, args=(api_key, model_name), daemon=True)
        thread.start()

    def _generate_exercises_thread(self, api_key: str, model_name: str):
        """연습문제 생성 스레드"""
        try:
            print(f"🤖 사용 모델: {model_name}")
            generator = ExerciseGenerator(api_key=api_key, model_name=model_name)
            self.exercises = []

            for step in self.analysis_steps:
                exercise = generator.generate_exercise(
                    original_problem=self.selected_problem['problem_latex'],
                    step_number=step['step'],
                    step_title=step['title'],
                    step_content=step['content']
                )

                if exercise:
                    self.exercises.append({
                        "step": step['step'],
                        "title": step['title'],
                        "exercise": exercise
                    })

                    # DB 저장
                    with DatabaseHandler() as db:
                        db.save_practice_problem(
                            problem_id=self.selected_problem_id,
                            step_number=step['step'],
                            exercise_latex=exercise,
                            difficulty_level="medium"
                        )

            self.parent.after(0, self._display_exercises)

        except Exception as e:
            import traceback
            error_msg = f"연습문제 생성 실패:\n{str(e)}\n\n{traceback.format_exc()}"
            self.parent.after(0, lambda: messagebox.showerror("오류", error_msg))

    def _display_exercises(self):
        """연습문제 표시"""
        self.exercises_text.delete("1.0", tk.END)

        for ex in self.exercises:
            text = f"""{'='*60}
단계 {ex['step']}: {ex['title']} - 연습문제
{'='*60}

{ex['exercise']}

"""
            self.exercises_text.insert(tk.END, text)

        messagebox.showinfo("완료", f"{len(self.exercises)}개 연습문제 생성 완료!")
        self.result_notebook.select(2)  # 연습문제 탭으로

    def generate_twins(self):
        """쌍둥이 문제 생성"""
        if not self.selected_problem:
            messagebox.showwarning("경고", "먼저 문제를 선택해주세요.")
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")
            return

        model_name = self.model_var.get()
        thread = threading.Thread(target=self._generate_twins_thread, args=(api_key, model_name), daemon=True)
        thread.start()

    def _generate_twins_thread(self, api_key: str, model_name: str):
        """쌍둥이 문제 생성 스레드"""
        try:
            print(f"🤖 사용 모델: {model_name}")
            generator = TwinProblemGenerator(api_key=api_key, model_name=model_name)
            twin = generator.generate_twin_problem(
                problem_latex=self.selected_problem['problem_latex'],
                explanation_latex=self.selected_problem['explanation_latex'],
                diagram_tikz=self.selected_problem['diagram_tikz']
            )

            if twin:
                self.twins = [twin]

                # DB 저장
                with DatabaseHandler() as db:
                    db.save_twin_problem(
                        problem_id=self.selected_problem_id,
                        twin_latex=twin['twin_problem'],
                        twin_solution_latex=twin['twin_solution']
                    )

                self.parent.after(0, self._display_twins)
            else:
                self.parent.after(0, lambda: messagebox.showerror("오류", "쌍둥이 문제 생성 실패"))

        except Exception as e:
            import traceback
            error_msg = f"쌍둥이 문제 생성 실패:\n{str(e)}\n\n{traceback.format_exc()}"
            self.parent.after(0, lambda: messagebox.showerror("오류", error_msg))

    def _display_twins(self):
        """쌍둥이 문제 표시"""
        self.twins_text.delete("1.0", tk.END)

        for i, twin in enumerate(self.twins, 1):
            text = f"""{'='*60}
쌍둥이 문제 {i}
{'='*60}

[문제]
{twin['twin_problem']}

[해설]
{twin['twin_solution']}

[그림]
{twin.get('twin_diagram', '(없음)')}

"""
            self.twins_text.insert(tk.END, text)

        messagebox.showinfo("완료", "쌍둥이 문제 생성 완료!")
        self.result_notebook.select(3)  # 쌍둥이 탭으로

    def _on_model_changed(self, *args):
        """모델 선택 변경 시 자동 저장"""
        model_name = self.model_var.get()
        if model_name:
            self.settings.set_model_name(model_name)
            print(f"✅ 모델 설정 저장: {model_name}")

    def _save_api_settings(self):
        """API 설정 수동 저장"""
        api_key = self.api_key_var.get().strip()

        if api_key:
            self.settings.set_api_key(api_key)
            messagebox.showinfo("저장 완료", "API 설정이 저장되었습니다!")
        else:
            messagebox.showwarning("경고", "API 키를 입력해주세요.")

    def go_to_export_tab(self):
        """HWP 내보내기 탭으로 이동"""
        # 상위 노트북 찾기 (main_window의 notebook)
        # 이 메서드는 main_window에서 export_tab_index를 설정해주어야 작동
        if hasattr(self, 'main_notebook') and hasattr(self, 'export_tab_index'):
            self.main_notebook.select(self.export_tab_index)
            messagebox.showinfo("안내", "분석 결과가 저장되었습니다.\nHWP 내보내기 탭에서 파일을 생성할 수 있습니다.")
        else:
            messagebox.showinfo("안내", "분석 결과가 DB에 저장되었습니다.\nHWP 내보내기 탭에서 파일을 생성할 수 있습니다.")
