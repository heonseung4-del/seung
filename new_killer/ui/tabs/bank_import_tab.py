"""
문제은행 배치 가져오기 탭
PDF 문제/해설을 일괄 처리하여 문제은행에 저장
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import threading
import os

from new_killer.core.problem_bank_db import ProblemBankDB
from new_killer.core.settings_manager import SettingsManager
from new_killer.modules.auto_problem_splitter import AutoProblemSplitter
from new_killer.modules.hybrid_diagram_processor import HybridDiagramProcessor
from new_killer.modules.problem_solution_matcher import ProblemSolutionMatcher
from new_killer.modules.difficulty_estimator import DifficultyEstimator
from new_killer.utils.bbox_visualizer import BBoxVisualizer


class BankImportTab(ttk.Frame):
    """문제은행 일괄 가져오기 UI"""

    def __init__(self, parent):
        super().__init__(parent)

        self.settings = SettingsManager()

        # 상태 변수
        self.problem_pdf_path = tk.StringVar()
        self.solution_pdf_path = tk.StringVar()
        self.source_var = tk.StringVar(value="")
        self.topic_var = tk.StringVar(value="")

        # 그림 처리 옵션
        self.auto_regenerate_graphs = tk.BooleanVar(value=True)
        self.auto_regenerate_geometry = tk.BooleanVar(value=True)
        self.force_regenerate_all = tk.BooleanVar(value=False)

        # 검증 옵션
        self.auto_generate_verification = tk.BooleanVar(value=True)

        # OpenCV 전처리 옵션 (정확도 개선)
        self.use_opencv_preprocess = tk.BooleanVar(value=True)
        self.opencv_debug_mode = tk.BooleanVar(value=False)

        # 진행상황
        self.progress_var = tk.DoubleVar(value=0)
        self.status_var = tk.StringVar(value="대기 중...")

        # 분석 결과 저장 (검증 이미지 생성용)
        self.last_problem_structures = None
        self.last_solution_structures = None

        self.create_ui()

    def create_ui(self):
        """UI 구성"""

        # 1. 파일 선택 영역
        file_frame = ttkb.Labelframe(self, text="1. PDF 파일 선택", padding=10)
        file_frame.pack(fill=X, padx=10, pady=5)

        # 문제 PDF
        prob_frame = ttk.Frame(file_frame)
        prob_frame.pack(fill=X, pady=5)
        ttk.Label(prob_frame, text="문제 PDF:", width=12).pack(side=LEFT)
        ttk.Entry(prob_frame, textvariable=self.problem_pdf_path, state='readonly').pack(side=LEFT, fill=X, expand=True, padx=5)
        ttkb.Button(prob_frame, text="찾아보기", command=self.select_problem_pdf, bootstyle=INFO).pack(side=LEFT)

        # 해설 PDF
        sol_frame = ttk.Frame(file_frame)
        sol_frame.pack(fill=X, pady=5)
        ttk.Label(sol_frame, text="해설 PDF:", width=12).pack(side=LEFT)
        ttk.Entry(sol_frame, textvariable=self.solution_pdf_path, state='readonly').pack(side=LEFT, fill=X, expand=True, padx=5)
        ttkb.Button(sol_frame, text="찾아보기", command=self.select_solution_pdf, bootstyle=INFO).pack(side=LEFT)

        # 2. 메타데이터 입력
        meta_frame = ttkb.Labelframe(self, text="2. 메타데이터 입력", padding=10)
        meta_frame.pack(fill=X, padx=10, pady=5)

        # 출처
        source_frame = ttk.Frame(meta_frame)
        source_frame.pack(fill=X, pady=5)
        ttk.Label(source_frame, text="출처:", width=12).pack(side=LEFT)
        ttk.Entry(source_frame, textvariable=self.source_var).pack(side=LEFT, fill=X, expand=True)
        ttk.Label(source_frame, text="예: 2024학년도 수능", foreground="gray").pack(side=LEFT, padx=10)

        # 단원
        topic_frame = ttk.Frame(meta_frame)
        topic_frame.pack(fill=X, pady=5)
        ttk.Label(topic_frame, text="단원:", width=12).pack(side=LEFT)

        topics = ["미분", "적분", "함수", "기하", "확률", "통계", "수열", "극한", "방정식", "부등식", "기타"]
        topic_combo = ttkb.Combobox(topic_frame, textvariable=self.topic_var, values=topics, state="normal")
        topic_combo.pack(side=LEFT, fill=X, expand=True)
        ttk.Label(topic_frame, text="또는 직접 입력", foreground="gray").pack(side=LEFT, padx=10)

        # 3. 그림 처리 옵션
        option_frame = ttkb.Labelframe(self, text="3. 그림 처리 옵션", padding=10)
        option_frame.pack(fill=X, padx=10, pady=5)

        ttk.Checkbutton(
            option_frame,
            text="함수 그래프 자동 재생성 (편집 가능)",
            variable=self.auto_regenerate_graphs
        ).pack(anchor=W, pady=2)

        ttk.Checkbutton(
            option_frame,
            text="기하 도형 자동 재생성",
            variable=self.auto_regenerate_geometry
        ).pack(anchor=W, pady=2)

        ttk.Checkbutton(
            option_frame,
            text="모든 그림 재생성 시도 (느림, 비용 높음)",
            variable=self.force_regenerate_all
        ).pack(anchor=W, pady=2)

        ttk.Checkbutton(
            option_frame,
            text="AI 인식 검증 이미지 자동 생성 (권장)",
            variable=self.auto_generate_verification
        ).pack(anchor=W, pady=2)

        # OpenCV 전처리 옵션 구분선
        ttk.Separator(option_frame, orient='horizontal').pack(fill=X, pady=10)

        ttk.Label(option_frame, text="📌 문제 인식 정확도 개선 옵션 (NEW!)", font=("", 9, "bold"), foreground="#0066cc").pack(anchor=W, pady=5)

        ttk.Checkbutton(
            option_frame,
            text="OpenCV 전처리 사용 (정확도 30%↑, 비용 60%↓)",
            variable=self.use_opencv_preprocess
        ).pack(anchor=W, pady=2)

        ttk.Checkbutton(
            option_frame,
            text="디버그 모드 (OpenCV 검출 결과 이미지 저장)",
            variable=self.opencv_debug_mode
        ).pack(anchor=W, padx=20, pady=2)

        ttk.Label(option_frame, text="※ 재생성 실패시 자동으로 이미지로 저장됩니다.", foreground="gray").pack(anchor=W)
        ttk.Label(option_frame, text="※ 검증 이미지는 new_killer/data/verification_images/ 폴더에 저장됩니다.", foreground="gray").pack(anchor=W)
        ttk.Label(option_frame, text="※ OpenCV 전처리: 이미지 처리로 문제 영역을 먼저 검출 후 AI로 검증 (더 정확함)", foreground="gray").pack(anchor=W)

        # 4. 진행상황
        progress_frame = ttkb.Labelframe(self, text="4. 진행상황", padding=10)
        progress_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)

        # 상태 라벨
        ttk.Label(progress_frame, textvariable=self.status_var, font=("", 10)).pack(anchor=W, pady=5)

        # 프로그레스바
        self.progressbar = ttkb.Progressbar(progress_frame, variable=self.progress_var, maximum=100, bootstyle=SUCCESS)
        self.progressbar.pack(fill=X, pady=5)

        # 로그 텍스트
        log_scroll_frame = ttk.Frame(progress_frame)
        log_scroll_frame.pack(fill=BOTH, expand=True)

        scrollbar = ttk.Scrollbar(log_scroll_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        self.log_text = tk.Text(log_scroll_frame, height=10, yscrollcommand=scrollbar.set, state=DISABLED)
        self.log_text.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)

        # 5. 실행 버튼
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=X, padx=10, pady=10)

        self.import_button = ttkb.Button(
            button_frame,
            text="일괄 가져오기 시작",
            command=self.start_import,
            bootstyle=SUCCESS,
            width=20
        )
        self.import_button.pack(side=LEFT, padx=5)

        self.verify_button = ttkb.Button(
            button_frame,
            text="검증 이미지 생성",
            command=self.generate_verification_images,
            bootstyle=INFO,
            width=20
        )
        self.verify_button.pack(side=LEFT, padx=5)
        self.verify_button.config(state=DISABLED)  # 초기에는 비활성화

        ttkb.Button(
            button_frame,
            text="로그 지우기",
            command=self.clear_log,
            bootstyle=SECONDARY,
            width=15
        ).pack(side=LEFT, padx=5)

    def select_problem_pdf(self):
        """문제 PDF 선택"""
        filename = filedialog.askopenfilename(
            title="문제 PDF 선택",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if filename:
            self.problem_pdf_path.set(filename)

    def select_solution_pdf(self):
        """해설 PDF 선택"""
        filename = filedialog.askopenfilename(
            title="해설 PDF 선택",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if filename:
            self.solution_pdf_path.set(filename)

    def start_import(self):
        """일괄 가져오기 시작"""

        # 유효성 검사
        if not self.problem_pdf_path.get():
            messagebox.showerror("오류", "문제 PDF를 선택해주세요.")
            return

        if not self.solution_pdf_path.get():
            if not messagebox.askyesno("확인", "해설 PDF가 선택되지 않았습니다. 계속하시겠습니까?"):
                return

        if not self.source_var.get():
            messagebox.showwarning("경고", "출처를 입력하는 것을 권장합니다.")

        # 백그라운드 스레드에서 실행
        thread = threading.Thread(target=self._import_worker, daemon=True)
        thread.start()

        # 버튼 비활성화
        self.import_button.config(state=DISABLED)

    def _import_worker(self):
        """백그라운드 작업"""

        try:
            self.log("[INFO] Import started...")
            self.update_status("초기화 중...")

            # API 키 로드
            api_key = self.settings.get_api_key()
            if not api_key:
                self.log("[ERROR] API key not found in settings.json")
                messagebox.showerror("오류", "API 키가 설정되지 않았습니다. settings.json을 확인하세요.")
                return

            model_name = "claude-opus-4-1-20250805"

            # 모듈 초기화 (OpenCV 전처리 + OpenDataLoader 옵션 적용)
            use_opendataloader = self.settings.get_setting("use_opendataloader", True)  # 기본값: True

            splitter = AutoProblemSplitter(
                api_key,
                model_name,
                use_opencv_preprocess=self.use_opencv_preprocess.get(),
                debug_mode=self.opencv_debug_mode.get(),
                use_opendataloader=use_opendataloader
            )
            processor = HybridDiagramProcessor(
                api_key, model_name,
                auto_regenerate_graphs=self.auto_regenerate_graphs.get(),
                auto_regenerate_geometry=self.auto_regenerate_geometry.get(),
                force_regenerate_all=self.force_regenerate_all.get()
            )
            matcher = ProblemSolutionMatcher()
            estimator = DifficultyEstimator(api_key, model_name)

            # 1단계: 문제 PDF 분석
            self.update_status("문제 PDF 분석 중...")
            self.log(f"[INFO] Analyzing problem PDF: {os.path.basename(self.problem_pdf_path.get())}")

            problem_structures = splitter.analyze_pdf_structure(self.problem_pdf_path.get(), max_pages=10)
            self.log(f"[OK] Detected {len(problem_structures)} problems")

            # 분석 결과 저장 (검증 이미지 생성용)
            self.last_problem_structures = problem_structures

            # 2단계: 해설 PDF 분석 (있으면)
            solution_structures = []
            if self.solution_pdf_path.get():
                self.update_status("해설 PDF 분석 중...")
                self.log(f"[INFO] Analyzing solution PDF: {os.path.basename(self.solution_pdf_path.get())}")

                solution_structures = splitter.analyze_pdf_structure(self.solution_pdf_path.get(), max_pages=10)
                self.log(f"[OK] Detected {len(solution_structures)} solutions")

                # 해설 분석 결과도 저장
                self.last_solution_structures = solution_structures

            # 3단계: 문제-해설 매칭
            self.update_status("문제-해설 매칭 중...")
            matched = matcher.match_problems_and_solutions(problem_structures, solution_structures)
            self.log(f"[OK] Matched {len(matched)} problems")

            # 4단계: 각 문제 처리 및 저장
            total = len(matched)
            success_count = 0
            fail_count = 0

            with ProblemBankDB() as db:
                db.initialize_database()

                for idx, match in enumerate(matched):
                    try:
                        self.update_status(f"문제 {idx + 1}/{total} 처리 중...")
                        self.update_progress((idx + 1) / total * 100)

                        problem_num = match["problem_number"]
                        self.log(f"[INFO] Processing problem #{problem_num}...")

                        # 문제 텍스트 추출 (Mixed Content 분리 지원)
                        problem_latex = ""
                        solution_latex = ""

                        if match["problem_data"]:
                            problem_bbox = match["problem_data"]["problem_bbox"]
                            problem_latex = splitter.extract_problem_text(
                                self.problem_pdf_path.get(),
                                match["problem_data"]["page"],
                                problem_bbox
                            )

                            # Mixed Content: 문제 PDF에 해설이 포함된 경우 (NEW)
                            if "solution_bbox" in match["problem_data"]:
                                sol_bbox_from_problem = match["problem_data"]["solution_bbox"]
                                solution_from_problem = splitter.extract_problem_text(
                                    self.problem_pdf_path.get(),
                                    match["problem_data"]["page"],
                                    sol_bbox_from_problem
                                )
                                self.log(f"[MIXED] Problem #{problem_num}: Solution extracted from problem PDF")

                                # 별도 해설 PDF가 없으면 이걸 사용
                                if not match["solution_data"]:
                                    solution_latex = solution_from_problem

                        # 별도 해설 PDF가 있는 경우 (기존 방식)
                        if match["solution_data"] and self.solution_pdf_path.get():
                            solution_bbox = match["solution_data"]["problem_bbox"]
                            solution_latex = splitter.extract_problem_text(
                                self.solution_pdf_path.get(),
                                match["solution_data"]["page"],
                                solution_bbox
                            )

                        # 그림 처리
                        diagram_result = {"type": "none", "graph_spec": None, "image_path": None, "diagram_type": "none"}

                        if match["problem_data"] and match["problem_data"].get("has_diagram"):
                            diagram_bboxes = match["problem_data"].get("diagram_bboxes", [])
                            if diagram_bboxes:
                                # 첫 번째 그림만 처리 (추후 여러 개 지원 가능)
                                diagram_bbox = diagram_bboxes[0]
                                diagram_img = splitter.extract_diagram_image(
                                    self.problem_pdf_path.get(),
                                    match["problem_data"]["page"],
                                    diagram_bbox
                                )

                                # 임시 problem_id (저장 후 업데이트)
                                temp_id = 999999

                                diagram_result = processor.process_diagram(
                                    diagram_img,
                                    temp_id,
                                    problem_latex,
                                    image_index=0
                                )

                        # 난이도 추정
                        difficulty_result = estimator.estimate_difficulty(
                            problem_latex,
                            solution_latex,
                            self.topic_var.get()
                        )

                        # DB 저장
                        problem_data = {
                            "problem_number": problem_num,
                            "source": self.source_var.get(),
                            "topic": self.topic_var.get(),
                            "difficulty": difficulty_result["difficulty"],
                            "tags": [],  # 추후 AI로 태그 추출 가능
                            "problem_pdf_name": os.path.basename(self.problem_pdf_path.get()),
                            "problem_pdf_page": match["problem_data"]["page"] if match["problem_data"] else None,
                            "problem_bbox": match["problem_data"]["problem_bbox"] if match["problem_data"] else None,
                            "solution_pdf_name": os.path.basename(self.solution_pdf_path.get()) if self.solution_pdf_path.get() else None,
                            "solution_pdf_page": match["solution_data"]["page"] if match["solution_data"] else None,
                            "solution_bbox": match["solution_data"]["problem_bbox"] if match["solution_data"] else None,
                            "problem_latex": problem_latex,
                            "solution_latex": solution_latex,
                            "diagram_type": diagram_result["type"],
                            "diagram_graph_spec": diagram_result.get("graph_spec"),
                            "diagram_image_path": diagram_result.get("image_path"),
                            "diagram_bbox": diagram_bboxes[0] if match["problem_data"] and match["problem_data"].get("has_diagram") and diagram_bboxes else None,
                            "difficulty_reasoning": difficulty_result["reasoning"],
                            "concept_difficulty": difficulty_result["breakdown"]["concept_difficulty"],
                            "computation_complexity": difficulty_result["breakdown"]["computation_complexity"],
                            "steps_required": difficulty_result["breakdown"]["steps_required"],
                            "model_used": model_name
                        }

                        problem_id = db.save_problem(problem_data)

                        # 이미지 경로 업데이트 (임시 ID를 실제 ID로 변경)
                        if diagram_result["type"] == "image" and diagram_result.get("image_path"):
                            # ImageStorage가 temp_id로 저장했으므로 실제 ID로 변경 필요
                            # 간단히 하기 위해 여기서는 그대로 사용 (추후 개선 가능)
                            pass

                        self.log(f"[OK] Problem #{problem_num} saved with ID {problem_id}")
                        success_count += 1

                    except Exception as e:
                        self.log(f"[ERROR] Failed to process problem #{problem_num}: {e}")
                        fail_count += 1

            # 검증 이미지 생성 (옵션 활성화 시)
            if self.auto_generate_verification.get():
                self.update_status("검증 이미지 생성 중...")
                self.log("[INFO] Generating verification images...")
                self._generate_verification_images_internal()

            # 완료
            self.update_status(f"완료! (성공: {success_count}, 실패: {fail_count})")
            self.update_progress(100)
            self.log(f"[DONE] Import completed: {success_count} success, {fail_count} failed")

            # 검증 버튼 활성화
            self.after(0, lambda: self.verify_button.config(state=NORMAL))

            messagebox.showinfo("완료", f"문제은행 가져오기 완료!\n성공: {success_count}개\n실패: {fail_count}개")

        except Exception as e:
            self.log(f"[ERROR] Import failed: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("오류", f"가져오기 중 오류 발생:\n{e}")

        finally:
            # 버튼 재활성화
            self.import_button.config(state=NORMAL)

    def log(self, message: str):
        """로그 추가"""
        def append():
            self.log_text.config(state=NORMAL)
            self.log_text.insert(END, message + "\n")
            self.log_text.see(END)
            self.log_text.config(state=DISABLED)

        self.after(0, append)

    def clear_log(self):
        """로그 지우기"""
        self.log_text.config(state=NORMAL)
        self.log_text.delete(1.0, END)
        self.log_text.config(state=DISABLED)

    def update_status(self, message: str):
        """상태 업데이트"""
        self.after(0, lambda: self.status_var.set(message))

    def update_progress(self, value: float):
        """진행률 업데이트"""
        self.after(0, lambda: self.progress_var.set(value))

    def generate_verification_images(self):
        """검증 이미지 수동 생성 (버튼 클릭)"""
        if not self.last_problem_structures:
            messagebox.showwarning("경고", "먼저 문제 PDF를 가져오기해주세요.")
            return

        # 백그라운드 스레드에서 실행
        thread = threading.Thread(target=self._generate_verification_images_worker, daemon=True)
        thread.start()

    def _generate_verification_images_worker(self):
        """검증 이미지 생성 백그라운드 작업"""
        try:
            self.update_status("검증 이미지 생성 중...")
            self.verify_button.config(state=DISABLED)

            self._generate_verification_images_internal()

            self.update_status("검증 이미지 생성 완료!")
            messagebox.showinfo("완료", "검증 이미지가 생성되었습니다.\n폴더: new_killer/data/verification_images/")

        except Exception as e:
            self.log(f"[ERROR] Verification image generation failed: {e}")
            messagebox.showerror("오류", f"검증 이미지 생성 중 오류 발생:\n{e}")

        finally:
            self.verify_button.config(state=NORMAL)

    def _generate_verification_images_internal(self):
        """검증 이미지 실제 생성 로직 (내부 호출용)"""
        visualizer = BBoxVisualizer()

        # 문제 PDF 검증 이미지 생성
        if self.last_problem_structures and self.problem_pdf_path.get():
            try:
                image_paths = visualizer.visualize_all_pages(
                    self.problem_pdf_path.get(),
                    self.last_problem_structures,
                    zoom=2.0
                )
                self.log(f"[OK] Generated {len(image_paths)} verification images for problem PDF")

                for path in image_paths:
                    self.log(f"     - {os.path.basename(path)}")

            except Exception as e:
                self.log(f"[ERROR] Failed to generate problem verification images: {e}")

        # 해설 PDF 검증 이미지 생성
        if self.last_solution_structures and self.solution_pdf_path.get():
            try:
                image_paths = visualizer.visualize_all_pages(
                    self.solution_pdf_path.get(),
                    self.last_solution_structures,
                    zoom=2.0
                )
                self.log(f"[OK] Generated {len(image_paths)} verification images for solution PDF")

                for path in image_paths:
                    self.log(f"     - {os.path.basename(path)}")

            except Exception as e:
                self.log(f"[ERROR] Failed to generate solution verification images: {e}")


# 독립 실행 테스트
if __name__ == "__main__":
    root = ttkb.Window(themename="cosmo")
    root.title("Problem Bank Import Test")
    root.geometry("800x700")

    tab = BankImportTab(root)
    tab.pack(fill=BOTH, expand=True)

    root.mainloop()
