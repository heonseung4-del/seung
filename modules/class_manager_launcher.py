# -*- coding: utf-8 -*-
"""
수강 반 관리 런처
반 개설/수정/삭제 + 수업 일정 관리 + 학생 배정
"""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, filedialog
from datetime import datetime
import sys
from pathlib import Path

# 데이터베이스 매니저 import
sys.path.insert(0, str(Path(__file__).parent))
try:
    from database_manager import DatabaseManager

    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("[WARNING] database_manager.py를 찾을 수 없습니다!")  # 이모지 제거


class ClassManagerLauncher:
    """수강 반 관리 런처"""

    def __init__(self, root, standalone=True):
        self.root = root
        self.standalone = standalone

        if standalone:
            self.root.title("🎓 수강 반 관리 시스템")
            self.root.geometry("1400x800")

        if not DB_AVAILABLE:
            self.show_error()
            return

        # 데이터베이스 연결
        self.db = DatabaseManager()
        self.db.connect()
        self.db.initialize_database()
        self.db.initialize_class_tables()  # 반 관련 테이블 초기화

        # 선택된 반 ID
        self.selected_class_id = None

        # 요일 정보
        self.days_of_week = {
            0: "월요일", 1: "화요일", 2: "수요일", 3: "목요일",
            4: "금요일", 5: "토요일", 6: "일요일"
        }

        # 요일별 체크박스 변수
        self.day_vars = {}
        self.start_time_vars = {}
        self.end_time_vars = {}

        # 학생 추가 검색 변수
        self.add_name_var = None
        self.add_grade_var = None
        self.add_school_var = None

        # 체크박스 상태 관리
        self.student_checked = {}  # {student_id: bool}

        self.create_widgets()
        self.load_initial_data()

    def show_error(self):
        """DB 오류 표시"""
        error_label = tb.Label(
            self.root,
            text="❌ 데이터베이스 모듈을 찾을 수 없습니다",
            font=("맑은 고딕", 16),
            bootstyle="danger"
        )
        error_label.pack(expand=True)

    def create_widgets(self):
        """UI 생성"""
        # 전체 컨테이너
        container = tb.Frame(self.root)
        container.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # === 상단: 제목 & 통계 ===
        top_frame = tb.Frame(container)
        top_frame.pack(fill=X, pady=(0, 10))

        title = tb.Label(
            top_frame,
            text="🎓 수강 반 관리",
            font=("맑은 고딕", 18, "bold")
        )
        title.pack(side=LEFT)

        self.stats_label = tb.Label(
            top_frame,
            text="총 0개 반",
            font=("맑은 고딕", 11),
            bootstyle="info"
        )
        self.stats_label.pack(side=RIGHT, padx=10)

        # === 메인 영역: PanedWindow (3분할) ===
        paned_window = tb.PanedWindow(container, orient=HORIZONTAL)
        paned_window.pack(fill=BOTH, expand=True)

        # 좌측: 반 목록
        left_frame = tb.Frame(paned_window)
        paned_window.add(left_frame, weight=2)

        # 중앙: 반 정보 및 일정
        middle_frame = tb.Frame(paned_window)
        paned_window.add(middle_frame, weight=3)

        # 우측: 학생 관리
        right_frame = tb.Frame(paned_window)
        paned_window.add(right_frame, weight=3)

        self.create_class_list_section(left_frame)
        self.create_class_detail_section(middle_frame)
        self.create_student_section(right_frame)

    def create_class_list_section(self, parent):
        """반 목록 섹션"""
        # 타이틀
        title_frame = tb.Frame(parent)
        title_frame.pack(fill=X, pady=(0, 10))

        tb.Label(
            title_frame,
            text="📚 반 목록",
            font=("맑은 고딕", 12, "bold")
        ).pack(side=LEFT)

        # 검색
        search_frame = tb.Frame(parent)
        search_frame.pack(fill=X, pady=(0, 10))

        tb.Label(search_frame, text="🔍", font=("맑은 고딕", 10)).pack(side=LEFT, padx=(0, 5))

        self.class_search_var = tb.StringVar()
        search_entry = tb.Entry(
            search_frame,
            textvariable=self.class_search_var,
            font=("맑은 고딕", 9)
        )
        search_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        search_entry.bind('<KeyRelease>', lambda e: self.search_classes())

        tb.Button(
            search_frame,
            text="전체",
            bootstyle="info",
            command=self.refresh_class_list,
            width=6
        ).pack(side=LEFT)

        # 반 목록 (Treeview)
        list_frame = tb.Frame(parent)
        list_frame.pack(fill=BOTH, expand=True)

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('name', 'students', 'schedules')
        style = tb.Style()
        style.configure("Treeview",
                        font=("맑은 고딕", 10),
                        rowheight=40,
                        padding=[0, 5, 0, 5])
        style.configure("Treeview.Heading",
                        font=("맑은 고딕", 11, "bold"),
                        padding=[0, 5, 0, 5])

        self.class_tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            selectmode='browse',
            bootstyle="info"
        )

        self.class_tree.heading('name', text='반 이름')
        self.class_tree.heading('students', text='학생수')
        self.class_tree.heading('schedules', text='수업')

        self.class_tree.column('name', width=200, anchor=W)
        self.class_tree.column('students', width=80, anchor=CENTER)
        self.class_tree.column('schedules', width=80, anchor=CENTER)

        self.class_tree.configure(height=14)

        self.class_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.class_tree.yview)

        # 더블클릭 이벤트
        self.class_tree.bind('<Double-1>', lambda e: self.load_class_detail())

        # 버튼들
        btn_frame = tb.Frame(parent)
        btn_frame.pack(fill=X, pady=(10, 0))

        tb.Button(
            btn_frame,
            text="🗑️ 반 삭제",
            bootstyle="danger",
            command=self.delete_class,
            width=15
        ).pack(fill=X)

    def create_class_detail_section(self, parent):
        """반 정보 입력/수정 섹션"""
        # 타이틀
        title_frame = tb.Frame(parent, bootstyle="primary")
        title_frame.pack(fill=X, pady=(0, 10))

        self.detail_title = tb.Label(
            title_frame,
            text="➕ 새 반 개설",
            font=("맑은 고딕", 12, "bold"),
            bootstyle="inverse-primary"
        )
        self.detail_title.pack(pady=8)

        # 스크롤 가능한 영역
        canvas = tb.Canvas(parent)
        scrollbar = tb.Scrollbar(parent, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = tb.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor=NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # === 반 기본 정보 ===
        info_frame = tb.LabelFrame(
            scrollable_frame,
            text="📋 반 기본 정보",
            padding=10
        )
        info_frame.pack(fill=X, padx=10, pady=(0, 10))

        # 반 이름
        name_frame = tb.Frame(info_frame)
        name_frame.pack(fill=X, pady=5)
        tb.Label(name_frame, text="반 이름 *", width=12, anchor=W).pack(side=LEFT)
        self.class_name_var = tb.StringVar()
        tb.Entry(name_frame, textvariable=self.class_name_var, font=("맑은 고딕", 10)).pack(
            side=LEFT, fill=X, expand=True
        )

        # 반 설명
        desc_frame = tb.Frame(info_frame)
        desc_frame.pack(fill=X, pady=5)
        tb.Label(desc_frame, text="반 설명", width=12, anchor=W).pack(side=LEFT)
        self.class_desc_var = tb.StringVar()
        tb.Entry(desc_frame, textvariable=self.class_desc_var, font=("맑은 고딕", 10)).pack(
            side=LEFT, fill=X, expand=True
        )

        # 교재
        textbook_frame = tb.Frame(info_frame)
        textbook_frame.pack(fill=X, pady=5)
        tb.Label(textbook_frame, text="교재", width=12, anchor=W).pack(side=LEFT)
        self.class_textbook_var = tb.StringVar()
        tb.Entry(textbook_frame, textvariable=self.class_textbook_var, font=("맑은 고딕", 10)).pack(
            side=LEFT, fill=X, expand=True
        )

        # 수업 자료
        materials_frame = tb.Frame(info_frame)
        materials_frame.pack(fill=X, pady=5)
        tb.Label(materials_frame, text="수업 자료", width=12, anchor=W).pack(side=LEFT)
        self.class_materials_var = tb.StringVar()
        tb.Entry(materials_frame, textvariable=self.class_materials_var, font=("맑은 고딕", 10)).pack(
            side=LEFT, fill=X, expand=True
        )

        # === 수업 일정 ===
        schedule_frame = tb.LabelFrame(
            scrollable_frame,
            text="📅 수업 일정",
            padding=10
        )
        schedule_frame.pack(fill=X, padx=10, pady=(0, 10))

        # 각 요일별 입력
        for day_num, day_name in self.days_of_week.items():
            day_frame = tb.Frame(schedule_frame)
            day_frame.pack(fill=X, pady=3)

            # 체크박스
            self.day_vars[day_num] = tb.BooleanVar(value=False)
            check = tb.Checkbutton(
                day_frame,
                text=day_name,
                variable=self.day_vars[day_num],
                bootstyle="primary-round-toggle",
                width=8
            )
            check.pack(side=LEFT, padx=(0, 10))

            # 시작 시간
            tb.Label(day_frame, text="시작:", font=("맑은 고딕", 9)).pack(side=LEFT, padx=(0, 5))
            self.start_time_vars[day_num] = tb.StringVar(value="14:00")
            start_entry = tb.Entry(
                day_frame,
                textvariable=self.start_time_vars[day_num],
                width=8,
                font=("맑은 고딕", 9)
            )
            start_entry.pack(side=LEFT, padx=(0, 10))

            # 종료 시간
            tb.Label(day_frame, text="종료:", font=("맑은 고딕", 9)).pack(side=LEFT, padx=(0, 5))
            self.end_time_vars[day_num] = tb.StringVar(value="16:00")
            end_entry = tb.Entry(
                day_frame,
                textvariable=self.end_time_vars[day_num],
                width=8,
                font=("맑은 고딕", 9)
            )
            end_entry.pack(side=LEFT)

        # === 메모 ===
        memo_frame = tb.LabelFrame(
            scrollable_frame,
            text="📝 메모",
            padding=10
        )
        memo_frame.pack(fill=BOTH, expand=True, padx=10, pady=(0, 10))

        self.class_memo_text = tb.Text(
            memo_frame,
            height=6,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        self.class_memo_text.pack(fill=BOTH, expand=True)

        # === 버튼들 ===
        button_frame = tb.Frame(scrollable_frame)
        button_frame.pack(fill=X, padx=10, pady=(0, 10))

        tb.Button(
            button_frame,
            text="➕ 반 개설",
            bootstyle="success",
            command=self.add_class,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="💾 저장",
            bootstyle="success",
            command=self.update_class,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="🔄 초기화",
            bootstyle="info",
            command=self.clear_class_form,
            width=15
        ).pack(side=LEFT, padx=5)

    def create_student_section(self, parent):
        """학생 관리 섹션"""
        # 타이틀
        title_frame = tb.Frame(parent)
        title_frame.pack(fill=X, pady=(0, 10))

        tb.Label(
            title_frame,
            text="👥 반 학생 관리",
            font=("맑은 고딕", 12, "bold")
        ).pack(side=LEFT)

        self.student_count_label = tb.Label(
            title_frame,
            text="0명",
            font=("맑은 고딕", 10),
            bootstyle="info"
        )
        self.student_count_label.pack(side=RIGHT)

        # === 현재 반 학생 목록 ===
        current_frame = tb.LabelFrame(
            parent,
            text="📌 현재 수강 학생",
            padding=10
        )
        current_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        # 간단 검색
        search_frame = tb.Frame(current_frame)
        search_frame.pack(fill=X, pady=(0, 5))

        tb.Label(search_frame, text="검색:", font=("맑은 고딕", 9)).pack(side=LEFT, padx=(0, 5))
        self.student_search_var = tb.StringVar()
        tb.Entry(
            search_frame,
            textvariable=self.student_search_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.student_search_var.trace('w', lambda *args: self.filter_current_students())

        # 학생 목록
        list_frame = tb.Frame(current_frame)
        list_frame.pack(fill=BOTH, expand=True, pady=(5, 0))

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('name', 'grade', 'school', 'days')
        self.current_student_tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            selectmode='extended',
            bootstyle="success"
        )

        self.current_student_tree.heading('name', text='이름')
        self.current_student_tree.heading('grade', text='학년')
        self.current_student_tree.heading('school', text='학교')
        self.current_student_tree.heading('days', text='수강요일')

        self.current_student_tree.column('name', width=70, anchor=CENTER)
        self.current_student_tree.column('grade', width=40, anchor=CENTER)
        self.current_student_tree.column('school', width=80, anchor=CENTER)
        self.current_student_tree.column('days', width=60, anchor=CENTER)

        self.current_student_tree.configure(height=10)

        self.current_student_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.current_student_tree.yview)

        # 제거 버튼
        btn_frame = tb.Frame(current_frame)
        btn_frame.pack(pady=(5, 0), fill=X)

        tb.Button(
            btn_frame,
            text="➖ 선택 학생 제거",
            bootstyle="danger",
            command=self.remove_students_from_class,
            width=15
        ).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        tb.Button(
            btn_frame,
            text="📅 수강 요일 수정",
            bootstyle="info",
            command=self.edit_student_days,
            width=15
        ).pack(side=LEFT, fill=X, expand=True)

        # === 학생 추가 ===
        add_frame = tb.LabelFrame(
            parent,
            text="➕ 학생 추가",
            padding=10
        )
        add_frame.pack(fill=BOTH, expand=True)

        # 복합 검색 필터
        filter_title = tb.Frame(add_frame)
        filter_title.pack(fill=X, pady=(0, 5))

        tb.Label(
            filter_title,
            text="🔍 학생 검색",
            font=("맑은 고딕", 10, "bold")
        ).pack(side=LEFT)

        tb.Button(
            filter_title,
            text="🔄",
            bootstyle="info",
            command=self.clear_student_filters,
            width=3
        ).pack(side=RIGHT)

        # 검색 필터 (학년, 이름, 학교)
        filter_row = tb.Frame(add_frame)
        filter_row.pack(fill=X, pady=(0, 5))

        # 이름
        name_filter_frame = tb.Frame(filter_row)
        name_filter_frame.pack(side=LEFT, fill=X, expand=True, padx=(0, 3))
        tb.Label(
            name_filter_frame,
            text="이름",
            font=("맑은 고딕", 8),
            width=5,
            anchor=W
        ).pack(side=LEFT)
        self.add_name_var = tb.StringVar()
        tb.Entry(
            name_filter_frame,
            textvariable=self.add_name_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.add_name_var.trace('w', lambda *args: self.filter_available_students())

        # 학년
        grade_filter_frame = tb.Frame(filter_row)
        grade_filter_frame.pack(side=LEFT, fill=X, expand=True, padx=(0, 3))
        tb.Label(
            grade_filter_frame,
            text="학년",
            font=("맑은 고딕", 8),
            width=5,
            anchor=W
        ).pack(side=LEFT)
        self.add_grade_var = tb.StringVar()
        tb.Entry(
            grade_filter_frame,
            textvariable=self.add_grade_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.add_grade_var.trace('w', lambda *args: self.filter_available_students())

        # 학교
        school_filter_frame = tb.Frame(filter_row)
        school_filter_frame.pack(side=LEFT, fill=X, expand=True)
        tb.Label(
            school_filter_frame,
            text="학교",
            font=("맑은 고딕", 8),
            width=5,
            anchor=W
        ).pack(side=LEFT)
        self.add_school_var = tb.StringVar()
        tb.Entry(
            school_filter_frame,
            textvariable=self.add_school_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.add_school_var.trace('w', lambda *args: self.filter_available_students())

        # 검색 결과 개수
        self.available_count_label = tb.Label(
            add_frame,
            text="전체 0명",
            font=("맑은 고딕", 8),
            bootstyle="secondary"
        )
        self.available_count_label.pack(fill=X, pady=(0, 5))

        # 추가 가능한 학생 목록
        list_frame2 = tb.Frame(add_frame)
        list_frame2.pack(fill=BOTH, expand=True, pady=(0, 5))

        scrollbar2 = tb.Scrollbar(list_frame2)
        scrollbar2.pack(side=RIGHT, fill=Y)

        columns = ('check', 'name', 'grade', 'school')
        self.available_student_tree = tb.Treeview(
            list_frame2,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar2.set,
            selectmode='browse',
            bootstyle="info"
        )

        self.available_student_tree.heading('check', text='✓')
        self.available_student_tree.heading('name', text='이름')
        self.available_student_tree.heading('grade', text='학년')
        self.available_student_tree.heading('school', text='학교')

        self.available_student_tree.column('check', width=30, anchor=CENTER)
        self.available_student_tree.column('name', width=70, anchor=CENTER)
        self.available_student_tree.column('grade', width=50, anchor=CENTER)
        self.available_student_tree.column('school', width=100, anchor=CENTER)

        self.available_student_tree.configure(height=8)

        self.available_student_tree.pack(fill=BOTH, expand=True)
        scrollbar2.config(command=self.available_student_tree.yview)

        # 체크박스 토글 이벤트
        self.available_student_tree.bind('<Button-1>', self.on_student_click)

        # 버튼 프레임
        add_btn_frame = tb.Frame(add_frame)
        add_btn_frame.pack(pady=(5, 0), fill=X)

        # 전체 선택/해제 버튼
        select_btn_frame = tb.Frame(add_btn_frame)
        select_btn_frame.pack(fill=X, pady=(0, 5))

        tb.Button(
            select_btn_frame,
            text="☑ 전체 선택",
            bootstyle="info",
            command=self.check_all_students,
            width=15
        ).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        tb.Button(
            select_btn_frame,
            text="☐ 전체 해제",
            bootstyle="info",
            command=self.uncheck_all_students,
            width=15
        ).pack(side=LEFT, fill=X, expand=True)

        # 추가 버튼 (2개)
        action_btn_frame = tb.Frame(add_btn_frame)
        action_btn_frame.pack(fill=X)

        tb.Button(
            action_btn_frame,
            text="➕ 체크한 학생 추가 (요일 선택)",
            bootstyle="success",
            command=self.add_checked_students_to_class,
            width=25
        ).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        tb.Button(
            action_btn_frame,
            text="⚡ 일괄 추가 (전체 요일)",
            bootstyle="success",
            command=self.bulk_add_checked_students_to_class,
            width=20
        ).pack(side=LEFT, fill=X, expand=True)

    # ===== 반 관리 함수들 =====

    def load_initial_data(self):
        """초기 데이터 로드"""
        self.refresh_class_list()

    def refresh_class_list(self):
        """반 목록 새로고침"""
        self.class_search_var.set("")

        for item in self.class_tree.get_children():
            self.class_tree.delete(item)

        classes = self.db.get_all_classes()

        for cls in classes:
            self.class_tree.insert('', END, iid=cls['id'], values=(
                cls['name'],
                cls['student_count'],
                f"{cls['schedule_count']}회"
            ))

        self.stats_label.config(text=f"총 {len(classes)}개 반")

    def search_classes(self):
        """반 검색"""
        keyword = self.class_search_var.get().strip()

        for item in self.class_tree.get_children():
            self.class_tree.delete(item)

        if not keyword:
            self.refresh_class_list()
            return

        classes = self.db.search_classes(keyword)

        for cls in classes:
            self.class_tree.insert('', END, iid=cls['id'], values=(
                cls['name'],
                cls['student_count'],
                "수업 있음" if cls.get('schedule_count', 0) > 0 else "-"
            ))

    def load_class_detail(self):
        """선택된 반 정보 로드"""
        selected = self.class_tree.selection()
        if not selected:
            return

        class_id = int(selected[0])
        class_info = self.db.get_class_by_id(class_id)

        if not class_info:
            return

        self.selected_class_id = class_id

        # 기본 정보
        self.class_name_var.set(class_info['name'] or '')
        self.class_desc_var.set(class_info['description'] or '')
        self.class_textbook_var.set(class_info['textbook'] or '')
        self.class_materials_var.set(class_info['materials'] or '')

        # 메모
        self.class_memo_text.delete(1.0, END)
        if class_info['memo']:
            self.class_memo_text.insert(1.0, class_info['memo'])

        # 수업 일정 초기화
        for day_num in self.days_of_week.keys():
            self.day_vars[day_num].set(False)
            self.start_time_vars[day_num].set("14:00")
            self.end_time_vars[day_num].set("16:00")

        # 수업 일정 로드
        schedules = self.db.get_class_schedules(class_id)
        for schedule in schedules:
            day_num = schedule['day_of_week']
            self.day_vars[day_num].set(True)
            self.start_time_vars[day_num].set(schedule['start_time'])
            self.end_time_vars[day_num].set(schedule['end_time'])

        # 타이틀 변경
        self.detail_title.config(text=f"✏️ {class_info['name']} 반 정보")

        # 학생 목록 로드
        self.load_class_students()

    def add_class(self):
        """반 추가"""
        name = self.class_name_var.get().strip()

        if not name:
            messagebox.showwarning("경고", "반 이름은 필수 입력 항목입니다!")
            return

        try:
            # 반 추가
            class_id = self.db.add_class(
                name=name,
                description=self.class_desc_var.get().strip() or None,
                textbook=self.class_textbook_var.get().strip() or None,
                materials=self.class_materials_var.get().strip() or None,
                memo=self.class_memo_text.get(1.0, END).strip() or None
            )

            # 수업 일정 추가
            for day_num, day_var in self.day_vars.items():
                if day_var.get():
                    start_time = self.start_time_vars[day_num].get()
                    end_time = self.end_time_vars[day_num].get()
                    self.db.add_class_schedule(class_id, day_num, start_time, end_time)

            messagebox.showinfo("성공", f"✅ {name} 반이 개설되었습니다!")
            self.clear_class_form()
            self.refresh_class_list()

        except Exception as e:
            messagebox.showerror("오류", f"반 개설 실패:\n{e}")

    def update_class(self):
        """반 정보 수정"""
        if not self.selected_class_id:
            messagebox.showwarning("경고", "수정할 반을 선택해주세요!")
            return

        name = self.class_name_var.get().strip()
        if not name:
            messagebox.showwarning("경고", "반 이름은 필수 입력 항목입니다!")
            return

        try:
            # 반 정보 수정
            self.db.update_class(
                self.selected_class_id,
                name=name,
                description=self.class_desc_var.get().strip() or None,
                textbook=self.class_textbook_var.get().strip() or None,
                materials=self.class_materials_var.get().strip() or None,
                memo=self.class_memo_text.get(1.0, END).strip() or None
            )

            # 기존 일정 삭제
            for day_num in self.days_of_week.keys():
                self.db.delete_class_schedule(self.selected_class_id, day_num)

            # 새 일정 추가
            for day_num, day_var in self.day_vars.items():
                if day_var.get():
                    start_time = self.start_time_vars[day_num].get()
                    end_time = self.end_time_vars[day_num].get()
                    self.db.add_class_schedule(self.selected_class_id, day_num, start_time, end_time)

            messagebox.showinfo("성공", f"✅ {name} 반 정보가 수정되었습니다!")
            self.refresh_class_list()

        except Exception as e:
            messagebox.showerror("오류", f"반 수정 실패:\n{e}")

    def delete_class(self):
        """반 삭제"""
        selected = self.class_tree.selection()
        if not selected:
            messagebox.showwarning("경고", "삭제할 반을 선택해주세요!")
            return

        class_id = int(selected[0])
        class_info = self.db.get_class_by_id(class_id)

        result = messagebox.askyesno(
            "확인",
            f"정말 '{class_info['name']}' 반을 삭제하시겠습니까?\n(학생 배정 정보도 함께 삭제됩니다)"
        )

        if result:
            try:
                self.db.delete_class(class_id)
                messagebox.showinfo("성공", f"✅ {class_info['name']} 반이 삭제되었습니다.")
                self.clear_class_form()
                self.refresh_class_list()

            except Exception as e:
                messagebox.showerror("오류", f"삭제 실패:\n{e}")

    def clear_class_form(self):
        """반 폼 초기화"""
        self.selected_class_id = None
        self.class_name_var.set('')
        self.class_desc_var.set('')
        self.class_textbook_var.set('')
        self.class_materials_var.set('')
        self.class_memo_text.delete(1.0, END)

        for day_num in self.days_of_week.keys():
            self.day_vars[day_num].set(False)
            self.start_time_vars[day_num].set("14:00")
            self.end_time_vars[day_num].set("16:00")

        self.detail_title.config(text="➕ 새 반 개설")

        # 학생 목록 초기화
        for item in self.current_student_tree.get_children():
            self.current_student_tree.delete(item)
        for item in self.available_student_tree.get_children():
            self.available_student_tree.delete(item)
        self.student_count_label.config(text="0명")

        # 체크박스 상태 초기화
        self.student_checked.clear()

        # 학생 검색 필터 초기화
        if hasattr(self, 'add_name_var') and self.add_name_var:
            self.add_name_var.set('')
            self.add_grade_var.set('')
            self.add_school_var.set('')
        if hasattr(self, 'student_search_var') and self.student_search_var:
            self.student_search_var.set('')
        if hasattr(self, 'available_count_label'):
            self.available_count_label.config(text="전체 0명")

    # ===== 학생 관리 함수들 =====

    def load_class_students(self, keep_filters=False):
        """
        반 학생 목록 로드

        Args:
            keep_filters: True면 검색 필터 유지, False면 초기화
        """
        if not self.selected_class_id:
            return

        # 검색 필터 초기화 (keep_filters가 False일 때만)
        if not keep_filters:
            if hasattr(self, 'student_search_var') and self.student_search_var:
                self.student_search_var.set('')
            if hasattr(self, 'add_name_var') and self.add_name_var:
                self.add_name_var.set('')
                self.add_grade_var.set('')
                self.add_school_var.set('')
            # 체크박스 상태도 초기화
            self.student_checked.clear()

        # 현재 학생 목록
        for item in self.current_student_tree.get_children():
            self.current_student_tree.delete(item)

        students = self.db.get_class_students(self.selected_class_id)
        for student in students:
            days_display = self.format_attending_days(student.get('attending_days'))

            self.current_student_tree.insert('', END, iid=student['id'], values=(
                student['name'],
                student['grade'] if student['grade'] else '',
                student['school'] if student['school'] else '',
                days_display
            ))

        self.student_count_label.config(text=f"{len(students)}명")

        # 추가 가능한 학생 목록 (필터링 함수 호출)
        self.filter_available_students()

    def filter_current_students(self):
        """현재 학생 필터링"""
        if not self.selected_class_id:
            return

        keyword = self.student_search_var.get().strip().lower()

        for item in self.current_student_tree.get_children():
            self.current_student_tree.delete(item)

        students = self.db.get_class_students(self.selected_class_id)

        for student in students:
            if not keyword or keyword in str(student['name']).lower() or keyword in str(student['school']).lower():
                days_display = self.format_attending_days(student.get('attending_days'))

                self.current_student_tree.insert('', END, iid=student['id'], values=(
                    student['name'],
                    student['grade'] if student['grade'] else '',
                    student['school'] if student['school'] else '',
                    days_display
                ))

    def remove_students_from_class(self):
        """반에서 학생 제거"""
        if not self.selected_class_id:
            messagebox.showwarning("경고", "반을 먼저 선택해주세요!")
            return

        selected = self.current_student_tree.selection()
        if not selected:
            messagebox.showwarning("경고", "제거할 학생을 선택해주세요!")
            return

        result = messagebox.askyesno(
            "확인",
            f"{len(selected)}명의 학생을 반에서 제거하시겠습니까?"
        )

        if result:
            try:
                for item_id in selected:
                    student_id = int(item_id)
                    self.db.remove_student_from_class(self.selected_class_id, student_id)

                messagebox.showinfo("성공", f"✅ {len(selected)}명의 학생이 제거되었습니다!")
                self.load_class_students(keep_filters=True)  # 필터 유지

            except Exception as e:
                messagebox.showerror("오류", f"학생 제거 실패:\n{e}")

    def clear_student_filters(self):
        """학생 검색 필터 초기화"""
        self.add_name_var.set("")
        self.add_grade_var.set("")
        self.add_school_var.set("")

    def filter_available_students(self):
        """추가 가능 학생 복합 필터링 (이름+학년+학교)"""
        if not self.selected_class_id:
            return

        # 검색 조건 가져오기
        name_filter = self.add_name_var.get().strip().lower()
        grade_filter = self.add_grade_var.get().strip().lower()
        school_filter = self.add_school_var.get().strip().lower()

        # 목록 초기화
        for item in self.available_student_tree.get_children():
            self.available_student_tree.delete(item)

        # 모든 추가 가능 학생 조회
        all_students = self.db.get_students_not_in_class(self.selected_class_id)

        # 필터링
        filtered_students = []
        for student in all_students:
            # 각 조건을 확인 (AND 조건)
            student_name = str(student['name'] if student['name'] else '').lower()
            student_grade = str(student['grade'] if student['grade'] else '').lower()
            student_school = str(student['school'] if student['school'] else '').lower()

            # 이름 필터
            if name_filter and name_filter not in student_name:
                continue

            # 학년 필터
            if grade_filter and grade_filter not in student_grade:
                continue

            # 학교 필터
            if school_filter and school_filter not in student_school:
                continue

            # 모든 조건을 통과한 학생
            filtered_students.append(student)

        # 결과 표시
        for student in filtered_students:
            student_id = student['id']
            # 체크박스 상태 확인
            is_checked = self.student_checked.get(student_id, False)
            check_mark = '☑' if is_checked else '☐'

            self.available_student_tree.insert('', END, iid=student_id, values=(
                check_mark,
                student['name'],
                student['grade'] if student['grade'] else '',
                student['school'] if student['school'] else ''
            ))

        # 검색 결과 개수 표시
        total_count = len(all_students)
        result_count = len(filtered_students)
        checked_count = sum(1 for sid in [s['id'] for s in filtered_students] if self.student_checked.get(sid, False))

        has_filter = any([name_filter, grade_filter, school_filter])

        if has_filter:
            self.available_count_label.config(
                text=f"검색 결과: {result_count}명 / 전체 {total_count}명 (✓ {checked_count}명)"
            )
        else:
            self.available_count_label.config(
                text=f"전체 {total_count}명 (✓ {checked_count}명)"
            )

    def on_student_click(self, event):
        """학생 목록 클릭 시 체크박스 토글"""
        region = self.available_student_tree.identify_region(event.x, event.y)
        if region != "cell":
            return

        # 클릭한 아이템 가져오기
        item = self.available_student_tree.identify_row(event.y)
        if not item:
            return

        column = self.available_student_tree.identify_column(event.x)

        # 체크박스 열(#1)을 클릭한 경우에만 토글
        if column == '#1':
            student_id = int(item)
            # 체크 상태 토글
            self.student_checked[student_id] = not self.student_checked.get(student_id, False)

            # 트리뷰 업데이트
            values = list(self.available_student_tree.item(item, 'values'))
            values[0] = '☑' if self.student_checked[student_id] else '☐'
            self.available_student_tree.item(item, values=values)

            # 체크된 개수 업데이트
            self.update_checked_count()

    def check_all_students(self):
        """현재 표시된 모든 학생 선택"""
        for item in self.available_student_tree.get_children():
            student_id = int(item)
            self.student_checked[student_id] = True

            values = list(self.available_student_tree.item(item, 'values'))
            values[0] = '☑'
            self.available_student_tree.item(item, values=values)

        self.update_checked_count()

    def uncheck_all_students(self):
        """현재 표시된 모든 학생 선택 해제"""
        for item in self.available_student_tree.get_children():
            student_id = int(item)
            self.student_checked[student_id] = False

            values = list(self.available_student_tree.item(item, 'values'))
            values[0] = '☐'
            self.available_student_tree.item(item, values=values)

        self.update_checked_count()

    def update_checked_count(self):
        """체크된 학생 수 업데이트"""
        if not self.selected_class_id:
            return

        all_students = self.db.get_students_not_in_class(self.selected_class_id)
        total_count = len(all_students)

        # 현재 표시된 학생들 중 체크된 수
        checked_count = 0
        for item in self.available_student_tree.get_children():
            student_id = int(item)
            if self.student_checked.get(student_id, False):
                checked_count += 1

        # 검색 필터 적용 여부 확인
        name_filter = self.add_name_var.get().strip()
        grade_filter = self.add_grade_var.get().strip()
        school_filter = self.add_school_var.get().strip()
        has_filter = any([name_filter, grade_filter, school_filter])

        result_count = len(self.available_student_tree.get_children())

        if has_filter:
            self.available_count_label.config(
                text=f"검색 결과: {result_count}명 / 전체 {total_count}명 (✓ {checked_count}명)"
            )
        else:
            self.available_count_label.config(
                text=f"전체 {total_count}명 (✓ {checked_count}명)"
            )

    def add_checked_students_to_class(self):
        """체크된 학생들을 반에 추가 (요일 선택 포함)"""
        if not self.selected_class_id:
            messagebox.showwarning("경고", "반을 먼저 선택해주세요!")
            return

        # 체크된 학생 ID 가져오기
        checked_students = [int(item) for item in self.available_student_tree.get_children()
                            if self.student_checked.get(int(item), False)]

        if not checked_students:
            messagebox.showwarning("경고", "추가할 학생을 체크해주세요!")
            return

        # 반의 수업 일정 조회
        schedules = self.db.get_class_schedules(self.selected_class_id)
        if not schedules:
            # 일정이 없으면 그냥 추가
            result = messagebox.askyesno(
                "확인",
                "이 반은 수업 일정이 설정되지 않았습니다.\n그래도 학생을 추가하시겠습니까?"
            )
            if result:
                try:
                    for student_id in checked_students:
                        self.db.add_student_to_class(self.selected_class_id, student_id, None)
                        # 체크 해제
                        self.student_checked[student_id] = False

                    messagebox.showinfo("성공", f"✅ {len(checked_students)}명의 학생이 추가되었습니다!")
                    self.load_class_students(keep_filters=True)  # 필터 유지
                except Exception as e:
                    messagebox.showerror("오류", f"학생 추가 실패:\n{e}")
            return

        # 수업 일정이 있으면 요일 선택 다이얼로그 표시
        available_days = [s['day_of_week'] for s in schedules]

        # 각 학생마다 요일 선택
        added_count = 0
        for student_id in checked_students:
            student = self.db.get_student_by_id(student_id)

            # 요일 선택 다이얼로그
            selected_days = self.show_day_selection_dialog(
                student['name'],
                available_days
            )

            if selected_days is None:  # 취소
                continue

            if not selected_days:  # 아무 요일도 선택 안함
                result = messagebox.askyesno(
                    "확인",
                    f"{student['name']} 학생의 수강 요일을 선택하지 않았습니다.\n그래도 추가하시겠습니까?"
                )
                if not result:
                    continue

            try:
                # 요일을 문자열로 변환 (예: [0, 6] -> "0,6")
                days_str = ','.join(map(str, selected_days)) if selected_days else None
                self.db.add_student_to_class(self.selected_class_id, student_id, days_str)
                added_count += 1
                # 체크 해제
                self.student_checked[student_id] = False
            except Exception as e:
                messagebox.showerror("오류", f"{student['name']} 추가 실패:\n{e}")

        if added_count > 0:
            messagebox.showinfo("성공", f"✅ {added_count}명의 학생이 추가되었습니다!")
            self.load_class_students(keep_filters=True)  # 필터 유지

    def bulk_add_checked_students_to_class(self):
        """
        체크된 학생들을 해당 반의 모든 요일을 수강하는 것으로 일괄 추가
        """
        if not self.selected_class_id:
            messagebox.showwarning("경고", "반을 먼저 선택해주세요!")
            return

        # 체크된 학생 ID 가져오기
        checked_students = [int(item) for item in self.available_student_tree.get_children()
                            if self.student_checked.get(int(item), False)]

        if not checked_students:
            messagebox.showwarning("경고", "추가할 학생을 체크해주세요!")
            return

        # 반의 수업 일정 조회
        schedules = self.db.get_class_schedules(self.selected_class_id)

        if not schedules:
            # 일정이 없으면 그냥 추가
            result = messagebox.askyesno(
                "확인",
                f"{len(checked_students)}명의 학생을 일괄 추가하시겠습니까?\n(수업 일정이 없으므로 요일 지정 없이 추가됩니다)"
            )
            if result:
                try:
                    for student_id in checked_students:
                        self.db.add_student_to_class(self.selected_class_id, student_id, None)
                        # 체크 해제
                        self.student_checked[student_id] = False

                    messagebox.showinfo("성공", f"✅ {len(checked_students)}명의 학생이 일괄 추가되었습니다!")
                    self.load_class_students(keep_filters=True)  # 필터 유지
                except Exception as e:
                    messagebox.showerror("오류", f"학생 일괄 추가 실패:\n{e}")
            return

        # 모든 수업 요일 가져오기
        all_days = sorted([s['day_of_week'] for s in schedules])
        days_str = ','.join(map(str, all_days))

        # 요일 표시
        day_names_short = {
            0: "월", 1: "화", 2: "수", 3: "목",
            4: "금", 5: "토", 6: "일"
        }
        days_display = ', '.join([day_names_short[d] for d in all_days])

        # 확인 메시지
        result = messagebox.askyesno(
            "일괄 추가 확인",
            f"{len(checked_students)}명의 학생을 일괄 추가하시겠습니까?\n\n"
            f"📅 수강 요일: {days_display}\n"
            f"(해당 반의 모든 수업 요일로 자동 배정됩니다)"
        )

        if result:
            try:
                added_count = 0
                for student_id in checked_students:
                    self.db.add_student_to_class(self.selected_class_id, student_id, days_str)
                    added_count += 1
                    # 체크 해제
                    self.student_checked[student_id] = False

                messagebox.showinfo("성공", f"✅ {added_count}명의 학생이 일괄 추가되었습니다!\n수강 요일: {days_display}")
                self.load_class_students(keep_filters=True)  # 필터 유지

            except Exception as e:
                messagebox.showerror("오류", f"학생 일괄 추가 실패:\n{e}")

    def add_students_to_class(self):
        """반에 학생 추가 (요일 선택 포함) - DEPRECATED, 체크박스 방식으로 대체됨"""
        pass

    def bulk_add_students_to_class(self):
        """
        선택한 학생들을 해당 반의 모든 요일을 수강하는 것으로 일괄 추가 - DEPRECATED, 체크박스 방식으로 대체됨
        """
        pass

    def show_day_selection_dialog(self, student_name, available_days):
        """
        요일 선택 다이얼로그 표시

        Args:
            student_name: 학생 이름
            available_days: 선택 가능한 요일 리스트 (예: [0, 6])

        Returns:
            선택된 요일 리스트 또는 None (취소)
        """
        dialog = tb.Toplevel(self.root)
        dialog.title(f"수강 요일 선택 - {student_name}")
        dialog.geometry("350x400")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        result = {'days': None}

        # 타이틀
        title_frame = tb.Frame(dialog, bootstyle="primary")
        title_frame.pack(fill=X, pady=(0, 15))

        tb.Label(
            title_frame,
            text=f"📅 {student_name} 학생",
            font=("맑은 고딕", 14, "bold"),
            bootstyle="inverse-primary"
        ).pack(pady=10)

        # 설명
        tb.Label(
            dialog,
            text="수강할 요일을 선택해주세요 (여러 개 선택 가능)",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(pady=(0, 10))

        # 요일 체크박스들
        day_vars = {}
        checkbox_frame = tb.Frame(dialog)
        checkbox_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)

        for day_num, day_name in self.days_of_week.items():
            day_frame = tb.Frame(checkbox_frame)
            day_frame.pack(fill=X, pady=5)

            day_vars[day_num] = tb.BooleanVar(value=False)

            # 해당 요일에 수업이 없으면 비활성화
            if day_num in available_days:
                check = tb.Checkbutton(
                    day_frame,
                    text=day_name,
                    variable=day_vars[day_num],
                    bootstyle="success-round-toggle"
                )
                check.pack(side=LEFT)
            else:
                check = tb.Checkbutton(
                    day_frame,
                    text=f"{day_name} (수업 없음)",
                    variable=day_vars[day_num],
                    bootstyle="secondary-round-toggle",
                    state=DISABLED
                )
                check.pack(side=LEFT)

        # 전체 선택 버튼
        tb.Button(
            dialog,
            text="전체 선택",
            bootstyle="info",
            command=lambda: [day_vars[d].set(True) for d in available_days],
            width=15
        ).pack(pady=(10, 5))

        # 확인/취소 버튼
        button_frame = tb.Frame(dialog)
        button_frame.pack(pady=20)

        def on_confirm():
            selected = [day for day, var in day_vars.items() if var.get()]
            result['days'] = selected
            dialog.destroy()

        def on_cancel():
            result['days'] = None
            dialog.destroy()

        tb.Button(
            button_frame,
            text="✅ 확인",
            bootstyle="success",
            command=on_confirm,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="❌ 취소",
            bootstyle="secondary",
            command=on_cancel,
            width=12
        ).pack(side=LEFT, padx=5)

        dialog.wait_window()
        return result['days']

    def edit_student_days(self):
        """선택한 학생의 수강 요일 수정"""
        if not self.selected_class_id:
            messagebox.showwarning("경고", "반을 먼저 선택해주세요!")
            return

        selected = self.current_student_tree.selection()
        if not selected:
            messagebox.showwarning("경고", "수정할 학생을 선택해주세요!")
            return

        if len(selected) > 1:
            messagebox.showwarning("경고", "한 명씩만 수정할 수 있습니다!")
            return

        student_id = int(selected[0])
        student = self.db.get_student_by_id(student_id)

        # 현재 수강 요일 조회
        students = self.db.get_class_students(self.selected_class_id)
        current_student = next((s for s in students if s['id'] == student_id), None)
        current_days = []

        # ⭐ 안전한 키 접근으로 수정
        if current_student and current_student.get('attending_days'):
            current_days = [int(d) for d in current_student['attending_days'].split(',')]

        # 반의 수업 일정 조회
        schedules = self.db.get_class_schedules(self.selected_class_id)
        available_days = [s['day_of_week'] for s in schedules]

        # 요일 선택 다이얼로그 (현재 요일 선택된 상태로)
        selected_days = self.show_day_edit_dialog(
            student['name'],
            available_days,
            current_days
        )

        if selected_days is None:  # 취소
            return

        try:
            # 요일을 문자열로 변환
            days_str = ','.join(map(str, selected_days)) if selected_days else None
            self.db.update_student_attending_days(self.selected_class_id, student_id, days_str)

            messagebox.showinfo("성공", f"✅ {student['name']} 학생의 수강 요일이 수정되었습니다!")
            self.load_class_students(keep_filters=True)  # 필터 유지
        except Exception as e:
            messagebox.showerror("오류", f"수강 요일 수정 실패:\n{e}")

    def show_day_edit_dialog(self, student_name, available_days, current_days):
        """
        요일 수정 다이얼로그 (기존 요일이 선택된 상태로 시작)

        Args:
            student_name: 학생 이름
            available_days: 선택 가능한 요일 리스트
            current_days: 현재 수강 중인 요일 리스트

        Returns:
            선택된 요일 리스트 또는 None (취소)
        """
        dialog = tb.Toplevel(self.root)
        dialog.title(f"수강 요일 수정 - {student_name}")
        dialog.geometry("350x400")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        result = {'days': None}

        # 타이틀
        title_frame = tb.Frame(dialog, bootstyle="warning")
        title_frame.pack(fill=X, pady=(0, 15))

        tb.Label(
            title_frame,
            text=f"📅 {student_name} 학생",
            font=("맑은 고딕", 14, "bold"),
            bootstyle="inverse-warning"
        ).pack(pady=10)

        # 설명
        tb.Label(
            dialog,
            text="수강할 요일을 선택해주세요",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(pady=(0, 10))

        # 요일 체크박스들
        day_vars = {}
        checkbox_frame = tb.Frame(dialog)
        checkbox_frame.pack(fill=BOTH, expand=True, padx=20, pady=10)

        for day_num, day_name in self.days_of_week.items():
            day_frame = tb.Frame(checkbox_frame)
            day_frame.pack(fill=X, pady=5)

            # 현재 수강 중인 요일이면 체크
            is_current = day_num in current_days
            day_vars[day_num] = tb.BooleanVar(value=is_current)

            if day_num in available_days:
                check = tb.Checkbutton(
                    day_frame,
                    text=day_name,
                    variable=day_vars[day_num],
                    bootstyle="success-round-toggle"
                )
                check.pack(side=LEFT)
            else:
                check = tb.Checkbutton(
                    day_frame,
                    text=f"{day_name} (수업 없음)",
                    variable=day_vars[day_num],
                    bootstyle="secondary-round-toggle",
                    state=DISABLED
                )
                check.pack(side=LEFT)

        # 전체 선택/해제 버튼
        btn_frame = tb.Frame(dialog)
        btn_frame.pack(pady=(10, 5))

        tb.Button(
            btn_frame,
            text="전체 선택",
            bootstyle="info",
            command=lambda: [day_vars[d].set(True) for d in available_days],
            width=12
        ).pack(side=LEFT, padx=3)

        tb.Button(
            btn_frame,
            text="전체 해제",
            bootstyle="info",
            command=lambda: [day_vars[d].set(False) for d in self.days_of_week.keys()],
            width=12
        ).pack(side=LEFT, padx=3)

        # 확인/취소 버튼
        button_frame = tb.Frame(dialog)
        button_frame.pack(pady=20)

        def on_confirm():
            selected = [day for day, var in day_vars.items() if var.get()]
            result['days'] = selected
            dialog.destroy()

        def on_cancel():
            result['days'] = None
            dialog.destroy()

        tb.Button(
            button_frame,
            text="✅ 확인",
            bootstyle="success",
            command=on_confirm,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="❌ 취소",
            bootstyle="secondary",
            command=on_cancel,
            width=12
        ).pack(side=LEFT, padx=5)

        dialog.wait_window()
        return result['days']

    def format_attending_days(self, days_str):
        """
        수강 요일 문자열을 보기 좋게 포맷

        Args:
            days_str: "0,6" 형식의 문자열

        Returns:
            "월,토" 형식의 문자열
        """
        if not days_str:
            return "전체"

        day_names_short = {
            0: "월", 1: "화", 2: "수", 3: "목",
            4: "금", 5: "토", 6: "일"
        }

        days = [int(d) for d in days_str.split(',')]
        return ','.join([day_names_short[d] for d in sorted(days)])

    def __del__(self):
        """소멸자: DB 연결 종료"""
        if hasattr(self, 'db') and self.db:
            self.db.close()


def main():
    """독립 실행"""
    root = tb.Window(themename="minty")
    app = ClassManagerLauncher(root, standalone=True)
    root.mainloop()


if __name__ == "__main__":
    main()