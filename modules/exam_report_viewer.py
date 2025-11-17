# -*- coding: utf-8 -*-
"""
성적 분석 보고서 GUI 화면
그래프와 테이블로 시험 결과를 시각화
"""

import tkinter as tk
from tkinter import messagebox, filedialog
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import font_manager
import os
from datetime import datetime
from PIL import ImageGrab


class ExamReportViewer:
    """성적 분석 보고서 뷰어"""

    def __init__(self, root, exam_info, student_results, question_stats,
                 score_distribution, statistics):
        """
        초기화

        Parameters:
        -----------
        root : tk.Tk or tb.Window
            루트 윈도우
        exam_info : dict
            시험 정보
        student_results : list
            학생별 성적 리스트
        question_stats : list
            문항별 정답률 리스트
        score_distribution : dict
            점수 분포
        statistics : dict
            전체 통계
        """
        self.root = root
        self.exam_info = exam_info
        self.student_results = student_results
        self.question_stats = question_stats
        self.score_distribution = score_distribution
        self.statistics = statistics

        self.root.title(f"[STAT] 성적 분석 - {exam_info['exam_name']}")
        self.root.geometry("1500x950")  # 창 크기 증가

        # 한글 폰트 설정
        self._setup_font()

        self._create_widgets()

        # 창이 완전히 그려진 후에 저장 버튼 활성화를 위해 update 호출
        self.root.update_idletasks()

    def _setup_font(self):
        """한글 폰트 설정"""
        try:
            # matplotlib 폰트 설정
            font_list = font_manager.findSystemFonts(fontpaths=None, fontext='ttf')
            korean_fonts = ['Malgun Gothic', 'NanumGothic', 'AppleGothic', 'Dotum']

            for font_name in korean_fonts:
                try:
                    plt.rcParams['font.family'] = font_name
                    break
                except:
                    continue

            # 마이너스 기호 깨짐 방지
            plt.rcParams['axes.unicode_minus'] = False

            # Labelframe 타이틀 폰트 크기 증가
            style = tb.Style()
            style.configure("TLabelframe.Label", font=("맑은 고딕", 13, "bold"))

        except Exception as e:
            print(f"폰트 설정 오류: {e}")

    def _create_widgets(self):
        """위젯 생성"""

        # 상단 버튼 영역 (고정) - 캡처 시 숨기기 위해 저장
        self.button_frame = tb.Frame(self.root, padding=10)
        self.button_frame.pack(fill=X, side=TOP)

        # 이미지로 저장 버튼
        save_btn = tb.Button(
            self.button_frame,
            text="[SAVE] 이미지로 저장",
            command=self._save_as_image,
            bootstyle="success",
            width=20
        )
        save_btn.pack(side=RIGHT)

        # 스크롤 가능한 메인 프레임
        main_canvas = tk.Canvas(self.root, highlightthickness=0)
        scrollbar = tb.Scrollbar(self.root, orient=VERTICAL, command=main_canvas.yview)

        # 스크롤바도 저장 (캡처 시 숨기기 위해)
        self.main_canvas = main_canvas
        self.scrollbar = scrollbar

        # 스크롤 가능한 프레임을 저장 (이미지 캡처에 사용)
        self.scrollable_frame = tb.Frame(main_canvas)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )

        main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor=NW)
        main_canvas.configure(yscrollcommand=scrollbar.set)

        main_canvas.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 마우스 휠 스크롤
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # 내부 프레임
        inner_frame = tb.Frame(self.scrollable_frame, padding=20)
        inner_frame.pack(fill=BOTH, expand=YES)

        # 1. 시험 정보 헤더
        self._create_header(inner_frame)

        # 2. 전체 통계 섹션
        self._create_statistics_section(inner_frame)

        # 3. 점수 분포 그래프
        self._create_distribution_chart(inner_frame)

        # 4. 문항별 정답률과 학생별 점수를 나란히 배치
        self._create_tables_side_by_side(inner_frame)

    def _create_header(self, parent):
        """시험 정보 헤더"""
        header_frame = tb.Labelframe(
            parent,
            text="[NOTE] 시험 정보",
            padding=25,
            bootstyle="info"
        )
        header_frame.pack(fill=X, pady=(0, 20))

        # 시험명
        exam_name_label = tb.Label(
            header_frame,
            text=self.exam_info['exam_name'],
            font=("맑은 고딕", 22, "bold"),
            bootstyle="primary"
        )
        exam_name_label.pack(anchor=W, pady=(0, 10))

        # 시험 상세 정보
        info_frame = tb.Frame(header_frame)
        info_frame.pack(fill=X, pady=(10, 0))

        info_items = []

        if self.exam_info.get('exam_date'):
            info_items.append(f"📅 시험일: {self.exam_info['exam_date']}")

        if self.exam_info.get('subject'):
            info_items.append(f"[BOOK] 과목: {self.exam_info['subject']}")

        if self.exam_info.get('grade'):
            info_items.append(f"[STUDENT] 학년: {self.exam_info['grade']}")

        info_items.append(f"[NOTE] 문항수: {self.exam_info['total_questions']}문항")
        info_items.append(f"👥 응시인원: {self.statistics['total_students']}명")

        info_text = "   |   ".join(info_items)

        info_label = tb.Label(
            info_frame,
            text=info_text,
            font=("맑은 고딕", 12),
            bootstyle="secondary"
        )
        info_label.pack(anchor=W)

    def _create_statistics_section(self, parent):
        """전체 통계 섹션"""
        stats_frame = tb.Labelframe(
            parent,
            text="[STAT] 전체 통계",
            padding=25,
            bootstyle="success"
        )
        stats_frame.pack(fill=X, pady=(0, 20))

        # 통계 카드들을 가로로 배치
        cards_frame = tb.Frame(stats_frame)
        cards_frame.pack(fill=X)

        stats_items = [
            ("평균", f"{self.statistics['avg_percentage']}%", "primary"),
            ("평균점수", f"{self.statistics['avg_score']}점", "info"),
            ("최고점", f"{self.statistics['max_percentage']}%", "success"),
            ("최저점", f"{self.statistics['min_percentage']}%", "warning")
        ]

        for i, (label, value, style) in enumerate(stats_items):
            # 카드 컨테이너 (배경 없음)
            card_container = tb.Frame(cards_frame)
            card_container.pack(side=LEFT, fill=BOTH, expand=YES, padx=(0, 15 if i < 3 else 0))

            # 레이블 (작은 텍스트)
            tb.Label(
                card_container,
                text=label,
                font=("맑은 고딕", 11),
                bootstyle="secondary"
            ).pack(pady=(5, 3))

            # 값 (큰 텍스트)
            tb.Label(
                card_container,
                text=value,
                font=("맑은 고딕", 32, "bold"),
                bootstyle=f"{style}"
            ).pack(pady=(0, 5))

    def _create_distribution_chart(self, parent):
        """점수 분포 그래프"""
        chart_frame = tb.Labelframe(
            parent,
            text="[CHART] 점수 분포",
            padding=20,
            bootstyle="primary"
        )
        chart_frame.pack(fill=BOTH, expand=YES, pady=(0, 20))

        # matplotlib 그래프 생성
        fig, ax = plt.subplots(figsize=(12, 5))

        # 점수 구간을 오름차순으로 정렬
        ranges = ['0-9', '10-19', '20-29', '30-39', '40-49',
                  '50-59', '60-69', '70-79', '80-89', '90-100']
        counts = [self.score_distribution.get(r, 0) for r in ranges]

        # 막대 그래프 (색상을 더 선명하게)
        bars = ax.bar(ranges, counts, color='#18BC9C', alpha=0.8, edgecolor='black', linewidth=1.5)

        # 막대 위에 숫자 표시 (폰트 크기 증가)
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height,
                    f'{int(height)}명',
                    ha='center',
                    va='bottom',
                    fontsize=12,
                    fontweight='bold'
                )

        ax.set_xlabel('점수 구간', fontsize=14, fontweight='bold')
        ax.set_ylabel('학생 수', fontsize=14, fontweight='bold')
        ax.set_title('점수 분포도', fontsize=16, fontweight='bold', pad=20)
        ax.grid(axis='y', alpha=0.3, linestyle='--')

        # x축 레이블 크기 증가
        plt.xticks(fontsize=11)
        plt.yticks(fontsize=11)
        plt.tight_layout()

        # tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=YES)

    def _create_tables_side_by_side(self, parent):
        """문항별 정답률과 학생별 점수를 좌우로 배치"""

        # 좌우 배치를 위한 컨테이너 프레임
        tables_container = tb.Frame(parent)
        tables_container.pack(fill=BOTH, expand=YES, pady=(0, 20))

        # 왼쪽: 문항별 정답률
        self._create_question_stats(tables_container)

        # 오른쪽: 학생별 점수
        self._create_student_table(tables_container)

    def _create_question_stats(self, parent):
        """문항별 정답률"""
        stats_frame = tb.Labelframe(
            parent,
            text="[NOTE] 문항별 정답률",
            padding=20,
            bootstyle="warning"
        )
        stats_frame.pack(side=LEFT, fill=BOTH, expand=YES, padx=(0, 10))

        # 폰트 설정
        tree_font = ("맑은 고딕", 11)

        # 트리뷰 스타일 설정
        style = tb.Style()
        style.configure("Custom.Treeview",
                        font=tree_font,
                        rowheight=30)
        style.configure("Custom.Treeview.Heading",
                        font=("맑은 고딕", 12, "bold"))

        # 트리뷰 - 문항과 정답률만 표시
        columns = ('question_number', 'accuracy')

        tree = tb.Treeview(
            stats_frame,
            columns=columns,
            show='headings',
            height=20,
            style="Custom.Treeview"
        )

        # 컬럼 설정
        tree.heading('question_number', text='문항')
        tree.heading('accuracy', text='정답률')

        tree.column('question_number', width=120, anchor=CENTER)
        tree.column('accuracy', width=250, anchor=CENTER)

        # 스크롤바
        scrollbar = tb.Scrollbar(
            stats_frame,
            orient=VERTICAL,
            command=tree.yview,
            bootstyle="warning-round"
        )
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 데이터 추가
        for stat in self.question_stats:
            values = (
                stat['question_number'],
                f"{stat['accuracy']}%"
            )

            # 정답률에 따라 색상 태그
            if stat['accuracy'] >= 80:
                tag = 'high'
            elif stat['accuracy'] >= 50:
                tag = 'medium'
            else:
                tag = 'low'

            tree.insert('', END, values=values, tags=(tag,))

        # 태그 스타일 설정
        tree.tag_configure('high', background='#d1e7dd')
        tree.tag_configure('medium', background='#fff3cd')
        tree.tag_configure('low', background='#f8d7da')

    def _create_student_table(self, parent):
        """학생별 점수표"""
        table_frame = tb.Labelframe(
            parent,
            text="👥 학생별 점수",
            padding=20,
            bootstyle="secondary"
        )
        table_frame.pack(side=LEFT, fill=BOTH, expand=YES, padx=(10, 0))

        # 폰트 설정
        tree_font = ("맑은 고딕", 11)

        # 트리뷰 스타일 설정
        style = tb.Style()
        style.configure("Student.Treeview",
                        font=tree_font,
                        rowheight=32)
        style.configure("Student.Treeview.Heading",
                        font=("맑은 고딕", 12, "bold"))

        # 트리뷰 - 순위, 이름, 총점, 백분율만 표시
        columns = ('rank', 'name', 'total_score', 'percentage')

        tree = tb.Treeview(
            table_frame,
            columns=columns,
            show='headings',
            height=20,
            style="Student.Treeview"
        )

        # 컬럼 설정
        tree.heading('rank', text='순위')
        tree.heading('name', text='이름')
        tree.heading('total_score', text='총점')
        tree.heading('percentage', text='백분율')

        tree.column('rank', width=100, anchor=CENTER)
        tree.column('name', width=180, anchor=CENTER)
        tree.column('total_score', width=180, anchor=CENTER)
        tree.column('percentage', width=180, anchor=CENTER)

        # 스크롤바
        scrollbar = tb.Scrollbar(
            table_frame,
            orient=VERTICAL,
            command=tree.yview,
            bootstyle="secondary-round"
        )
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 데이터 추가
        for rank, result in enumerate(self.student_results, 1):
            values = (
                rank,
                result['student_name'],
                f"{result['total_score']}/{result['total_questions']}",
                f"{result['percentage']:.1f}%"
            )

            # 순위에 따라 색상 태그
            if rank == 1:
                tag = 'first'
            elif rank <= 3:
                tag = 'top'
            else:
                tag = ''

            tree.insert('', END, values=values, tags=(tag,) if tag else ())

        # 태그 스타일 설정
        tree.tag_configure('first', background='#ffd700', foreground='black')
        tree.tag_configure('top', background='#e3f2fd')

    def _save_as_image(self):
        """화면을 이미지로 저장 (버튼/스크롤바 제외, 콘텐츠만 깔끔하게)"""
        try:
            # 기본 파일명 생성
            exam_name = self.exam_info['exam_name']
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{exam_name}_분석_{timestamp}.png"

            # 파일 저장 대화상자
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                initialfile=default_filename,
                filetypes=[
                    ("PNG 이미지", "*.png"),
                    ("JPEG 이미지", "*.jpg"),
                    ("모든 파일", "*.*")
                ],
                title="이미지로 저장"
            )

            if not file_path:
                return

            # 현재 창 크기 저장
            original_geometry = self.root.geometry()

            # 버튼과 스크롤바 숨기기
            self.button_frame.pack_forget()
            self.scrollbar.pack_forget()

            # 캔버스를 전체 크기로 확장
            self.main_canvas.pack(fill=BOTH, expand=YES)

            # 콘텐츠 전체 크기 계산
            self.root.update_idletasks()
            content_height = self.scrollable_frame.winfo_reqheight()
            content_width = self.scrollable_frame.winfo_reqwidth()

            # 창 크기를 콘텐츠에 맞춰 조정 (패딩 포함)
            total_width = content_width + 60  # 좌우 패딩
            total_height = content_height + 60  # 상하 패딩

            # 최대 크기 제한
            total_width = min(total_width, 2000)
            total_height = min(total_height, 3000)

            # 창 크기 조정
            self.root.geometry(f"{total_width}x{total_height}")
            self.root.update()

            # 렌더링 완료 대기
            self.root.after(500)
            self.root.update()

            # 창을 화면 맨 앞으로
            self.root.lift()
            self.root.attributes('-topmost', True)
            self.root.update()
            self.root.after(100)
            self.root.update()

            # scrollable_frame의 실제 화면 위치 계산
            frame_x = self.scrollable_frame.winfo_rootx()
            frame_y = self.scrollable_frame.winfo_rooty()
            frame_width = self.scrollable_frame.winfo_width()
            frame_height = self.scrollable_frame.winfo_height()

            # topmost 해제
            self.root.attributes('-topmost', False)

            # 콘텐츠 프레임 영역만 정확히 캡처
            screenshot = ImageGrab.grab(
                bbox=(frame_x, frame_y,
                      frame_x + frame_width,
                      frame_y + frame_height),
                all_screens=False
            )

            # 이미지 저장
            screenshot.save(file_path, quality=95, optimize=True)

            # UI 복원: 버튼과 스크롤바 다시 표시
            self.button_frame.pack(fill=X, side=TOP)
            self.scrollbar.pack(side=RIGHT, fill=Y)

            # 원래 창 크기로 복원
            self.root.geometry(original_geometry)
            self.root.update()

            # 성공 메시지
            messagebox.showinfo(
                "저장 완료",
                f"이미지가 저장되었습니다!\n\n{file_path}\n\n크기: {frame_width}x{frame_height}px"
            )

        except Exception as e:
            # 오류 발생 시에도 UI 복원
            try:
                self.button_frame.pack(fill=X, side=TOP)
                self.scrollbar.pack(side=RIGHT, fill=Y)
                self.root.geometry(original_geometry)
                self.root.attributes('-topmost', False)
            except:
                pass

            import traceback
            error_detail = traceback.format_exc()
            messagebox.showerror(
                "저장 실패",
                f"이미지 저장 중 오류가 발생했습니다:\n{str(e)}"
            )


