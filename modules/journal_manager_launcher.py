# -*- coding: utf-8 -*-
"""
수업일지 관리 런처 (개선 버전)
- 요일별 학생 자동 필터링
- 학생 추가/삭제 기능
- 영상보강 출결 옵션 추가
"""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, filedialog
from datetime import datetime
import sys
from pathlib import Path
import openpyxl

# 데이터베이스 매니저 import
sys.path.insert(0, str(Path(__file__).parent))
try:
    from database_manager import DatabaseManager

    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("[WARNING] database_manager.py를 찾을 수 없습니다!")  # 이모지 제거


class JournalManagerLauncher:
    """수업일지 관리 런처"""

    def __init__(self, root, standalone=True):
        self.root = root
        self.standalone = standalone

        if standalone:
            self.root.title("📝 수업일지 관리 시스템")
            self.root.geometry("1600x900")

        if not DB_AVAILABLE:
            self.show_error()
            return

        # 데이터베이스 연결
        self.db = DatabaseManager()
        self.db.connect()
        self.db.initialize_database()
        self.db.initialize_class_tables()
        self.db.initialize_journal_tables()

        # 현재 수업일지 ID
        self.current_journal_id = None
        self.current_journal_date = None  # 요일 확인용

        # 과제 항목 (동적으로 추가 가능)
        self.assignment_names = ["본 교재", "개별 프린트"]

        # 출결 상태 옵션 (영상보강 추가)
        self.attendance_options = {
            'present': '정시도착',
            'late': '지각',
            'absent': '결석',
            'early_leave': '조퇴',
            'video_makeup': '영상보강'  # 추가
        }

        # 과제 등급 옵션
        self.grade_options = ['S', 'A', 'B', 'C', 'D', 'E', 'F']

        # 요일 매핑
        self.weekday_map = {
            0: '월', 1: '화', 2: '수', 3: '목',
            4: '금', 5: '토', 6: '일'
        }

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

    def get_weekday_from_date(self, date_str):
        """날짜 문자열에서 요일 추출 (0=월요일, 6=일요일)"""
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        return date_obj.weekday()

    def get_weekday_name(self, date_str):
        """날짜 문자열에서 요일 이름 추출"""
        weekday_num = self.get_weekday_from_date(date_str)
        return self.weekday_map[weekday_num]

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
            text="📝 수업일지 관리",
            font=("맑은 고딕", 18, "bold")
        )
        title.pack(side=LEFT)

        self.stats_label = tb.Label(
            top_frame,
            text="총 0개 일지",
            font=("맑은 고딕", 11),
            bootstyle="info"
        )
        self.stats_label.pack(side=RIGHT, padx=10)

        # === 메인 영역: PanedWindow ===
        paned_window = tb.PanedWindow(container, orient=HORIZONTAL)
        paned_window.pack(fill=BOTH, expand=True)

        # 좌측: 수업일지 목록
        left_frame = tb.Frame(paned_window)
        paned_window.add(left_frame, weight=2)

        # 우측: 수업일지 상세
        right_frame = tb.Frame(paned_window)
        paned_window.add(right_frame, weight=5)

        self.create_journal_list_section(left_frame)
        self.create_journal_detail_section(right_frame)

    def create_journal_list_section(self, parent):
        """수업일지 목록 섹션"""
        # === 타이틀 ===
        title_frame = tb.Frame(parent)
        title_frame.pack(fill=X, pady=(0, 10))

        tb.Label(
            title_frame,
            text="📋 수업일지 목록",
            font=("맑은 고딕", 12, "bold")
        ).pack(side=LEFT)

        # === 새 일지 작성 버튼 ===
        new_frame = tb.LabelFrame(parent, text="✏️ 새 수업일지", padding=10)
        new_frame.pack(fill=X, pady=(0, 10))

        # 날짜 선택
        date_frame = tb.Frame(new_frame)
        date_frame.pack(fill=X, pady=(0, 5))

        tb.Label(date_frame, text="날짜:", width=6).pack(side=LEFT)
        self.new_date_var = tb.StringVar(value=datetime.now().strftime("%Y-%m-%d"))

        date_entry = tb.Entry(
            date_frame,
            textvariable=self.new_date_var,
            width=15,
            font=("맑은 고딕", 9)
        )
        date_entry.pack(side=LEFT, padx=(0, 5))

        # 요일 표시
        self.weekday_label = tb.Label(
            date_frame,
            text=f"({self.get_weekday_name(self.new_date_var.get())})",
            font=("맑은 고딕", 9, "bold"),
            bootstyle="info"
        )
        self.weekday_label.pack(side=LEFT)

        # 날짜 변경 시 요일 업데이트
        self.new_date_var.trace('w', self.update_weekday_label)

        # 반 선택
        class_frame = tb.Frame(new_frame)
        class_frame.pack(fill=X, pady=(0, 5))

        tb.Label(class_frame, text="반:", width=6).pack(side=LEFT)
        self.new_class_var = tb.StringVar()
        self.new_class_combo = tb.Combobox(
            class_frame,
            textvariable=self.new_class_var,
            state='readonly',
            width=18,
            font=("맑은 고딕", 9)
        )
        self.new_class_combo.pack(side=LEFT)

        # 작성 버튼
        tb.Button(
            new_frame,
            text="➕ 새 일지 작성",
            bootstyle="success",
            command=self.create_new_journal,
            width=20
        ).pack(pady=(5, 0))

        # === 검색 ===
        search_frame = tb.LabelFrame(parent, text="🔍 검색", padding=10)
        search_frame.pack(fill=X, pady=(0, 10))

        self.search_var = tb.StringVar()
        self.search_var.trace('w', lambda *args: self.search_journals())

        tb.Entry(
            search_frame,
            textvariable=self.search_var,
            font=("맑은 고딕", 10)
        ).pack(fill=X, pady=(0, 5))

        tb.Label(
            search_frame,
            text="반 이름, 교재, 과제 내용으로 검색",
            font=("맑은 고딕", 8),
            bootstyle="secondary"
        ).pack()

        # === 일지 목록 ===
        list_frame = tb.Frame(parent)
        list_frame.pack(fill=BOTH, expand=True)

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('date', 'class', 'students', 'exam')
        self.journal_tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            selectmode='browse',
            bootstyle="info"
        )

        self.journal_tree.heading('date', text='날짜')
        self.journal_tree.heading('class', text='반')
        self.journal_tree.heading('students', text='학생수')
        self.journal_tree.heading('exam', text='시험')

        self.journal_tree.column('date', width=90, anchor=CENTER)
        self.journal_tree.column('class', width=100, anchor=CENTER)
        self.journal_tree.column('students', width=60, anchor=CENTER)
        self.journal_tree.column('exam', width=50, anchor=CENTER)

        self.journal_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.journal_tree.yview)

        self.journal_tree.bind('<<TreeviewSelect>>', lambda e: self.load_journal_detail())

    def update_weekday_label(self, *args):
        """날짜 변경 시 요일 라벨 업데이트"""
        try:
            date_str = self.new_date_var.get()
            weekday_name = self.get_weekday_name(date_str)
            self.weekday_label.config(text=f"({weekday_name})")
        except:
            self.weekday_label.config(text="")

    def create_journal_detail_section(self, parent):
        """수업일지 상세 섹션"""
        # === 타이틀 ===
        title_frame = tb.Frame(parent)
        title_frame.pack(fill=X, pady=(0, 10))

        self.detail_title = tb.Label(
            title_frame,
            text="수업일지를 선택하세요",
            font=("맑은 고딕", 12, "bold")
        )
        self.detail_title.pack(side=LEFT)

        # 버튼들
        button_frame = tb.Frame(title_frame)
        button_frame.pack(side=RIGHT)

        tb.Button(
            button_frame,
            text="💾 저장",
            bootstyle="success",
            command=self.save_journal,
            width=10
        ).pack(side=LEFT, padx=2)

        tb.Button(
            button_frame,
            text="🗑️ 삭제",
            bootstyle="danger",
            command=self.delete_journal,
            width=10
        ).pack(side=LEFT, padx=2)

        tb.Button(
            button_frame,
            text="🔄 초기화",
            bootstyle="info",
            command=self.clear_detail_form,
            width=10
        ).pack(side=LEFT, padx=2)

        # === 스크롤 가능한 메인 영역 ===
        canvas = tb.Canvas(parent, highlightthickness=0)
        scrollbar = tb.Scrollbar(parent, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = tb.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 마우스 휠 스크롤 (간단하고 확실한 버전)
        def _on_mousewheel(event):
            try:
                if canvas.winfo_exists():
                    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            except (tk.TclError, RuntimeError):
                pass

        # 여러 위젯에 바인딩하여 어디서든 작동하게
        canvas.bind("<MouseWheel>", _on_mousewheel)
        scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
        parent.bind("<MouseWheel>", _on_mousewheel)  # parent (탭 프레임)에도 바인딩

        # === 진도 기록 ===
        progress_frame = tb.LabelFrame(
            scrollable_frame,
            text="📚 진도 기록",
            padding=10
        )
        progress_frame.pack(fill=X, padx=10, pady=(0, 10))

        # 교재명
        book_frame = tb.Frame(progress_frame)
        book_frame.pack(fill=X, pady=(0, 5))
        tb.Label(book_frame, text="교재명:", width=10).pack(side=LEFT)
        self.progress_book_var = tb.StringVar()
        tb.Entry(
            book_frame,
            textvariable=self.progress_book_var,
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, fill=X, expand=True, padx=(0, 5))

        # 단원/챕터
        chapter_frame = tb.Frame(progress_frame)
        chapter_frame.pack(fill=X, pady=(0, 5))
        tb.Label(chapter_frame, text="단원/챕터:", width=10).pack(side=LEFT)
        self.progress_chapter_var = tb.StringVar()
        tb.Entry(
            chapter_frame,
            textvariable=self.progress_chapter_var,
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, fill=X, expand=True, padx=(0, 5))

        # 페이지
        pages_frame = tb.Frame(progress_frame)
        pages_frame.pack(fill=X)
        tb.Label(pages_frame, text="페이지:", width=10).pack(side=LEFT)
        self.progress_pages_var = tb.StringVar()
        tb.Entry(
            pages_frame,
            textvariable=self.progress_pages_var,
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, fill=X, expand=True, padx=(0, 5))

        # === 다음 수업 과제 ===
        assignment_frame = tb.LabelFrame(
            scrollable_frame,
            text="📝 다음 수업까지의 과제",
            padding=10
        )
        assignment_frame.pack(fill=X, padx=10, pady=(0, 10))

        self.next_assignment_text = tb.Text(
            assignment_frame,
            height=4,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        self.next_assignment_text.pack(fill=X)

        # === 시험 결과 업로드 ===
        exam_frame = tb.LabelFrame(
            scrollable_frame,
            text="📊 시험 결과 불러오기",
            padding=10
        )
        exam_frame.pack(fill=X, padx=10, pady=(0, 10))

        # 방법 선택 라디오 버튼
        method_frame = tb.Frame(exam_frame)
        method_frame.pack(fill=X, pady=(0, 10))

        self.exam_method_var = tk.StringVar(value="omr")

        tb.Radiobutton(
            method_frame,
            text="🤖 OMR 채점 결과에서 가져오기",
            variable=self.exam_method_var,
            value="omr",
            bootstyle="primary",
            command=self.toggle_exam_method
        ).pack(side=LEFT, padx=(0, 15))

        tb.Radiobutton(
            method_frame,
            text="📁 엑셀 파일 업로드",
            variable=self.exam_method_var,
            value="excel",
            bootstyle="primary",
            command=self.toggle_exam_method
        ).pack(side=LEFT)

        # OMR 선택 프레임
        self.omr_frame = tb.Frame(exam_frame)
        self.omr_frame.pack(fill=X, pady=(0, 5))

        # 시험지 선택
        omr_row1 = tb.Frame(self.omr_frame)
        omr_row1.pack(fill=X, pady=(0, 5))

        tb.Label(
            omr_row1,
            text="시험지:",
            width=10,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT)

        self.exam_combo = tb.Combobox(
            omr_row1,
            font=("맑은 고딕", 9),
            state="readonly",
            width=50
        )
        self.exam_combo.pack(side=LEFT, padx=(5, 0))
        self.exam_combo.bind("<<ComboboxSelected>>", self.on_exam_selected)

        # 채점 세션 선택
        omr_row2 = tb.Frame(self.omr_frame)
        omr_row2.pack(fill=X, pady=(0, 5))

        tb.Label(
            omr_row2,
            text="채점 세션:",
            width=10,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT)

        self.session_combo = tb.Combobox(
            omr_row2,
            font=("맑은 고딕", 9),
            state="readonly",
            width=50
        )
        self.session_combo.pack(side=LEFT, padx=(5, 5))

        # 새로고침 버튼
        tb.Button(
            omr_row2,
            text="🔄",
            bootstyle="info-outline",
            command=self.refresh_omr_data,
            width=3
        ).pack(side=LEFT, padx=(2, 5))

        tb.Button(
            omr_row2,
            text="✓ 불러오기",
            bootstyle="success",
            command=self.load_from_omr,
            width=12
        ).pack(side=LEFT, padx=(5, 0))

        # 엑셀 선택 프레임
        self.excel_frame = tb.Frame(exam_frame)
        # 초기에는 숨김

        exam_btn_frame = tb.Frame(self.excel_frame)
        exam_btn_frame.pack(fill=X, pady=(0, 5))

        tb.Button(
            exam_btn_frame,
            text="📁 엑셀 파일 선택",
            bootstyle="primary",
            command=self.upload_exam_excel,
            width=20
        ).pack(side=LEFT, padx=(0, 5))

        # 상태 표시 레이블
        self.exam_info_label = tb.Label(
            exam_frame,
            text="시험 결과 없음",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        )
        self.exam_info_label.pack(pady=(5, 0))

        self.exam_average_label = tb.Label(
            exam_frame,
            text="",
            font=("맑은 고딕", 11, "bold"),
            bootstyle="info"
        )
        self.exam_average_label.pack()

        # === 학생 관리 ===
        student_frame = tb.LabelFrame(
            scrollable_frame,
            text="👥 학생별 기록",
            padding=10
        )
        student_frame.pack(fill=BOTH, expand=True, padx=10, pady=(0, 10))

        # 학생 추가 버튼
        student_btn_frame = tb.Frame(student_frame)
        student_btn_frame.pack(fill=X, pady=(0, 10))

        tb.Button(
            student_btn_frame,
            text="➕ 학생 추가",
            bootstyle="success",
            command=self.add_student_to_journal,
            width=15
        ).pack(side=LEFT, padx=(0, 5))

        tb.Button(
            student_btn_frame,
            text="➕ 과제 항목 추가",
            bootstyle="success",
            command=self.add_assignment_type,
            width=15
        ).pack(side=LEFT, padx=(0, 5))

        tb.Button(
            student_btn_frame,
            text="⚙️ 과제 항목 관리",
            bootstyle="info",
            command=self.manage_assignment_types,
            width=15
        ).pack(side=LEFT)

        # 학생 목록이 들어갈 프레임
        self.students_container = tb.Frame(student_frame)
        self.students_container.pack(fill=BOTH, expand=True)

    # ===== 초기 데이터 로드 =====

    def load_initial_data(self):
        """초기 데이터 로드"""
        # 반 목록 로드
        classes = self.db.get_all_classes()
        class_names = [c['name'] for c in classes]
        self.new_class_combo['values'] = class_names

        # 수업일지 목록 로드
        self.refresh_journal_list()

        # 초기 상태: OMR 방식 선택
        self.toggle_exam_method()

    def refresh_journal_list(self):
        """수업일지 목록 새로고침"""
        self.search_var.set("")

        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        journals = self.db.get_all_journals(limit=100)

        for journal in journals:
            exam_mark = "✓" if journal.get('exam_average') else ""

            self.journal_tree.insert('', END, iid=journal['id'], values=(
                journal['date'],
                journal['class_name'],
                journal.get('student_count', 0),
                exam_mark
            ))

        self.stats_label.config(text=f"총 {len(journals)}개 일지")

    def search_journals(self):
        """수업일지 검색"""
        keyword = self.search_var.get().strip()

        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        if not keyword:
            self.refresh_journal_list()
            return

        journals = self.db.search_journals(keyword=keyword)

        for journal in journals:
            exam_mark = "✓" if journal.get('exam_average') else ""

            self.journal_tree.insert('', END, iid=journal['id'], values=(
                journal['date'],
                journal['class_name'],
                journal.get('student_count', 0),
                exam_mark
            ))

    # ===== 새 수업일지 작성 =====

    def create_new_journal(self):
        """새 수업일지 작성 (요일별 학생 필터링 적용)"""
        date = self.new_date_var.get().strip()
        class_name = self.new_class_var.get().strip()

        if not date or not class_name:
            messagebox.showwarning("경고", "날짜와 반을 선택해주세요!")
            return

        # 요일 확인
        try:
            weekday = self.get_weekday_from_date(date)
            weekday_name = self.weekday_map[weekday]
        except:
            messagebox.showerror("오류", "올바른 날짜 형식이 아닙니다! (YYYY-MM-DD)")
            return

        # 반 ID 찾기
        classes = self.db.get_all_classes()
        class_obj = next((c for c in classes if c['name'] == class_name), None)

        if not class_obj:
            messagebox.showerror("오류", "선택한 반을 찾을 수 없습니다!")
            return

        # 이미 존재하는지 확인
        existing = self.db.get_journal_by_date_and_class(date, class_obj['id'])
        if existing:
            result = messagebox.askyesno(
                "확인",
                f"{date} {class_name} 수업일지가 이미 존재합니다.\n불러오시겠습니까?"
            )
            if result:
                self.current_journal_id = existing['id']
                self.current_journal_date = date
                self.load_journal_detail()
            return

        # 새 수업일지 생성
        try:
            journal_id = self.db.create_journal(
                date=date,
                class_id=class_obj['id'],
                class_name=class_name
            )

            # 반의 학생들 중 해당 요일에 수업이 있는 학생만 추가
            all_students = self.db.get_class_students(class_obj['id'])

            # ⭐ 요일별 필터링 수정 (attending_days는 "0,6" 형식)
            filtered_students = []
            for student in all_students:
                attending_days_str = student.get('attending_days', '')

                if attending_days_str:
                    try:
                        # "0,6" -> [0, 6]
                        attending_days = [int(d.strip()) for d in attending_days_str.split(',')]
                        # 현재 요일(weekday)이 포함되어 있으면 추가
                        if weekday in attending_days:
                            filtered_students.append(student)
                    except:
                        # 파싱 실패 시 전체 요일로 간주
                        filtered_students.append(student)
                else:
                    # attending_days가 없으면 전체 요일 수강으로 간주
                    filtered_students.append(student)

            # 필터링된 학생이 없으면 전체 학생 추가 (하위 호환성)
            students_to_add = filtered_students if filtered_students else all_students

            added_count = 0
            for student in students_to_add:
                journal_student_id = self.db.add_journal_student(
                    journal_id=journal_id,
                    student_id=student['id'],
                    student_name=student['name']
                )

                # 기본 과제 항목 추가
                for assignment_name in self.assignment_names:
                    self.db.add_journal_assignment(
                        journal_student_id=journal_student_id,
                        assignment_name=assignment_name
                    )
                added_count += 1

            message = f"✅ {date} ({weekday_name}) {class_name} 수업일지가 생성되었습니다!\n"
            if filtered_students and filtered_students != all_students:
                message += f"📌 {weekday_name}요일 수업 학생 {added_count}명이 추가되었습니다."
            else:
                message += f"📌 전체 학생 {added_count}명이 추가되었습니다."

            messagebox.showinfo("성공", message)

            self.current_journal_id = journal_id
            self.current_journal_date = date
            self.refresh_journal_list()

            # 트리에서 선택
            self.journal_tree.selection_set(journal_id)
            self.load_journal_detail()

        except Exception as e:
            messagebox.showerror("오류", f"수업일지 생성 실패:\n{e}")

    # ===== 수업일지 상세 로드 =====

    def load_journal_detail(self):
        """선택된 수업일지 상세 정보 로드"""
        selected = self.journal_tree.selection()
        if not selected:
            return

        journal_id = int(selected[0])
        self.current_journal_id = journal_id

        # 수업일지 정보 로드
        journal = self.db.get_journal_with_students(journal_id)

        if not journal:
            return

        self.current_journal_date = journal['date']

        # 요일 표시
        try:
            weekday_name = self.get_weekday_name(journal['date'])
            weekday_display = f" ({weekday_name})"
        except:
            weekday_display = ""

        # 타이틀 변경
        self.detail_title.config(
            text=f"📝 {journal['date']}{weekday_display} - {journal['class_name']}"
        )

        # 진도 기록
        self.progress_book_var.set(journal.get('progress_book', ''))
        self.progress_chapter_var.set(journal.get('progress_chapter', ''))
        self.progress_pages_var.set(journal.get('progress_pages', ''))

        # 다음 수업 과제
        self.next_assignment_text.delete(1.0, END)
        if journal.get('next_assignment'):
            self.next_assignment_text.insert(1.0, journal['next_assignment'])

        # 시험 정보
        if journal.get('exam_average'):
            self.exam_info_label.config(
                text=journal.get('exam_file_path', '시험 파일'),
                bootstyle="success"
            )
            self.exam_average_label.config(
                text=f"반 평균: {journal['exam_average']:.1f}%"
            )
        else:
            self.exam_info_label.config(
                text="시험 파일 없음",
                bootstyle="secondary"
            )
            self.exam_average_label.config(text="")

        # 학생 목록 로드
        self.load_students_ui(journal['students'])

    def load_students_ui(self, students):
        """학생 UI 생성"""
        # 기존 UI 제거
        for widget in self.students_container.winfo_children():
            widget.destroy()

        if not students:
            tb.Label(
                self.students_container,
                text="등록된 학생이 없습니다.",
                font=("맑은 고딕", 10),
                bootstyle="secondary"
            ).pack(pady=20)
            return

        # 과제 항목 업데이트 (첫 번째 학생 기준)
        if students and students[0].get('assignments'):
            self.assignment_names = [a['assignment_name'] for a in students[0]['assignments']]

        # 각 학생별 UI
        for student in students:
            self.create_student_row(student)

    def create_student_row(self, student):
        """학생 한 명의 UI 생성"""
        student_frame = tb.LabelFrame(
            self.students_container,
            text=f"👤 {student['student_name']}",
            padding=10
        )
        student_frame.pack(fill=X, pady=(0, 10))

        # === 상단: 출결 + 삭제 버튼 ===
        top_frame = tb.Frame(student_frame)
        top_frame.pack(fill=X, pady=(0, 5))

        attendance_frame = tb.Frame(top_frame)
        attendance_frame.pack(side=LEFT, fill=X, expand=True)

        tb.Label(
            attendance_frame,
            text="출결:",
            width=8
        ).pack(side=LEFT)

        attendance_var = tb.StringVar(value=student['attendance'])

        for status, label in self.attendance_options.items():
            tb.Radiobutton(
                attendance_frame,
                text=label,
                variable=attendance_var,
                value=status,
                bootstyle="primary-toolbutton",
                command=lambda s=student, v=attendance_var: self.update_student_attendance(s['id'], v.get())
            ).pack(side=LEFT, padx=2)

        # 학생 삭제 버튼
        tb.Button(
            top_frame,
            text="❌",
            bootstyle="danger",
            command=lambda s=student: self.remove_student_from_journal(s),
            width=3
        ).pack(side=RIGHT, padx=(5, 0))

        # 시험 점수
        if student.get('exam_score') is not None:
            tb.Label(
                top_frame,
                text=f"시험: {student['exam_score']:.1f}%",
                font=("맑은 고딕", 9, "bold"),
                bootstyle="info"
            ).pack(side=RIGHT, padx=10)

        # === 과제 완성도 ===
        assignment_frame = tb.Frame(student_frame)
        assignment_frame.pack(fill=X, pady=(0, 5))

        tb.Label(
            assignment_frame,
            text="과제:",
            width=8
        ).pack(side=LEFT)

        for assignment in student.get('assignments', []):
            assign_inner_frame = tb.Frame(assignment_frame)
            assign_inner_frame.pack(side=LEFT, padx=(0, 10))

            tb.Label(
                assign_inner_frame,
                text=f"{assignment['assignment_name']}:",
                font=("맑은 고딕", 8)
            ).pack(side=LEFT, padx=(0, 3))

            grade_var = tb.StringVar(value=assignment.get('grade', ''))

            for grade in self.grade_options:
                tb.Radiobutton(
                    assign_inner_frame,
                    text=grade,
                    variable=grade_var,
                    value=grade,
                    bootstyle="success-toolbutton",
                    command=lambda a=assignment, v=grade_var: self.update_assignment_grade(a['id'], v.get())
                ).pack(side=LEFT)

        # === 개별 코멘트 ===
        comment_frame = tb.Frame(student_frame)
        comment_frame.pack(fill=X)

        tb.Label(
            comment_frame,
            text="코멘트:",
            width=8
        ).pack(side=LEFT, anchor=N)

        comment_text = tb.Text(
            comment_frame,
            height=2,
            font=("맑은 고딕", 9),
            wrap=WORD
        )
        comment_text.pack(side=LEFT, fill=X, expand=True)

        if student.get('comment'):
            comment_text.insert(1.0, student['comment'])

        # 코멘트 저장 (포커스 아웃 시)
        comment_text.bind(
            '<FocusOut>',
            lambda e, s=student, t=comment_text: self.update_student_comment(s['id'], t.get(1.0, END).strip())
        )

    # ===== 업데이트 함수들 =====

    def update_student_attendance(self, journal_student_id, attendance):
        """학생 출결 업데이트"""
        try:
            self.db.update_journal_student(
                journal_student_id=journal_student_id,
                attendance=attendance
            )
        except Exception as e:
            messagebox.showerror("오류", f"출결 업데이트 실패:\n{e}")

    def update_assignment_grade(self, assignment_id, grade):
        """과제 완성도 업데이트"""
        try:
            self.db.update_journal_assignment(
                assignment_id=assignment_id,
                grade=grade
            )
        except Exception as e:
            messagebox.showerror("오류", f"과제 완성도 업데이트 실패:\n{e}")

    def update_student_comment(self, journal_student_id, comment):
        """학생 코멘트 업데이트"""
        try:
            self.db.update_journal_student(
                journal_student_id=journal_student_id,
                comment=comment
            )
        except Exception as e:
            messagebox.showerror("오류", f"코멘트 업데이트 실패:\n{e}")

    # ===== 시험 결과 불러오기 =====

    def toggle_exam_method(self):
        """시험 결과 불러오기 방법 전환"""
        method = self.exam_method_var.get()

        if method == "omr":
            # OMR 프레임 표시, 엑셀 프레임 숨김
            self.omr_frame.pack(fill=X, pady=(0, 5))
            self.excel_frame.pack_forget()
            # OMR 데이터 로드
            self.load_omr_exams()
        else:
            # 엑셀 프레임 표시, OMR 프레임 숨김
            self.excel_frame.pack(fill=X, pady=(0, 5))
            self.omr_frame.pack_forget()

    def refresh_omr_data(self):
        """OMR 시험지 및 채점 세션 데이터 새로고침"""
        try:
            # 현재 선택된 시험지와 세션 이름 저장
            current_exam = self.exam_combo.get() if self.exam_combo['values'] else None
            current_session = self.session_combo.get() if self.session_combo['values'] else None

            # 데이터 새로고침
            self.load_omr_exams()

            # 이전 선택 복원 시도
            if current_exam and current_exam in self.exam_data:
                self.exam_combo.set(current_exam)
                self.on_exam_selected(None)

                # 세션도 복원 시도
                if current_session and current_session in self.session_data:
                    self.session_combo.set(current_session)

            messagebox.showinfo("완료", "최신 채점 데이터를 불러왔습니다!")

        except Exception as e:
            messagebox.showerror("오류", f"데이터 새로고침 실패:\n{e}")

    def load_omr_exams(self):
        """시험지 목록 로드"""
        try:
            exams = self.db.get_all_exams_for_journal()

            # 콤보박스 데이터 저장
            self.exam_data = {f"{e['exam_name']} ({e['exam_date'] or '날짜없음'})": e for e in exams}

            # 콤보박스에 표시
            self.exam_combo['values'] = list(self.exam_data.keys())

            if self.exam_combo['values']:
                self.exam_combo.current(0)
                self.on_exam_selected(None)
            else:
                self.session_combo['values'] = []
                messagebox.showinfo("안내", "등록된 시험지가 없습니다.\n먼저 OMR 채점을 진행해주세요.")

        except Exception as e:
            messagebox.showerror("오류", f"시험지 목록 로드 실패:\n{e}")

    def on_exam_selected(self, event):
        """시험지 선택 시 채점 세션 로드"""
        selected = self.exam_combo.get()
        if not selected or selected not in self.exam_data:
            return

        exam = self.exam_data[selected]
        exam_id = exam['id']

        try:
            sessions = self.db.get_sessions_by_exam(exam_id)

            # 콤보박스 데이터 저장
            self.session_data = {
                f"{s['session_name']} ({s['grading_date'] or '날짜없음'}) - {s['total_students']}명": s
                for s in sessions
            }

            # 콤보박스에 표시
            self.session_combo['values'] = list(self.session_data.keys())

            if self.session_combo['values']:
                self.session_combo.current(0)
            else:
                messagebox.showwarning("안내", "해당 시험의 채점 세션이 없습니다.")

        except Exception as e:
            messagebox.showerror("오류", f"채점 세션 로드 실패:\n{e}")

    def load_from_omr(self):
        """OMR 채점 결과를 수업일지에 불러오기"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        selected_session = self.session_combo.get()
        if not selected_session or selected_session not in self.session_data:
            messagebox.showwarning("경고", "채점 세션을 선택해주세요!")
            return

        session = self.session_data[selected_session]
        session_id = session['id']

        try:
            # OMR 결과를 수업일지에 매핑
            result = self.db.map_omr_to_journal(self.current_journal_id, session_id)

            success = result['success']
            failed = result['failed']
            average = result['average']

            # 결과 메시지 생성
            message = f"✓ 성공: {success}명\n✗ 실패: {failed}명\n\n반 평균: {average:.1f}%"

            if failed > 0:
                message += "\n\n실패 상세:"
                for detail in result['details']:
                    if detail['status'] != 'success':
                        message += f"\n- {detail['student_name']}: {detail.get('message', '알 수 없는 오류')}"

            messagebox.showinfo("불러오기 완료", message)

            # UI 업데이트
            self.exam_info_label.config(text=f"✓ {selected_session}")
            self.exam_average_label.config(text=f"반 평균: {average:.1f}%")

            # 학생 목록 새로고침
            self.load_journal_detail()

        except Exception as e:
            messagebox.showerror("오류", f"OMR 결과 불러오기 실패:\n{e}")
            import traceback
            traceback.print_exc()

    # ===== 시험 엑셀 업로드 (기존 방식) =====

    def upload_exam_excel(self):
        """시험 엑셀 파일 업로드"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        file_path = filedialog.askopenfilename(
            title="시험 결과 엑셀 선택",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )

        if not file_path:
            return

        try:
            # 엑셀 파일 읽기
            wb = openpyxl.load_workbook(file_path, data_only=True)

            # 시트3 - B5 평균
            sheet3 = wb.worksheets[2]  # 0-indexed
            average_cell = sheet3['B5']

            # ✅ 퍼센트 처리 함수 추가
            def parse_percentage(value):
                """퍼센트 문자열 또는 숫자를 float로 변환"""
                if value is None:
                    return 0.0

                # 문자열인 경우 (예: '59.0%')
                if isinstance(value, str):
                    value = value.strip().replace('%', '')
                    return float(value)

                # 이미 숫자인 경우 (0.59 → 59.0으로 변환)
                if isinstance(value, (int, float)):
                    if value <= 1:  # 0.59 같은 비율 형태
                        return value * 100
                    return float(value)

                return 0.0

            average = parse_percentage(average_cell.value)

            # 시트1 - A열(이름), F열(점수)
            sheet1 = wb.worksheets[0]

            scores = {}
            for row in sheet1.iter_rows(min_row=2, values_only=True):  # 헤더 제외
                if row[0] and row[5] is not None:  # A열과 F열
                    name = str(row[0]).strip()
                    # ✅ 점수도 퍼센트 처리
                    score = parse_percentage(row[5])
                    scores[name] = score

            # 수업일지 업데이트
            self.db.update_journal(
                journal_id=self.current_journal_id,
                exam_file_path=Path(file_path).name,
                exam_average=average
            )

            # 학생별 점수 업데이트
            journal = self.db.get_journal_with_students(self.current_journal_id)
            for student in journal['students']:
                student_name = student['student_name']
                if student_name in scores:
                    self.db.update_journal_student(
                        journal_student_id=student['id'],
                        exam_score=scores[student_name]
                    )

            messagebox.showinfo(
                "성공",
                f"✅ 시험 결과를 불러왔습니다!\n\n반 평균: {average:.1f}%\n학생 점수: {len(scores)}명"
            )

            # UI 새로고침
            self.load_journal_detail()

        except Exception as e:
            messagebox.showerror("오류", f"엑셀 파일 읽기 실패:\n{e}")

    # ===== 학생 추가/삭제 =====

    def add_student_to_journal(self):
        """수업일지에 학생 추가 (보강, 다른 반 학생 등)"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        # 모든 학생 목록
        all_students = self.db.get_all_students()

        # 이미 등록된 학생 제외
        journal = self.db.get_journal_with_students(self.current_journal_id)
        registered_ids = [s['student_id'] for s in journal['students']]

        available_students = [s for s in all_students if s['id'] not in registered_ids]

        if not available_students:
            messagebox.showinfo("안내", "추가 가능한 학생이 없습니다.")
            return

        # 선택 다이얼로그
        dialog = tk.Toplevel(self.root)
        dialog.title("학생 추가")
        dialog.geometry("450x550")
        dialog.transient(self.root)
        dialog.grab_set()

        tb.Label(
            dialog,
            text="➕ 수업일지에 학생 추가",
            font=("맑은 고딕", 13, "bold")
        ).pack(pady=10)

        tb.Label(
            dialog,
            text="보강, 다른 반 학생 등을 추가할 수 있습니다",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(pady=(0, 10))

        # 검색
        search_frame = tb.Frame(dialog)
        search_frame.pack(fill=X, padx=20, pady=(0, 10))

        # ✅ Label로 안내 추가
        tb.Label(
            search_frame,
            text="학생 이름 검색:",
            font=("맑은 고딕", 9)
        ).pack(anchor=W, pady=(0, 2))

        search_var = tb.StringVar()
        # ✅ placeholder 제거
        tb.Entry(
            search_frame,
            textvariable=search_var,
            font=("맑은 고딕", 10)
        ).pack(fill=X)

        # 리스트박스
        list_frame = tb.Frame(dialog)
        list_frame.pack(fill=BOTH, expand=True, padx=20, pady=(0, 10))

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        listbox = tk.Listbox(
            list_frame,
            font=("맑은 고딕", 10),
            yscrollcommand=scrollbar.set
        )
        listbox.pack(fill=BOTH, expand=True)
        scrollbar.config(command=listbox.yview)

        def update_list(*args):
            keyword = search_var.get().strip().lower()
            listbox.delete(0, END)

            for student in available_students:
                display = f"{student['name']} ({student.get('grade', '')} - {student.get('school', '')})"
                if not keyword or keyword in student['name'].lower():
                    listbox.insert(END, display)

        search_var.trace('w', update_list)
        update_list()

        def add_selected():
            selection = listbox.curselection()
            if not selection:
                messagebox.showwarning("경고", "학생을 선택해주세요!", parent=dialog)
                return

            # 실제 학생 찾기
            selected_text = listbox.get(selection[0])
            selected_name = selected_text.split('(')[0].strip()
            selected_student = next((s for s in available_students if s['name'] == selected_name), None)

            if not selected_student:
                messagebox.showerror("오류", "학생 정보를 찾을 수 없습니다!", parent=dialog)
                return

            try:
                journal_student_id = self.db.add_journal_student(
                    journal_id=self.current_journal_id,
                    student_id=selected_student['id'],
                    student_name=selected_student['name']
                )

                # 과제 항목 추가
                for assignment_name in self.assignment_names:
                    self.db.add_journal_assignment(
                        journal_student_id=journal_student_id,
                        assignment_name=assignment_name
                    )

                messagebox.showinfo("성공", f"✅ {selected_student['name']} 학생이 추가되었습니다!", parent=dialog)
                dialog.destroy()
                self.load_journal_detail()

            except Exception as e:
                messagebox.showerror("오류", f"학생 추가 실패:\n{e}", parent=dialog)

        # 버튼
        button_frame = tb.Frame(dialog)
        button_frame.pack(pady=10)

        tb.Button(
            button_frame,
            text="추가",
            bootstyle="success",
            command=add_selected,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="취소",
            bootstyle="secondary",
            command=dialog.destroy,
            width=15
        ).pack(side=LEFT, padx=5)

    def remove_student_from_journal(self, student):
        """수업일지에서 학생 제거"""
        result = messagebox.askyesno(
            "확인",
            f"'{student['student_name']}' 학생을 이 수업일지에서 제거하시겠습니까?\n\n"
            "※ 학생 정보는 삭제되지 않으며, 이 수업일지에서만 제거됩니다."
        )

        if not result:
            return

        try:
            # journal_students 테이블에서 삭제
            # 관련 과제 정보도 CASCADE로 삭제됨
            self.db.delete_journal_student(student['id'])

            messagebox.showinfo("성공", f"✅ {student['student_name']} 학생이 제거되었습니다!")
            self.load_journal_detail()

        except Exception as e:
            messagebox.showerror("오류", f"학생 제거 실패:\n{e}")

    # ===== 과제 항목 관리 =====

    def add_assignment_type(self):
        """과제 항목 추가"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        # 입력 다이얼로그
        from tkinter import simpledialog
        assignment_name = simpledialog.askstring(
            "과제 항목 추가",
            "과제 이름을 입력하세요:",
            parent=self.root
        )

        if not assignment_name:
            return

        assignment_name = assignment_name.strip()

        try:
            # 모든 학생에게 과제 항목 추가
            journal = self.db.get_journal_with_students(self.current_journal_id)

            for student in journal['students']:
                self.db.add_journal_assignment(
                    journal_student_id=student['id'],
                    assignment_name=assignment_name
                )

            self.assignment_names.append(assignment_name)

            messagebox.showinfo("성공", f"✅ '{assignment_name}' 과제 항목이 추가되었습니다!")
            self.load_journal_detail()

        except Exception as e:
            messagebox.showerror("오류", f"과제 항목 추가 실패:\n{e}")

    def manage_assignment_types(self):
        """과제 항목 관리 (이름 변경, 삭제)"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        if not self.assignment_names:
            messagebox.showinfo("안내", "관리할 과제 항목이 없습니다.")
            return

        # 관리 다이얼로그
        dialog = tk.Toplevel(self.root)
        dialog.title("과제 항목 관리")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()

        # 타이틀
        tb.Label(
            dialog,
            text="⚙️ 과제 항목 관리",
            font=("맑은 고딕", 14, "bold")
        ).pack(pady=10)

        tb.Label(
            dialog,
            text="과제를 선택하여 이름 변경 또는 삭제",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(pady=(0, 10))

        # 리스트박스
        list_frame = tb.Frame(dialog)
        list_frame.pack(fill=BOTH, expand=True, padx=20, pady=(0, 10))

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        listbox = tk.Listbox(
            list_frame,
            font=("맑은 고딕", 11),
            yscrollcommand=scrollbar.set
        )
        listbox.pack(fill=BOTH, expand=True)
        scrollbar.config(command=listbox.yview)

        for assignment_name in self.assignment_names:
            listbox.insert(END, assignment_name)

        # 버튼 프레임
        button_frame = tb.Frame(dialog)
        button_frame.pack(pady=10)

        def rename_assignment():
            selection = listbox.curselection()
            if not selection:
                messagebox.showwarning("경고", "이름을 변경할 과제를 선택해주세요!", parent=dialog)
                return

            old_name = self.assignment_names[selection[0]]

            from tkinter import simpledialog
            new_name = simpledialog.askstring(
                "과제 이름 변경",
                f"'{old_name}'의 새 이름을 입력하세요:",
                parent=dialog
            )

            if not new_name:
                return

            new_name = new_name.strip()

            if new_name == old_name:
                return

            try:
                # 데이터베이스에서 이름 변경
                self.db.rename_journal_assignments(
                    journal_id=self.current_journal_id,
                    old_name=old_name,
                    new_name=new_name
                )

                # 로컬 리스트 업데이트
                self.assignment_names[selection[0]] = new_name

                # 리스트박스 업데이트
                listbox.delete(selection[0])
                listbox.insert(selection[0], new_name)
                listbox.selection_set(selection[0])

                messagebox.showinfo("성공", f"✅ '{old_name}' → '{new_name}'으로 변경되었습니다!", parent=dialog)

            except Exception as e:
                messagebox.showerror("오류", f"과제 이름 변경 실패:\n{e}", parent=dialog)

        def delete_assignment():
            selection = listbox.curselection()
            if not selection:
                messagebox.showwarning("경고", "삭제할 과제를 선택해주세요!", parent=dialog)
                return

            assignment_name = self.assignment_names[selection[0]]

            result = messagebox.askyesno(
                "확인",
                f"정말 '{assignment_name}' 과제 항목을 삭제하시겠습니까?\n모든 학생의 해당 과제 정보가 삭제됩니다.",
                parent=dialog
            )

            if not result:
                return

            try:
                # 데이터베이스에서 삭제
                self.db.delete_journal_assignments_by_name(
                    journal_id=self.current_journal_id,
                    assignment_name=assignment_name
                )

                # 로컬 리스트에서 제거
                self.assignment_names.pop(selection[0])

                # 리스트박스에서 제거
                listbox.delete(selection[0])

                messagebox.showinfo("성공", f"✅ '{assignment_name}' 과제 항목이 삭제되었습니다!", parent=dialog)

                # 리스트가 비었으면 다이얼로그 닫기
                if not self.assignment_names:
                    messagebox.showinfo("안내", "모든 과제 항목이 삭제되었습니다.", parent=dialog)
                    dialog.destroy()

            except Exception as e:
                messagebox.showerror("오류", f"과제 항목 삭제 실패:\n{e}", parent=dialog)

        def close_dialog():
            dialog.destroy()
            # UI 새로고침
            self.load_journal_detail()

        tb.Button(
            button_frame,
            text="✏️ 이름 변경",
            bootstyle="info",
            command=rename_assignment,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="🗑️ 삭제",
            bootstyle="danger",
            command=delete_assignment,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="닫기",
            bootstyle="secondary",
            command=close_dialog,
            width=15
        ).pack(side=LEFT, padx=5)

    # ===== 저장 및 삭제 =====

    def save_journal(self):
        """수업일지 저장"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        try:
            # 진도 및 과제 업데이트
            self.db.update_journal(
                journal_id=self.current_journal_id,
                progress_book=self.progress_book_var.get().strip(),
                progress_chapter=self.progress_chapter_var.get().strip(),
                progress_pages=self.progress_pages_var.get().strip(),
                next_assignment=self.next_assignment_text.get(1.0, END).strip()
            )

            messagebox.showinfo("성공", "✅ 수업일지가 저장되었습니다!")
            self.refresh_journal_list()

        except Exception as e:
            messagebox.showerror("오류", f"저장 실패:\n{e}")

    def delete_journal(self):
        """수업일지 삭제"""
        if not self.current_journal_id:
            messagebox.showwarning("경고", "수업일지를 먼저 선택해주세요!")
            return

        journal = self.db.get_journal_by_id(self.current_journal_id)

        result = messagebox.askyesno(
            "확인",
            f"정말 {journal['date']} {journal['class_name']} 수업일지를 삭제하시겠습니까?"
        )

        if result:
            try:
                self.db.delete_journal(self.current_journal_id)
                messagebox.showinfo("성공", "✅ 수업일지가 삭제되었습니다!")

                self.clear_detail_form()
                self.refresh_journal_list()

            except Exception as e:
                messagebox.showerror("오류", f"삭제 실패:\n{e}")

    def clear_detail_form(self):
        """상세 폼 초기화"""
        self.current_journal_id = None
        self.current_journal_date = None
        self.detail_title.config(text="수업일지를 선택하세요")

        self.progress_book_var.set('')
        self.progress_chapter_var.set('')
        self.progress_pages_var.set('')
        self.next_assignment_text.delete(1.0, END)
        self.exam_info_label.config(text="시험 파일 없음", bootstyle="secondary")
        self.exam_average_label.config(text="")

        for widget in self.students_container.winfo_children():
            widget.destroy()


def main():
    """메인 실행"""
    root = tb.Window(themename="minty")
    app = JournalManagerLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()