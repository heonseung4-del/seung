# -*- coding: utf-8 -*-
"""
성적 분석 시스템 (삭제 기능 추가)
시험지 정보와 채점 결과를 조회하고 분석하는 UI
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
from datetime import datetime
import sqlite3

# database_manager 임포트
try:
    from database_manager import DatabaseManager
except ImportError:
    # 상대 경로로 시도
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    from database_manager import DatabaseManager


class ExamAnalysisLauncher:
    """성적 분석 런처 (삭제 기능 추가)"""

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
            self.root = ttkb.Window(themename="litera")
            self.root.title("📊 성적 분석 시스템")
            self.root.geometry("1400x900")
        else:
            self.root = parent

        # 데이터베이스 연결 - module/data/database/ 경로 사용
        current_file = os.path.abspath(__file__)  # module/modules/xxx.py
        modules_dir = os.path.dirname(current_file)  # module/modules/
        project_root = os.path.dirname(modules_dir)  # module/
        db_path = os.path.join(project_root, "data", "database", "class_management.db")
        self.db = DatabaseManager(db_path=db_path)
        self.db.connect()

        # 선택된 시험지와 세션
        self.selected_exam_id = None
        self.selected_session_id = None

        # UI 구성
        self.create_ui()

        # 초기 데이터 로드
        self.load_exam_list()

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
            text="📊 성적 분석",
            font=("맑은 고딕", 16, "bold")
        )
        title_label.pack(side=LEFT)

        # 새로고침 버튼
        refresh_btn = ttkb.Button(
            title_frame,
            text="🔄 새로고침",
            command=self.refresh_all,
            bootstyle="info"
        )
        refresh_btn.pack(side=RIGHT)

        # ============================================================
        # 좌측: 시험지 목록
        # ============================================================
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 5))

        # 시험지 목록 헤더
        exam_header = ttk.Frame(left_frame)
        exam_header.pack(fill=X, pady=(0, 5))

        exam_label = ttk.Label(
            exam_header,
            text="📝 시험지 목록",
            font=("맑은 고딕", 12, "bold")
        )
        exam_label.pack(side=LEFT)

        # 시험지 삭제 버튼 추가
        delete_exam_btn = ttkb.Button(
            exam_header,
            text="🗑️ 시험지 삭제",
            command=self.delete_selected_exam,
            bootstyle="danger",
            width=12
        )
        delete_exam_btn.pack(side=RIGHT, padx=5)

        # 시험지 목록 트리뷰
        exam_tree_frame = ttk.Frame(left_frame)
        exam_tree_frame.pack(fill=BOTH, expand=True)

        # 스크롤바
        exam_scroll_y = ttk.Scrollbar(exam_tree_frame, orient=VERTICAL)
        exam_scroll_y.pack(side=RIGHT, fill=Y)

        exam_scroll_x = ttk.Scrollbar(exam_tree_frame, orient=HORIZONTAL)
        exam_scroll_x.pack(side=BOTTOM, fill=X)

        # 트리뷰
        self.exam_tree = ttk.Treeview(
            exam_tree_frame,
            columns=("id", "name", "date", "subject", "grade", "sessions"),
            show="headings",
            yscrollcommand=exam_scroll_y.set,
            xscrollcommand=exam_scroll_x.set
        )

        exam_scroll_y.config(command=self.exam_tree.yview)
        exam_scroll_x.config(command=self.exam_tree.xview)

        # 컬럼 설정
        self.exam_tree.heading("id", text="ID")
        self.exam_tree.heading("name", text="시험지명")
        self.exam_tree.heading("date", text="시험일자")
        self.exam_tree.heading("subject", text="과목")
        self.exam_tree.heading("grade", text="학년")
        self.exam_tree.heading("sessions", text="채점횟수")

        self.exam_tree.column("id", width=50, anchor=CENTER)
        self.exam_tree.column("name", width=500)
        self.exam_tree.column("date", width=100, anchor=CENTER)
        self.exam_tree.column("subject", width=80, anchor=CENTER)
        self.exam_tree.column("grade", width=80, anchor=CENTER)
        self.exam_tree.column("sessions", width=80, anchor=CENTER)

        self.exam_tree.pack(fill=BOTH, expand=True)

        # 시험지 선택 이벤트
        self.exam_tree.bind("<<TreeviewSelect>>", self.on_exam_selected)

        # 시험지 우클릭 메뉴
        self.exam_context_menu = tk.Menu(self.root, tearoff=0)
        self.exam_context_menu.add_command(
            label="🗑️ 시험지 삭제",
            command=self.delete_selected_exam
        )
        self.exam_tree.bind("<Button-3>", self.show_exam_context_menu)

        # ============================================================
        # 우측: 채점 세션 목록 및 상세 정보
        # ============================================================
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(5, 0))

        # 상단: 채점 세션 목록
        session_frame = ttk.Frame(right_frame)
        session_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        # 채점 세션 헤더
        session_header = ttk.Frame(session_frame)
        session_header.pack(fill=X, pady=(0, 5))

        session_label = ttk.Label(
            session_header,
            text="📋 채점 세션 목록",
            font=("맑은 고딕", 12, "bold")
        )
        session_label.pack(side=LEFT)

        # 세션 삭제 버튼 추가
        delete_session_btn = ttkb.Button(
            session_header,
            text="🗑️ 세션 삭제",
            command=self.delete_selected_session,
            bootstyle="danger",
            width=12
        )
        delete_session_btn.pack(side=RIGHT, padx=5)

        # 채점 세션 트리뷰
        session_tree_frame = ttk.Frame(session_frame)
        session_tree_frame.pack(fill=BOTH, expand=True)

        # 스크롤바
        session_scroll_y = ttk.Scrollbar(session_tree_frame, orient=VERTICAL)
        session_scroll_y.pack(side=RIGHT, fill=Y)

        session_scroll_x = ttk.Scrollbar(session_tree_frame, orient=HORIZONTAL)
        session_scroll_x.pack(side=BOTTOM, fill=X)

        # 트리뷰
        self.session_tree = ttk.Treeview(
            session_tree_frame,
            columns=("id", "name", "date", "students", "obj_q", "subj_q", "avg"),
            show="headings",
            yscrollcommand=session_scroll_y.set,
            xscrollcommand=session_scroll_x.set
        )

        session_scroll_y.config(command=self.session_tree.yview)
        session_scroll_x.config(command=self.session_tree.xview)

        # 컬럼 설정
        self.session_tree.heading("id", text="ID")
        self.session_tree.heading("name", text="세션명")
        self.session_tree.heading("date", text="채점일자")
        self.session_tree.heading("students", text="학생수")
        self.session_tree.heading("obj_q", text="객관식")
        self.session_tree.heading("subj_q", text="주관식")
        self.session_tree.heading("avg", text="평균")

        self.session_tree.column("id", width=50, anchor=CENTER)
        self.session_tree.column("name", width=400)
        self.session_tree.column("date", width=100, anchor=CENTER)
        self.session_tree.column("students", width=80, anchor=CENTER)
        self.session_tree.column("obj_q", width=80, anchor=CENTER)
        self.session_tree.column("subj_q", width=80, anchor=CENTER)
        self.session_tree.column("avg", width=80, anchor=CENTER)

        self.session_tree.pack(fill=BOTH, expand=True)

        # 세션 선택 이벤트
        self.session_tree.bind("<<TreeviewSelect>>", self.on_session_selected)

        # 세션 우클릭 메뉴
        self.session_context_menu = tk.Menu(self.root, tearoff=0)
        self.session_context_menu.add_command(
            label="🗑️ 세션 삭제",
            command=self.delete_selected_session
        )
        self.session_tree.bind("<Button-3>", self.show_session_context_menu)

        # 하단: 학생별 결과 목록
        result_frame = ttk.Frame(right_frame)
        result_frame.pack(fill=BOTH, expand=True)

        # 결과 헤더
        result_header = ttk.Frame(result_frame)
        result_header.pack(fill=X, pady=(0, 5))

        result_label = ttk.Label(
            result_header,
            text="👥 학생별 채점 결과",
            font=("맑은 고딕", 12, "bold")
        )
        result_label.pack(side=LEFT)

        # 학생 수동 추가 버튼
        add_student_btn = ttkb.Button(
            result_header,
            text="➕ 학생 추가",
            command=self.add_student_manually,
            bootstyle="success",
            width=12
        )
        add_student_btn.pack(side=RIGHT, padx=5)

        # 선택 삭제 버튼 추가
        delete_selected_btn = ttkb.Button(
            result_header,
            text="🗑️ 선택 삭제",
            command=self.delete_selected_results,
            bootstyle="danger",
            width=12
        )
        delete_selected_btn.pack(side=RIGHT, padx=5)

        # 엑셀 내보내기 버튼
        export_btn = ttkb.Button(
            result_header,
            text="📊 엑셀 내보내기",
            command=self.export_to_excel,
            bootstyle="primary"
        )
        export_btn.pack(side=RIGHT, padx=5)

        # 상세보기 버튼
        detail_btn = ttkb.Button(
            result_header,
            text="🔍 문제별 답안 보기",
            command=self.show_answer_detail,
            bootstyle="info"
        )
        detail_btn.pack(side=RIGHT)

        # 결과 트리뷰
        result_tree_frame = ttk.Frame(result_frame)
        result_tree_frame.pack(fill=BOTH, expand=True)

        # 스크롤바
        result_scroll_y = ttk.Scrollbar(result_tree_frame, orient=VERTICAL)
        result_scroll_y.pack(side=RIGHT, fill=Y)

        result_scroll_x = ttk.Scrollbar(result_tree_frame, orient=HORIZONTAL)
        result_scroll_x.pack(side=BOTTOM, fill=X)

        # 트리뷰 (체크박스 추가)
        self.result_tree = ttk.Treeview(
            result_tree_frame,
            columns=("check", "id", "name", "obj_score", "subj_score", "total", "percent", "wrong"),
            show="tree headings",  # tree 컬럼 표시 (체크박스용)
            yscrollcommand=result_scroll_y.set,
            xscrollcommand=result_scroll_x.set
        )

        result_scroll_y.config(command=self.result_tree.yview)
        result_scroll_x.config(command=self.result_tree.xview)

        # 컬럼 설정
        self.result_tree.heading("#0", text="☑")  # 체크박스 컬럼
        self.result_tree.heading("check", text="")
        self.result_tree.heading("id", text="ID")
        self.result_tree.heading("name", text="학생이름")
        self.result_tree.heading("obj_score", text="객관식")
        self.result_tree.heading("subj_score", text="주관식")
        self.result_tree.heading("total", text="총점")
        self.result_tree.heading("percent", text="정답률")
        self.result_tree.heading("wrong", text="오답수")

        self.result_tree.column("#0", width=40, anchor=CENTER)
        self.result_tree.column("check", width=0, stretch=False)  # 숨김
        self.result_tree.column("id", width=50, anchor=CENTER)
        self.result_tree.column("name", width=120)
        self.result_tree.column("obj_score", width=100, anchor=CENTER)
        self.result_tree.column("subj_score", width=100, anchor=CENTER)
        self.result_tree.column("total", width=100, anchor=CENTER)
        self.result_tree.column("percent", width=100, anchor=CENTER)
        self.result_tree.column("wrong", width=100, anchor=CENTER)

        self.result_tree.pack(fill=BOTH, expand=True)

        # 체크박스 클릭 이벤트
        self.result_tree.bind("<Button-1>", self.toggle_checkbox)

        # 더블클릭으로 이름 수정
        self.result_tree.bind("<Double-Button-1>", self.on_student_name_doubleclick)

    def load_exam_list(self):
        """시험지 목록 로드"""
        try:
            # 기존 데이터 삭제
            for item in self.exam_tree.get_children():
                self.exam_tree.delete(item)

            # DB에서 시험지 목록 조회
            cursor = self.db.conn.execute("""
                SELECT 
                    e.id,
                    e.exam_name,
                    e.exam_date,
                    e.subject,
                    e.grade,
                    COUNT(s.id) as session_count
                FROM exams e
                LEFT JOIN omr_grading_sessions s ON e.id = s.exam_id
                GROUP BY e.id
                ORDER BY e.exam_date DESC, e.id DESC
            """)

            exams = cursor.fetchall()

            # 트리뷰에 추가
            for exam in exams:
                self.exam_tree.insert("", END, values=(
                    exam[0],  # id
                    exam[1],  # name
                    exam[2],  # date
                    exam[3] or "",  # subject
                    exam[4] or "",  # grade
                    exam[5]  # sessions
                ))

            print(f"[OK] 시험지 {len(exams)}개 로드 완료")  # 이모지 제거

        except Exception as e:
            print(f"[ERROR] 시험지 목록 로드 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"시험지 목록을 불러오는 중 오류가 발생했습니다.\n{e}")

    def on_exam_selected(self, event):
        """시험지 선택 시"""
        selection = self.exam_tree.selection()
        if not selection:
            return

        item = self.exam_tree.item(selection[0])
        values = item['values']

        if values:
            self.selected_exam_id = values[0]
            print(f"[NOTE] 선택된 시험지 ID: {self.selected_exam_id}")  # 이모지 제거

            # 채점 세션 로드
            self.load_session_list()

    def load_session_list(self):
        """채점 세션 목록 로드"""
        if not self.selected_exam_id:
            return

        try:
            # 기존 데이터 삭제
            for item in self.session_tree.get_children():
                self.session_tree.delete(item)

            # 학생 결과도 초기화
            for item in self.result_tree.get_children():
                self.result_tree.delete(item)

            # DB에서 세션 목록 조회
            cursor = self.db.conn.execute("""
                SELECT 
                    s.id,
                    s.session_name,
                    s.grading_date,
                    COUNT(DISTINCT r.id) as student_count,
                    s.objective_questions,
                    s.subjective_questions,
                    ROUND(AVG(r.total_score), 1) as avg_score
                FROM omr_grading_sessions s
                LEFT JOIN omr_student_results r ON s.id = r.session_id
                WHERE s.exam_id = ?
                GROUP BY s.id
                ORDER BY s.grading_date DESC, s.id DESC
            """, (self.selected_exam_id,))

            sessions = cursor.fetchall()

            # 트리뷰에 추가
            for session in sessions:
                self.session_tree.insert("", END, values=(
                    session[0],  # id
                    session[1],  # name
                    session[2],  # date
                    session[3],  # students
                    session[4] or 0,  # obj_q
                    session[5] or 0,  # subj_q
                    f"{session[6]:.1f}" if session[6] else "0.0"  # avg
                ))

            print(f"[OK] 세션 {len(sessions)}개 로드 완료")  # 이모지 제거

        except Exception as e:
            print(f"[ERROR] 세션 목록 로드 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"세션 목록을 불러오는 중 오류가 발생했습니다.\n{e}")

    def on_session_selected(self, event):
        """세션 선택 시"""
        selection = self.session_tree.selection()
        if not selection:
            return

        item = self.session_tree.item(selection[0])
        values = item['values']

        if values:
            self.selected_session_id = values[0]
            print(f"[LIST] 선택된 세션 ID: {self.selected_session_id}")  # 이모지 제거

            # 학생별 결과 로드
            self.load_student_results()

    def load_student_results(self):
        """학생별 결과 로드"""
        if not self.selected_session_id:
            return

        try:
            # 기존 데이터 삭제
            for item in self.result_tree.get_children():
                self.result_tree.delete(item)

            # DB에서 학생 결과 조회
            cursor = self.db.conn.execute("""
                SELECT 
                    id,
                    student_name,
                    objective_score,
                    subjective_score,
                    total_score,
                    percentage,
                    wrong_questions
                FROM omr_student_results
                WHERE session_id = ?
                ORDER BY total_score DESC, student_name
            """, (self.selected_session_id,))

            results = cursor.fetchall()

            # 트리뷰에 추가 (체크박스 포함)
            for result in results:
                # 오답수 계산 (wrong_questions는 쉼표로 구분된 문자열)
                wrong_count = 0
                if result[6]:  # wrong_questions
                    wrong_count = len([q for q in result[6].split(',') if q.strip()])

                self.result_tree.insert("", END, text="☐", values=(
                    "unchecked",  # check 상태
                    result[0],  # id
                    result[1],  # name
                    f"{result[2]:.1f}" if result[2] else "0.0",  # obj_score
                    f"{result[3]:.1f}" if result[3] else "0.0",  # subj_score
                    f"{result[4]:.1f}" if result[4] else "0.0",  # total
                    f"{result[5]:.1f}%" if result[5] else "0.0%",  # percentage
                    wrong_count  # wrong_count (계산됨)
                ))

            print(f"[OK] 학생 결과 {len(results)}개 로드 완료")  # 이모지 제거

        except Exception as e:
            print(f"[ERROR] 학생 결과 로드 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"학생 결과를 불러오는 중 오류가 발생했습니다.\n{e}")

    def toggle_checkbox(self, event):
        """체크박스 토글"""
        # 클릭한 영역 확인
        region = self.result_tree.identify_region(event.x, event.y)

        if region == "tree":  # 체크박스 영역
            item = self.result_tree.identify_row(event.y)
            if item:
                # 현재 상태 확인
                current_text = self.result_tree.item(item, "text")
                current_values = self.result_tree.item(item, "values")

                # 상태 토글
                if current_values[0] == "unchecked":
                    self.result_tree.item(item, text="☑", values=("checked",) + current_values[1:])
                else:
                    self.result_tree.item(item, text="☐", values=("unchecked",) + current_values[1:])

    def show_answer_detail(self):
        """문제별 답안 상세보기"""
        selection = self.result_tree.selection()
        if not selection:
            messagebox.showwarning("선택 필요", "학생을 선택해주세요.")
            return

        item = self.result_tree.item(selection[0])
        values = item['values']

        if not values:
            return

        result_id = values[1]  # check 컬럼 때문에 인덱스 +1
        student_name = values[2]

        try:
            # DB에서 답안 상세 조회
            answers = self.db.get_omr_question_answers(result_id)

            if not answers:
                messagebox.showinfo("안내", "답안 데이터가 없습니다.")
                return

            # 상세보기 창
            detail_window = tk.Toplevel(self.root)
            detail_window.title(f"📝 {student_name} - 문제별 답안")
            detail_window.geometry("900x600")
            detail_window.transient(self.root)

            # 헤더
            header = ttk.Frame(detail_window, padding=10)
            header.pack(fill=X)

            header_label = ttk.Label(
                header,
                text=f"👤 {student_name} - 문제별 답안",
                font=("맑은 고딕", 14, "bold")
            )
            header_label.pack()

            # 트리뷰
            tree_frame = ttk.Frame(detail_window, padding=10)
            tree_frame.pack(fill=BOTH, expand=True)

            scroll_y = ttk.Scrollbar(tree_frame, orient=VERTICAL)
            scroll_y.pack(side=RIGHT, fill=Y)

            answer_tree = ttk.Treeview(
                tree_frame,
                columns=("q_num", "type", "student", "correct", "result"),
                show="headings",
                yscrollcommand=scroll_y.set
            )

            scroll_y.config(command=answer_tree.yview)

            # 컬럼 설정
            answer_tree.heading("q_num", text="문항")
            answer_tree.heading("type", text="유형")
            answer_tree.heading("student", text="학생답안")
            answer_tree.heading("correct", text="정답")
            answer_tree.heading("result", text="결과")

            answer_tree.column("q_num", width=80, anchor=CENTER)
            answer_tree.column("type", width=100, anchor=CENTER)
            answer_tree.column("student", width=250, anchor=CENTER)
            answer_tree.column("correct", width=250, anchor=CENTER)
            answer_tree.column("result", width=100, anchor=CENTER)

            answer_tree.pack(fill=BOTH, expand=True)

            # 데이터 추가
            for ans in answers:
                result_text = "⭕ 정답" if ans['is_correct'] else "❌ 오답"

                # 색상 태그
                tag = "correct" if ans['is_correct'] else "wrong"

                answer_tree.insert("", END, values=(
                    ans['question_number'],
                    ans['question_type'] or "",
                    ans['student_answer'] or "",
                    ans['correct_answer'] or "",
                    result_text
                ), tags=(tag,))

            # 태그 색상 설정
            answer_tree.tag_configure("correct", foreground="green")
            answer_tree.tag_configure("wrong", foreground="red")

            # 닫기 버튼
            close_btn = ttkb.Button(
                detail_window,
                text="닫기",
                command=detail_window.destroy,
                bootstyle="secondary"
            )
            close_btn.pack(pady=10)

        except Exception as e:
            print(f"[ERROR] 답안 상세보기 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"답안을 불러오는 중 오류가 발생했습니다.\n{e}")

    def export_to_excel(self):
        """엑셀로 내보내기"""
        if not self.selected_session_id:
            messagebox.showwarning("선택 필요", "채점 세션을 선택해주세요.")
            return

        try:
            # 세션 정보 조회
            session = self.db.get_omr_session(self.selected_session_id)

            if not session:
                messagebox.showerror("오류", "세션 정보를 찾을 수 없습니다.")
                return

            # 저장된 엑셀 파일 경로 확인
            excel_path = session.get('excel_file_path')

            if excel_path and os.path.exists(excel_path):
                # 파일 열기
                os.startfile(excel_path)
                print(f"[OK] 엑셀 파일 열기: {excel_path}")  # 이모지 제거
            else:
                messagebox.showinfo("안내", "저장된 엑셀 파일이 없습니다.\n새로 생성하시겠습니까?")

        except Exception as e:
            print(f"[ERROR] 엑셀 내보내기 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"엑셀 파일을 여는 중 오류가 발생했습니다.\n{e}")

    # ============================================================
    # 삭제 기능
    # ============================================================

    def delete_selected_results(self):
        """선택된 학생 결과 삭제"""
        # 체크된 항목 찾기
        checked_items = []
        for item in self.result_tree.get_children():
            values = self.result_tree.item(item, "values")
            if values[0] == "checked":
                checked_items.append((item, values[1], values[2]))  # item, id, name

        if not checked_items:
            messagebox.showwarning("선택 필요", "삭제할 학생을 체크해주세요.")
            return

        # 확인 메시지
        student_names = ", ".join([item[2] for item in checked_items])
        confirm = messagebox.askyesno(
            "삭제 확인",
            f"선택한 {len(checked_items)}명의 채점 결과를 삭제하시겠습니까?\n\n{student_names}\n\n이 작업은 되돌릴 수 없습니다."
        )

        if not confirm:
            return

        try:
            # DB에서 삭제
            for item_id, result_id, name in checked_items:
                # 답안 데이터 먼저 삭제
                self.db.conn.execute("""
                    DELETE FROM omr_question_answers
                    WHERE result_id = ?
                """, (result_id,))

                # 결과 데이터 삭제
                self.db.conn.execute("""
                    DELETE FROM omr_student_results
                    WHERE id = ?
                """, (result_id,))

                # 트리뷰에서 삭제
                self.result_tree.delete(item_id)

            self.db.conn.commit()

            messagebox.showinfo("완료", f"{len(checked_items)}명의 채점 결과가 삭제되었습니다.")
            print(f"[OK] {len(checked_items)}개 결과 삭제 완료")  # 이모지 제거

            # 세션 목록 새로고침 (학생수 업데이트)
            self.load_session_list()

        except Exception as e:
            self.db.conn.rollback()
            print(f"[ERROR] 결과 삭제 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"결과 삭제 중 오류가 발생했습니다.\n{e}")

    def show_exam_context_menu(self, event):
        """시험지 우클릭 메뉴 표시"""
        # 클릭한 아이템 선택
        item = self.exam_tree.identify_row(event.y)
        if item:
            self.exam_tree.selection_set(item)
            self.exam_context_menu.post(event.x_root, event.y_root)

    def show_session_context_menu(self, event):
        """세션 우클릭 메뉴 표시"""
        # 클릭한 아이템 선택
        item = self.session_tree.identify_row(event.y)
        if item:
            self.session_tree.selection_set(item)
            self.session_context_menu.post(event.x_root, event.y_root)

    def delete_selected_exam(self):
        """선택된 시험지 삭제"""
        selection = self.exam_tree.selection()
        if not selection:
            messagebox.showwarning("선택 필요", "삭제할 시험지를 선택해주세요.")
            return

        item = self.exam_tree.item(selection[0])
        values = item['values']

        if not values:
            return

        exam_id = values[0]
        exam_name = values[1]
        session_count = values[5]

        # 확인 메시지
        confirm = messagebox.askyesno(
            "삭제 확인",
            f"시험지 '{exam_name}'를 삭제하시겠습니까?\n\n"
            f"관련된 {session_count}개의 채점 세션과\n"
            f"모든 채점 결과가 함께 삭제됩니다.\n\n"
            f"이 작업은 되돌릴 수 없습니다."
        )

        if not confirm:
            return

        try:
            # 트랜잭션 시작
            # 1. 먼저 관련된 모든 답안 삭제
            self.db.conn.execute("""
                DELETE FROM omr_question_answers
                WHERE result_id IN (
                    SELECT r.id FROM omr_student_results r
                    JOIN omr_grading_sessions s ON r.session_id = s.id
                    WHERE s.exam_id = ?
                )
            """, (exam_id,))

            # 2. 학생 결과 삭제
            self.db.conn.execute("""
                DELETE FROM omr_student_results
                WHERE session_id IN (
                    SELECT id FROM omr_grading_sessions WHERE exam_id = ?
                )
            """, (exam_id,))

            # 3. 세션 삭제
            self.db.conn.execute("""
                DELETE FROM omr_grading_sessions
                WHERE exam_id = ?
            """, (exam_id,))

            # 4. 시험지 삭제
            self.db.conn.execute("""
                DELETE FROM exams
                WHERE id = ?
            """, (exam_id,))

            self.db.conn.commit()

            # UI 업데이트
            self.exam_tree.delete(selection[0])

            # 세션 및 결과 트리 초기화
            for item in self.session_tree.get_children():
                self.session_tree.delete(item)
            for item in self.result_tree.get_children():
                self.result_tree.delete(item)

            self.selected_exam_id = None
            self.selected_session_id = None

            messagebox.showinfo("완료", f"시험지 '{exam_name}'가 삭제되었습니다.")
            print(f"[OK] 시험지 삭제 완료: {exam_name}")  # 이모지 제거

        except Exception as e:
            self.db.conn.rollback()
            print(f"[ERROR] 시험지 삭제 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"시험지 삭제 중 오류가 발생했습니다.\n{e}")

    def delete_selected_session(self):
        """선택된 채점 세션 삭제"""
        selection = self.session_tree.selection()
        if not selection:
            messagebox.showwarning("선택 필요", "삭제할 세션을 선택해주세요.")
            return

        item = self.session_tree.item(selection[0])
        values = item['values']

        if not values:
            return

        session_id = values[0]
        session_name = values[1]
        student_count = values[3]

        # 확인 메시지
        confirm = messagebox.askyesno(
            "삭제 확인",
            f"채점 세션 '{session_name}'를 삭제하시겠습니까?\n\n"
            f"{student_count}명의 채점 결과가 함께 삭제됩니다.\n\n"
            f"이 작업은 되돌릴 수 없습니다."
        )

        if not confirm:
            return

        try:
            # 트랜잭션 시작
            # 1. 먼저 관련된 모든 답안 삭제
            self.db.conn.execute("""
                DELETE FROM omr_question_answers
                WHERE result_id IN (
                    SELECT id FROM omr_student_results WHERE session_id = ?
                )
            """, (session_id,))

            # 2. 학생 결과 삭제
            self.db.conn.execute("""
                DELETE FROM omr_student_results
                WHERE session_id = ?
            """, (session_id,))

            # 3. 세션 삭제
            self.db.conn.execute("""
                DELETE FROM omr_grading_sessions
                WHERE id = ?
            """, (session_id,))

            self.db.conn.commit()

            # UI 업데이트
            self.session_tree.delete(selection[0])

            # 결과 트리 초기화
            for item in self.result_tree.get_children():
                self.result_tree.delete(item)

            self.selected_session_id = None

            # 시험지 목록 새로고침 (세션 카운트 업데이트)
            self.load_exam_list()

            # 시험지가 선택되어 있으면 세션 목록 다시 로드
            if self.selected_exam_id:
                # 기존 선택 복원
                for item in self.exam_tree.get_children():
                    values = self.exam_tree.item(item, "values")
                    if values[0] == self.selected_exam_id:
                        self.exam_tree.selection_set(item)
                        self.load_session_list()
                        break

            messagebox.showinfo("완료", f"채점 세션 '{session_name}'가 삭제되었습니다.")
            print(f"[OK] 세션 삭제 완료: {session_name}")  # 이모지 제거

        except Exception as e:
            self.db.conn.rollback()
            print(f"[ERROR] 세션 삭제 오류: {e}")  # 이모지 제거
            messagebox.showerror("오류", f"세션 삭제 중 오류가 발생했습니다.\n{e}")

    def add_student_manually(self):
        """학생을 수동으로 추가 (OMR 스캔 없이) - O/X 직접 입력"""
        # 세션이 선택되어 있는지 확인
        if not self.selected_session_id:
            messagebox.showwarning("선택 필요", "먼저 채점 세션을 선택해주세요.")
            return

        try:
            # 1. 세션 정보 가져오기
            session = self.db.get_omr_session(self.selected_session_id)
            if not session:
                messagebox.showerror("오류", "세션 정보를 불러올 수 없습니다.")
                return

            exam_id = session['exam_id']
            if not exam_id:
                messagebox.showerror("오류", "이 세션은 시험지와 연결되어 있지 않습니다.")
                return

            # 2. 시험지 정보 가져오기
            exam_info = self.db.get_exam_by_id(exam_id)
            if not exam_info:
                messagebox.showerror("오류", "시험지 정보를 불러올 수 없습니다.")
                return

            exam_name = exam_info['exam_name']
            total_questions = exam_info['total_questions']

            # 3. O/X 입력 다이얼로그 표시 (간소화 버전)
            student_data = self.show_simple_ox_input_dialog(
                exam_name,
                total_questions
            )

            if not student_data:
                return  # 취소됨

            # 4. 데이터베이스에 저장
            self.save_simple_student_result(
                self.selected_session_id,
                student_data,
                total_questions
            )

            # 5. UI 새로고침
            self.load_student_results()
            messagebox.showinfo("완료", f"학생 '{student_data['name']}'이(가) 추가되었습니다.")

        except Exception as e:
            print(f"[ERROR] 학생 추가 오류: {e}")  # 이모지 제거
            import traceback
            traceback.print_exc()
            messagebox.showerror("오류", f"학생 추가 중 오류가 발생했습니다.\n{e}")

    def refresh_all(self):
        """전체 새로고침"""
        self.load_exam_list()

        # 기존 선택 유지
        if self.selected_exam_id:
            self.load_session_list()

        if self.selected_session_id:
            self.load_student_results()

        messagebox.showinfo("완료", "새로고침 완료!")

    def show_simple_ox_input_dialog(self, exam_name, total_questions):
        """간단한 O/X 입력 다이얼로그"""
        dialog = tk.Toplevel(self.root)
        dialog.title("학생 추가 (O/X 입력)")
        dialog.geometry("600x700")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (300)
        y = (dialog.winfo_screenheight() // 2) - (350)
        dialog.geometry(f"+{x}+{y}")

        # 메인 프레임
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill=BOTH, expand=True)

        # 시험지 정보
        info_frame = ttkb.Frame(main_frame, bootstyle="info", padding=10)
        info_frame.pack(fill=X, pady=(0, 15))

        info_label = ttk.Label(
            info_frame,
            text=f"📝 {exam_name} (총 {total_questions}문제)",
            font=("맑은 고딕", 11, "bold")
        )
        info_label.pack()

        # 스크롤 영역
        canvas = tk.Canvas(main_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 1. 학생 선택
        name_frame = ttk.LabelFrame(scrollable_frame, text="👤 학생 선택", padding=10)
        name_frame.pack(fill=X, pady=(0, 10))

        # 기존 학생 목록
        try:
            cursor = self.db.conn.execute("""
                SELECT DISTINCT name FROM students 
                WHERE is_active = 1
                ORDER BY name
            """)
            existing_students = [row[0] for row in cursor.fetchall()]
        except:
            existing_students = []

        if not existing_students:
            ttk.Label(
                name_frame,
                text="⚠️ 등록된 학생이 없습니다.",
                foreground="red"
            ).pack()

            ttk.Button(
                main_frame,
                text="확인",
                command=lambda: dialog.destroy()
            ).pack(pady=10)

            dialog.wait_window()
            return None

        name_var = tk.StringVar()
        name_combo = ttk.Combobox(
            name_frame,
            textvariable=name_var,
            values=existing_students,
            state='readonly',
            font=("맑은 고딕", 11),
            width=30
        )
        name_combo.pack(fill=X, pady=5)
        if existing_students:
            name_combo.current(0)

        # 2. O/X 입력
        ox_frame = ttk.LabelFrame(scrollable_frame, text="✏️ 정답 여부 (✓ = 맞음)", padding=10)
        ox_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        ttk.Label(
            ox_frame,
            text="맞은 문제에 체크하세요",
            font=("맑은 고딕", 9),
            foreground="gray"
        ).pack(anchor=W, pady=(0, 10))

        # 체크박스 변수들
        check_vars = {}

        # 그리드로 배치 (5개씩)
        grid_frame = ttk.Frame(ox_frame)
        grid_frame.pack(fill=BOTH, expand=True)

        for i in range(1, total_questions + 1):
            row = (i - 1) // 5
            col = (i - 1) % 5

            var = tk.BooleanVar(value=False)
            check_vars[i] = var

            cb_frame = ttk.Frame(grid_frame)
            cb_frame.grid(row=row, column=col, padx=8, pady=5, sticky=W)

            cb = ttkb.Checkbutton(
                cb_frame,
                text=f"{i}번",
                variable=var,
                bootstyle="success-round-toggle"
            )
            cb.pack()

        # 결과
        result = [None]

        def on_ok():
            student_name = name_var.get().strip()
            if not student_name:
                messagebox.showwarning("경고", "학생을 선택하세요.", parent=dialog)
                return

            # 맞은 문제/틀린 문제 파악
            correct_questions = []
            wrong_questions = []

            for q_num in range(1, total_questions + 1):
                if check_vars[q_num].get():
                    correct_questions.append(q_num)
                else:
                    wrong_questions.append(q_num)

            result[0] = {
                'name': student_name,
                'correct_questions': correct_questions,
                'wrong_questions': wrong_questions
            }
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        # 버튼
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=15)

        ttkb.Button(
            btn_frame,
            text="✅ 추가",
            command=on_ok,
            bootstyle="success",
            width=12
        ).pack(side=LEFT, padx=5)

        ttkb.Button(
            btn_frame,
            text="취소",
            command=on_cancel,
            bootstyle="secondary",
            width=12
        ).pack(side=LEFT, padx=5)

        dialog.bind("<Escape>", lambda e: on_cancel())
        dialog.wait_window()

        return result[0]

    def save_simple_student_result(self, session_id, student_data, total_questions):
        """간단한 O/X 결과를 DB에 저장"""
        try:
            # 학생 ID 찾기
            student_id = None
            student_name = student_data['name']

            cursor = self.db.conn.execute("""
                SELECT id FROM students 
                WHERE name = ? AND is_active = 1
                LIMIT 1
            """, (student_name,))

            result = cursor.fetchone()
            if result:
                student_id = result[0]

            # 점수 계산
            correct_count = len(student_data['correct_questions'])
            wrong_count = len(student_data['wrong_questions'])
            percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0

            # wrong_questions 문자열
            wrong_questions_str = ','.join(str(q) for q in student_data['wrong_questions']) if student_data[
                'wrong_questions'] else ''

            # DB 저장
            result_id = self.db.save_omr_student_result(
                session_id=session_id,
                student_id=student_id,
                student_name=student_name,
                image_file=None,
                objective_score=correct_count,
                objective_total=total_questions,
                subjective_score=0,
                subjective_total=0,
                total_score=correct_count,
                total_questions=total_questions,
                percentage=round(percentage, 1),
                wrong_questions=wrong_questions_str
            )

            # 세션 학생 수 업데이트
            self.db.conn.execute("""
                UPDATE omr_grading_sessions
                SET total_students = (
                    SELECT COUNT(*) FROM omr_student_results WHERE session_id = ?
                )
                WHERE id = ?
            """, (session_id, session_id))

            self.db.conn.commit()

            print(f"[OK] 학생 '{student_name}' 추가 완료 (맞음: {correct_count}/{total_questions}, 점수: {percentage:.1f}%)")  # 이모지 제거

        except Exception as e:
            self.db.conn.rollback()
            raise e

    def show_student_input_dialog(self, exam_name, obj_count, subj_count, answer_key, subjective_answers):
        """학생 정보 입력 다이얼로그"""
        dialog = tk.Toplevel(self.root)
        dialog.title("학생 수동 추가")
        dialog.geometry("700x800")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (350)
        y = (dialog.winfo_screenheight() // 2) - (400)
        dialog.geometry(f"+{x}+{y}")

        # 메인 프레임
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill=BOTH, expand=True)

        # 시험지 정보 표시
        info_frame = ttkb.Frame(main_frame, bootstyle="info", padding=10)
        info_frame.pack(fill=X, pady=(0, 15))

        info_text = f"📝 시험지: {exam_name}\n"
        info_text += f"객관식 {obj_count}문제 / 주관식 {subj_count}문제"

        info_label = ttk.Label(
            info_frame,
            text=info_text,
            font=("맑은 고딕", 10)
        )
        info_label.pack()

        # 스크롤 가능한 입력 영역
        canvas = tk.Canvas(main_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 1. 학생 이름 선택 (등록된 학생만)
        name_frame = ttk.LabelFrame(scrollable_frame, text="👤 학생 선택", padding=10)
        name_frame.pack(fill=X, pady=(0, 10))

        # 기존 학생 목록 가져오기
        try:
            cursor = self.db.conn.execute("""
                SELECT DISTINCT name FROM students 
                WHERE is_active = 1
                ORDER BY name
            """)
            existing_students = [row[0] for row in cursor.fetchall()]
        except:
            existing_students = []

        # 등록된 학생이 없는 경우 경고
        if not existing_students:
            no_student_label = ttk.Label(
                name_frame,
                text="⚠️ 등록된 학생이 없습니다. 먼저 '학생 관리' 탭에서 학생을 등록하세요.",
                font=("맑은 고딕", 10),
                foreground="red"
            )
            no_student_label.pack(pady=10)

            # 취소 버튼만 표시
            btn_frame = ttk.Frame(main_frame)
            btn_frame.pack(pady=15)

            cancel_btn = ttkb.Button(
                btn_frame,
                text="확인",
                command=lambda: dialog.destroy(),
                bootstyle="secondary",
                width=12
            )
            cancel_btn.pack()

            dialog.wait_window()
            return None

        # 드롭다운 전용 콤보박스 (readonly)
        name_var = tk.StringVar()
        name_entry = ttk.Combobox(
            name_frame,
            textvariable=name_var,
            font=("맑은 고딕", 12),
            width=28,
            values=existing_students,
            state='readonly'  # 직접 입력 불가, 선택만 가능
        )
        name_entry.pack(fill=X, pady=5)

        # 첫 번째 학생을 기본값으로 설정
        if existing_students:
            name_entry.current(0)

        name_entry.focus()

        # 안내 레이블
        help_label = ttk.Label(
            name_frame,
            text=f"💡 드롭다운에서 학생을 선택하세요 (총 {len(existing_students)}명)",
            font=("맑은 고딕", 9),
            foreground="gray"
        )
        help_label.pack(anchor=W, pady=(3, 0))

        # 2. 객관식 답안 입력
        if obj_count > 0:
            obj_frame = ttk.LabelFrame(scrollable_frame, text="✏️ 객관식 답안", padding=10)
            obj_frame.pack(fill=X, pady=(0, 10))

            obj_help = ttk.Label(
                obj_frame,
                text="각 문제의 답을 입력하세요 (예: 1번→3, 2번→1,2(복수정답), 3번→5)",
                font=("맑은 고딕", 9),
                foreground="gray"
            )
            obj_help.pack(anchor=W, pady=(0, 5))

            # 객관식 문제별 입력 필드
            obj_entries = {}
            obj_grid_frame = ttk.Frame(obj_frame)
            obj_grid_frame.pack(fill=BOTH, expand=True)

            for i in range(1, obj_count + 1):
                row = (i - 1) // 5  # 한 줄에 5개씩
                col = (i - 1) % 5

                q_frame = ttk.Frame(obj_grid_frame)
                q_frame.grid(row=row, column=col, padx=5, pady=5, sticky=W)

                ttk.Label(q_frame, text=f"{i}.", font=("맑은 고딕", 9)).pack(side=LEFT)

                entry = ttk.Entry(q_frame, font=("맑은 고딕", 10), width=8)
                entry.pack(side=LEFT, padx=(3, 0))
                obj_entries[i] = entry

        # 3. 주관식 답안 입력
        subj_entries = {}
        if subj_count > 0:
            subj_frame = ttk.LabelFrame(scrollable_frame, text="📝 주관식 답안", padding=10)
            subj_frame.pack(fill=X, pady=(0, 10))

            subj_help = ttk.Label(
                subj_frame,
                text="각 문제의 답을 입력하세요",
                font=("맑은 고딕", 9),
                foreground="gray"
            )
            subj_help.pack(anchor=W, pady=(0, 5))

            for q_num_str in subjective_answers.keys():
                q_num = int(q_num_str) if q_num_str.isdigit() else q_num_str

                q_input_frame = ttk.Frame(subj_frame)
                q_input_frame.pack(fill=X, pady=3)

                ttk.Label(
                    q_input_frame,
                    text=f"{q_num}번:",
                    font=("맑은 고딕", 10),
                    width=8
                ).pack(side=LEFT)

                entry = ttk.Entry(q_input_frame, font=("맑은 고딕", 10))
                entry.pack(side=LEFT, fill=X, expand=True, padx=(5, 0))
                subj_entries[q_num] = entry

        # 결과 저장 변수
        result = [None]

        def on_ok():
            """확인 버튼 클릭"""
            student_name = name_var.get().strip()

            # 학생이 선택되지 않았거나 유효하지 않은 경우
            if not student_name or student_name not in existing_students:
                messagebox.showwarning("경고", "학생을 선택하세요.", parent=dialog)
                return

            # 객관식 답안 수집
            obj_answers = {}
            if obj_count > 0:
                for q_num, entry in obj_entries.items():
                    answer_str = entry.get().strip()
                    if answer_str:
                        # 복수 정답 지원 (예: "1,2" → [1, 2])
                        try:
                            obj_answers[q_num] = [int(x.strip()) for x in answer_str.split(',')]
                        except ValueError:
                            messagebox.showwarning(
                                "경고",
                                f"{q_num}번 답이 올바르지 않습니다. 숫자만 입력하세요.",
                                parent=dialog
                            )
                            return

            # 주관식 답안 수집
            subj_user_answers = {}
            if subj_count > 0:
                for q_num, entry in subj_entries.items():
                    answer = entry.get().strip()
                    subj_user_answers[q_num] = answer

            result[0] = {
                'name': student_name,
                'obj_answers': obj_answers,
                'subj_answers': subj_user_answers
            }
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        # 버튼 프레임
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=15)

        ok_btn = ttkb.Button(
            btn_frame,
            text="✅ 추가",
            command=on_ok,
            bootstyle="success",
            width=12
        )
        ok_btn.pack(side=LEFT, padx=5)

        cancel_btn = ttkb.Button(
            btn_frame,
            text="취소",
            command=on_cancel,
            bootstyle="secondary",
            width=12
        )
        cancel_btn.pack(side=LEFT, padx=5)

        # ESC 키로 취소
        dialog.bind("<Escape>", lambda e: on_cancel())

        # 다이얼로그가 닫힐 때까지 대기
        dialog.wait_window()

        return result[0]

    def save_manual_student_result(self, session_id, student_data, answer_key, subjective_answers):
        """수동 입력된 학생 결과를 DB에 저장"""
        try:
            # 0. 학생 이름으로 students 테이블에서 student_id 찾기
            student_id = None
            student_name = student_data['name']

            cursor = self.db.conn.execute("""
                SELECT id FROM students 
                WHERE name = ? AND is_active = 1
                LIMIT 1
            """, (student_name,))

            result = cursor.fetchone()
            if result:
                student_id = result[0]
                print(f"[OK] 기존 학생 데이터와 연결: {student_name} (ID: {student_id})")  # 이모지 제거
            else:
                print(f"ℹ 신규 학생 이름으로 저장: {student_name} (students 테이블에 없음)")  # 이모지 제거

            # 1. 채점 수행
            obj_score = 0
            obj_total = len(answer_key)
            subj_score = 0
            subj_total = len(subjective_answers)
            wrong_questions = []

            # 객관식 채점
            obj_results = {}
            for q_num, correct_answers in answer_key.items():
                student_answer = student_data['obj_answers'].get(q_num, [])

                # 복수 정답: 정답과 학생 답이 완전히 일치해야 정답
                is_correct = set(student_answer) == set(correct_answers)
                obj_results[q_num] = is_correct

                if is_correct:
                    obj_score += 1
                else:
                    wrong_questions.append(str(q_num))

            # 주관식 채점
            subj_results = {}
            for q_num, correct_answer in subjective_answers.items():
                student_answer = student_data['subj_answers'].get(q_num, '')
                is_correct = student_answer.strip() == correct_answer.strip()
                subj_results[q_num] = is_correct

                if is_correct:
                    subj_score += 1
                else:
                    wrong_questions.append(str(q_num))

            # 총점 계산
            total_score = obj_score + subj_score
            total_questions = obj_total + subj_total
            percentage = (total_score / total_questions * 100) if total_questions > 0 else 0

            # 2. omr_student_results에 저장 (student_id 포함)
            result_id = self.db.save_omr_student_result(
                session_id=session_id,
                student_id=student_id,  # 찾은 student_id 전달 (없으면 None)
                student_name=student_data['name'],
                image_file=None,  # 수동 입력이므로 이미지 없음
                objective_score=obj_score,
                objective_total=obj_total,
                subjective_score=subj_score,
                subjective_total=subj_total,
                total_score=total_score,
                total_questions=total_questions,
                percentage=round(percentage, 1),
                wrong_questions=','.join(wrong_questions) if wrong_questions else ''  # ✅ None 대신 빈 문자열
            )

            # 3. omr_question_answers에 문제별 답안 저장
            # 객관식
            for q_num, is_correct in obj_results.items():
                student_ans = student_data['obj_answers'].get(q_num, [])
                correct_ans = answer_key.get(q_num, [])

                self.db.save_omr_question_answer(
                    result_id=result_id,
                    question_number=str(q_num),
                    question_type='객관식',
                    student_answer=','.join(map(str, student_ans)),
                    correct_answer=','.join(map(str, correct_ans)),
                    is_correct=is_correct
                )

            # 주관식
            for q_num, is_correct in subj_results.items():
                student_ans = student_data['subj_answers'].get(q_num, '')
                correct_ans = subjective_answers.get(q_num, '')

                self.db.save_omr_question_answer(
                    result_id=result_id,
                    question_number=str(q_num),
                    question_type='주관식',
                    student_answer=student_ans,
                    correct_answer=correct_ans,
                    is_correct=is_correct
                )

            # 4. 세션의 학생 수 업데이트
            self.db.conn.execute("""
                UPDATE omr_grading_sessions
                SET total_students = (
                    SELECT COUNT(*) FROM omr_student_results WHERE session_id = ?
                )
                WHERE id = ?
            """, (session_id, session_id))

            self.db.conn.commit()

            print(f"[OK] 학생 '{student_data['name']}' 추가 완료 (총점: {total_score}/{total_questions})")  # 이모지 제거

        except Exception as e:
            self.db.conn.rollback()
            raise e

    def on_student_name_doubleclick(self, event):
        """학생 이름 더블클릭 시 이름 수정 및 DB 학생 연결"""
        # 클릭한 위치 확인
        region = self.result_tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        # 클릭한 아이템과 컬럼 확인
        item = self.result_tree.identify_row(event.y)
        column = self.result_tree.identify_column(event.x)

        if not item:
            return

        # 이름 컬럼(#3)만 수정 가능 (체크박스 때문에 +1)
        if column != "#3":  # name 컬럼
            return

        # 현재 값 가져오기
        values = self.result_tree.item(item, "values")
        if not values:
            return

        result_id = values[1]  # omr_student_results 테이블의 id (check 컬럼 때문에 +1)
        current_name = values[2]

        # 이름 수정 다이얼로그 - (이름, student_id) 튜플 반환
        result = self.show_name_edit_dialog(current_name)

        if result:
            new_name, new_student_id = result

            if new_name != current_name or new_student_id:
                # DB 업데이트 - 이름과 student_id 모두 업데이트
                try:
                    self.db.conn.execute("""
                        UPDATE omr_student_results
                        SET student_name = ?, student_id = ?
                        WHERE id = ?
                    """, (new_name, new_student_id, result_id))
                    self.db.conn.commit()

                    # 트리뷰 업데이트
                    self.result_tree.item(item, values=(
                        values[0],  # check
                        values[1],  # id
                        new_name,  # name (수정됨)
                        values[3],  # obj_score
                        values[4],  # subj_score
                        values[5],  # total
                        values[6],  # percent
                        values[7]  # wrong
                    ))

                    if new_student_id:
                        messagebox.showinfo(
                            "완료",
                            f"'{current_name}' → '{new_name}'으로 수정되었습니다.\n"
                            f"DB 학생 ID {new_student_id}와 연결되었습니다."
                        )
                    else:
                        messagebox.showinfo("완료", f"'{current_name}' → '{new_name}'으로 수정되었습니다.")

                except Exception as e:
                    messagebox.showerror("오류", f"이름 수정 실패: {e}")

    def show_name_edit_dialog(self, current_name):
        """이름 수정 다이얼로그 - DB 학생 선택"""
        dialog = tk.Toplevel(self.root)
        dialog.title("학생 이름 수정")
        dialog.geometry("400x180")
        dialog.transient(self.root)
        dialog.grab_set()

        # 중앙 배치
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        # 프레임
        frame = ttk.Frame(dialog, padding=20)
        frame.pack(fill=BOTH, expand=True)

        # 안내 라벨
        label = ttk.Label(
            frame,
            text=f"현재 이름: {current_name}\n\n등록된 학생을 선택하세요:",
            font=("맑은 고딕", 10)
        )
        label.pack(pady=(0, 10))

        # DB에서 활성 학생 목록 조회
        student_dict = {}  # {이름: student_id}
        try:
            cursor = self.db.conn.execute("""
                SELECT id, name FROM students
                WHERE is_active = 1
                ORDER BY name
            """)
            students = cursor.fetchall()
            for student_id, name in students:
                student_dict[name] = student_id
        except Exception as e:
            print(f"학생 목록 조회 오류: {e}")

        student_names = list(student_dict.keys())

        # 콤보박스로 학생 선택
        combo = ttk.Combobox(
            frame,
            values=student_names,
            font=("맑은 고딕", 12),
            width=28,
            state="readonly"
        )
        combo.pack(pady=10)

        # 현재 이름이 목록에 있으면 선택
        if current_name in student_names:
            combo.set(current_name)
        elif student_names:
            combo.current(0)

        # 결과 저장 변수 - (이름, student_id) 튜플
        result = [None]

        def on_ok():
            selected_name = combo.get().strip()
            if not selected_name:
                messagebox.showwarning("경고", "학생을 선택하세요.")
                return

            student_id = student_dict.get(selected_name)
            result[0] = (selected_name, student_id)
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        # 버튼 프레임
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)

        ok_btn = ttkb.Button(
            btn_frame,
            text="확인",
            command=on_ok,
            bootstyle="success",
            width=10
        )
        ok_btn.pack(side=LEFT, padx=5)

        cancel_btn = ttkb.Button(
            btn_frame,
            text="취소",
            command=on_cancel,
            bootstyle="secondary",
            width=10
        )
        cancel_btn.pack(side=LEFT, padx=5)

        # Enter 키로 확인
        combo.bind("<Return>", lambda e: on_ok())
        # ESC 키로 취소
        dialog.bind("<Escape>", lambda e: on_cancel())

        # 다이얼로그가 닫힐 때까지 대기
        dialog.wait_window()

        return result[0]  # (이름, student_id) 튜플 또는 None

    def run(self):
        """앱 실행 (독립 실행 모드)"""
        if self.is_standalone:
            self.root.mainloop()

    def __del__(self):
        """소멸자"""
        if hasattr(self, 'db'):
            self.db.close()


# ==================== 메인 실행 ====================
if __name__ == "__main__":
    app = ExamAnalysisLauncher()
    app.run()