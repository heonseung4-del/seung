# -*- coding: utf-8 -*-
"""
학생 관리 런처 (항목별 검색창 버전)
학생 추가/수정/삭제/조회 UI + 전체 선택 기능 + 분리된 검색창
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


class StudentManagerLauncher:
    """학생 관리 런처"""

    def __init__(self, root, standalone=True):
        self.root = root
        self.standalone = standalone

        if standalone:
            self.root.title("👥 학생 관리 시스템")
            self.root.geometry("1200x700")

        if not DB_AVAILABLE:
            self.show_error()
            return

        # 데이터베이스 연결
        self.db = DatabaseManager()
        self.db.connect()
        self.db.initialize_database()

        # 선택된 학생 ID
        self.selected_student_id = None

        # 체크된 학생들 (ID 리스트)
        self.checked_students = set()

        # 전체 선택 상태
        self.select_all_state = False

        # 검색 변수들 (초기화)
        self.search_name_var = None
        self.search_grade_var = None
        self.search_class_var = None
        self.search_school_var = None
        self.search_phone_var = None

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

        # 제목
        title = tb.Label(
            top_frame,
            text="👥 학생 관리",
            font=("맑은 고딕", 18, "bold")
        )
        title.pack(side=LEFT)

        # 통계
        self.stats_label = tb.Label(
            top_frame,
            text="총 0명",
            font=("맑은 고딕", 11),
            bootstyle="info"
        )
        self.stats_label.pack(side=RIGHT, padx=10)

        # 선택된 학생 수
        self.selected_label = tb.Label(
            top_frame,
            text="선택: 0명",
            font=("맑은 고딕", 11),
            bootstyle="success"
        )
        self.selected_label.pack(side=RIGHT, padx=10)

        # === 메인 영역: PanedWindow ===
        paned_window = tb.PanedWindow(container, orient=HORIZONTAL)
        paned_window.pack(fill=BOTH, expand=True)

        # 좌측: 학생 목록 프레임
        left_frame = tb.Frame(paned_window)
        paned_window.add(left_frame, weight=8)

        # 우측: 학생 정보 프레임
        right_frame = tb.Frame(paned_window)
        paned_window.add(right_frame, weight=2)

        self.create_list_section(left_frame)
        self.create_detail_section(right_frame)

    def create_list_section(self, parent):
        """학생 목록 섹션"""
        # === 상단: 검색 타이틀 ===
        search_title_frame = tb.Frame(parent)
        search_title_frame.pack(fill=X, pady=(0, 8))

        tb.Label(
            search_title_frame,
            text="🔍 검색 필터",
            font=("맑은 고딕", 11, "bold")
        ).pack(side=LEFT)

        tb.Button(
            search_title_frame,
            text="🔄 초기화",
            bootstyle="info",
            command=self.clear_all_filters,
            width=10
        ).pack(side=RIGHT)

        # === 검색창들 (각 항목별로 분리) ===
        # 첫 번째 줄: 이름, 학년, 반
        search_row1 = tb.Frame(parent)
        search_row1.pack(fill=X, pady=(0, 5))

        # 이름 검색
        name_frame = tb.Frame(search_row1)
        name_frame.pack(side=LEFT, fill=X, expand=False, padx=(0, 5))
        tb.Label(
            name_frame,
            text="이름",
            font=("맑은 고딕", 9),
            width=10,
            anchor=W
        ).pack(side=LEFT)
        self.search_name_var = tb.StringVar()
        tb.Entry(
            name_frame,
            textvariable=self.search_name_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.search_name_var.trace('w', lambda *args: self.apply_filters())

        # 학년 검색
        grade_frame = tb.Frame(search_row1)
        grade_frame.pack(side=LEFT, fill=X, expand=False, padx=(0, 5))
        tb.Label(
            grade_frame,
            text="학년",
            font=("맑은 고딕", 9),
            width=10,
            anchor=W
        ).pack(side=LEFT)
        self.search_grade_var = tb.StringVar()
        tb.Entry(
            grade_frame,
            textvariable=self.search_grade_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.search_grade_var.trace('w', lambda *args: self.apply_filters())

        # 반 검색
        class_frame = tb.Frame(search_row1)
        class_frame.pack(side=LEFT, fill=X, expand=False)
        tb.Label(
            class_frame,
            text="반",
            font=("맑은 고딕", 9),
            width=10,
            anchor=W
        ).pack(side=LEFT)
        self.search_class_var = tb.StringVar()
        tb.Entry(
            class_frame,
            textvariable=self.search_class_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.search_class_var.trace('w', lambda *args: self.apply_filters())

        # 두 번째 줄: 학교, 전화번호
        search_row2 = tb.Frame(parent)
        search_row2.pack(fill=X, pady=(0, 8))

        # 학교 검색
        school_frame = tb.Frame(search_row2)
        school_frame.pack(side=LEFT, fill=X, expand=False, padx=(0, 5))
        tb.Label(
            school_frame,
            text="학교",
            font=("맑은 고딕", 9),
            width=10,
            anchor=W
        ).pack(side=LEFT)
        self.search_school_var = tb.StringVar()
        tb.Entry(
            school_frame,
            textvariable=self.search_school_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.search_school_var.trace('w', lambda *args: self.apply_filters())

        # 전화번호 검색
        phone_frame = tb.Frame(search_row2)
        phone_frame.pack(side=LEFT, fill=X, expand=False)
        tb.Label(
            phone_frame,
            text="전화번호",
            font=("맑은 고딕", 9),
            width=10,
            anchor=W
        ).pack(side=LEFT)
        self.search_phone_var = tb.StringVar()
        tb.Entry(
            phone_frame,
            textvariable=self.search_phone_var,
            font=("맑은 고딕", 9)
        ).pack(side=LEFT, fill=X, expand=True)
        self.search_phone_var.trace('w', lambda *args: self.apply_filters())

        # === Excel 버튼들 ===
        excel_frame = tb.Frame(parent)
        excel_frame.pack(fill=X, pady=(0, 7))

        tb.Button(
            excel_frame,
            text="📥 Excel 가져오기",
            bootstyle="primary",
            command=self.import_from_excel,
            width=20
        ).pack(side=LEFT, padx=(0, 5), fill=X, expand=True)

        tb.Button(
            excel_frame,
            text="📤 Excel 내보내기",
            bootstyle="primary",
            command=self.export_to_excel,
            width=20
        ).pack(side=LEFT, fill=X, expand=True)

        # === 일괄 작업 버튼 ===
        batch_frame = tb.Frame(parent)
        batch_frame.pack(fill=X, pady=(0, 7))

        tb.Button(
            batch_frame,
            text="🗑️ 선택 학생 삭제",
            bootstyle="danger",
            command=self.delete_selected_students,
            width=20
        ).pack(fill=X)

        # === 학생 목록 (Treeview) ===
        list_frame = tb.Frame(parent)
        list_frame.pack(fill=BOTH, expand=True)

        # 스크롤바
        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        # Treeview
        columns = ('check', 'name', 'grade', 'school', 'student_phone', 'parent_phone')
        self.tree = tb.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            selectmode='browse',
            bootstyle="info"
        )

        # 컬럼 설정
        self.tree.heading('check', text='☐ 전체', command=self.toggle_select_all)
        self.tree.heading('name', text='이름')
        self.tree.heading('grade', text='학년')
        self.tree.heading('school', text='학교')
        self.tree.heading('student_phone', text='학생 연락처')
        self.tree.heading('parent_phone', text='학부모 연락처')

        self.tree.column('check', width=60, anchor=CENTER)
        self.tree.column('name', width=100, anchor=CENTER)
        self.tree.column('grade', width=80, anchor=CENTER)
        self.tree.column('school', width=150, anchor=CENTER)
        self.tree.column('student_phone', width=120, anchor=CENTER)
        self.tree.column('parent_phone', width=120, anchor=CENTER)

        self.tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)

        # 이벤트 바인딩
        self.tree.bind('<Button-1>', self.on_tree_click)
        self.tree.bind('<Double-1>', lambda e: self.load_student_detail())

    def clear_all_filters(self):
        """모든 검색 필터 초기화"""
        self.search_name_var.set("")
        self.search_grade_var.set("")
        self.search_class_var.set("")
        self.search_school_var.set("")
        self.search_phone_var.set("")
        # apply_filters()는 자동으로 호출됨 (trace로 연결됨)

    def apply_filters(self):
        """
        모든 검색 필터를 적용하여 학생 목록 표시
        각 검색창의 조건을 AND로 결합
        """
        # 기존 항목 삭제
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 검색 조건 가져오기
        name_filter = self.search_name_var.get().strip().lower()
        grade_filter = self.search_grade_var.get().strip().lower()
        class_filter = self.search_class_var.get().strip().lower()
        school_filter = self.search_school_var.get().strip().lower()
        phone_filter = self.search_phone_var.get().strip().lower()

        # 모든 학생 조회
        all_students = self.db.get_all_students()

        # 필터링
        filtered_students = []
        for student in all_students:
            try:
                # sqlite3.Row 객체는 딕셔너리처럼 접근 (get 메서드 대신 직접 접근)
                # 각 조건을 확인 (AND 조건)
                student_name = str(student['name'] if student['name'] else '').lower()
                student_grade = str(student['grade'] if student['grade'] else '').lower()
                student_class = str(student['class_name'] if student['class_name'] else '').lower()
                student_school = str(student['school'] if student['school'] else '').lower()
                student_phone_num = str(student['student_phone'] if student['student_phone'] else '').lower()
                parent_phone_num = str(student['parent_phone'] if student['parent_phone'] else '').lower()

                # 이름 필터
                if name_filter and name_filter not in student_name:
                    continue

                # 학년 필터
                if grade_filter and grade_filter not in student_grade:
                    continue

                # 반 필터
                if class_filter and class_filter not in student_class:
                    continue

                # 학교 필터
                if school_filter and school_filter not in student_school:
                    continue

                # 전화번호 필터 (학생 또는 학부모)
                if phone_filter:
                    if phone_filter not in student_phone_num and phone_filter not in parent_phone_num:
                        continue

                # 모든 조건을 통과한 학생
                filtered_students.append(student)

            except (KeyError, TypeError) as e:
                # 필드가 없거나 타입 오류 발생 시 해당 학생 스킵
                print(f"[WARNING] 학생 데이터 처리 오류: {e}")  # 이모지 제거
                continue

        # 결과 표시
        for student in filtered_students:
            check_mark = '☑' if student['id'] in self.checked_students else '☐'

            self.tree.insert('', END, iid=student['id'], values=(
                check_mark,
                student['name'] if student['name'] else '',
                student['grade'] if student['grade'] else '',
                student['school'] if student['school'] else '',
                student['student_phone'] if student['student_phone'] else '',
                student['parent_phone'] if student['parent_phone'] else ''
            ))

        # 검색 결과 개수 표시
        total_count = len(all_students)
        result_count = len(filtered_students)

        # 필터가 적용되었는지 확인
        has_filter = any([name_filter, grade_filter, class_filter, school_filter, phone_filter])

        if has_filter:
            self.stats_label.config(
                text=f"검색 결과: {result_count}명 / 전체 {total_count}명",
                bootstyle="warning"
            )
        else:
            self.stats_label.config(
                text=f"총 {total_count}명",
                bootstyle="info"
            )

        self.update_selected_count()
        self.update_tree_display()

    def on_tree_click(self, event):
        """트리뷰 클릭 이벤트"""
        region = self.tree.identify_region(event.x, event.y)
        column = self.tree.identify_column(event.x)

        # 체크박스 컬럼 클릭
        if column == '#1':
            item = self.tree.identify_row(event.y)
            if item:
                self.toggle_check(item)

    def toggle_check(self, item_id):
        """개별 학생 체크 토글"""
        student_id = int(item_id)

        if student_id in self.checked_students:
            self.checked_students.remove(student_id)
        else:
            self.checked_students.add(student_id)

        self.update_tree_display()
        self.update_selected_count()

    def toggle_select_all(self):
        """전체 선택/해제"""
        self.select_all_state = not self.select_all_state

        if self.select_all_state:
            # 모든 학생 선택
            for item in self.tree.get_children():
                student_id = int(item)
                self.checked_students.add(student_id)
        else:
            # 모든 학생 선택 해제
            self.checked_students.clear()

        self.update_tree_display()
        self.update_selected_count()

    def update_tree_display(self):
        """트리뷰 체크 표시 업데이트"""
        for item in self.tree.get_children():
            student_id = int(item)
            values = list(self.tree.item(item, 'values'))

            # 체크 상태 업데이트
            if student_id in self.checked_students:
                values[0] = '☑'
            else:
                values[0] = '☐'

            self.tree.item(item, values=values)

        # 헤더 업데이트
        if len(self.checked_students) == len(self.tree.get_children()) and len(self.tree.get_children()) > 0:
            self.tree.heading('check', text='☑ 전체')
            self.select_all_state = True
        else:
            self.tree.heading('check', text='☐ 전체')
            self.select_all_state = False

    def update_selected_count(self):
        """선택된 학생 수 업데이트"""
        count = len(self.checked_students)
        self.selected_label.config(text=f"선택: {count}명")

    def delete_selected_students(self):
        """선택된 학생들 삭제"""
        if not self.checked_students:
            messagebox.showwarning("경고", "삭제할 학생을 선택해주세요!")
            return

        count = len(self.checked_students)
        result = messagebox.askyesno(
            "확인",
            f"선택한 {count}명의 학생을 삭제하시겠습니까?\n(출석, 성적 기록도 함께 삭제됩니다)"
        )

        if result:
            try:
                for student_id in list(self.checked_students):
                    self.db.delete_student(student_id)

                messagebox.showinfo("성공", f"✅ {count}명의 학생이 삭제되었습니다.")
                self.checked_students.clear()
                self.apply_filters()

            except Exception as e:
                messagebox.showerror("오류", f"삭제 실패:\n{e}")

    def create_detail_section(self, parent):
        """학생 정보 입력/수정 섹션"""
        # 타이틀
        title_frame = tb.Frame(parent, bootstyle="primary")
        title_frame.pack(fill=X, pady=(0, 15))

        self.detail_title = tb.Label(
            title_frame,
            text="➕ 새 학생 추가",
            font=("맑은 고딕", 14, "bold"),
            bootstyle="inverse-primary"
        )
        self.detail_title.pack(pady=10)

        # 입력 폼
        form_frame = tb.Frame(parent)
        form_frame.pack(fill=BOTH, expand=True, padx=10)

        # 입력 필드들
        self.name_var = tb.StringVar()
        self.grade_var = tb.StringVar()
        self.class_var = tb.StringVar()
        self.school_var = tb.StringVar()
        self.student_phone_var = tb.StringVar()
        self.parent_phone_var = tb.StringVar()

        fields = [
            ("이름 *", self.name_var),
            ("학년", self.grade_var),
            ("반", self.class_var),
            ("학교", self.school_var),
            ("학생 전화번호", self.student_phone_var),
            ("학부모 전화번호", self.parent_phone_var),
        ]

        for label_text, var in fields:
            field_frame = tb.Frame(form_frame)
            field_frame.pack(fill=X, pady=8)

            tb.Label(
                field_frame,
                text=label_text,
                font=("맑은 고딕", 10),
                width=15,
                anchor=W
            ).pack(side=LEFT)

            tb.Entry(
                field_frame,
                textvariable=var,
                font=("맑은 고딕", 10)
            ).pack(side=LEFT, fill=X, expand=True)

        # 메모 (여러 줄)
        memo_label_frame = tb.Frame(form_frame)
        memo_label_frame.pack(fill=X, pady=(8, 3))

        tb.Label(
            memo_label_frame,
            text="메모 (특이사항)",
            font=("맑은 고딕", 10),
            anchor=W
        ).pack(side=LEFT)

        self.memo_text = tb.Text(
            form_frame,
            height=5,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        self.memo_text.pack(fill=BOTH, expand=True, pady=(0, 10))

        # 버튼들
        button_frame = tb.Frame(form_frame)
        button_frame.pack(fill=X, pady=10)

        tb.Button(
            button_frame,
            text="➕ 추가",
            bootstyle="success",
            command=self.add_student,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="💾 저장",
            bootstyle="success",
            command=self.update_student,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="🗑️ 삭제",
            bootstyle="danger",
            command=self.delete_student,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            button_frame,
            text="🔄 초기화",
            bootstyle="info",
            command=self.clear_form,
            width=12
        ).pack(side=LEFT, padx=5)

    def load_initial_data(self):
        """초기 데이터 로드"""
        self.apply_filters()

    def load_student_detail(self):
        """선택된 학생 정보 로드"""
        selected = self.tree.selection()
        if not selected:
            return

        student_id = int(selected[0])
        student = self.db.get_student_by_id(student_id)

        if not student:
            return

        # 폼에 데이터 채우기
        self.selected_student_id = student_id
        self.name_var.set(student['name'] or '')
        self.grade_var.set(student['grade'] or '')
        self.class_var.set(student['class_name'] or '')
        self.school_var.set(student['school'] or '')
        self.student_phone_var.set(student['student_phone'] or '')
        self.parent_phone_var.set(student['parent_phone'] or '')

        self.memo_text.delete(1.0, END)
        if student['memo']:
            self.memo_text.insert(1.0, student['memo'])

        # 타이틀 변경
        self.detail_title.config(text=f"✏️ {student['name']} 학생 정보")

    def add_student(self):
        """학생 추가"""
        name = self.name_var.get().strip()

        if not name:
            messagebox.showwarning("경고", "이름은 필수 입력 항목입니다!")
            return

        try:
            student_id = self.db.add_student(
                name=name,
                grade=self.grade_var.get().strip() or None,
                class_name=self.class_var.get().strip() or None,
                school=self.school_var.get().strip() or None,
                student_phone=self.student_phone_var.get().strip() or None,
                parent_phone=self.parent_phone_var.get().strip() or None,
                memo=self.memo_text.get(1.0, END).strip() or None
            )

            messagebox.showinfo("성공", f"✅ {name} 학생이 추가되었습니다!")
            self.clear_form()
            self.clear_all_filters()

        except Exception as e:
            messagebox.showerror("오류", f"학생 추가 실패:\n{e}")

    def update_student(self):
        """학생 정보 수정"""
        if not self.selected_student_id:
            messagebox.showwarning("경고", "수정할 학생을 선택해주세요!")
            return

        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("경고", "이름은 필수 입력 항목입니다!")
            return

        try:
            self.db.update_student(
                self.selected_student_id,
                name=name,
                grade=self.grade_var.get().strip() or None,
                class_name=self.class_var.get().strip() or None,
                school=self.school_var.get().strip() or None,
                student_phone=self.student_phone_var.get().strip() or None,
                parent_phone=self.parent_phone_var.get().strip() or None,
                memo=self.memo_text.get(1.0, END).strip() or None
            )

            messagebox.showinfo("성공", f"✅ {name} 학생 정보가 수정되었습니다!")
            self.clear_form()
            self.apply_filters()

        except Exception as e:
            messagebox.showerror("오류", f"정보 수정 실패:\n{e}")

    def delete_student(self):
        """학생 삭제"""
        if not self.selected_student_id:
            messagebox.showwarning("경고", "삭제할 학생을 선택해주세요!")
            return

        name = self.name_var.get()

        result = messagebox.askyesno(
            "확인",
            f"정말 {name} 학생을 삭제하시겠습니까?\n(출석, 성적 기록도 함께 삭제됩니다)"
        )

        if result:
            try:
                self.db.delete_student(self.selected_student_id)
                messagebox.showinfo("성공", f"✅ {name} 학생이 삭제되었습니다.")
                self.clear_form()
                self.apply_filters()

            except Exception as e:
                messagebox.showerror("오류", f"삭제 실패:\n{e}")

    def clear_form(self):
        """폼 초기화"""
        self.selected_student_id = None
        self.name_var.set('')
        self.grade_var.set('')
        self.class_var.set('')
        self.school_var.set('')
        self.student_phone_var.set('')
        self.parent_phone_var.set('')
        self.memo_text.delete(1.0, END)
        self.detail_title.config(text="➕ 새 학생 추가")

    def import_from_excel(self):
        """Excel에서 가져오기"""
        filename = filedialog.askopenfilename(
            title="학생 명단 Excel 선택",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )

        if not filename:
            return

        try:
            result = self.db.import_from_excel(filename)

            message = f"""
Excel 가져오기 완료!

✅ 성공: {result['success']}명
⭐ 중복: {result['skip']}명
❌ 실패: {result['fail']}명
            """

            messagebox.showinfo("완료", message)
            self.apply_filters()

        except Exception as e:
            messagebox.showerror("오류", f"Excel 가져오기 실패:\n{e}")

    def export_to_excel(self):
        """Excel로 내보내기"""
        filename = filedialog.asksaveasfilename(
            title="저장 위치 선택",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialfile=f"학생명단_{datetime.now().strftime('%Y%m%d')}.xlsx"
        )

        if not filename:
            return

        try:
            self.db.export_to_excel(filename)
            messagebox.showinfo("성공", f"✅ Excel 파일이 저장되었습니다!\n\n{filename}")

        except Exception as e:
            messagebox.showerror("오류", f"Excel 내보내기 실패:\n{e}")

    def __del__(self):
        """소멸자: DB 연결 종료"""
        if hasattr(self, 'db') and self.db:
            self.db.close()


def main():
    """독립 실행"""
    root = tb.Window(themename="minty")
    app = StudentManagerLauncher(root, standalone=True)
    root.mainloop()


if __name__ == "__main__":
    main()