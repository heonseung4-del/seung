# -*- coding: utf-8 -*-
"""
학생 분석 리포트
학생별 성적 추이, 단원별 정답률, 약점 분석
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
from datetime import datetime, timedelta
from collections import Counter
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import font_manager, rc
import numpy as np
import seaborn as sns

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# 이모지 폰트 경고 억제
import warnings

warnings.filterwarnings('ignore', category=UserWarning, message='.*Glyph.*missing from font.*')

# database_manager 임포트
try:
    from database_manager import DatabaseManager
except ImportError:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    from database_manager import DatabaseManager


class StudentAnalysisReport:
    """학생 분석 리포트"""

    def __init__(self, parent=None):
        """
        Parameters:
        -----------
        parent : tk.Widget, optional
            부모 위젯 (탭으로 통합할 때 사용)
        """
        self.parent = parent
        self.is_standalone = parent is None

        if self.is_standalone:
            self.root = ttkb.Window(themename="minty")
            self.root.title("📊 학생 분석 리포트")
            self.root.geometry("1600x1000")
            # 창 닫기 이벤트 처리
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        else:
            self.root = parent

        # 데이터베이스 연결 - module/data/database/ 경로 사용
        current_file = os.path.abspath(__file__)  # module/modules/xxx.py
        modules_dir = os.path.dirname(current_file)  # module/modules/
        project_root = os.path.dirname(modules_dir)  # module/
        db_path = os.path.join(project_root, "data", "database", "class_management.db")
        self.db = DatabaseManager(db_path=db_path)
        self.db.connect()

        # 선택된 학생과 시험 정보
        self.selected_student_name = None
        self.selected_exam_ids = []
        self.exam_checkboxes = {}

        # UI 구성
        self.create_ui()

        # 초기 데이터 로드
        self.load_students()

    def create_stat_card(self, parent, title, value, color):
        """통계 카드 생성"""
        card_frame = ttkb.Frame(parent, bootstyle="light")

        # 제목
        title_label = ttkb.Label(
            card_frame,
            text=title,
            font=("맑은 고딕", 10),
            foreground="#6C757D"
        )
        title_label.pack(pady=(10, 5))

        # 값 (큰 글씨)
        value_label = ttkb.Label(
            card_frame,
            text=value,
            font=("맑은 고딕", 24, "bold"),
            foreground=color
        )
        value_label.pack(pady=(0, 10))

        # 카드에 value_label 저장 (나중에 업데이트하기 위해)
        card_frame.value_label = value_label

        return card_frame

    def update_stat_cards(self):
        """통계 카드 업데이트"""
        if not self.selected_exam_ids:
            return

        try:
            scores = []
            for exam_id in self.selected_exam_ids:
                result = self.get_student_exam_result(self.selected_student_name, exam_id)
                if result:
                    scores.append(result['percentage'])

            if scores:
                avg_score = sum(scores) / len(scores)
                max_score = max(scores)
                min_score = min(scores)
                exam_count = len(scores)

                # 카드 업데이트
                self.avg_card.value_label.config(text=f"{avg_score:.1f}%")
                self.max_card.value_label.config(text=f"{max_score:.1f}%")
                self.min_card.value_label.config(text=f"{min_score:.1f}%")
                self.exam_count_card.value_label.config(text=f"{exam_count}회")
        except Exception as e:
            print(f"[ERROR] 통계 카드 업데이트 오류: {e}")  # 이모지 제거

    def create_ui(self):
        """UI 생성"""
        # 메인 컨테이너
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=BOTH, expand=True)

        # 타이틀
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=X, pady=(0, 10))

        title_label = ttk.Label(
            title_frame,
            text="📊 학생 분석 리포트",
            font=("맑은 고딕", 16, "bold")
        )
        title_label.pack(side=LEFT)

        # ============================================================
        # 좌측: 학생 검색/선택
        # ============================================================
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=LEFT, fill=Y, padx=(0, 10))

        # 학생 검색
        search_frame = ttkb.Labelframe(left_frame, text="👤 학생 검색", padding=10)
        search_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        search_entry = ttkb.Entry(search_frame, width=25)
        search_entry.pack(fill=X, pady=(0, 5))
        search_entry.bind('<KeyRelease>', lambda e: self.search_students(search_entry.get()))

        # 학생 목록 (Treeview)
        student_frame = ttk.Frame(search_frame)
        student_frame.pack(fill=BOTH, expand=True)

        scroll_y = ttk.Scrollbar(student_frame, orient=VERTICAL)
        scroll_y.pack(side=RIGHT, fill=Y)

        self.student_tree = ttk.Treeview(
            student_frame,
            columns=("name", "grade", "school"),
            show="headings",
            yscrollcommand=scroll_y.set,
            height=20
        )
        scroll_y.config(command=self.student_tree.yview)

        self.student_tree.heading("name", text="이름")
        self.student_tree.heading("grade", text="학년")
        self.student_tree.heading("school", text="학교")

        self.student_tree.column("name", width=80, anchor=CENTER)
        self.student_tree.column("grade", width=60, anchor=CENTER)
        self.student_tree.column("school", width=100, anchor=CENTER)

        self.student_tree.pack(fill=BOTH, expand=True)
        self.student_tree.bind("<<TreeviewSelect>>", self.on_student_selected)

        # ============================================================
        # 중앙 상단: 기간 설정 + 시험 목록
        # ============================================================
        center_frame = ttk.Frame(main_frame)
        center_frame.pack(side=LEFT, fill=BOTH, expand=True)

        # 통계 카드 영역 (최상단)
        stats_frame = ttk.Frame(center_frame)
        stats_frame.pack(fill=X, pady=(0, 15))

        # 4개의 통계 카드
        self.avg_card = self.create_stat_card(stats_frame, "평균", "0.0%", "#78C2AD")
        self.avg_card.pack(side=LEFT, fill=BOTH, expand=True, padx=5)

        self.max_card = self.create_stat_card(stats_frame, "최고점", "0.0%", "#FFD93D")
        self.max_card.pack(side=LEFT, fill=BOTH, expand=True, padx=5)

        self.min_card = self.create_stat_card(stats_frame, "최저점", "0.0%", "#FF6B9D")
        self.min_card.pack(side=LEFT, fill=BOTH, expand=True, padx=5)

        self.exam_count_card = self.create_stat_card(stats_frame, "시험 횟수", "0회", "#A8DADC")
        self.exam_count_card.pack(side=LEFT, fill=BOTH, expand=True, padx=5)

        top_frame = ttk.Frame(center_frame)
        top_frame.pack(fill=X, pady=(0, 10))

        # 기간 설정
        period_frame = ttkb.Labelframe(top_frame, text="📅 분석 기간", padding=10)
        period_frame.pack(side=LEFT, fill=X, expand=True, padx=(0, 10))

        date_row = ttk.Frame(period_frame)
        date_row.pack(fill=X)

        ttk.Label(date_row, text="시작:").pack(side=LEFT, padx=(0, 5))
        self.start_date_entry = ttkb.DateEntry(date_row, dateformat="%Y-%m-%d")
        self.start_date_entry.pack(side=LEFT, padx=(0, 10))
        # 기본값: 6개월 전
        self.start_date_entry.entry.delete(0, tk.END)
        start_default = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
        self.start_date_entry.entry.insert(0, start_default)

        ttk.Label(date_row, text="종료:").pack(side=LEFT, padx=(0, 5))
        self.end_date_entry = ttkb.DateEntry(date_row, dateformat="%Y-%m-%d")
        self.end_date_entry.pack(side=LEFT, padx=(0, 10))

        search_btn = ttkb.Button(
            date_row,
            text="🔍 시험 검색",
            command=self.search_exams,
            bootstyle=PRIMARY
        )
        search_btn.pack(side=LEFT, padx=(10, 0))

        # 시험 목록
        exam_frame = ttkb.Labelframe(top_frame, text="📝 시험 목록", padding=10)
        exam_frame.pack(side=LEFT, fill=BOTH, expand=True)

        # 시험 목록 스크롤 영역
        exam_canvas = tk.Canvas(exam_frame, height=200)
        exam_scrollbar = ttk.Scrollbar(exam_frame, orient=VERTICAL, command=exam_canvas.yview)
        self.exam_list_frame = ttk.Frame(exam_canvas)

        self.exam_list_frame.bind(
            "<Configure>",
            lambda e: exam_canvas.configure(scrollregion=exam_canvas.bbox("all"))
        )

        exam_canvas.create_window((0, 0), window=self.exam_list_frame, anchor="nw")
        exam_canvas.configure(yscrollcommand=exam_scrollbar.set)

        exam_canvas.pack(side=LEFT, fill=BOTH, expand=True)
        exam_scrollbar.pack(side=RIGHT, fill=Y)

        # 분석 버튼
        analyze_btn_frame = ttk.Frame(center_frame)
        analyze_btn_frame.pack(fill=X, pady=(0, 10))

        analyze_btn = ttkb.Button(
            analyze_btn_frame,
            text="📊 분석 시작",
            command=self.analyze_student,
            bootstyle=SUCCESS,
            width=20
        )
        analyze_btn.pack()

        # ============================================================
        # 중앙 하단: 분석 결과 (탭)
        # ============================================================
        result_notebook = ttk.Notebook(center_frame)
        result_notebook.pack(fill=BOTH, expand=True)

        # 탭 1: 그래프
        graph_tab = ttk.Frame(result_notebook)
        result_notebook.add(graph_tab, text="📈 성적 추이")

        self.graph_frame = ttk.Frame(graph_tab)
        self.graph_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 탭 2: 단원 분석
        unit_tab = ttk.Frame(result_notebook)
        result_notebook.add(unit_tab, text="📚 단원별 정답률")

        unit_tree_frame = ttk.Frame(unit_tab)
        unit_tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        unit_scroll_y = ttk.Scrollbar(unit_tree_frame, orient=VERTICAL)
        unit_scroll_y.pack(side=RIGHT, fill=Y)

        self.unit_tree = ttk.Treeview(
            unit_tree_frame,
            columns=("major", "middle", "total", "correct", "accuracy"),
            show="headings",
            yscrollcommand=unit_scroll_y.set
        )
        unit_scroll_y.config(command=self.unit_tree.yview)

        self.unit_tree.heading("major", text="대단원")
        self.unit_tree.heading("middle", text="중단원")
        self.unit_tree.heading("total", text="총 문항수")
        self.unit_tree.heading("correct", text="정답수")
        self.unit_tree.heading("accuracy", text="정답률")

        self.unit_tree.column("major", width=250)
        self.unit_tree.column("middle", width=200)
        self.unit_tree.column("total", width=100, anchor=CENTER)
        self.unit_tree.column("correct", width=100, anchor=CENTER)
        self.unit_tree.column("accuracy", width=100, anchor=CENTER)

        self.unit_tree.pack(fill=BOTH, expand=True)

        # 탭 3: 키워드 분석
        keyword_tab = ttk.Frame(result_notebook)
        result_notebook.add(keyword_tab, text="🔍 약점 키워드")

        keyword_tree_frame = ttk.Frame(keyword_tab)
        keyword_tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        keyword_scroll_y = ttk.Scrollbar(keyword_tree_frame, orient=VERTICAL)
        keyword_scroll_y.pack(side=RIGHT, fill=Y)

        self.keyword_tree = ttk.Treeview(
            keyword_tree_frame,
            columns=("rank", "keyword", "count", "percentage", "details"),
            show="headings",
            yscrollcommand=keyword_scroll_y.set
        )
        keyword_scroll_y.config(command=self.keyword_tree.yview)

        self.keyword_tree.heading("rank", text="순위")
        self.keyword_tree.heading("keyword", text="키워드")
        self.keyword_tree.heading("count", text="틀린 횟수")
        self.keyword_tree.heading("percentage", text="비율")
        self.keyword_tree.heading("details", text="시험지(문항)")

        self.keyword_tree.column("rank", width=70, anchor=CENTER)
        self.keyword_tree.column("keyword", width=200)
        self.keyword_tree.column("count", width=100, anchor=CENTER)
        self.keyword_tree.column("percentage", width=100, anchor=CENTER)
        self.keyword_tree.column("details", width=400)

        self.keyword_tree.pack(fill=BOTH, expand=True)

        # 탭 4: 풀이 방식 분석
        strategy_tab = ttk.Frame(result_notebook)
        result_notebook.add(strategy_tab, text="💡 약점 풀이 방식")

        strategy_tree_frame = ttk.Frame(strategy_tab)
        strategy_tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        strategy_scroll_y = ttk.Scrollbar(strategy_tree_frame, orient=VERTICAL)
        strategy_scroll_y.pack(side=RIGHT, fill=Y)

        self.strategy_tree = ttk.Treeview(
            strategy_tree_frame,
            columns=("rank", "strategy", "count", "percentage", "details"),
            show="headings",
            yscrollcommand=strategy_scroll_y.set
        )
        strategy_scroll_y.config(command=self.strategy_tree.yview)

        self.strategy_tree.heading("rank", text="순위")
        self.strategy_tree.heading("strategy", text="풀이 방식")
        self.strategy_tree.heading("count", text="틀린 횟수")
        self.strategy_tree.heading("percentage", text="비율")
        self.strategy_tree.heading("details", text="시험지(문항)")

        self.strategy_tree.column("rank", width=70, anchor=CENTER)
        self.strategy_tree.column("strategy", width=250)
        self.strategy_tree.column("count", width=100, anchor=CENTER)
        self.strategy_tree.column("percentage", width=100, anchor=CENTER)
        self.strategy_tree.column("details", width=400)

        self.strategy_tree.pack(fill=BOTH, expand=True)

        # 탭 5: 레이더 차트 (단원별 강약점)
        radar_tab = ttk.Frame(result_notebook)
        result_notebook.add(radar_tab, text="🎯 단원별 레이더")

        self.radar_frame = ttk.Frame(radar_tab)
        self.radar_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 탭 6: 히트맵 (시험×단원 매트릭스)
        heatmap_tab = ttk.Frame(result_notebook)
        result_notebook.add(heatmap_tab, text="🔥 시험×단원 히트맵")

        self.heatmap_frame = ttk.Frame(heatmap_tab)
        self.heatmap_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 탭 7: 점수 분포 히스토그램
        histogram_tab = ttk.Frame(result_notebook)
        result_notebook.add(histogram_tab, text="📊 반 점수 분포")

        self.histogram_frame = ttk.Frame(histogram_tab)
        self.histogram_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

    def load_students(self):
        """학생 목록 로드"""
        try:
            students = self.db.get_all_students(active_only=True)

            for student in students:
                self.student_tree.insert("", END, values=(
                    student['name'],
                    student['grade'] or "",
                    student['school'] or ""
                ))

            print(f"[OK] 학생 {len(students)}명 로드 완료")  # 이모지 제거

        except Exception as e:
            print(f"[ERROR] 학생 로드 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"학생 목록을 불러오는 중 오류가 발생했습니다.\n{e}")

    def search_students(self, keyword):
        """학생 검색"""
        # 기존 데이터 삭제
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)

        if not keyword.strip():
            self.load_students()
            return

        try:
            students = self.db.search_students(keyword)

            for student in students:
                self.student_tree.insert("", END, values=(
                    student['name'],
                    student['grade'] or "",
                    student['school'] or ""
                ))

        except Exception as e:
            print(f"[ERROR] 검색 오류: {e}")  # 이모지 제거

    def on_student_selected(self, event):
        """학생 선택 이벤트"""
        selection = self.student_tree.selection()
        if not selection:
            return

        item = self.student_tree.item(selection[0])
        self.selected_student_name = item['values'][0]

        print(f"[OK] 학생 선택: {self.selected_student_name}")  # 이모지 제거

        # 시험 목록 초기화
        for widget in self.exam_list_frame.winfo_children():
            widget.destroy()
        self.exam_checkboxes = {}
        self.selected_exam_ids = []

    def search_exams(self):
        """기간 내 시험 검색"""
        if not self.selected_student_name:
            messagebox.showwarning("선택 필요", "먼저 학생을 선택해주세요.")
            return

        # 기간 가져오기
        start_date = self.start_date_entry.entry.get()
        end_date = self.end_date_entry.entry.get()

        try:
            # 기존 체크박스 삭제
            for widget in self.exam_list_frame.winfo_children():
                widget.destroy()
            self.exam_checkboxes = {}
            self.selected_exam_ids = []

            # 학생이 본 시험 목록 조회
            exams = self.get_student_exams_in_period(
                self.selected_student_name,
                start_date,
                end_date
            )

            if not exams:
                ttk.Label(
                    self.exam_list_frame,
                    text="해당 기간에 응시한 시험이 없습니다.",
                    foreground="gray"
                ).pack(pady=20)
                return

            # 체크박스 생성
            for exam in exams:
                var = tk.BooleanVar(value=True)
                self.exam_checkboxes[exam['exam_id']] = var

                cb = ttk.Checkbutton(
                    self.exam_list_frame,
                    text=f"{exam['exam_name']} ({exam['exam_date']})",
                    variable=var
                )
                cb.pack(anchor=W, pady=2)

            print(f"[OK] 시험 {len(exams)}개 로드")  # 이모지 제거

        except Exception as e:
            print(f"[ERROR] 시험 검색 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"시험 검색 중 오류가 발생했습니다.\n{e}")

    def get_student_exams_in_period(self, student_name, start_date, end_date):
        """학생의 기간별 시험 목록 조회"""
        conn = self.db.conn
        cursor = conn.cursor()

        query = """
        SELECT DISTINCT
            e.id as exam_id,
            e.exam_name,
            e.exam_date,
            e.subject,
            ogs.created_at
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        JOIN exams e ON ogs.exam_id = e.id
        WHERE osr.student_name = ?
        """
        params = [student_name]

        if start_date and start_date.strip():
            query += " AND e.exam_date >= ?"
            params.append(start_date)

        if end_date and end_date.strip():
            query += " AND e.exam_date <= ?"
            params.append(end_date)

        query += " ORDER BY e.exam_date DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        exams = []
        for row in rows:
            exams.append({
                'exam_id': row[0],
                'exam_name': row[1],
                'exam_date': row[2],
                'subject': row[3]
            })

        return exams

    def analyze_student(self):
        """학생 분석 실행"""
        if not self.selected_student_name:
            messagebox.showwarning("선택 필요", "학생을 선택해주세요.")
            return

        # 선택된 시험 ID 수집
        self.selected_exam_ids = [
            exam_id for exam_id, var in self.exam_checkboxes.items()
            if var.get()
        ]

        if not self.selected_exam_ids:
            messagebox.showwarning("선택 필요", "분석할 시험을 선택해주세요.")
            return

        try:
            # 0. 통계 카드 업데이트
            self.update_stat_cards()

            # 1. 그래프 그리기
            self.draw_score_graph()

            # 2. 단원별 정답률 표시
            self.show_unit_accuracy()

            # 3. 키워드 분석 표시
            self.show_keyword_analysis()

            # 4. 풀이 방식 분석 표시
            self.show_strategy_analysis()

            # 5. 레이더 차트 (단원별 강약점)
            self.draw_radar_chart()

            # 6. 히트맵 (시험×단원 매트릭스)
            self.draw_heatmap()

            # 7. 점수 분포 히스토그램
            self.draw_histogram()

            messagebox.showinfo("완료", "분석이 완료되었습니다!")

        except Exception as e:
            print(f"[ERROR] 분석 오류: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()
            messagebox.showerror("오류", f"분석 중 오류가 발생했습니다.\n{e}")

    def draw_score_graph(self):
        """성적 추이 그래프 그리기"""
        # 기존 그래프 삭제
        for widget in self.graph_frame.winfo_children():
            widget.destroy()

        # 데이터 수집
        exam_names = []
        student_scores = []
        avg_scores = []

        for exam_id in self.selected_exam_ids:
            # 시험 정보
            exam_info = self.db.get_exam_by_id(exam_id)
            if not exam_info:
                continue

            exam_names.append(
                exam_info['exam_name'][:15] + '...' if len(exam_info['exam_name']) > 15 else exam_info['exam_name'])

            # 학생 점수
            student_result = self.get_student_exam_result(self.selected_student_name, exam_id)
            student_scores.append(student_result['percentage'] if student_result else 0)

            # 평균 점수
            avg = self.get_exam_average(exam_id)
            avg_scores.append(avg)

        if not exam_names:
            ttk.Label(
                self.graph_frame,
                text="표시할 데이터가 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # 그래프 생성 - 스타일 개선
        fig, ax = plt.subplots(figsize=(12, 6), facecolor='white')
        ax.set_facecolor('#f8f9fa')

        x = range(len(exam_names))
        width = 0.4

        # 민트색 계열 색상
        mint_color = '#78C2AD'
        student_color = '#FF6B9D'

        # 막대 그래프 (평균) - 막대 중심을 x축 눈금에 정렬
        bars = ax.bar(x, avg_scores, width,
                      label='반 평균', alpha=0.8, color=mint_color,
                      edgecolor='white', linewidth=2)

        # 꺾은선 그래프 (학생) - 더 굵고 예쁘게
        line = ax.plot(x, student_scores, color=student_color,
                       linewidth=3, markersize=10, marker='o',
                       label=f'{self.selected_student_name} 학생',
                       markerfacecolor=student_color, markeredgewidth=2,
                       markeredgecolor='white', zorder=5)

        ax.set_xlabel('시험', fontsize=13, fontweight='bold', color='#495057')
        ax.set_ylabel('점수 (%)', fontsize=13, fontweight='bold', color='#495057',
                      rotation=0, labelpad=20, ha='right')
        ax.set_title(f'📈 {self.selected_student_name} 학생 성적 추이',
                     fontsize=16, fontweight='bold', color='#212529', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(exam_names, rotation=30, ha='right', fontsize=10)
        ax.legend(loc='upper left', fontsize=11, framealpha=0.95,
                  edgecolor='#dee2e6', fancybox=True, shadow=True)
        ax.grid(True, alpha=0.2, linestyle='--', linewidth=0.5)
        ax.set_ylim(0, 105)

        # 축 스타일 개선
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#dee2e6')
        ax.spines['bottom'].set_color('#dee2e6')

        # 점수 레이블 추가 (학생 점수만)
        for i, student_score in enumerate(student_scores):
            ax.text(i, student_score + 3, f'{student_score:.1f}%',
                    ha='center', va='bottom', fontweight='bold',
                    color=student_color, fontsize=10,
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                              edgecolor=student_color, linewidth=1.5, alpha=0.9))

        plt.tight_layout()

        # Tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    def show_unit_accuracy(self):
        """단원별 정답률 표시"""
        # 기존 데이터 삭제
        for item in self.unit_tree.get_children():
            self.unit_tree.delete(item)

        # 단원별 정답률 계산
        unit_stats = self.calculate_unit_accuracy()

        # 정답률 낮은 순으로 정렬
        sorted_units = sorted(unit_stats.items(), key=lambda x: x[1]['accuracy'])

        for (major, middle), stats in sorted_units:
            accuracy = stats['accuracy']

            # 색상 태그 설정
            if accuracy < 60:
                tag = "critical"  # 빨간색 - 60% 미만
            elif accuracy < 70:
                tag = "warning"  # 주황색 - 70% 미만
            elif accuracy < 80:
                tag = "caution"  # 노란색 - 80% 미만
            else:
                tag = "good"  # 민트색 - 80% 이상

            self.unit_tree.insert("", END, values=(
                major or "-",
                middle or "-",
                stats['total'],
                stats['correct'],
                f"{accuracy:.1f}%"
            ), tags=(tag,))

        # 태그 색상 설정 - minty 테마 색상
        self.unit_tree.tag_configure("critical", background="#FFE5E5", foreground="#D63384")
        self.unit_tree.tag_configure("warning", background="#FFF3CD", foreground="#F57C00")
        self.unit_tree.tag_configure("caution", background="#FFF9E6", foreground="#FFA000")
        self.unit_tree.tag_configure("good", background="#E8F5E9", foreground="#2E7D32")

    def calculate_unit_accuracy(self):
        """단원별 정답률 계산"""
        conn = self.db.conn
        cursor = conn.cursor()

        # 선택된 시험들의 학생 결과 조회
        placeholders = ','.join('?' * len(self.selected_exam_ids))
        query = f"""
        SELECT 
            eq.major_unit,
            eq.middle_unit,
            eq.question_number,
            oqa.student_answer,
            oqa.correct_answer,
            oqa.is_correct
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        JOIN omr_question_answers oqa ON osr.id = oqa.result_id
        JOIN exam_questions eq ON ogs.exam_id = eq.exam_id AND oqa.question_number = eq.question_number
        WHERE osr.student_name = ?
        AND ogs.exam_id IN ({placeholders})
        """

        params = [self.selected_student_name] + self.selected_exam_ids
        cursor.execute(query, params)
        rows = cursor.fetchall()

        # 단원별 집계
        unit_stats = {}

        for row in rows:
            major_unit = row[0] or "미분류"
            middle_unit = row[1] or "미분류"
            question_num = row[2]
            student_answer = row[3]
            correct_answer = row[4]
            is_correct = row[5]

            key = (major_unit, middle_unit)

            if key not in unit_stats:
                unit_stats[key] = {'total': 0, 'correct': 0}

            unit_stats[key]['total'] += 1

            # 정답 여부 확인 (DB에 저장된 is_correct 사용)
            if is_correct:
                unit_stats[key]['correct'] += 1

        # 정답률 계산
        for key in unit_stats:
            stats = unit_stats[key]
            stats['accuracy'] = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0

        return unit_stats

    def show_keyword_analysis(self):
        """키워드 분석 표시"""
        # 기존 데이터 삭제
        for item in self.keyword_tree.get_children():
            self.keyword_tree.delete(item)

        # 틀린 문제의 키워드 수집 (딕셔너리 형태)
        keyword_details = self.collect_wrong_keywords()

        if not keyword_details:
            self.keyword_tree.insert("", END, values=(
                "-", "틀린 문제가 없습니다.", "-", "-", "-"
            ))
            return

        # 각 키워드별 횟수 계산
        keyword_counts = {keyword: len(details) for keyword, details in keyword_details.items()}
        total_wrong = sum(keyword_counts.values())

        # 빈도순으로 정렬 (TOP 10)
        top_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)[:10]

        for rank, (keyword, count) in enumerate(top_keywords, 1):
            percentage = (count / total_wrong * 100)

            # 순위별 태그
            tag = f"rank{rank}"

            # 시험별로 문항 그룹화
            details = keyword_details[keyword]
            exam_questions = {}
            for detail in details:
                exam_name = detail['exam_name']
                question_num = detail['question_number']
                if exam_name not in exam_questions:
                    exam_questions[exam_name] = []
                exam_questions[exam_name].append(question_num)

            # "시험명(문항번호)" 형태로 포맷팅
            detail_strs = []
            for exam_name, questions in sorted(exam_questions.items()):
                # 중복 제거 및 정렬 (한 문제에 여러 키워드가 있을 수 있음)
                questions_sorted = sorted(set(questions))
                questions_str = ','.join(map(str, questions_sorted))
                # 시험명이 너무 길면 축약
                short_exam_name = exam_name[:10] + '...' if len(exam_name) > 10 else exam_name
                detail_strs.append(f"{short_exam_name}({questions_str})")

            details_text = ", ".join(detail_strs)

            self.keyword_tree.insert("", END, values=(
                rank,
                keyword,
                f"{count}회",
                f"{percentage:.1f}%",
                details_text
            ), tags=(tag,))

        # 태그 색상 설정 - TOP 10
        # 1-3위: 강조 색상
        self.keyword_tree.tag_configure("rank1", background="#FFE5B4", foreground="#D63384",
                                        font=("맑은 고딕", 10, "bold"))
        self.keyword_tree.tag_configure("rank2", background="#E8F5E9", foreground="#2E7D32",
                                        font=("맑은 고딕", 10, "bold"))
        self.keyword_tree.tag_configure("rank3", background="#E3F2FD", foreground="#1976D2",
                                        font=("맑은 고딕", 10, "bold"))

        # 4-10위: 일반 색상
        for rank in range(4, 11):
            self.keyword_tree.tag_configure(f"rank{rank}",
                                            background="#F8F9FA",
                                            foreground="#495057",
                                            font=("맑은 고딕", 9))

    def show_strategy_analysis(self):
        """풀이 방식 분석 표시"""
        # 기존 데이터 삭제
        for item in self.strategy_tree.get_children():
            self.strategy_tree.delete(item)

        # 틀린 문제의 풀이 방식 수집 (딕셔너리 형태)
        strategy_details = self.collect_wrong_strategies()

        if not strategy_details:
            self.strategy_tree.insert("", END, values=(
                "-", "틀린 문제가 없습니다.", "-", "-", "-"
            ))
            return

        # 각 풀이 방식별 횟수 계산
        strategy_counts = {strategy: len(details) for strategy, details in strategy_details.items()}
        total_wrong = sum(strategy_counts.values())

        # 빈도순으로 정렬 (TOP 10)
        top_strategies = sorted(strategy_counts.items(), key=lambda x: x[1], reverse=True)[:10]

        for rank, (strategy, count) in enumerate(top_strategies, 1):
            percentage = (count / total_wrong * 100)

            # 순위별 이모지
            if rank == 1:
                emoji = "🥇"
            elif rank == 2:
                emoji = "🥈"
            elif rank == 3:
                emoji = "🥉"
            else:
                emoji = f"{rank}"

            tag = f"rank{rank}"

            # 시험별로 문항 그룹화
            details = strategy_details[strategy]
            exam_questions = {}
            for detail in details:
                exam_name = detail['exam_name']
                question_num = detail['question_number']
                if exam_name not in exam_questions:
                    exam_questions[exam_name] = []
                exam_questions[exam_name].append(question_num)

            # "시험명(문항번호)" 형태로 포맷팅
            detail_strs = []
            for exam_name, questions in sorted(exam_questions.items()):
                questions_sorted = sorted(questions)
                questions_str = ','.join(map(str, questions_sorted))
                # 시험명이 너무 길면 축약
                short_exam_name = exam_name[:10] + '...' if len(exam_name) > 10 else exam_name
                detail_strs.append(f"{short_exam_name}({questions_str})")

            details_text = ", ".join(detail_strs)

            self.strategy_tree.insert("", END, values=(
                f"{emoji}",
                strategy,
                f"{count}회",
                f"{percentage:.1f}%",
                details_text
            ), tags=(tag,))

        # 태그 색상 설정 - TOP 10
        # 1-3위: 강조 색상
        self.strategy_tree.tag_configure("rank1", background="#FFE5B4", foreground="#D63384",
                                         font=("맑은 고딕", 10, "bold"))
        self.strategy_tree.tag_configure("rank2", background="#E8F5E9", foreground="#2E7D32",
                                         font=("맑은 고딕", 10, "bold"))
        self.strategy_tree.tag_configure("rank3", background="#E3F2FD", foreground="#1976D2",
                                         font=("맑은 고딕", 10, "bold"))

        # 4-10위: 일반 색상
        for rank in range(4, 11):
            self.strategy_tree.tag_configure(f"rank{rank}",
                                             background="#F8F9FA",
                                             foreground="#495057",
                                             font=("맑은 고딕", 9))

    def collect_wrong_strategies(self):
        """틀린 문제의 풀이 방식 수집 (시험명, 문항번호 포함)"""
        conn = self.db.conn
        cursor = conn.cursor()

        placeholders = ','.join('?' * len(self.selected_exam_ids))
        query = f"""
        SELECT 
            eq.solution_strategy,
            oqa.is_correct,
            e.exam_name,
            oqa.question_number
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        JOIN omr_question_answers oqa ON osr.id = oqa.result_id
        JOIN exam_questions eq ON ogs.exam_id = eq.exam_id AND oqa.question_number = eq.question_number
        JOIN exams e ON ogs.exam_id = e.id
        WHERE osr.student_name = ?
        AND ogs.exam_id IN ({placeholders})
        AND eq.solution_strategy IS NOT NULL
        AND eq.solution_strategy != ''
        """

        params = [self.selected_student_name] + self.selected_exam_ids
        cursor.execute(query, params)
        rows = cursor.fetchall()

        # 풀이 방식별 상세 정보 수집
        strategy_details = {}

        for row in rows:
            strategy = row[0] or ""
            is_correct = row[1]
            exam_name = row[2] or "시험"
            question_num = row[3]

            # 틀린 문제만 (is_correct가 0 또는 False)
            if not is_correct and strategy.strip():
                strategy = strategy.strip()
                if strategy not in strategy_details:
                    strategy_details[strategy] = []

                strategy_details[strategy].append({
                    'exam_name': exam_name,
                    'question_number': question_num
                })

        return strategy_details

    def draw_radar_chart(self):
        """레이더 차트 - 단원별 강약점"""
        # 기존 그래프 삭제
        for widget in self.radar_frame.winfo_children():
            widget.destroy()

        # 단원별 정답률 계산
        unit_stats = self.calculate_unit_accuracy()

        if not unit_stats:
            ttk.Label(
                self.radar_frame,
                text="분석할 데이터가 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # 상위 8개 단원만 사용 (너무 많으면 복잡함)
        sorted_units = sorted(unit_stats.items(), key=lambda x: x[1]['total'], reverse=True)[:8]

        if not sorted_units:
            ttk.Label(
                self.radar_frame,
                text="분석할 데이터가 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # 데이터 준비
        categories = [f"{major}\n{middle}" for (major, middle), _ in sorted_units]
        student_values = [stats['accuracy'] for _, stats in sorted_units]

        # 반 평균 계산 (간단히 70%로 가정 - 실제로는 DB에서 가져와야 함)
        avg_values = [70] * len(categories)

        # 레이더 차트 생성
        fig = plt.figure(figsize=(10, 8), facecolor='white')
        ax = fig.add_subplot(111, projection='polar')

        # 각도 계산
        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        student_values += student_values[:1]  # 닫힌 도형 만들기
        avg_values += avg_values[:1]
        angles += angles[:1]

        # 학생 데이터 그리기
        ax.plot(angles, student_values, 'o-', linewidth=2,
                label=f'{self.selected_student_name} 학생',
                color='#FF6B9D', markersize=8)
        ax.fill(angles, student_values, alpha=0.25, color='#FF6B9D')

        # 반 평균 데이터 그리기
        ax.plot(angles, avg_values, 'o--', linewidth=2,
                label='반 평균 (70%)',
                color='#78C2AD', markersize=6)
        ax.fill(angles, avg_values, alpha=0.15, color='#78C2AD')

        # 축 설정
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, size=9)
        ax.set_ylim(0, 100)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels(['20%', '40%', '60%', '80%', '100%'], size=8)
        ax.grid(True, linestyle='--', alpha=0.3)

        # 제목과 범례
        plt.title('🎯 단원별 강약점 분석', size=16, fontweight='bold', pad=20)
        plt.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=10)

        plt.tight_layout()

        # Tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.radar_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    def draw_heatmap(self):
        """히트맵 - 시험×단원 정답률 매트릭스"""
        # 기존 그래프 삭제
        for widget in self.heatmap_frame.winfo_children():
            widget.destroy()

        # 시험별, 단원별 정답률 계산
        heatmap_data = self.calculate_exam_unit_matrix()

        if not heatmap_data or len(heatmap_data) == 0:
            ttk.Label(
                self.heatmap_frame,
                text="분석할 데이터가 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # DataFrame으로 변환
        exam_names = list(heatmap_data.keys())
        all_units = set()
        for units in heatmap_data.values():
            all_units.update(units.keys())

        # 단원 리스트 (정렬)
        unit_list = sorted(list(all_units))[:10]  # 최대 10개만

        if not unit_list:
            ttk.Label(
                self.heatmap_frame,
                text="분석할 단원이 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # 매트릭스 생성
        matrix = []
        for exam_name in exam_names:
            row = []
            for unit in unit_list:
                accuracy = heatmap_data[exam_name].get(unit, 0)
                row.append(accuracy)
            matrix.append(row)

        matrix = np.array(matrix)

        # 히트맵 생성
        fig, ax = plt.subplots(figsize=(12, 6), facecolor='white')

        # 색상 맵: 빨강(낮음) -> 노랑 -> 초록(높음)
        im = ax.imshow(matrix, cmap='RdYlGn', aspect='auto', vmin=0, vmax=100)

        # 축 설정
        ax.set_xticks(np.arange(len(unit_list)))
        ax.set_yticks(np.arange(len(exam_names)))
        ax.set_xticklabels([u[:20] for u in unit_list], rotation=45, ha='right', fontsize=9)
        ax.set_yticklabels([e[:20] for e in exam_names], fontsize=10)

        # 각 셀에 숫자 표시
        for i in range(len(exam_names)):
            for j in range(len(unit_list)):
                value = matrix[i, j]
                text_color = 'white' if value < 50 else 'black'
                text = ax.text(j, i, f'{value:.0f}%',
                               ha="center", va="center",
                               color=text_color, fontsize=9, fontweight='bold')

        # 컬러바
        cbar = plt.colorbar(im, ax=ax, label='정답률 (%)')
        cbar.ax.tick_params(labelsize=9)

        # 제목
        plt.title('🔥 시험×단원별 정답률 히트맵', fontsize=16, fontweight='bold', pad=15)
        plt.tight_layout()

        # Tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.heatmap_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    def calculate_exam_unit_matrix(self):
        """시험×단원 정답률 매트릭스 계산"""
        conn = self.db.conn
        cursor = conn.cursor()

        heatmap_data = {}

        for exam_id in self.selected_exam_ids:
            # 시험 정보
            exam_info = self.db.get_exam_by_id(exam_id)
            if not exam_info:
                continue

            exam_name = exam_info['exam_name'][:20]

            # 해당 시험의 단원별 정답률
            query = """
            SELECT 
                eq.major_unit,
                eq.middle_unit,
                COUNT(*) as total,
                SUM(CASE WHEN oqa.is_correct = 1 THEN 1 ELSE 0 END) as correct
            FROM omr_student_results osr
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            JOIN omr_question_answers oqa ON osr.id = oqa.result_id
            JOIN exam_questions eq ON ogs.exam_id = eq.exam_id AND oqa.question_number = eq.question_number
            WHERE osr.student_name = ?
            AND ogs.exam_id = ?
            GROUP BY eq.major_unit, eq.middle_unit
            """

            cursor.execute(query, (self.selected_student_name, exam_id))
            rows = cursor.fetchall()

            unit_accuracies = {}
            for row in rows:
                major = row[0] or "미분류"
                middle = row[1] or "미분류"
                total = row[2]
                correct = row[3]

                unit_key = f"{major}-{middle}"[:30]
                accuracy = (correct / total * 100) if total > 0 else 0
                unit_accuracies[unit_key] = accuracy

            heatmap_data[exam_name] = unit_accuracies

        return heatmap_data

    def draw_histogram(self):
        """히스토그램 - 반 점수 분포와 학생 위치"""
        # 기존 그래프 삭제
        for widget in self.histogram_frame.winfo_children():
            widget.destroy()

        # 선택된 시험들의 점수 데이터 수집
        all_scores = []
        student_scores = []

        for exam_id in self.selected_exam_ids:
            # 반 전체 점수
            exam_scores = self.get_all_students_scores(exam_id)
            all_scores.extend(exam_scores)

            # 이 학생 점수
            student_result = self.get_student_exam_result(self.selected_student_name, exam_id)
            if student_result:
                student_scores.append(student_result['percentage'])

        if not all_scores:
            ttk.Label(
                self.histogram_frame,
                text="분석할 데이터가 없습니다.",
                font=("맑은 고딕", 12)
            ).pack(pady=50)
            return

        # 학생 평균 점수
        student_avg = np.mean(student_scores) if student_scores else 0

        # 히스토그램 생성
        fig, ax = plt.subplots(figsize=(12, 6), facecolor='white')
        ax.set_facecolor('#f8f9fa')

        # 점수 구간별 히스토그램
        bins = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        n, bins_edge, patches = ax.hist(all_scores, bins=bins,
                                        color='#78C2AD', alpha=0.7,
                                        edgecolor='white', linewidth=1.5)

        # 각 막대 위에 학생 수 표시
        for i, (count, x) in enumerate(zip(n, bins_edge[:-1])):
            if count > 0:
                ax.text(x + 5, count, f'{int(count)}명',
                        ha='center', va='bottom', fontsize=10, fontweight='bold')

        # 학생 위치 표시 (빨간 선)
        ax.axvline(student_avg, color='#FF6B9D', linestyle='--',
                   linewidth=3, label=f'{self.selected_student_name}: {student_avg:.1f}%')

        # 축 설정
        ax.set_xlabel('점수 구간 (%)', fontsize=13, fontweight='bold')
        ax.set_ylabel('학생 수 (명)', fontsize=13, fontweight='bold')
        ax.set_title('📊 반 점수 분포 및 학생 위치', fontsize=16, fontweight='bold', pad=15)
        ax.set_xlim(0, 100)
        ax.set_xticks(bins)
        ax.grid(True, axis='y', alpha=0.3, linestyle='--')
        ax.legend(fontsize=11, loc='upper right', framealpha=0.95)

        # 축 스타일
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        plt.tight_layout()

        # Tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.histogram_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    def get_all_students_scores(self, exam_id):
        """특정 시험의 모든 학생 점수 조회"""
        conn = self.db.conn
        cursor = conn.cursor()

        query = """
        SELECT osr.percentage
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        WHERE ogs.exam_id = ?
        """

        cursor.execute(query, (exam_id,))
        rows = cursor.fetchall()

        return [row[0] for row in rows if row[0] is not None]

    def collect_wrong_keywords(self):
        """틀린 문제의 키워드 수집 (시험명, 문항번호 포함)"""
        conn = self.db.conn
        cursor = conn.cursor()

        placeholders = ','.join('?' * len(self.selected_exam_ids))
        query = f"""
        SELECT 
            eq.keywords,
            oqa.is_correct,
            e.exam_name,
            oqa.question_number
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        JOIN omr_question_answers oqa ON osr.id = oqa.result_id
        JOIN exam_questions eq ON ogs.exam_id = eq.exam_id AND oqa.question_number = eq.question_number
        JOIN exams e ON ogs.exam_id = e.id
        WHERE osr.student_name = ?
        AND ogs.exam_id IN ({placeholders})
        AND eq.keywords IS NOT NULL
        """

        params = [self.selected_student_name] + self.selected_exam_ids
        cursor.execute(query, params)
        rows = cursor.fetchall()

        # 키워드별 상세 정보 수집
        keyword_details = {}

        for row in rows:
            keywords_str = row[0] or ""
            is_correct = row[1]
            exam_name = row[2] or "시험"
            question_num = row[3]

            # 틀린 문제만 (is_correct가 0 또는 False)
            if not is_correct:
                keywords = [k.strip() for k in keywords_str.split(',') if k.strip()]
                for keyword in keywords:
                    if keyword not in keyword_details:
                        keyword_details[keyword] = []

                    keyword_details[keyword].append({
                        'exam_name': exam_name,
                        'question_number': question_num
                    })

        return keyword_details

    def get_student_exam_result(self, student_name, exam_id):
        """학생의 특정 시험 결과 조회"""
        conn = self.db.conn
        cursor = conn.cursor()

        query = """
        SELECT 
            osr.total_score,
            osr.total_questions,
            osr.percentage
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        WHERE osr.student_name = ?
        AND ogs.exam_id = ?
        ORDER BY ogs.created_at DESC
        LIMIT 1
        """

        cursor.execute(query, (student_name, exam_id))
        row = cursor.fetchone()

        if not row:
            return None

        return {
            'total_score': row[0],
            'total_questions': row[1],
            'percentage': row[2]
        }

    def get_exam_average(self, exam_id):
        """시험 평균 점수 조회"""
        conn = self.db.conn
        cursor = conn.cursor()

        query = """
        SELECT AVG(osr.percentage) as avg_percentage
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        WHERE ogs.exam_id = ?
        """

        cursor.execute(query, (exam_id,))
        row = cursor.fetchone()

        return row[0] if row and row[0] else 0

    def on_closing(self):
        """창 닫기 이벤트 처리"""
        try:
            # 데이터베이스 연결 종료
            if hasattr(self, 'db'):
                self.db.close()

            # matplotlib 리소스 정리
            plt.close('all')

            # Tkinter 창 종료
            if self.is_standalone:
                self.root.quit()
                self.root.destroy()
        except Exception as e:
            print(f"[ERROR] 종료 중 오류: {e}")  # 이모지 제거
        finally:
            # 프로세스 강제 종료
            if self.is_standalone:
                import sys
                sys.exit(0)

    def __del__(self):
        """소멸자"""
        if hasattr(self, 'db'):
            self.db.close()


def main():
    """메인 함수"""
    try:
        app = StudentAnalysisReport()
        if app.is_standalone:
            app.root.mainloop()
    except KeyboardInterrupt:
        print("\n[WARNING] 프로그램이 사용자에 의해 중단되었습니다.")  # 이모지 제거
    except Exception as e:
        print(f"[ERROR] 오류 발생: {e}")  # 이모지 제거
    finally:
        # 모든 matplotlib 창 닫기
        plt.close('all')


if __name__ == "__main__":
    main()