# -*- coding: utf-8 -*-
"""
학생 보고서 생성 런처
특정 학생의 기간 내 수강 기록 조회 및 보고서 생성
"""

import os
import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, simpledialog
from datetime import datetime, timedelta
import sys
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import font_manager, rc
import numpy as np
from collections import defaultdict
import json

sys.path.insert(0, str(Path(__file__).parent))
from database_manager import DatabaseManager
from chart_utils import ChartGenerator, DataAggregator, GradeConverter

# 한글 폰트 설정 (chart_utils에도 있지만 명시적으로 유지)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False


# GradeConverter는 chart_utils에서 import하여 사용


class StudentReportLauncher:
    def __init__(self, root, standalone=True):
        self.root = root
        self.standalone = standalone

        if standalone:
            self.root.title("📊 학생 수강 보고서")
            self.root.geometry("1200x800")

        self.db = DatabaseManager()
        self.db.connect()

        # 초기화
        self.current_student_id = None
        self.current_class_name = None
        self.current_start_date = None
        self.current_end_date = None

        # 탭 로드 상태 추적 (lazy loading)
        self.loaded_tabs = {
            'stats': False,
            'history': False,
            'assignment': False,
            'exam': False,
            'weakness': False
        }

        # 시험 선택 상태 저장
        self.exam_checkboxes = {}
        self.exam_data = []  # 현재 표시된 시험 데이터 저장

        # AI 설정 파일 경로
        self.ai_config_path = Path(__file__).parent / "config" / "ai_settings.json"
        self.ai_settings = self.load_ai_settings()

        # 창 닫기 이벤트 핸들러 등록 (standalone 모드에만)
        if standalone:
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.setup_ui()
        self.load_students()

    def get_optimal_figsize(self):
        """화면 해상도에 따른 최적 figsize 계산"""
        screen_width = self.root.winfo_screenwidth()

        if screen_width >= 2560:  # 고해상도 (2K, 3K, 4K 등)
            return (4, 3)
        elif screen_width >= 1920:  # FHD
            return (5, 4)
        else:  # 일반 해상도
            return (6, 4)

    def setup_ui(self):
        """UI 구성"""
        # 좌측: 학생 선택 패널
        left_panel = tb.Frame(self.root, width=300)
        left_panel.pack(side=LEFT, fill=Y, padx=10, pady=10)

        tb.Label(
            left_panel,
            text="👤 학생 선택",
            font=("맑은 고딕", 14, "bold")
        ).pack(pady=(0, 10))

        # 학생 검색
        search_frame = tb.Frame(left_panel)
        search_frame.pack(fill=X, pady=(0, 5))

        self.student_search_var = tb.StringVar()
        self.student_search_var.trace('w', lambda *args: self.filter_students())

        tb.Label(search_frame, text="검색:").pack(side=LEFT, padx=(0, 5))
        tb.Entry(
            search_frame,
            textvariable=self.student_search_var,
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, fill=X, expand=True)

        # 학생 리스트
        list_frame = tb.Frame(left_panel)
        list_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        self.student_listbox = tk.Listbox(
            list_frame,
            font=("맑은 고딕", 10),
            yscrollcommand=scrollbar.set
        )
        self.student_listbox.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.student_listbox.yview)

        self.student_listbox.bind('<<ListboxSelect>>', lambda e: self.load_student_report())

        # 기간 선택
        period_frame = tb.LabelFrame(left_panel, text="📅 기간 선택", padding=10)
        period_frame.pack(fill=X, pady=(0, 10))

        # 시작일
        tb.Label(period_frame, text="시작:").grid(row=0, column=0, sticky=W, pady=2)
        self.start_date_var = tb.StringVar(value=(datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
        tb.Entry(
            period_frame,
            textvariable=self.start_date_var,
            font=("맑은 고딕", 10)
        ).grid(row=0, column=1, sticky=EW, pady=2, padx=(5, 0))

        # 종료일
        tb.Label(period_frame, text="종료:").grid(row=1, column=0, sticky=W, pady=2)
        self.end_date_var = tb.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        tb.Entry(
            period_frame,
            textvariable=self.end_date_var,
            font=("맑은 고딕", 10)
        ).grid(row=1, column=1, sticky=EW, pady=2, padx=(5, 0))

        period_frame.columnconfigure(1, weight=1)

        # 조회 버튼
        tb.Button(
            left_panel,
            text="🔍 보고서 조회",
            bootstyle="info",
            command=self.load_student_report,
            width=20
        ).pack(pady=(0, 5))

        # Word 문서 생성 버튼
        tb.Button(
            left_panel,
            text="📄 Word 문서 생성",
            bootstyle="success",
            command=self.generate_word_report,
            width=20
        ).pack(pady=(0, 5))

        # AI 설정 버튼
        ai_button_frame = tb.Frame(left_panel)
        ai_button_frame.pack(pady=(0, 5), fill=X)

        tb.Button(
            ai_button_frame,
            text="🤖 AI 설정",
            bootstyle="info",
            command=self.open_ai_settings,
            width=20
        ).pack()

        # AI 상태 표시 레이블
        self.ai_status_label = tb.Label(
            ai_button_frame,
            text=self._get_ai_status_text(),
            font=("맑은 고딕", 8),
            foreground="gray"
        )
        self.ai_status_label.pack(pady=(2, 0))

        # 우측: 보고서 표시 패널
        right_panel = tb.Frame(self.root)
        right_panel.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 10), pady=10)

        # 학생 정보 헤더
        self.header_label = tb.Label(
            right_panel,
            text="학생을 선택하세요",
            font=("맑은 고딕", 16, "bold")
        )
        self.header_label.pack(pady=(0, 10))

        # 탭 생성
        self.notebook = tb.Notebook(right_panel, bootstyle="info")
        self.notebook.pack(fill=BOTH, expand=True)

        # 탭 전환 이벤트 연결 (lazy loading)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # 탭 1: 통계 요약
        self.stats_tab = tb.Frame(self.notebook)
        self.notebook.add(self.stats_tab, text="📊 통계 요약")
        self.setup_stats_tab()

        # 탭 2: 수업 기록
        self.history_tab = tb.Frame(self.notebook)
        self.notebook.add(self.history_tab, text="📝 수업 기록")
        self.setup_history_tab()

        # 탭 3: 과제 기록
        self.assignment_tab = tb.Frame(self.notebook)
        self.notebook.add(self.assignment_tab, text="📚 과제 기록")
        self.setup_assignment_tab()

        # 탭 4: 시험 성적 분석
        self.exam_analysis_tab = tb.Frame(self.notebook)
        self.notebook.add(self.exam_analysis_tab, text="📝 시험 분석")
        self.setup_exam_analysis_tab()

        # 탭 5: 취약점 분석
        self.weakness_tab = tb.Frame(self.notebook)
        self.notebook.add(self.weakness_tab, text="⚠️ 취약점 분석")
        self.setup_weakness_tab()

    def setup_stats_tab(self):
        """통계 요약 탭 구성"""
        # 스크롤 가능한 프레임
        canvas = tb.Canvas(self.stats_tab)
        scrollbar = tb.Scrollbar(self.stats_tab, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = tb.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor=NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        self.stats_container = scrollable_frame

    def setup_history_tab(self):
        """수업 기록 탭 구성"""
        list_frame = tb.Frame(self.history_tab)
        list_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('date', 'class', 'attendance', 'exam_score', 'progress', 'comment')
        self.history_tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            bootstyle="info"
        )

        self.history_tree.heading('date', text='날짜')
        self.history_tree.heading('class', text='반')
        self.history_tree.heading('attendance', text='출결')
        self.history_tree.heading('exam_score', text='시험점수')
        self.history_tree.heading('progress', text='진도')
        self.history_tree.heading('comment', text='코멘트')

        self.history_tree.column('date', width=100, anchor=CENTER)
        self.history_tree.column('class', width=100, anchor=CENTER)
        self.history_tree.column('attendance', width=80, anchor=CENTER)
        self.history_tree.column('exam_score', width=80, anchor=CENTER)
        self.history_tree.column('progress', width=200)
        self.history_tree.column('comment', width=300)

        self.history_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.history_tree.yview)

    def setup_assignment_tab(self):
        """과제 기록 탭 구성"""
        # 상단: 과제 리스트
        list_frame = tb.Frame(self.assignment_tab)
        list_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('date', 'class', 'assignment', 'grade')
        self.assignment_tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            bootstyle="info"
        )

        self.assignment_tree.heading('date', text='날짜')
        self.assignment_tree.heading('class', text='반')
        self.assignment_tree.heading('assignment', text='과제명')
        self.assignment_tree.heading('grade', text='등급')

        self.assignment_tree.column('date', width=100, anchor=CENTER)
        self.assignment_tree.column('class', width=150, anchor=CENTER)
        self.assignment_tree.column('assignment', width=300)
        self.assignment_tree.column('grade', width=80, anchor=CENTER)

        self.assignment_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.assignment_tree.yview)

        # 하단: 그래프 영역
        self.chart_frame = tb.Frame(self.assignment_tab)
        self.chart_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

    def setup_exam_analysis_tab(self):
        """시험 성적 분석 탭 구성"""
        # 상단: 시험 목록과 체크박스
        top_frame = tb.Frame(self.exam_analysis_tab)
        top_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 시험 목록 헤더
        header_frame = tb.Frame(top_frame)
        header_frame.pack(fill=X, pady=(0, 5))

        tb.Label(
            header_frame,
            text="📋 시험 목록 (체크하여 선택)",
            font=("맑은 고딕", 12, "bold")
        ).pack(side=LEFT)

        # 그래프 생성 버튼
        tb.Button(
            header_frame,
            text="📊 선택한 시험 그래프 그리기",
            bootstyle="info",
            command=self.draw_selected_exams_graph
        ).pack(side=RIGHT, padx=5)

        # 단원 기준 선택
        unit_frame = tb.Frame(header_frame)
        unit_frame.pack(side=RIGHT, padx=10)

        tb.Label(
            unit_frame,
            text="레이더 차트:",
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, padx=(0, 5))

        self.unit_type_var = tb.StringVar(value="middle")

        tb.Radiobutton(
            unit_frame,
            text="중단원",
            variable=self.unit_type_var,
            value="middle",
            bootstyle="info"
        ).pack(side=LEFT, padx=2)

        tb.Radiobutton(
            unit_frame,
            text="소단원",
            variable=self.unit_type_var,
            value="minor",
            bootstyle="info"
        ).pack(side=LEFT, padx=2)

        # 전체 선택/해제 버튼
        btn_frame = tb.Frame(header_frame)
        btn_frame.pack(side=RIGHT)

        tb.Button(
            btn_frame,
            text="전체 선택",
            bootstyle="info",
            command=self.select_all_exams,
            width=10
        ).pack(side=LEFT, padx=2)

        tb.Button(
            btn_frame,
            text="선택 해제",
            bootstyle="secondary",
            command=self.deselect_all_exams,
            width=10
        ).pack(side=LEFT, padx=2)

        # 시험 목록 (스크롤 가능한 프레임)
        list_container = tb.Frame(top_frame)
        list_container.pack(fill=BOTH, expand=True)

        list_scrollbar = tb.Scrollbar(list_container)
        list_scrollbar.pack(side=RIGHT, fill=Y)

        # Canvas와 Scrollable Frame
        self.exam_list_canvas = tk.Canvas(list_container, yscrollcommand=list_scrollbar.set, height=200)
        self.exam_list_canvas.pack(side=LEFT, fill=BOTH, expand=True)
        list_scrollbar.config(command=self.exam_list_canvas.yview)

        self.exam_list_frame = tb.Frame(self.exam_list_canvas)
        self.exam_list_canvas_window = self.exam_list_canvas.create_window(
            (0, 0),
            window=self.exam_list_frame,
            anchor=NW
        )

        # 프레임 크기 변경시 스크롤 영역 업데이트
        self.exam_list_frame.bind("<Configure>", lambda e: self.exam_list_canvas.configure(
            scrollregion=self.exam_list_canvas.bbox("all")
        ))

        # Canvas 크기 변경시 내부 윈도우 너비 조정
        self.exam_list_canvas.bind("<Configure>", self._on_canvas_configure)

        # ✅ 수정: 그리드 레이아웃으로 변경
        charts_container = tb.Frame(self.exam_analysis_tab)
        charts_container.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 그리드 설정: 2개의 컬럼, 동일한 비율
        charts_container.columnconfigure(0, weight=1)
        charts_container.columnconfigure(1, weight=1)
        charts_container.rowconfigure(0, weight=1)

        # 좌측: 시험별 점수 그래프
        self.exam_score_chart_frame = tb.LabelFrame(
            charts_container,
            text="📊 시험별 점수 비교",
            padding=10
        )
        self.exam_score_chart_frame.grid(row=0, column=0, sticky=NSEW, padx=(0, 5))

        # 우측: 단원별 정답률 레이더 차트
        self.exam_radar_chart_frame = tb.LabelFrame(
            charts_container,
            text="🎯 중단원별 정답률 (선택한 시험 평균)",
            padding=10
        )
        self.exam_radar_chart_frame.grid(row=0, column=1, sticky=NSEW, padx=(5, 0))

    def _on_canvas_configure(self, event):
        """Canvas 크기 변경시 내부 윈도우 너비 조정"""
        self.exam_list_canvas.itemconfig(self.exam_list_canvas_window, width=event.width)

    def select_all_exams(self):
        """모든 시험 선택"""
        for var in self.exam_checkboxes.values():
            var.set(True)

    def deselect_all_exams(self):
        """모든 시험 선택 해제"""
        for var in self.exam_checkboxes.values():
            var.set(False)

    def draw_selected_exams_graph(self):
        """선택한 시험들의 그래프 그리기"""
        if not self.current_student_id:
            messagebox.showwarning("경고", "학생을 먼저 선택하세요.")
            return

        # 선택된 시험 필터링
        selected_exams = []
        for idx, (exam_key, var) in enumerate(self.exam_checkboxes.items()):
            if var.get():  # 체크된 경우
                selected_exams.append(self.exam_data[idx])

        if not selected_exams:
            messagebox.showinfo("알림", "시험을 선택하세요.")
            return

        # 그래프 그리기
        self.create_exam_score_chart(selected_exams)
        self.create_exam_radar_chart(self.current_student_id, selected_exams)

    def setup_weakness_tab(self):
        """취약점 분석 탭 구성"""
        # 설명 레이블
        desc_frame = tb.Frame(self.weakness_tab)
        desc_frame.pack(fill=X, padx=10, pady=10)

        tb.Label(
            desc_frame,
            text="💡 학생의 취약 문제 유형을 분석합니다 (키워드: 정답률 기준 / 풀이전략: 틀린 횟수 기준)",
            font=("맑은 고딕", 10),
            bootstyle="info"
        ).pack(anchor=W)

        # 키워드 분석 섹션
        keyword_frame = tb.LabelFrame(
            self.weakness_tab,
            text="🔑 취약 키워드 (정답률 낮은 순)",
            padding=10
        )
        keyword_frame.pack(fill=BOTH, expand=True, padx=10, pady=(0, 5))

        keyword_list_frame = tb.Frame(keyword_frame)
        keyword_list_frame.pack(fill=BOTH, expand=True)

        keyword_scrollbar = tb.Scrollbar(keyword_list_frame)
        keyword_scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('content', 'accuracy', 'total', 'wrong', 'units', 'exams')
        self.keyword_tree = tb.Treeview(
            keyword_list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=keyword_scrollbar.set,
            bootstyle="info"
        )

        self.keyword_tree.heading('content', text='키워드')
        self.keyword_tree.heading('accuracy', text='정답률')
        self.keyword_tree.heading('total', text='시도')
        self.keyword_tree.heading('wrong', text='오답')
        self.keyword_tree.heading('units', text='단원')
        self.keyword_tree.heading('exams', text='시험')

        self.keyword_tree.column('content', width=150)
        self.keyword_tree.column('accuracy', width=80, anchor=CENTER)
        self.keyword_tree.column('total', width=60, anchor=CENTER)
        self.keyword_tree.column('wrong', width=60, anchor=CENTER)
        self.keyword_tree.column('units', width=180)
        self.keyword_tree.column('exams', width=250)

        self.keyword_tree.pack(fill=BOTH, expand=True)
        keyword_scrollbar.config(command=self.keyword_tree.yview)

        # 풀이전략 분석 섹션
        strategy_frame = tb.LabelFrame(
            self.weakness_tab,
            text="📖 자주 틀리는 풀이 유형",
            padding=10
        )
        strategy_frame.pack(fill=BOTH, expand=True, padx=10, pady=(5, 10))

        strategy_list_frame = tb.Frame(strategy_frame)
        strategy_list_frame.pack(fill=BOTH, expand=True)

        strategy_scrollbar = tb.Scrollbar(strategy_list_frame)
        strategy_scrollbar.pack(side=RIGHT, fill=Y)

        # 풀이전략은 예전 컬럼 구조 사용 (틀린 횟수만)
        strategy_columns = ('content', 'count', 'units', 'exams')
        self.strategy_tree = tb.Treeview(
            strategy_list_frame,
            columns=strategy_columns,
            show='headings',
            yscrollcommand=strategy_scrollbar.set,
            bootstyle="info"  # warning에서 info로 변경 (텍스트 가독성 개선)
        )

        self.strategy_tree.heading('content', text='풀이전략')
        self.strategy_tree.heading('count', text='틀린 횟수')
        self.strategy_tree.heading('units', text='단원')
        self.strategy_tree.heading('exams', text='시험')

        self.strategy_tree.column('content', width=200)
        self.strategy_tree.column('count', width=100, anchor=CENTER)
        self.strategy_tree.column('units', width=200)
        self.strategy_tree.column('exams', width=300)

        self.strategy_tree.pack(fill=BOTH, expand=True)
        strategy_scrollbar.config(command=self.strategy_tree.yview)

    def load_students(self):
        """전체 학생 목록 로드"""
        raw_students = self.db.get_all_students()

        self.all_students = []
        for student in raw_students:
            self.all_students.append({
                'id': student['id'],
                'name': student['name'],
                'grade': student['grade'] if student['grade'] else '',
                'school': student['school'] if student['school'] else '',
                'class_name': student['class_name'] if student['class_name'] else ''
            })

        self.filter_students()

    def filter_students(self):
        """학생 필터링"""
        keyword = self.student_search_var.get().strip().lower()

        self.student_listbox.delete(0, END)

        for student in self.all_students:
            name = student['name']
            grade = student.get('grade', '')
            school = student.get('school', '')

            display = f"{name} ({grade} - {school})"

            if not keyword or keyword in name.lower():
                self.student_listbox.insert(END, display)

    def load_student_report(self):
        """선택된 학생의 보고서 로드"""
        selection = self.student_listbox.curselection()
        if not selection:
            return

        # 선택된 학생 찾기
        selected_text = self.student_listbox.get(selection[0])
        selected_name = selected_text.split('(')[0].strip()
        selected_student = next((s for s in self.all_students if s['name'] == selected_name), None)

        if not selected_student:
            return

        self.current_student_id = selected_student['id']
        self.current_class_name = selected_student['class_name']
        self.current_start_date = self.start_date_var.get().strip()
        self.current_end_date = self.end_date_var.get().strip()

        # 헤더 업데이트
        self.header_label.config(
            text=f"📊 {selected_student['name']} 학생 보고서 ({self.current_start_date} ~ {self.current_end_date})"
        )

        # 모든 탭 로드 상태 초기화
        for key in self.loaded_tabs:
            self.loaded_tabs[key] = False

        # 현재 선택된 탭만 로드 (보통 첫 번째 탭)
        self.load_current_tab()

    def on_tab_changed(self, event):
        """탭 전환 시 호출되는 이벤트 핸들러"""
        if not self.current_student_id:
            return

        self.load_current_tab()

    def load_current_tab(self):
        """현재 선택된 탭의 데이터 로드 (아직 로드되지 않은 경우에만)"""
        if not self.current_student_id:
            return

        # 현재 선택된 탭 인덱스 가져오기
        current_tab_index = self.notebook.index(self.notebook.select())

        # 탭 인덱스에 따라 적절한 로드 메서드 호출
        if current_tab_index == 0 and not self.loaded_tabs['stats']:
            # 통계 요약 탭
            self.load_statistics(self.current_student_id, self.current_start_date, self.current_end_date)
            self.loaded_tabs['stats'] = True

        elif current_tab_index == 1 and not self.loaded_tabs['history']:
            # 수업 기록 탭
            self.load_history(self.current_student_id, self.current_start_date, self.current_end_date)
            self.loaded_tabs['history'] = True

        elif current_tab_index == 2 and not self.loaded_tabs['assignment']:
            # 과제 기록 탭
            self.load_assignments(self.current_student_id, self.current_start_date, self.current_end_date)
            self.loaded_tabs['assignment'] = True

        elif current_tab_index == 3 and not self.loaded_tabs['exam']:
            # 시험 분석 탭
            self.load_exam_analysis(self.current_student_id, self.current_start_date, self.current_end_date)
            self.loaded_tabs['exam'] = True

        elif current_tab_index == 4 and not self.loaded_tabs['weakness']:
            # 취약점 분석 탭
            self.load_weakness_analysis(self.current_student_id, self.current_start_date, self.current_end_date)
            self.loaded_tabs['weakness'] = True

    def calculate_assignment_average(self, assignments):
        """과제 완성도 평균 계산"""
        scores = []

        for assignment in assignments:
            grade = assignment.get('grade')
            score = GradeConverter.grade_to_score(grade)
            if score is not None:
                scores.append(score)

        if not scores:
            return None, None

        avg_score = sum(scores) / len(scores)
        avg_grade = GradeConverter.score_to_grade(avg_score)

        return avg_score, avg_grade

    def load_statistics(self, student_id, start_date, end_date):
        """통계 정보 로드"""
        # 기존 통계 제거
        for widget in self.stats_container.winfo_children():
            widget.destroy()

        stats = self.db.get_student_statistics(student_id, start_date, end_date)

        # 출결 통계
        attendance_frame = tb.LabelFrame(
            self.stats_container,
            text="📋 출결 통계",
            padding=20
        )
        attendance_frame.pack(fill=X, padx=10, pady=10)

        tb.Label(
            attendance_frame,
            text=f"총 수업: {stats['total_classes']}회",
            font=("맑은 고딕", 12, "bold")
        ).pack(anchor=W, pady=2)

        tb.Label(
            attendance_frame,
            text=f"출석: {stats['present_count']}회 | 지각: {stats['late_count']}회 | "
                 f"결석: {stats['absent_count']}회 | 조퇴: {stats['early_leave_count']}회 | "
                 f"영상보강: {stats['video_count']}회",
            font=("맑은 고딕", 11)
        ).pack(anchor=W, pady=2)

        tb.Label(
            attendance_frame,
            text=f"출석률: {stats['attendance_rate']:.1f}%",
            font=("맑은 고딕", 12, "bold"),
            bootstyle="success" if stats['attendance_rate'] >= 80 else "warning"
        ).pack(anchor=W, pady=5)

        # 시험 통계
        if stats['avg_exam_score'] is not None:
            exam_frame = tb.LabelFrame(
                self.stats_container,
                text="📝 시험 통계",
                padding=20
            )
            exam_frame.pack(fill=X, padx=10, pady=10)

            tb.Label(
                exam_frame,
                text=f"평균 점수: {stats['avg_exam_score']:.1f}점",
                font=("맑은 고딕", 12, "bold"),
                bootstyle="info"
            ).pack(anchor=W, pady=2)

        # 과제 통계
        assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)
        avg_score, avg_grade = self.calculate_assignment_average(assignments)

        if avg_score is not None:
            assignment_frame = tb.LabelFrame(
                self.stats_container,
                text="📚 과제 완성도 통계",
                padding=20
            )
            assignment_frame.pack(fill=X, padx=10, pady=10)

            # 평균 완성도 표시
            tb.Label(
                assignment_frame,
                text=f"평균 완성도: {avg_score:.1f}점 ({avg_grade})",
                font=("맑은 고딕", 12, "bold"),
                bootstyle="success" if avg_score >= 80 else "info" if avg_score >= 60 else "warning"
            ).pack(anchor=W, pady=5)

            # 등급별 분포
            if stats['assignment_grades']:
                tb.Label(
                    assignment_frame,
                    text="등급별 분포:",
                    font=("맑은 고딕", 11, "bold")
                ).pack(anchor=W, pady=(10, 5))

                for grade, count in sorted(stats['assignment_grades'].items()):
                    grade_display = grade if grade else '미평가'
                    tb.Label(
                        assignment_frame,
                        text=f"  {grade_display}: {count}회",
                        font=("맑은 고딕", 10)
                    ).pack(anchor=W, pady=2)

    def load_history(self, student_id, start_date, end_date):
        """수업 기록 로드"""
        # 기존 항목 제거
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        history = self.db.get_student_journal_history(student_id, start_date, end_date)

        attendance_map = {
            'present': '출석',
            'late': '지각',
            'absent': '결석',
            'early_leave': '조퇴',
            'video': '영상보강'
        }

        for record in history:
            progress = f"{record.get('progress_book', '')} {record.get('progress_chapter', '')} {record.get('progress_pages', '')}".strip()
            exam_score = f"{record['exam_score']:.1f}" if record.get('exam_score') else ''

            self.history_tree.insert('', END, values=(
                record['date'],
                record['class_name'],
                attendance_map.get(record['attendance'], record['attendance']),
                exam_score,
                progress,
                record.get('comment', '')
            ))

    def load_assignments(self, student_id, start_date, end_date):
        """과제 기록 로드 및 그래프 표시"""
        # 기존 항목 제거
        for item in self.assignment_tree.get_children():
            self.assignment_tree.delete(item)

        assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)

        for record in assignments:
            grade_display = record['grade'] if record.get('grade') else '미평가'

            self.assignment_tree.insert('', END, values=(
                record['date'],
                record['class_name'],
                record['assignment_name'],
                grade_display
            ))

        # 그래프 생성
        self.create_assignment_chart(student_id, start_date, end_date)

    def create_assignment_chart(self, student_id, start_date, end_date):
        """과제 완성도 비교 그래프 생성 (chart_utils 사용)"""
        # 기존 그래프 제거
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        # matplotlib 그래프 메모리 정리
        plt.close('all')

        # 학생 과제 데이터
        student_assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)

        if not student_assignments:
            tb.Label(
                self.chart_frame,
                text="표시할 과제 데이터가 없습니다.",
                font=("맑은 고딕", 11)
            ).pack(pady=20)
            return

        # 반 평균 데이터 (같은 날짜의 반 전체 평균)
        class_averages = self.get_class_assignment_averages(self.current_class_name, start_date, end_date)

        # 데이터 집계 (chart_utils 사용)
        dates, student_scores = DataAggregator.aggregate_assignment_by_date(student_assignments)

        # 반 평균 매칭
        class_scores = [class_averages.get(date, 0) for date in dates]

        # 차트 생성 (chart_utils 사용)
        fig = ChartGenerator.create_assignment_performance_chart(
            dates=dates,
            student_scores=student_scores,
            class_scores=class_scores,
            figsize=(10, 5)
        )

        # Tkinter에 그래프 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

    def get_class_assignment_averages(self, class_name, start_date, end_date):
        """반 전체의 날짜별 과제 평균 계산"""
        try:
            # 반의 모든 학생 가져오기
            students = self.db.get_all_students(class_name=class_name)

            date_scores = {}

            for student in students:
                assignments = self.db.get_student_assignments_history(
                    student['id'], start_date, end_date
                )

                for assignment in assignments:
                    date = assignment['date']
                    score = GradeConverter.grade_to_score(assignment.get('grade'))

                    if score is not None:
                        if date not in date_scores:
                            date_scores[date] = []
                        date_scores[date].append(score)

            # 날짜별 평균 계산
            averages = {}
            for date, scores in date_scores.items():
                if scores:
                    averages[date] = sum(scores) / len(scores)

            return averages

        except Exception as e:
            print(f"반 평균 계산 오류: {e}")
            return {}

    def load_exam_analysis(self, student_id, start_date, end_date):
        """시험 성적 분석 로드"""
        # 학생의 시험 결과 가져오기
        exam_results = self.db.get_student_exam_results_by_period(
            student_id, start_date, end_date
        )

        # ✅ exam_id가 있는 것만 필터링 (시험지 메타데이터가 있는 것만)
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        if not exam_results:
            # 기존 체크박스 제거
            for widget in self.exam_list_frame.winfo_children():
                widget.destroy()
            self.exam_checkboxes.clear()
            self.exam_data = []

            tb.Label(
                self.exam_list_frame,
                text="해당 기간에 시험 기록이 없습니다.",
                font=("맑은 고딕", 10)
            ).pack(pady=20)

            # 그래프도 초기화
            for widget in self.exam_score_chart_frame.winfo_children():
                widget.destroy()
            for widget in self.exam_radar_chart_frame.winfo_children():
                widget.destroy()
            return

        # exam_id 기준으로 가장 최근 것만 사용 (같은 시험은 한 번만)
        exam_dict = {}
        for result in exam_results:
            exam_id = result.get('exam_id')
            grading_date = result.get('grading_date', '')

            if exam_id not in exam_dict:
                exam_dict[exam_id] = result
            else:
                # 더 최근 것으로 업데이트
                if grading_date > exam_dict[exam_id].get('grading_date', ''):
                    exam_dict[exam_id] = result

        # 날짜순 정렬 (최신순)
        unique_exams = sorted(
            exam_dict.values(),
            key=lambda x: x.get('grading_date', ''),
            reverse=True
        )

        self.exam_data = unique_exams

        # 기존 체크박스 제거
        for widget in self.exam_list_frame.winfo_children():
            widget.destroy()
        self.exam_checkboxes.clear()

        # 체크박스 생성
        for idx, result in enumerate(unique_exams):
            # exam_name 우선, 없으면 session_name
            exam_name = result.get('exam_name') or result.get('session_name') or '시험'
            grading_date = result.get('grading_date', '')
            score = result.get('percentage', 0)

            # 체크박스 프레임
            exam_frame = tb.Frame(self.exam_list_frame)
            exam_frame.pack(fill=X, pady=2, padx=5)

            # 체크박스 변수
            var = tk.BooleanVar(value=True)  # 기본적으로 모두 선택
            exam_key = f"exam_{idx}"
            self.exam_checkboxes[exam_key] = var

            # 체크박스
            cb = tb.Checkbutton(
                exam_frame,
                variable=var,
                bootstyle="primary-round-toggle"
            )
            cb.pack(side=LEFT, padx=(0, 10))

            # 시험 정보 레이블
            info_text = f"{exam_name} ({grading_date}) - {score:.1f}점"
            tb.Label(
                exam_frame,
                text=info_text,
                font=("맑은 고딕", 10)
            ).pack(side=LEFT, fill=X, expand=True)

        # 기본적으로 전체 선택된 상태로 그래프 그리기
        self.draw_selected_exams_graph()

    def create_exam_score_chart(self, exam_results):
        """시험별 점수 비교 차트 (선택된 시험들만) - chart_utils 사용"""
        # 기존 그래프 제거
        for widget in self.exam_score_chart_frame.winfo_children():
            widget.destroy()

        # matplotlib 그래프 메모리 정리
        plt.close('all')

        if not exam_results:
            tb.Label(
                self.exam_score_chart_frame,
                text="선택된 시험이 없습니다.",
                font=("맑은 고딕", 10)
            ).pack(pady=20)
            return

        # 데이터 준비
        exam_names = []
        student_scores = []
        all_students_averages = []

        for result in reversed(exam_results):  # 시간순 정렬 (오래된 것부터)
            exam_name = result.get('exam_name') or result.get('session_name') or '시험'
            exam_names.append(exam_name[:10] if len(exam_name) > 10 else exam_name)

            # 학생 점수
            try:
                score = float(result.get('percentage', 0))
            except (ValueError, TypeError):
                score = 0.0
            student_scores.append(score)

            # 평균 계산 (해당 시험을 본 모든 학생의 최근 기록 기준)
            session_id = result.get('session_id')
            if session_id:
                avg = self.calculate_exam_average(session_id)
                all_students_averages.append(avg)
            else:
                all_students_averages.append(0.0)

        # ✅ 수정: 동적 figsize 사용
        figsize = self.get_optimal_figsize()

        # 차트 생성 (chart_utils 사용)
        fig = ChartGenerator.create_exam_trend_chart(
            exam_names=exam_names,
            student_scores=student_scores,
            all_students_averages=all_students_averages,
            student_name='학생 점수',
            figsize=figsize
        )

        # Tkinter에 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.exam_score_chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

    def calculate_exam_average(self, session_id):
        """
        특정 세션의 전체 학생 평균 계산
        같은 학생이 여러번 본 경우 가장 최근 기록만 사용
        """
        # 해당 세션의 모든 학생 결과 가져오기
        all_results = self.db.get_omr_student_results(session_id)

        if not all_results:
            return 0.0

        # student_name 기준으로 최신 기록만 선택
        # (실제로는 같은 session_id에서는 중복이 없겠지만, 안전장치)
        student_scores = {}
        for result in all_results:
            student_name = result.get('student_name', '')
            score = result.get('percentage', 0)

            if student_name not in student_scores:
                student_scores[student_name] = score

        # 평균 계산
        if student_scores:
            return sum(student_scores.values()) / len(student_scores)
        return 0.0

    def create_exam_radar_chart(self, student_id, exam_results):
        """단원별 정답률 레이더 차트 (선택된 시험들 기준) - chart_utils 사용"""
        # 기존 그래프 제거
        for widget in self.exam_radar_chart_frame.winfo_children():
            widget.destroy()

        # matplotlib 그래프 메모리 정리
        plt.close('all')

        if not exam_results:
            tb.Label(
                self.exam_radar_chart_frame,
                text="선택된 시험이 없습니다.",
                font=("맑은 고딕", 10)
            ).pack(pady=20)
            return

        # 단원 기준 확인 (소단원/중단원)
        unit_type = self.unit_type_var.get()  # 'minor' 또는 'middle'
        unit_field = 'minor_unit' if unit_type == 'minor' else 'middle_unit'
        unit_name = '소단원' if unit_type == 'minor' else '중단원'

        # 레이더 차트 프레임 제목 변경
        self.exam_radar_chart_frame.config(text=f"🎯 {unit_name}별 정답률 (선택한 시험 평균)")

        # 선택된 시험들의 단원별 정답률 집계
        student_unit_data = defaultdict(lambda: {'correct': 0, 'total': 0})
        all_students_unit_data = defaultdict(lambda: {'correct': 0, 'total': 0})

        for result in exam_results:
            exam_id = result.get('exam_id')
            session_id = result.get('session_id')

            if not exam_id or not session_id:
                continue

            # 시험 문제 정보 가져오기
            questions = self.db.get_exam_questions(exam_id)
            if not questions:
                continue

            # 학생의 틀린 문제 가져오기
            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()

            # ✅ 'None' 문자열이나 None 값 필터링
            if wrong_questions_str and wrong_questions_str != 'None':
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q and q != 'None':  # 'None' 문자열도 제외
                        wrong_questions.add(q)

            # 학생의 단원별 정답률 집계 (chart_utils 사용)
            student_data = DataAggregator.calculate_unit_accuracy(
                questions=questions,
                wrong_questions=wrong_questions,
                unit_field=unit_field
            )

            # 결과를 누적
            for unit, data in student_data.items():
                student_unit_data[unit]['correct'] += data['correct']
                student_unit_data[unit]['total'] += data['total']

            # 전체 학생의 단원별 정답률 집계
            self.aggregate_all_students_unit_accuracy(
                session_id, exam_id, questions, all_students_unit_data, unit_field
            )

        if not student_unit_data and not all_students_unit_data:
            tb.Label(
                self.exam_radar_chart_frame,
                text=f"{unit_name} 데이터가 없습니다.",
                font=("맑은 고딕", 10)
            ).pack(pady=20)
            return

        # 단원 목록 (정렬)
        all_units = set(student_unit_data.keys()) | set(all_students_unit_data.keys())
        units = sorted(all_units)

        # 정답률 계산 (chart_utils 사용)
        student_values = DataAggregator.unit_data_to_accuracy_list(student_unit_data, units)
        all_students_values = DataAggregator.unit_data_to_accuracy_list(all_students_unit_data, units)

        # ✅ 수정: 동적 figsize 사용
        figsize = self.get_optimal_figsize()

        if len(units) < 3:
            # 레이더 차트는 최소 3개 이상의 데이터 필요 -> 막대그래프로 대체
            tb.Label(
                self.exam_radar_chart_frame,
                text=f"{unit_name}이 3개 미만입니다.\n막대 그래프로 표시합니다.",
                font=("맑은 고딕", 9)
            ).pack(pady=10)

            # 차트 생성 (chart_utils 사용)
            fig = ChartGenerator.create_unit_bar_chart(
                units=units,
                student_values=student_values,
                all_students_values=all_students_values,
                unit_name=unit_name,
                figsize=figsize
            )
        else:
            # 레이더 차트 생성 (chart_utils 사용)
            fig = ChartGenerator.create_unit_radar_chart(
                units=units,
                student_values=student_values,
                all_students_values=all_students_values,
                unit_name=unit_name,
                figsize=figsize
            )

        # Tkinter에 삽입
        canvas = FigureCanvasTkAgg(fig, master=self.exam_radar_chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

    def aggregate_all_students_unit_accuracy(self, session_id, exam_id, questions, unit_data, unit_field='middle_unit'):
        """
        특정 세션의 전체 학생 단원별 정답률 집계
        같은 학생의 중복 기록은 고려하지 않음 (session_id가 같으면 중복 없음)

        Parameters:
        -----------
        session_id : int
            OMR 채점 세션 ID
        exam_id : int
            시험 ID
        questions : dict
            문제 정보 딕셔너리
        unit_data : defaultdict
            집계할 단원 데이터
        unit_field : str
            단원 필드명 ('minor_unit' 또는 'middle_unit')
        """
        # 해당 세션의 모든 학생 결과
        all_results = self.db.get_omr_student_results(session_id)

        for result in all_results:
            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            # 단원별 집계
            for q_num, q_info in questions.items():
                unit = q_info.get(unit_field, '')
                if not unit:
                    continue

                unit_data[unit]['total'] += 1
                if q_num not in wrong_questions:
                    unit_data[unit]['correct'] += 1

    def load_weakness_analysis(self, student_id, start_date, end_date):
        """취약점 분석 로드 (정답률 기준)"""
        # 기존 항목 제거
        for item in self.keyword_tree.get_children():
            self.keyword_tree.delete(item)
        for item in self.strategy_tree.get_children():
            self.strategy_tree.delete(item)

        # 학생의 모든 시험 결과 가져오기
        exam_results = self.db.get_student_exam_results_by_period(
            student_id, start_date, end_date
        )

        # exam_id가 있는 것만 필터링
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        if not exam_results:
            self.keyword_tree.insert('', END, values=(
                '데이터 없음', '-', '-', '-', '-', '-'
            ))
            self.strategy_tree.insert('', END, values=(
                '데이터 없음', '-', '-', '-', '-', '-'
            ))
            return

        # 키워드/풀이전략별 통계 집계
        keyword_stats = defaultdict(lambda: {
            'total': 0,
            'wrong': 0,
            'units': set(),
            'exams': set()
        })

        # 풀이전략은 틀린 횟수만 집계
        strategy_stats = defaultdict(lambda: {
            'wrong': 0,
            'units': set(),
            'exams': set()
        })

        # 각 시험별로 처리
        for result in exam_results:
            exam_id = result.get('exam_id')
            exam_name = result.get('exam_name') or result.get('session_name', '시험')

            if not exam_id:
                continue

            # 시험 문제 정보 가져오기
            questions = self.db.get_exam_questions(exam_id)
            if not questions:
                continue

            # 학생이 틀린 문제 목록
            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            # 각 문제별로 집계
            for q_num, q_info in questions.items():
                # 키워드 집계 (모든 문제)
                keywords = q_info.get('keywords', [])
                if isinstance(keywords, str):
                    keywords = [kw.strip() for kw in keywords.split(',') if kw.strip()]

                for keyword in keywords:
                    if keyword:
                        keyword_stats[keyword]['total'] += 1
                        if q_num in wrong_questions:
                            keyword_stats[keyword]['wrong'] += 1

                        middle_unit = q_info.get('middle_unit', '')
                        if middle_unit:
                            keyword_stats[keyword]['units'].add(middle_unit)
                        keyword_stats[keyword]['exams'].add(exam_name[:15])

                # 풀이전략 집계 (틀린 문제만)
                if q_num in wrong_questions:
                    # DB에서는 solution_strategy로 저장됨 (쉼표로 구분된 여러 개일 수도 있음)
                    strategy_text = q_info.get('solution_strategy', '')

                    if strategy_text and strategy_text.strip():
                        # 쉼표로 구분된 여러 전략일 수도 있으므로 split
                        strategies = [s.strip() for s in strategy_text.split(',') if s.strip()]

                        # 각 전략별로 집계
                        for strategy in strategies:
                            strategy_stats[strategy]['wrong'] += 1

                            middle_unit = q_info.get('middle_unit', '')
                            if middle_unit:
                                strategy_stats[strategy]['units'].add(middle_unit)
                            strategy_stats[strategy]['exams'].add(exam_name[:15])

        # 정답률 계산 및 필터링
        MIN_ATTEMPTS = 3  # 최소 3회 이상 푼 키워드만 표시

        # 키워드 정답률 계산
        keyword_list = []
        for keyword, stats in keyword_stats.items():
            if stats['total'] >= MIN_ATTEMPTS:  # 최소 시도 횟수 필터
                accuracy = (1 - stats['wrong'] / stats['total']) * 100
                keyword_list.append({
                    'content': keyword,
                    'accuracy': accuracy,
                    'total': stats['total'],
                    'wrong': stats['wrong'],
                    'units': ', '.join(sorted(stats['units']))[:30],
                    'exams': ', '.join(sorted(stats['exams']))[:40]
                })

        # 정답률 낮은 순으로 정렬
        keyword_list.sort(key=lambda x: x['accuracy'])

        # 키워드 트리뷰 채우기
        if keyword_list:
            for item in keyword_list:
                # 정답률에 따라 색상 구분
                accuracy_text = f"{item['accuracy']:.1f}%"

                self.keyword_tree.insert('', END, values=(
                    item['content'],
                    accuracy_text,
                    item['total'],
                    item['wrong'],
                    item['units'],
                    item['exams']
                ), tags=('low' if item['accuracy'] < 50 else 'medium' if item['accuracy'] < 70 else 'high',))
        else:
            self.keyword_tree.insert('', END, values=(
                '데이터 없음 (최소 3회 이상 풀어야 표시)', '-', '-', '-', '-', '-'
            ))

        # 풀이전략 정답률 계산 → 예전 방식: 틀린 횟수만 카운트
        strategy_list = []
        for strategy, stats in strategy_stats.items():
            # 최소 시도 횟수 필터 제거, 틀린 횟수만 체크
            if stats['wrong'] > 0:  # 틀린 적이 있는 것만
                strategy_list.append({
                    'content': strategy,
                    'count': stats['wrong'],  # 틀린 횟수
                    'units': ', '.join(sorted(stats['units']))[:30],
                    'exams': ', '.join(sorted(stats['exams']))[:40]
                })

        # 틀린 횟수 많은 순으로 정렬
        strategy_list.sort(key=lambda x: x['count'], reverse=True)

        # 풀이전략 트리뷰 채우기
        if strategy_list:
            for item in strategy_list:
                self.strategy_tree.insert('', END, values=(
                    item['content'],
                    item['count'],
                    item['units'],
                    item['exams']
                ))
        else:
            self.strategy_tree.insert('', END, values=(
                '데이터 없음', '-', '-', '-'
            ))

        # 키워드만 정답률에 따른 색상 태그 설정
        self.keyword_tree.tag_configure('low', background='#ffcccc', foreground='#000000')  # 빨강 배경 + 검은 텍스트
        self.keyword_tree.tag_configure('medium', background='#ffffcc', foreground='#000000')  # 노랑 배경 + 검은 텍스트
        self.keyword_tree.tag_configure('high', background='#ccffcc', foreground='#000000')  # 초록 배경 + 검은 텍스트

    def on_closing(self):
        """창 닫기 이벤트 처리"""
        try:
            # matplotlib 차트 정리
            plt.close('all')

            # 데이터베이스 연결 종료
            if self.db and self.db.conn:
                self.db.close()
                print("[OK] 데이터베이스 연결 종료")  # 이모지 제거
        except Exception as e:
            print(f"[WARNING] 종료 중 오류: {e}")  # 이모지 제거
        finally:
            # 창 닫기
            self.root.quit()  # 이벤트 루프 종료
            self.root.destroy()  # 창 파괴
            sys.exit(0)  # 프로그램 완전 종료

    def generate_word_report(self):
        """Word 문서 보고서 생성"""
        # 학생이 선택되었는지 확인
        if not self.current_student_id:
            messagebox.showwarning("경고", "먼저 학생을 선택하세요.")
            return

        # 날짜 확인
        start_date = self.start_date_var.get().strip()
        end_date = self.end_date_var.get().strip()

        if not start_date or not end_date:
            messagebox.showwarning("경고", "시작일과 종료일을 입력하세요.")
            return

        try:
            # student_report_pdf_generator 임포트
            try:
                from student_report_pdf_generator import StudentReportGenerator
            except ImportError:
                # 현재 디렉토리 기준으로 임포트 시도
                current_dir = Path(__file__).parent
                sys.path.insert(0, str(current_dir))
                from student_report_pdf_generator import StudentReportGenerator

            # 데이터베이스 경로 - module/data/database/ 경로 사용
            current_file = Path(__file__).resolve()  # module/modules/student_report.py
            modules_dir = current_file.parent  # module/modules/
            project_root = modules_dir.parent  # module/
            db_path = project_root / "data" / "database" / "class_management.db"

            # AI 설정 적용
            enable_ai = self.ai_settings.get('enabled', False)
            api_key = self.ai_settings.get('api_key', '')

            # AI가 활성화되어 있는데 API 키가 없으면 경고
            if enable_ai and not api_key:
                result = messagebox.askyesno(
                    "AI 설정 확인",
                    "AI 코멘트가 활성화되어 있지만 API 키가 설정되지 않았습니다.\n\n"
                    "AI 없이 보고서를 생성하시겠습니까?"
                )
                if not result:
                    return
                enable_ai = False

            # 보고서 생성
            generator = StudentReportGenerator(
                db_path=str(db_path),
                enable_ai_comments=enable_ai,
                api_key=api_key if enable_ai else None
            )

            # 생성 안내 메시지
            ai_msg = " (AI 코멘트 포함)" if enable_ai else ""
            messagebox.showinfo("알림", f"문서를 생성 중입니다{ai_msg}...\n잠시만 기다려주세요.")

            output_path = generator.generate_report(
                student_id=self.current_student_id,
                start_date=start_date,
                end_date=end_date
            )

            generator.close()

            # 성공 메시지 및 파일 열기 옵션
            result = messagebox.askyesno(
                "완료",
                f"보고서가 생성되었습니다!{ai_msg}\n\n{output_path}\n\n파일을 열어보시겠습니까?"
            )

            if result:
                # 파일 열기 (OS별 처리)
                import platform
                if platform.system() == 'Windows':
                    os.startfile(output_path)
                elif platform.system() == 'Darwin':  # macOS
                    os.system(f'open "{output_path}"')
                else:  # Linux
                    os.system(f'xdg-open "{output_path}"')

        except Exception as e:
            messagebox.showerror("오류", f"문서 생성 중 오류가 발생했습니다:\n\n{str(e)}")
            print(f"[ERROR] 오류 상세: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()

    # ==================== AI 설정 관련 메서드 ====================

    def load_ai_settings(self):
        """AI 설정 로드"""
        try:
            if self.ai_config_path.exists():
                with open(self.ai_config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                # 기본 설정 반환
                return {
                    'enabled': False,
                    'api_key': ''
                }
        except Exception as e:
            print(f"[WARNING] AI 설정 로드 실패: {e}")  # 이모지 제거
            return {
                'enabled': False,
                'api_key': ''
            }

    def save_ai_settings(self, settings):
        """AI 설정 저장"""
        try:
            # config 디렉토리 생성
            self.ai_config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.ai_config_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            print(f"[WARNING] AI 설정 저장 실패: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"설정 저장에 실패했습니다:\n{e}")
            return False

    def _get_ai_status_text(self):
        """AI 상태 텍스트 반환"""
        if self.ai_settings.get('enabled', False):
            if self.ai_settings.get('api_key', ''):
                return "✅ AI 활성화"
            else:
                return "⚠️ API 키 필요"
        else:
            return "❌ AI 비활성화"

    def open_ai_settings(self):
        """AI 설정 다이얼로그 열기"""
        # 다이얼로그 창 생성
        dialog = tk.Toplevel(self.root)
        dialog.title("🤖 AI 코멘트 설정")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"600x400+{x}+{y}")

        # 메인 프레임
        main_frame = tb.Frame(dialog, padding=20)
        main_frame.pack(fill=BOTH, expand=True)

        # 제목
        title_label = tb.Label(
            main_frame,
            text="AI 코멘트 생성 설정",
            font=("맑은 고딕", 14, "bold")
        )
        title_label.pack(pady=(0, 15))

        # 설명
        desc_label = tb.Label(
            main_frame,
            text="Claude AI를 사용하여 학생 보고서에 자동으로 종합평가, 강점분석, 개선영역, 학습제언을 추가합니다.",
            font=("맑은 고딕", 9),
            wraplength=550,
            justify=LEFT
        )
        desc_label.pack(pady=(0, 15))

        # AI 활성화 체크박스
        enable_var = tk.BooleanVar(value=self.ai_settings.get('enabled', False))
        enable_check = tb.Checkbutton(
            main_frame,
            text="AI 코멘트 생성 활성화",
            variable=enable_var,
            bootstyle="success-round-toggle"
        )
        enable_check.pack(anchor=W, pady=(0, 15))

        # API 키 입력 프레임
        api_frame = tb.LabelFrame(main_frame, text="Anthropic API 키", padding=10)
        api_frame.pack(fill=X, pady=(0, 15))

        # API 키 설명
        api_desc = tb.Label(
            api_frame,
            text="• API 키는 https://console.anthropic.com/ 에서 발급받을 수 있습니다.\n"
                 "• 학생 1명당 약 ₩50-100 정도의 비용이 발생합니다.",
            font=("맑은 고딕", 8),
            foreground="gray",
            justify=LEFT
        )
        api_desc.pack(anchor=W, pady=(0, 10))

        # API 키 입력
        api_key_var = tk.StringVar(value=self.ai_settings.get('api_key', ''))

        key_input_frame = tb.Frame(api_frame)
        key_input_frame.pack(fill=X)

        tb.Label(key_input_frame, text="API 키:", width=8).pack(side=LEFT)

        api_key_entry = tb.Entry(
            key_input_frame,
            textvariable=api_key_var,
            font=("맑은 고딕", 10),
            show="*"  # 비밀번호처럼 표시
        )
        api_key_entry.pack(side=LEFT, fill=X, expand=True, padx=(5, 5))

        # 표시/숨김 토글 버튼
        show_key_var = tk.BooleanVar(value=False)

        def toggle_key_visibility():
            if show_key_var.get():
                api_key_entry.config(show="")
                toggle_btn.config(text="🙈")
            else:
                api_key_entry.config(show="*")
                toggle_btn.config(text="👁️")

        toggle_btn = tb.Button(
            key_input_frame,
            text="👁️",
            command=toggle_key_visibility,
            width=3,
            bootstyle="info"
        )
        toggle_btn.pack(side=LEFT)

        # 비용 정보
        cost_frame = tb.LabelFrame(main_frame, text="💰 예상 비용", padding=10)
        cost_frame.pack(fill=X, pady=(0, 15))

        cost_info = tb.Label(
            cost_frame,
            text="• 사용 모델: Claude 3.5 Haiku (비용 최적화)\n"
                 "• 학생 1명: 약 ₩50-100\n"
                 "• 학급 30명: 약 ₩1,500-3,000",
            font=("맑은 고딕", 9),
            justify=LEFT
        )
        cost_info.pack(anchor=W)

        # 버튼 프레임
        button_frame = tb.Frame(main_frame)
        button_frame.pack(side=BOTTOM, fill=X, pady=(10, 0))

        def save_and_close():
            """설정 저장 및 창 닫기"""
            new_settings = {
                'enabled': enable_var.get(),
                'api_key': api_key_var.get().strip()
            }

            # 저장
            if self.save_ai_settings(new_settings):
                self.ai_settings = new_settings
                self.ai_status_label.config(text=self._get_ai_status_text())
                messagebox.showinfo("완료", "AI 설정이 저장되었습니다.", parent=dialog)
                dialog.destroy()

        def test_api_key():
            """API 키 테스트"""
            api_key = api_key_var.get().strip()
            if not api_key:
                messagebox.showwarning("경고", "API 키를 입력하세요.", parent=dialog)
                return

            try:
                # anthropic 라이브러리 확인
                try:
                    import anthropic
                except ImportError:
                    messagebox.showerror(
                        "오류",
                        "anthropic 라이브러리가 설치되지 않았습니다.\n\n"
                        "설치: pip install anthropic",
                        parent=dialog
                    )
                    return

                # API 키 테스트
                messagebox.showinfo("테스트 중", "API 키를 테스트하는 중입니다...\n잠시만 기다려주세요.", parent=dialog)

                client = anthropic.Anthropic(api_key=api_key)

                # 간단한 테스트 요청
                message = client.messages.create(
                    model="claude-3-5-haiku-20241022",
                    max_tokens=100,
                    messages=[
                        {"role": "user", "content": "안녕하세요. 테스트입니다."}
                    ]
                )

                messagebox.showinfo(
                    "성공",
                    "✅ API 키가 정상적으로 작동합니다!\n\n"
                    f"응답: {message.content[0].text[:50]}...",
                    parent=dialog
                )

            except Exception as e:
                messagebox.showerror(
                    "오류",
                    f"❌ API 키 테스트에 실패했습니다:\n\n{str(e)}",
                    parent=dialog
                )

        # 버튼들
        tb.Button(
            button_frame,
            text="💾 저장",
            command=save_and_close,
            bootstyle="success",
            width=10
        ).pack(side=RIGHT, padx=(5, 0))

        tb.Button(
            button_frame,
            text="❌ 취소",
            command=dialog.destroy,
            bootstyle="secondary",
            width=10
        ).pack(side=RIGHT, padx=(5, 0))

        tb.Button(
            button_frame,
            text="🧪 API 키 테스트",
            command=test_api_key,
            bootstyle="info",
            width=15
        ).pack(side=LEFT)


def main():
    root = tb.Window(themename="minty")
    app = StudentReportLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()