def main():
    """테스트용 메인 함수"""
    # 테스트 데이터
    exam_info = {
        'id': 1,
        'exam_name': '2024년 1학기 중간고사',
        'exam_date': '2024-05-10',
        'subject': '수학',
        'grade': '중1',
        'total_questions': 20
    }

    student_results = [
        {
            'id': 1,
            'student_name': '홍길동',
            'total_score': 95,
            'total_questions': 100,
            'percentage': 95.0,
            'objective_score': 45,
            'objective_total': 50,
            'subjective_score': 50,
            'subjective_total': 50,
            'wrong_questions': '3,7,15'
        },
        {
            'id': 2,
            'student_name': '김철수',
            'total_score': 88,
            'total_questions': 100,
            'percentage': 88.0,
            'objective_score': 43,
            'objective_total': 50,
            'subjective_score': 45,
            'subjective_total': 50,
            'wrong_questions': '2,5,7,12,18'
        }
    ]

    question_stats = [
        {'question_number': '1', 'question_type': '객관식', 'accuracy': 95.0,
         'correct_count': 19, 'total_students': 20},
        {'question_number': '2', 'question_type': '객관식', 'accuracy': 45.0,
         'correct_count': 9, 'total_students': 20},
    ]

    score_distribution = {
        '90-100': 5,
        '80-89': 8,
        '70-79': 4,
        '60-69': 2,
        '50-59': 1,
        '40-49': 0,
        '30-39': 0,
        '20-29': 0,
        '10-19': 0,
        '0-9': 0
    }

    statistics = {
        'total_students': 20,
        'avg_percentage': 78.5,
        'avg_score': 78.5,
        'max_percentage': 95.0,
        'min_percentage': 52.0
    }

    root = tb.Window(themename="cosmo")
    app = ExamReportViewer(root, exam_info, student_results, question_stats,
                           score_distribution, statistics)
    root.mainloop()


if __name__ == "__main__":
    main()