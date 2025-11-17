# -*- coding: utf-8 -*-
"""
성적 분석 보고서 런처
시험을 선택하고 성적 분석 GUI를 표시
"""

import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import os
from exam_report_generator import ExamReportGenerator
from exam_report_viewer import ExamReportViewer


class ExamReportLauncher:
    """성적 분석 보고서 런처"""

    def __init__(self, root):
        self.root = root

        # standalone 모드 감지 (Window or Toplevel이면 standalone)
        self.is_standalone = isinstance(root, (tb.Window, tk.Toplevel))

        if self.is_standalone:
            self.root.title("[STAT] 성적 분석 보고서 생성기")
            self.root.geometry("900x600")
            # 창 닫기 이벤트 처리
            self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        # Labelframe 타이틀 폰트 크기 증가
        style = tb.Style()
        style.configure("TLabelframe.Label", font=("맑은 고딕", 12, "bold"))

        # 열린 뷰어 창 추적
        self.viewer_windows = []

        # 데이터베이스 경로 설정
        current_file = os.path.abspath(__file__)  # module/modules/exam_report_launcher.py
        modules_dir = os.path.dirname(current_file)  # module/modules/
        project_root = os.path.dirname(modules_dir)  # module/
        db_path = os.path.join(project_root, "data", "database", "class_management.db")

        # 보고서 생성기 초기화
        try:
            self.generator = ExamReportGenerator(db_path)
        except FileNotFoundError as e:
            messagebox.showerror("오류", str(e))
            if self.is_standalone:
                self.root.destroy()
            return

        # 선택된 시험 ID
        self.selected_exam_id = None

        self._create_widgets()
        self._load_exam_list()

    def _create_widgets(self):
        """위젯 생성"""

        # 메인 프레임
        main_frame = tb.Frame(self.root, padding=20)
        main_frame.pack(fill=BOTH, expand=YES)

        # 타이틀
        title_frame = tb.Frame(main_frame)
        title_frame.pack(fill=X, pady=(0, 20))

        title = tb.Label(
            title_frame,
            text="[STAT] 성적 분석 보고서",
            font=("맑은 고딕", 20, "bold"),
            bootstyle="primary"
        )
        title.pack()

        subtitle = tb.Label(
            title_frame,
            text="시험을 선택하고 성적 분석 보고서를 확인하세요",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        )
        subtitle.pack()

        # 시험 목록 프레임
        list_frame = tb.Labelframe(
            main_frame,
            text="[BOOK] 시험 목록",
            padding=15,
            bootstyle="primary"
        )
        list_frame.pack(fill=BOTH, expand=YES, pady=(0, 15))

        # 트리뷰 스타일 설정
        style = tb.Style()

        # 고DPI 대응: 폰트 높이 기반 동적 rowheight 계산
        import tkinter.font as tkfont
        font = tkfont.Font(family="맑은 고딕", size=10)
        row_height = max(font.metrics('linespace') + 8, 30)  # 폰트 높이 + 패딩, 최소 30

        style.configure("Launcher.Treeview",
                        font=("맑은 고딕", 10),
                        rowheight=row_height)
        style.configure("Launcher.Treeview.Heading",
                        font=("맑은 고딕", 11, "bold"))

        # 트리뷰 (시험 목록 테이블)
        columns = ('id', 'exam_name', 'date', 'subject', 'grade', 'questions', 'students')

        self.tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            height=15,
            style="Launcher.Treeview"
        )

        # 컬럼 설정
        self.tree.heading('id', text='ID')
        self.tree.heading('exam_name', text='시험명')
        self.tree.heading('date', text='시험일자')
        self.tree.heading('subject', text='과목')
        self.tree.heading('grade', text='학년')
        self.tree.heading('questions', text='문항수')
        self.tree.heading('students', text='시험 횟수')

        self.tree.column('id', width=50, anchor=CENTER)
        self.tree.column('exam_name', width=300, anchor=W)
        self.tree.column('date', width=100, anchor=CENTER)
        self.tree.column('subject', width=80, anchor=CENTER)
        self.tree.column('grade', width=80, anchor=CENTER)
        self.tree.column('questions', width=80, anchor=CENTER)
        self.tree.column('students', width=80, anchor=CENTER)

        # 스크롤바
        scrollbar = tb.Scrollbar(
            list_frame,
            orient=VERTICAL,
            command=self.tree.yview,
            bootstyle="primary-round"
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 트리뷰 선택 이벤트
        self.tree.bind('<<TreeviewSelect>>', self._on_exam_select)

        # 더블클릭으로 보고서 열기
        self.tree.bind('<Double-1>', lambda e: self._generate_report())

        # 버튼 프레임
        button_frame = tb.Frame(main_frame)
        button_frame.pack(fill=X)

        # 새로고침 버튼
        refresh_btn = tb.Button(
            button_frame,
            text="[RELOAD] 새로고침",
            command=self._load_exam_list,
            bootstyle="info",
            width=15
        )
        refresh_btn.pack(side=LEFT, padx=(0, 10))

        # 보고서 보기 버튼
        self.generate_btn = tb.Button(
            button_frame,
            text="[STAT] 분석 보기",
            command=self._generate_report,
            bootstyle="success",
            width=20,
            state=DISABLED
        )
        self.generate_btn.pack(side=RIGHT)

        # 상태 표시 레이블
        self.status_label = tb.Label(
            main_frame,
            text="시험을 선택해주세요",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        )
        self.status_label.pack(pady=(10, 0))

    def _load_exam_list(self):
        """시험 목록 로드"""

        # 기존 항목 삭제
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 시험 목록 조회
        try:
            exams = self.generator.get_all_exams()
        except Exception as e:
            self.status_label.config(
                text=f"[ERROR] 오류: {str(e)}",
                bootstyle="danger"
            )
            return

        if not exams:
            self.status_label.config(
                text="[ERROR] 등록된 시험이 없습니다",
                bootstyle="danger"
            )
            return

        # 트리뷰에 추가
        for exam in exams:
            values = (
                exam['id'],
                exam['exam_name'],
                exam['exam_date'] or '-',
                exam['subject'] or '-',
                exam['grade'] or '-',
                exam['total_questions'],
                exam['student_count']
            )

            # 채점 횟수가 0이면 회색으로 표시
            tags = ('no_data',) if exam['student_count'] == 0 else ()
            self.tree.insert('', END, values=values, tags=tags)

        # 태그 스타일 설정
        self.tree.tag_configure('no_data', foreground='gray')

        self.status_label.config(
            text=f"[OK] {len(exams)}개의 시험을 불러왔습니다",
            bootstyle="success"
        )

    def _on_exam_select(self, event):
        """시험 선택 이벤트"""
        selection = self.tree.selection()

        if not selection:
            self.selected_exam_id = None
            self.generate_btn.config(state=DISABLED)
            self.status_label.config(
                text="시험을 선택해주세요",
                bootstyle="secondary"
            )
            return

        # 선택된 항목 가져오기
        try:
            item = self.tree.item(selection[0])
            values = item['values']

            # 각 값을 변수에 할당
            exam_id = values[0]
            exam_name = values[1]
            student_count = values[6]

            # 선택된 시험 ID 저장
            self.selected_exam_id = exam_id

            # 채점 횟수 체크
            if student_count == 0:
                self.generate_btn.config(state=DISABLED)
                self.status_label.config(
                    text=f"[ERROR] '{exam_name}'의 채점 결과가 없습니다",
                    bootstyle="danger"
                )
            else:
                self.generate_btn.config(state=NORMAL)
                self.status_label.config(
                    text=f"[OK] '{exam_name}' 선택됨 (채점 {student_count}회)",
                    bootstyle="success"
                )

        except Exception as e:
            messagebox.showerror("오류", f"시험 선택 중 오류가 발생했습니다:\n{str(e)}")
            self.selected_exam_id = None
            self.generate_btn.config(state=DISABLED)

    def _generate_report(self):
        """보고서 생성 및 표시"""

        if not self.selected_exam_id:
            messagebox.showwarning("경고", "시험을 선택해주세요.")
            return

        # 선택된 시험 정보
        selection = self.tree.selection()
        if not selection:
            return

        try:
            item = self.tree.item(selection[0])
            exam_name = item['values'][1]

            # 상태 표시
            self.status_label.config(
                text="[STAT] 보고서 생성 중...",
                bootstyle="info"
            )
            self.root.update()

            # 데이터 조회
            exam_info = self.generator.get_exam_info(self.selected_exam_id)
            student_results = self.generator.get_student_results(self.selected_exam_id)
            question_stats = self.generator.get_question_statistics(self.selected_exam_id)
            score_distribution = self.generator.get_score_distribution(self.selected_exam_id)
            statistics = self.generator.get_statistics(self.selected_exam_id)

            # 데이터 확인
            if not student_results:
                messagebox.showwarning(
                    "경고",
                    f"'{exam_name}'의 성적 데이터가 없습니다."
                )
                self.status_label.config(
                    text="[ERROR] 성적 데이터가 없습니다",
                    bootstyle="danger"
                )
                return

            # 새 창에서 보고서 표시
            viewer_window = tb.Toplevel(self.root)

            # 뷰어 창을 리스트에 추가
            self.viewer_windows.append(viewer_window)

            # 뷰어 창이 닫힐 때 리스트에서 제거
            def on_viewer_close():
                if viewer_window in self.viewer_windows:
                    self.viewer_windows.remove(viewer_window)
                viewer_window.destroy()

            viewer_window.protocol("WM_DELETE_WINDOW", on_viewer_close)

            ExamReportViewer(
                viewer_window,
                exam_info,
                student_results,
                question_stats,
                score_distribution,
                statistics
            )

            self.status_label.config(
                text=f"[OK] '{exam_name}' 보고서 표시 완료",
                bootstyle="success"
            )

        except Exception as e:
            messagebox.showerror(
                "오류",
                f"보고서 생성 중 오류가 발생했습니다:\n{str(e)}"
            )
            self.status_label.config(
                text=f"[ERROR] 오류: {str(e)}",
                bootstyle="danger"
            )
            import traceback
            print(traceback.format_exc())

    def _on_closing(self):
        """런처 창 종료 시 처리"""
        try:
            # 열린 모든 뷰어 창 닫기
            for viewer_window in self.viewer_windows[:]:  # 리스트 복사본으로 순회
                try:
                    if viewer_window.winfo_exists():
                        viewer_window.destroy()
                except:
                    pass

            # 뷰어 창 리스트 초기화
            self.viewer_windows.clear()

            # 데이터베이스 연결 정리
            if hasattr(self, 'generator'):
                del self.generator

        except Exception as e:
            print(f"종료 처리 중 오류: {e}")
        finally:
            # standalone 모드일 때만 mainloop 종료 후 창 파괴
            if self.is_standalone:
                self.root.quit()  # mainloop 종료
                self.root.destroy()  # 창 파괴


def main():
    """메인 함수"""
    root = tb.Window(themename="minty")  # minty 테마 적용
    app = ExamReportLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()