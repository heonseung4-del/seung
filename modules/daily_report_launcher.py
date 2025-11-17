# -*- coding: utf-8 -*-
"""
일일 리포트 생성 및 이미지 전송 (줌 기능 포함)

[이미지 생성]
PNG 이미지는 템플릿의 캔버스 크기에 정확히 맞춰 생성되며, 불필요한 여백이 없습니다.
"""

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, filedialog
from datetime import datetime
import sys
from pathlib import Path
import json
import os
from PIL import Image, ImageTk
import io

sys.path.insert(0, str(Path(__file__).parent))
from database_manager import DatabaseManager
from parent_message_generator import ParentMessageGenerator

# Playwright 임포트
try:
    from playwright.sync_api import sync_playwright

    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# 카카오톡 전송 임포트
try:
    from kakao_sender import KakaoTalkSender
    KAKAO_AVAILABLE = True
except ImportError:
    KAKAO_AVAILABLE = False


class TemplateRenderer:
    """HTML 템플릿을 이미지로 변환"""

    @staticmethod
    def render_to_image(template_data, data_values, output_path):
        """템플릿 + 데이터 → PNG 이미지 저장 (템플릿 크기에 맞춤, 여백 없음)"""
        if not PLAYWRIGHT_AVAILABLE:
            raise Exception("Playwright가 설치되지 않았습니다!\npip install playwright\nplaywright install chromium")

        html = TemplateRenderer._generate_html(template_data, data_values)

        # 템플릿 크기 가져오기
        canvas = template_data.get('canvas', {'width': 375, 'height': 812})
        width = canvas['width']
        height = canvas['height']

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            # 뷰포트를 템플릿 크기로 설정 + 고해상도 렌더링 (3배 화질)
            page = browser.new_page(
                viewport={'width': width, 'height': height},
                device_scale_factor=3  # 3배 해상도로 렌더링 (고화질)
            )
            page.set_content(html)
            # 템플릿 영역만 정확히 캡처 (고화질)
            page.screenshot(
                path=output_path,
                clip={'x': 0, 'y': 0, 'width': width, 'height': height}
            )
            browser.close()

    @staticmethod
    def render_to_bytes(template_data, data_values):
        """템플릿 + 데이터 → 메모리 이미지 (미리보기용, 템플릿 크기에 맞춤)"""
        if not PLAYWRIGHT_AVAILABLE:
            raise Exception("Playwright가 설치되지 않았습니다!")

        html = TemplateRenderer._generate_html(template_data, data_values)

        # 템플릿 크기 가져오기
        canvas = template_data.get('canvas', {'width': 375, 'height': 812})
        width = canvas['width']
        height = canvas['height']

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            # 뷰포트를 템플릿 크기로 설정 + 고해상도 렌더링 (3배 화질)
            page = browser.new_page(
                viewport={'width': width, 'height': height},
                device_scale_factor=3  # 3배 해상도로 렌더링 (고화질)
            )
            page.set_content(html)
            # 템플릿 영역만 정확히 캡처 (고화질)
            screenshot_bytes = page.screenshot(
                clip={'x': 0, 'y': 0, 'width': width, 'height': height}
            )
            browser.close()

        return screenshot_bytes

    @staticmethod
    def _generate_html(template_data, data_values):
        """템플릿 → HTML 생성"""
        canvas = template_data.get('canvas', {'width': 375, 'height': 812})
        blocks = template_data.get('blocks', [])

        html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <style>
        body {{ margin: 0; padding: 0; font-family: 'Malgun Gothic', sans-serif; }}
        .template-container {{
            position: relative;
            width: {canvas['width']}px;
            height: {canvas['height']}px;
            background: white;
        }}
        .block {{ 
            position: absolute; 
            box-sizing: border-box;
            white-space: pre-wrap;  /* 줄바꿈 유지 */
            word-wrap: break-word;  /* 긴 단어 줄바꿈 */
        }}
    </style>
</head>
<body>
    <div class="template-container">
"""

        for block in blocks:
            styles = []
            styles.append(f"left: {block['x']}px")
            styles.append(f"top: {block['y']}px")
            styles.append(f"width: {block['width']}px")
            styles.append(f"height: {block['height']}px")

            for key, value in block.get('styles', {}).items():
                css_key = ''.join(['-' + c.lower() if c.isupper() else c for c in key]).lstrip('-')
                styles.append(f"{css_key}: {value}")

            if block.get('styles', {}).get('borderWidth', '0px') != '0px':
                styles.append("border-style: solid")

            style_str = '; '.join(styles)

            # 데이터 바인딩
            content = block.get('content', '')
            if block.get('type') == 'data' and block.get('dataField'):
                content = str(data_values.get(block['dataField'], f"{{{block['dataField']}}}"))

            html += f'        <div class="block" style="{style_str}">{content}</div>\n'

        html += """    </div>
</body>
</html>"""

        return html


class DailyReportLauncher:
    def __init__(self, root, standalone=True):
        self.root = root

        # standalone 모드일 때만 title/geometry 설정
        if standalone:
            self.root.title("📱 일일 학습 리포트")
            self.root.geometry("1600x900")

        self.db = DatabaseManager()
        self.db.connect()
        self.db.initialize_database()
        self.db.initialize_class_tables()
        self.db.initialize_journal_tables()

        self.current_journal_id = None
        self.current_students = []
        self.journal_data = {}

        # 템플릿 관련
        self.template_data = None
        self.template_path = None
        self.config_file = Path(__file__).parent / "daily_report_config.json"

        # AI 메시지 생성기
        self.message_generator = ParentMessageGenerator()

        self.setup_ui()
        self.load_recent_journals()
        self.load_last_template()  # 마지막 템플릿 자동 로드

    def setup_ui(self):
        """UI 구성"""
        container = tb.Frame(self.root)
        container.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 상단: 제목 + 템플릿 버튼
        top_frame = tb.Frame(container)
        top_frame.pack(fill=X, pady=(0, 10))

        title = tb.Label(
            top_frame,
            text="📱 일일 학습 리포트",
            font=("맑은 고딕", 18, "bold")
        )
        title.pack(side=LEFT)

        # AI 설정 버튼 추가
        tb.Button(
            top_frame,
            text="⚙️ AI 설정",
            bootstyle="info",
            command=self.show_ai_settings
        ).pack(side=RIGHT, padx=5)

        # 템플릿 버튼
        tb.Button(
            top_frame,
            text="📄 템플릿 불러오기",
            bootstyle="primary",
            command=self.load_template
        ).pack(side=RIGHT, padx=5)

        self.template_label = tb.Label(
            top_frame,
            text="템플릿: 없음",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        )
        self.template_label.pack(side=RIGHT, padx=10)

        # PanedWindow
        paned = tb.PanedWindow(container, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=True)

        # 좌측: 수업일지 선택
        left_frame = tb.Frame(paned, width=350)
        paned.add(left_frame, weight=1)
        self.setup_journal_list(left_frame)

        # 우측: 학생별 리포트 편집
        right_frame = tb.Frame(paned)
        paned.add(right_frame, weight=3)
        self.setup_report_editor(right_frame)

    def setup_journal_list(self, parent):
        """수업일지 목록"""
        # 제목과 새로고침 버튼
        title_frame = tb.Frame(parent)
        title_frame.pack(fill=X, pady=(0, 10))

        tb.Label(
            title_frame,
            text="📝 수업일지 선택",
            font=("맑은 고딕", 14, "bold")
        ).pack(side=LEFT)

        # 새로고침 버튼
        tb.Button(
            title_frame,
            text="🔄",
            bootstyle="info",
            command=self.refresh_journal_list,
            width=3
        ).pack(side=RIGHT)

        # 검색
        search_frame = tb.Frame(parent)
        search_frame.pack(fill=X, pady=(0, 5))

        tb.Label(search_frame, text="검색:").pack(side=LEFT, padx=(0, 5))
        self.journal_search_var = tb.StringVar()
        self.journal_search_var.trace('w', lambda *args: self.search_journals())

        tb.Entry(
            search_frame,
            textvariable=self.journal_search_var,
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, fill=X, expand=True)

        # 트리
        list_frame = tb.Frame(parent)
        list_frame.pack(fill=BOTH, expand=True, pady=(0, 10))

        scrollbar = tb.Scrollbar(list_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('date', 'class', 'students')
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
        self.journal_tree.heading('students', text='학생 수')

        self.journal_tree.column('date', width=100, anchor=CENTER)
        self.journal_tree.column('class', width=120, anchor=CENTER)
        self.journal_tree.column('students', width=80, anchor=CENTER)

        self.journal_tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.journal_tree.yview)

        self.journal_tree.bind('<<TreeviewSelect>>', lambda e: self.load_journal_for_report())

    def setup_report_editor(self, parent):
        """리포트 편집 영역"""
        header_frame = tb.Frame(parent)
        header_frame.pack(fill=X, pady=(0, 10))

        self.report_title = tb.Label(
            header_frame,
            text="수업일지를 선택하세요",
            font=("맑은 고딕", 14, "bold")
        )
        self.report_title.pack(side=LEFT)

        # 버튼들
        # 카카오톡 전송 버튼 (KAKAO_AVAILABLE일 때만)
        if KAKAO_AVAILABLE:
            tb.Button(
                header_frame,
                text="📤 카톡 전송",
                bootstyle="success",
                command=self.send_to_kakao,
                width=15
            ).pack(side=RIGHT, padx=5)

        tb.Button(
            header_frame,
            text="🤖 전체 AI 생성",
            bootstyle="success",
            command=self.generate_all_ai_comments,
            width=18
        ).pack(side=RIGHT, padx=5)

        tb.Button(
            header_frame,
            text="🖼️ 전체 이미지 생성",
            bootstyle="success",
            command=self.generate_all_images,
            width=18
        ).pack(side=RIGHT, padx=5)

        tb.Button(
            header_frame,
            text="💾 전체 저장",
            bootstyle="success",
            command=self.save_all_reports,
            width=15
        ).pack(side=RIGHT, padx=5)

        # 학생 탭
        self.student_notebook = tb.Notebook(parent, bootstyle="info")
        self.student_notebook.pack(fill=BOTH, expand=True)

    def load_template(self):
        """템플릿 JSON 파일 불러오기"""
        filepath = filedialog.askopenfilename(
            title="템플릿 선택",
            filetypes=[("JSON 파일", "*.json"), ("모든 파일", "*.*")]
        )

        if not filepath:
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.template_data = json.load(f)

            self.template_path = filepath
            template_name = Path(filepath).stem
            self.template_label.config(
                text=f"템플릿: {template_name}",
                bootstyle="success"
            )

            self.save_config()  # 템플릿 경로 저장
            messagebox.showinfo("완료", f"템플릿을 불러왔습니다!\n{template_name}")

        except Exception as e:
            messagebox.showerror("오류", f"템플릿 로드 실패:\n{e}")

    def save_config(self):
        """마지막 템플릿 경로 저장"""
        try:
            config = {
                'last_template_path': str(self.template_path) if self.template_path else None
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"설정 저장 오류: {e}")

    def load_last_template(self):
        """저장된 템플릿 자동 로드"""
        if not self.config_file.exists():
            return

        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)

            last_template = config.get('last_template_path')
            if last_template and Path(last_template).exists():
                # 템플릿 로드
                with open(last_template, 'r', encoding='utf-8') as f:
                    self.template_data = json.load(f)

                self.template_path = last_template
                template_name = Path(last_template).stem
                self.template_label.config(
                    text=f"템플릿: {template_name}",
                    bootstyle="success"
                )
                print(f"[OK] 마지막 템플릿 자동 로드: {template_name}")  # 이모지 제거

        except Exception as e:
            print(f"템플릿 자동 로드 오류: {e}")

    def load_recent_journals(self):
        """최근 수업일지 목록 로드"""
        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        journals = self.db.get_all_journals(limit=50)

        for journal in journals:
            self.journal_tree.insert('', END, iid=journal['id'], values=(
                journal['date'],
                journal['class_name'],
                journal.get('student_count', 0)
            ))

    def refresh_journal_list(self):
        """수업일지 목록 새로고침"""
        # 현재 선택된 항목 저장
        selected = self.journal_tree.selection()
        selected_id = selected[0] if selected else None

        # 검색어가 있으면 검색, 없으면 전체 목록
        keyword = self.journal_search_var.get().strip()

        # 트리 초기화
        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        # 목록 다시 로드
        if keyword:
            journals = self.db.search_journals(keyword=keyword)
        else:
            journals = self.db.get_all_journals(limit=50)

        for journal in journals:
            self.journal_tree.insert('', END, iid=journal['id'], values=(
                journal['date'],
                journal['class_name'],
                journal.get('student_count', 0)
            ))

        # 이전에 선택된 항목 재선택
        if selected_id:
            try:
                self.journal_tree.selection_set(selected_id)
                self.journal_tree.see(selected_id)
                # 현재 편집 중인 journal 데이터도 새로고침
                self.load_journal_for_report()
            except:
                # 선택된 항목이 더 이상 없으면 무시
                pass

        messagebox.showinfo("완료", "수업일지 목록을 새로고침했습니다!")

    def search_journals(self):
        """수업일지 검색"""
        keyword = self.journal_search_var.get().strip()

        for item in self.journal_tree.get_children():
            self.journal_tree.delete(item)

        if keyword:
            journals = self.db.search_journals(keyword=keyword)
        else:
            journals = self.db.get_all_journals(limit=50)

        for journal in journals:
            self.journal_tree.insert('', END, iid=journal['id'], values=(
                journal['date'],
                journal['class_name'],
                journal.get('student_count', 0)
            ))

    def load_journal_for_report(self):
        """선택된 수업일지의 리포트 데이터 로드"""
        selection = self.journal_tree.selection()
        if not selection:
            return

        try:
            journal_id = int(selection[0])
            self.current_journal_id = journal_id

            report_data = self.db.get_daily_report_data(journal_id)

            if not report_data:
                messagebox.showerror("오류", "수업일지 데이터를 불러올 수 없습니다.")
                return

            self.journal_data = {
                'date': report_data.get('date', ''),
                'class_name': report_data.get('class_name', ''),
                'next_assignment': report_data.get('next_assignment', ''),
                'students': report_data.get('students', [])
            }

            self.report_title.config(
                text=f"📱 {self.journal_data['date']} - {self.journal_data['class_name']} 일일 리포트"
            )

            self.current_students = []
            for student in self.journal_data['students']:
                clean_student = {
                    'id': student.get('id', 0),
                    'student_id': student.get('student_id', 0),
                    'student_name': student.get('student_name', '이름없음'),
                    'attendance': student.get('attendance', 'present'),
                    'comment': student.get('comment', ''),
                    'exam_score': student.get('exam_score'),
                    'homework': student.get('homework', ''),
                    'parent_phone': student.get('parent_phone', ''),
                    'student_phone': student.get('student_phone', ''),
                    'assignments': student.get('assignments', [])
                }
                self.current_students.append(clean_student)

            for tab in self.student_notebook.tabs():
                self.student_notebook.forget(tab)

            for student in self.current_students:
                self.create_student_report_tab(student)

        except Exception as e:
            messagebox.showerror("오류", f"리포트 로드 실패:\n{e}")

    def create_student_report_tab(self, student):
        """학생별 리포트 탭 생성"""
        tab = tb.Frame(self.student_notebook)
        self.student_notebook.add(tab, text=student['student_name'])

        # 좌우 분할
        paned = tb.PanedWindow(tab, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=True, padx=5, pady=5)

        # 좌측: 편집 영역
        left_panel = tb.Frame(paned)
        paned.add(left_panel, weight=1)

        canvas = tb.Canvas(left_panel)
        scrollbar = tb.Scrollbar(left_panel, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = tb.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor=NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 학생 정보
        info_frame = tb.LabelFrame(scrollable_frame, text="👤 학생 정보", padding=15)
        info_frame.pack(fill=X, pady=(0, 10), padx=10)

        tb.Label(
            info_frame,
            text=f"이름: {student['student_name']}",
            font=("맑은 고딕", 12, "bold")
        ).pack(anchor=W, pady=2)

        if student.get('parent_phone'):
            tb.Label(
                info_frame,
                text=f"학부모 연락처: {student['parent_phone']}",
                font=("맑은 고딕", 10)
            ).pack(anchor=W, pady=2)

        # 출결 상태
        attendance_frame = tb.LabelFrame(scrollable_frame, text="📋 출결", padding=15)
        attendance_frame.pack(fill=X, pady=(0, 10), padx=10)

        attendance_map = {
            'present': ('✅ 정시도착', 'success'),
            'late': ('⏰ 지각', 'warning'),
            'absent': ('❌ 결석', 'danger'),
            'early_leave': ('🏃 조퇴', 'warning'),
            'video_makeup': ('📹 영상보강', 'info')
        }

        att_text, att_style = attendance_map.get(
            student['attendance'],
            (student['attendance'], 'secondary')
        )

        tb.Label(
            attendance_frame,
            text=att_text,
            font=("맑은 고딕", 12, "bold"),
            bootstyle=att_style
        ).pack(anchor=W)

        # 과제 완성도
        assignment_frame = tb.LabelFrame(scrollable_frame, text="📚 과제 완성도", padding=15)
        assignment_frame.pack(fill=X, pady=(0, 10), padx=10)

        if student.get('assignments'):
            for assignment in student['assignments']:
                grade = assignment.get('grade', '미평가')
                grade_color = self.get_grade_color(grade)

                assignment_row = tb.Frame(assignment_frame)
                assignment_row.pack(fill=X, pady=2)

                tb.Label(
                    assignment_row,
                    text=f"{assignment['assignment_name']}:",
                    font=("맑은 고딕", 11)
                ).pack(side=LEFT)

                tb.Label(
                    assignment_row,
                    text=grade,
                    font=("맑은 고딕", 11, "bold"),
                    bootstyle=grade_color
                ).pack(side=LEFT, padx=(5, 0))
        else:
            tb.Label(
                assignment_frame,
                text="과제 정보 없음",
                font=("맑은 고딕", 10),
                bootstyle="secondary"
            ).pack(anchor=W)

        # 시험 점수
        if student.get('exam_score') is not None:
            exam_frame = tb.LabelFrame(scrollable_frame, text="📝 일일 테스트", padding=15)
            exam_frame.pack(fill=X, pady=(0, 10), padx=10)

            score = student['exam_score']
            score_color = 'success' if score >= 80 else 'warning' if score >= 60 else 'danger'

            tb.Label(
                exam_frame,
                text=f"{score:.1f}점",
                font=("맑은 고딕", 16, "bold"),
                bootstyle=score_color
            ).pack(anchor=W)

        # 다음 숙제
        homework_frame = tb.LabelFrame(scrollable_frame, text="📖 다음 숙제", padding=15)
        homework_frame.pack(fill=X, pady=(0, 10), padx=10)

        tb.Label(
            homework_frame,
            text="공통 숙제:",
            font=("맑은 고딕", 10, "bold")
        ).pack(anchor=W, pady=(0, 5))

        common_homework = self.journal_data.get('next_assignment', '')
        tb.Label(
            homework_frame,
            text=common_homework if common_homework else "숙제 없음",
            font=("맑은 고딕", 10),
            wraplength=400,
            justify=LEFT
        ).pack(anchor=W, pady=(0, 10))

        tb.Label(
            homework_frame,
            text="개별 추가 숙제:",
            font=("맑은 고딕", 10, "bold")
        ).pack(anchor=W, pady=(0, 5))

        student['homework_text'] = tb.Text(
            homework_frame,
            height=3,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        student['homework_text'].pack(fill=X)

        if student.get('homework'):
            student['homework_text'].insert(1.0, student['homework'])

        # 코멘트
        comment_frame = tb.LabelFrame(scrollable_frame, text="💬 선생님 코멘트", padding=15)
        comment_frame.pack(fill=X, pady=(0, 10), padx=10)

        btn_frame = tb.Frame(comment_frame)
        btn_frame.pack(fill=X, pady=(0, 5))

        tb.Button(
            btn_frame,
            text="🤖 AI 코멘트 자동생성",
            bootstyle="info",
            command=lambda s=student: self.generate_ai_comment(s),
            width=20
        ).pack(side=LEFT)

        student['comment_text'] = tb.Text(
            comment_frame,
            height=5,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        student['comment_text'].pack(fill=X)

        if student.get('comment'):
            student['comment_text'].insert(1.0, student['comment'])

        # 저장 버튼
        action_frame = tb.Frame(scrollable_frame)
        action_frame.pack(fill=X, pady=10, padx=10)

        tb.Button(
            action_frame,
            text="💾 저장",
            bootstyle="success",
            command=lambda s=student: self.save_student_report(s),
            width=15
        ).pack(side=LEFT, padx=(0, 5))

        tb.Button(
            action_frame,
            text="👁️ 미리보기",
            bootstyle="info",
            command=lambda s=student: self.show_preview(s),
            width=15
        ).pack(side=LEFT, padx=(0, 5))

        # 우측: 미리보기 영역 (줌 기능 포함!)
        right_panel = tb.Frame(paned)
        paned.add(right_panel, weight=1)

        preview_header_frame = tb.Frame(right_panel)
        preview_header_frame.pack(fill=X, pady=10, padx=10)

        tb.Label(
            preview_header_frame,
            text="👁️ 미리보기",
            font=("맑은 고딕", 12, "bold")
        ).pack(side=LEFT)

        # 줌 컨트롤 추가
        zoom_frame = tb.Frame(preview_header_frame)
        zoom_frame.pack(side=RIGHT)

        student['zoom_level'] = 1.0  # 초기 줌 레벨

        tb.Button(
            zoom_frame,
            text="🔍+",
            bootstyle="info",
            command=lambda s=student: self.zoom_preview(s, 0.2),
            width=4
        ).pack(side=LEFT, padx=2)

        student['zoom_label'] = tb.Label(
            zoom_frame,
            text="100%",
            font=("맑은 고딕", 10, "bold"),
            width=7
        )
        student['zoom_label'].pack(side=LEFT, padx=5)

        tb.Button(
            zoom_frame,
            text="🔍-",
            bootstyle="info",
            command=lambda s=student: self.zoom_preview(s, -0.2),
            width=4
        ).pack(side=LEFT, padx=2)

        tb.Button(
            zoom_frame,
            text="맞춤",
            bootstyle="info",
            command=lambda s=student: self.zoom_fit_preview(s),
            width=6
        ).pack(side=LEFT, padx=2)

        tb.Button(
            zoom_frame,
            text="리셋",
            bootstyle="info",
            command=lambda s=student: self.zoom_reset_preview(s),
            width=6
        ).pack(side=LEFT, padx=2)

        # 스크롤 가능한 미리보기 캔버스
        preview_container = tb.Frame(right_panel)
        preview_container.pack(fill=BOTH, expand=True, padx=10, pady=(0, 10))

        preview_canvas = tk.Canvas(preview_container, bg='white')
        preview_scrollbar_y = tb.Scrollbar(preview_container, orient=VERTICAL, command=preview_canvas.yview)
        preview_scrollbar_x = tb.Scrollbar(preview_container, orient=HORIZONTAL, command=preview_canvas.xview)

        preview_canvas.configure(
            yscrollcommand=preview_scrollbar_y.set,
            xscrollcommand=preview_scrollbar_x.set
        )

        preview_scrollbar_y.pack(side=RIGHT, fill=Y)
        preview_scrollbar_x.pack(side=BOTTOM, fill=X)
        preview_canvas.pack(side=LEFT, fill=BOTH, expand=True)

        # 미리보기 관련 변수 저장
        student['preview_canvas'] = preview_canvas
        student['preview_container'] = preview_container
        student['preview_image_id'] = None
        student['preview_original_image'] = None

        # 초기 메시지
        preview_canvas.create_text(
            150, 200,
            text="'미리보기' 버튼을 클릭하세요",
            font=("맑은 고딕", 10),
            fill='gray',
            tags='placeholder'
        )

    def zoom_preview(self, student, delta):
        """미리보기 줌 조절"""
        if 'preview_original_image' not in student or student['preview_original_image'] is None:
            messagebox.showinfo("안내", "먼저 미리보기를 생성하세요!")
            return

        student['zoom_level'] = max(0.3, min(3.0, student['zoom_level'] + delta))
        student['zoom_label'].config(text=f"{int(student['zoom_level'] * 100)}%")

        # 미리보기 다시 렌더링
        self.render_preview_with_zoom(student)

    def zoom_fit_preview(self, student):
        """미리보기를 컨테이너에 맞춤"""
        if 'preview_original_image' not in student or student['preview_original_image'] is None:
            messagebox.showinfo("안내", "먼저 미리보기를 생성하세요!")
            return

        # 약간의 지연을 두고 크기 계산
        self.root.after(50, lambda: self._do_zoom_fit(student))

    def _do_zoom_fit(self, student):
        """실제 맞춤 줌 계산 및 적용"""
        container = student['preview_container']
        original_image = student['preview_original_image']

        # 컨테이너 크기
        container_width = container.winfo_width() - 40
        container_height = container.winfo_height() - 40

        if container_width < 100 or container_height < 100:
            container_width = 400
            container_height = 600

        # 이미지 크기
        img_width = original_image.width
        img_height = original_image.height

        # 비율 계산
        scale_x = container_width / img_width
        scale_y = container_height / img_height

        student['zoom_level'] = min(scale_x, scale_y, 2.5)
        student['zoom_label'].config(text=f"{int(student['zoom_level'] * 100)}%")

        self.render_preview_with_zoom(student)

    def zoom_reset_preview(self, student):
        """줌을 100%로 리셋"""
        if 'preview_original_image' not in student or student['preview_original_image'] is None:
            messagebox.showinfo("안내", "먼저 미리보기를 생성하세요!")
            return

        student['zoom_level'] = 1.0
        student['zoom_label'].config(text="100%")
        self.render_preview_with_zoom(student)

    def render_preview_with_zoom(self, student):
        """줌 레벨 적용하여 미리보기 렌더링"""
        if 'preview_original_image' not in student or student['preview_original_image'] is None:
            return

        try:
            original_image = student['preview_original_image']
            zoom = student['zoom_level']

            # 줌 적용
            preview_width = int(original_image.width * zoom)
            preview_height = int(original_image.height * zoom)

            image_resized = original_image.resize((preview_width, preview_height), Image.Resampling.LANCZOS)

            # Tkinter 이미지로 변환
            photo = ImageTk.PhotoImage(image_resized)

            # 캔버스에 표시
            canvas = student['preview_canvas']

            # 기존 이미지 제거
            canvas.delete('all')

            # 캔버스 스크롤 영역 설정
            canvas.config(scrollregion=(0, 0, preview_width, preview_height))

            # 이미지 표시
            image_id = canvas.create_image(0, 0, anchor=tk.NW, image=photo)

            # 참조 유지
            student['preview_photo'] = photo
            student['preview_image_id'] = image_id

        except Exception as e:
            messagebox.showerror("오류", f"줌 적용 실패:\n{e}")

    def get_grade_color(self, grade):
        """과제 등급별 색상"""
        grade_colors = {
            'S': 'success',
            'A': 'success',
            'B': 'info',
            'C': 'warning',
            'D': 'warning',
            'E': 'danger',
            'F': 'danger'
        }
        return grade_colors.get(grade, 'secondary')

    def generate_ai_comment(self, student):
        """AI 코멘트 자동생성"""
        try:
            comment = self.generate_default_comment(student)
            student['comment_text'].delete(1.0, END)
            student['comment_text'].insert(1.0, comment)
            messagebox.showinfo("완료", "코멘트가 생성되었습니다!")
        except Exception as e:
            messagebox.showerror("오류", f"코멘트 생성 실패:\n{e}")

    def generate_default_comment(self, student):
        """기본 코멘트 생성"""
        comments = []

        if student['attendance'] == 'present':
            comments.append("오늘도 정시에 출석하여 수업에 잘 참여해주었습니다.")
        elif student['attendance'] == 'late':
            comments.append("지각했지만 수업에는 성실하게 임했습니다.")

        if student.get('assignments'):
            good_grades = sum(1 for a in student['assignments'] if a.get('grade') in ['S', 'A'])
            if good_grades > 0:
                comments.append(f"과제를 성실히 수행하여 좋은 평가를 받았습니다.")

        if student.get('exam_score') is not None:
            score = student['exam_score']
            if score >= 80:
                comments.append(f"일일 테스트에서 {score:.0f}점으로 우수한 성적을 거두었습니다.")
            elif score >= 60:
                comments.append(f"일일 테스트에서 {score:.0f}점을 받았습니다. 조금만 더 노력하면 좋은 결과가 있을 것입니다.")

        comments.append("다음 수업도 기대하겠습니다!")
        return " ".join(comments)

    def get_student_data(self, student):
        """학생 데이터를 템플릿용으로 변환"""
        # 과제 등급 추출 (이름으로 매칭)
        assignments = student.get('assignments', [])

        # 디버깅: 실제 과제 이름 출력
        print("\n=== 과제 디버깅 ===")
        print(f"학생: {student.get('student_name')}")
        for i, assignment in enumerate(assignments):
            print(f"과제 {i}: 이름='{assignment.get('assignment_name', '')}', 등급='{assignment.get('grade', '-')}'")

        # assignment_name으로 매칭
        과제1 = '-'
        과제2 = '-'
        과제3 = '-'

        for assignment in assignments:
            name = assignment.get('assignment_name', '')
            grade = assignment.get('grade', '-')

            if '본 교재' in name or '본교재' in name:
                과제1 = grade
                print(f"✓ 과제1 매칭: '{name}'  '{grade}'")  # 이모지 제거
            elif '개별' in name or '프린트' in name:
                과제2 = grade
                print(f"✓ 과제2 매칭: '{name}'  '{grade}'")  # 이모지 제거
            elif '오답' in name:
                과제3 = grade
                print(f"✓ 과제3 매칭: '{name}'  '{grade}'")  # 이모지 제거

        # 시험 점수
        시험점수 = f"{student['exam_score']:.0f}점" if student.get('exam_score') is not None else '-'

        # 출결 상태 추가 (5가지 상태 모두 처리)
        attendance = student.get('attendance', 'unknown')
        if attendance == 'present':
            출결 = '✅ 정시도착'
        elif attendance == 'late':
            출결 = '⏰ 지각'
        elif attendance == 'absent':
            출결 = '❌ 결석'
        elif attendance == 'early_leave':
            출결 = '🏃 조퇴'
        elif attendance == 'video_makeup':
            출결 = '📹 영상보강'
        else:
            출결 = '-'

        # 다음 숙제 (공통 + 개별)
        common_hw = self.journal_data.get('next_assignment', '')
        individual_hw = student['homework_text'].get(1.0,
                                                     END).strip() if 'homework_text' in student else student.get(
            'homework', '')

        다음숙제 = common_hw
        if individual_hw:
            다음숙제 += f"\n[개별] {individual_hw}"

        # 코멘트
        코멘트 = student['comment_text'].get(1.0, END).strip() if 'comment_text' in student else student.get(
            'comment', '')

        result = {
            '날짜': self.journal_data.get('date', ''),
            '학생이름': student['student_name'],
            '출결': 출결,
            '시험점수': 시험점수,
            '과제1': 과제1,
            '과제2': 과제2,
            '과제3': 과제3,
            '다음숙제': 다음숙제,
            '선생님코멘트': 코멘트
        }

        print(f"최종 반환값: 출결='{출결}', 과제1='{과제1}', 과제2='{과제2}', 과제3='{과제3}'")
        print("==================\n")

        return result

    def show_preview(self, student):
        """미리보기 표시"""
        if not self.template_data:
            messagebox.showwarning("경고", "먼저 템플릿을 불러오세요!")
            return

        if not PLAYWRIGHT_AVAILABLE:
            messagebox.showerror("오류", "Playwright가 설치되지 않았습니다!\n\npip install playwright\nplaywright install chromium")
            return

        try:
            # 현재 입력된 데이터 가져오기
            data = self.get_student_data(student)

            # 이미지 생성 (메모리)
            img_bytes = TemplateRenderer.render_to_bytes(self.template_data, data)

            # PIL로 이미지 로드
            image = Image.open(io.BytesIO(img_bytes))

            # 원본 이미지 저장 (줌 계산용)
            student['preview_original_image'] = image

            # 자동으로 화면에 맞춤
            self.zoom_fit_preview(student)

        except Exception as e:
            messagebox.showerror("오류", f"미리보기 생성 실패:\n{e}\n\n상세 오류는 콘솔을 확인하세요.")
            import traceback
            traceback.print_exc()

    def save_student_report(self, student):
        """학생 리포트 저장"""
        try:
            homework = student['homework_text'].get(1.0, END).strip()
            self.db.update_student_homework(student['id'], homework)

            comment = student['comment_text'].get(1.0, END).strip()
            self.db.save_daily_report_comment(student['id'], comment)

            messagebox.showinfo("완료", f"{student['student_name']} 학생의 리포트가 저장되었습니다!")

        except Exception as e:
            messagebox.showerror("오류", f"저장 실패:\n{e}")

    def save_all_reports(self):
        """전체 리포트 저장"""
        if not self.current_students:
            messagebox.showwarning("경고", "먼저 수업일지를 선택하세요!")
            return

        result = messagebox.askyesno(
            "확인",
            f"{len(self.current_students)}명의 학생 리포트를 저장하시겠습니까?"
        )

        if result:
            success_count = 0
            for student in self.current_students:
                try:
                    # 개별 메시지 없이 바로 저장
                    homework = student['homework_text'].get(1.0, END).strip()
                    self.db.update_student_homework(student['id'], homework)

                    comment = student['comment_text'].get(1.0, END).strip()
                    self.db.save_daily_report_comment(student['id'], comment)

                    success_count += 1
                except:
                    pass

            messagebox.showinfo("완료", f"{success_count}명의 리포트가 저장되었습니다!")

    def generate_all_ai_comments(self):
        """전체 학생 AI 코멘트 일괄 생성"""
        if not self.current_students:
            messagebox.showwarning("경고", "먼저 수업일지를 선택하세요!")
            return

        # API 키 확인
        if not self.message_generator.api_key:
            result = messagebox.askyesno(
                "API 키 필요",
                "Claude API 키가 설정되지 않았습니다.\nAI 설정 창을 여시겠습니까?"
            )
            if result:
                self.show_ai_settings()
            return

        # 공통 제시어 입력 창
        keywords_win = tb.Toplevel(self.root)
        keywords_win.title("🤖 전체 AI 생성")
        keywords_win.geometry("600x350")
        keywords_win.transient(self.root)
        keywords_win.grab_set()

        # 제목
        tb.Label(
            keywords_win,
            text=f"📝 전체 학생 AI 코멘트 생성",
            font=("맑은 고딕", 14, "bold")
        ).pack(pady=15)

        # 학생 수 표시
        info_frame = tb.LabelFrame(keywords_win, text="📊 생성 정보", padding=10)
        info_frame.pack(fill=X, padx=20, pady=(0, 15))

        info_text = f"총 학생 수: {len(self.current_students)}명\n"
        info_text += f"예상 비용: 약 {len(self.current_students) * 20}~{len(self.current_students) * 40}원\n"
        info_text += f"소요 시간: 약 {len(self.current_students) * 3}~{len(self.current_students) * 5}초"

        tb.Label(
            info_frame,
            text=info_text,
            font=("맑은 고딕", 10),
            justify=LEFT
        ).pack(anchor=W)

        # 공통 제시어 입력
        tb.Label(
            keywords_win,
            text="💡 공통 강조 내용 (선택사항):",
            font=("맑은 고딕", 10, "bold")
        ).pack(anchor=W, padx=20, pady=(0, 5))

        tb.Label(
            keywords_win,
            text="※ 모든 학생에게 공통으로 적용됩니다. 비워두면 기본 생성됩니다.",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(anchor=W, padx=20, pady=(0, 5))

        tb.Label(
            keywords_win,
            text="예: 다음 시험 준비 강조, 오답노트 필수 제출, 복습 권장 등",
            font=("맑은 고딕", 9),
            bootstyle="info"
        ).pack(anchor=W, padx=20, pady=(0, 10))

        keywords_text = tb.Text(
            keywords_win,
            height=4,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        keywords_text.pack(fill=X, padx=20, pady=(0, 15))

        # 버튼
        btn_frame = tb.Frame(keywords_win)
        btn_frame.pack(pady=10)

        def start_generation():
            """생성 시작"""
            keywords = keywords_text.get(1.0, END).strip()
            keywords_win.destroy()

            # 진행 상황 창
            progress_win = tb.Toplevel(self.root)
            progress_win.title("AI 코멘트 생성 중...")
            progress_win.geometry("500x220")
            progress_win.transient(self.root)
            progress_win.grab_set()

            tb.Label(
                progress_win,
                text="🤖 AI가 학생별 코멘트를 생성하고 있습니다...",
                font=("맑은 고딕", 12, "bold")
            ).pack(pady=15)

            # 공통 제시어 표시
            if keywords:
                tb.Label(
                    progress_win,
                    text=f"공통 강조: {keywords}",
                    font=("맑은 고딕", 9),
                    bootstyle="info"
                ).pack(pady=5)

            progress_var = tb.DoubleVar()
            progress_bar = tb.Progressbar(
                progress_win,
                variable=progress_var,
                maximum=len(self.current_students),
                bootstyle="info"
            )
            progress_bar.pack(fill=X, padx=30, pady=10)

            status_label = tb.Label(
                progress_win,
                text="",
                font=("맑은 고딕", 10)
            )
            status_label.pack(pady=10)

            detail_label = tb.Label(
                progress_win,
                text="",
                font=("맑은 고딕", 9),
                bootstyle="secondary"
            )
            detail_label.pack()

            success_count = 0
            failed_students = []

            # 말투와 금지어 미리 로드
            speaking_style = self.message_generator.load_speaking_style()
            forbidden_words = self.message_generator.load_forbidden_words()

            for idx, student in enumerate(self.current_students, 1):
                try:
                    status_label.config(text=f"{student['student_name']} ({idx}/{len(self.current_students)})")
                    detail_label.config(text="데이터 준비 중...")
                    progress_var.set(idx - 0.5)
                    progress_win.update()

                    # 학생 데이터 준비
                    student_data = {
                        'student_name': student['student_name'],
                        'attendance': student['attendance'],
                        'exam_score': student.get('exam_score'),
                        'comment': student['comment_text'].get(1.0, END).strip()
                    }

                    # 과제 데이터 추가
                    if student.get('assignments'):
                        for assignment in student['assignments']:
                            name = assignment.get('assignment_name', '')
                            grade = assignment.get('grade', '-')

                            if '본 교재' in name or '본교재' in name:
                                student_data['과제1'] = grade
                            elif '개별' in name or '프린트' in name:
                                student_data['과제2'] = grade
                            elif '오답' in name:
                                student_data['과제3'] = grade

                    detail_label.config(text="AI 생성 중... (3~5초 소요)")
                    progress_win.update()

                    # AI 생성 (공통 제시어 적용)
                    message = self.message_generator.generate_message(
                        student_data,
                        keywords,  # 공통 제시어
                        speaking_style,
                        forbidden_words
                    )

                    # 생성된 코멘트 삽입
                    if not message.startswith("❌"):
                        student['comment_text'].delete(1.0, END)
                        student['comment_text'].insert(1.0, message)
                        success_count += 1
                    else:
                        failed_students.append(f"{student['student_name']}: {message}")

                    progress_var.set(idx)
                    progress_win.update()

                except Exception as e:
                    failed_students.append(f"{student['student_name']}: {str(e)}")

            progress_win.destroy()

            # 결과 표시
            result_msg = f"✅ 성공: {success_count}명의 코멘트 생성 완료\n"

            if keywords:
                result_msg += f"\n📝 적용된 공통 강조: {keywords}\n"

            if failed_students:
                result_msg += f"\n❌ 실패: {len(failed_students)}명\n"
                result_msg += "\n".join(failed_students[:3])
                if len(failed_students) > 3:
                    result_msg += f"\n... 외 {len(failed_students) - 3}명"

            result_msg += f"\n\n💡 Tip: 생성된 코멘트를 확인하고 필요시 수정하세요."

            messagebox.showinfo("완료", result_msg)

        tb.Button(
            btn_frame,
            text="✨ 생성 시작",
            bootstyle="success",
            command=start_generation,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            btn_frame,
            text="취소",
            bootstyle="secondary",
            command=keywords_win.destroy,
            width=12
        ).pack(side=LEFT, padx=5)

    def generate_all_images(self):
        """전체 학생 이미지 일괄 생성 (템플릿 크기에 맞춤, 여백 없음)"""
        if not self.current_students:
            messagebox.showwarning("경고", "먼저 수업일지를 선택하세요!")
            return

        if not self.template_data:
            messagebox.showwarning("경고", "먼저 템플릿을 불러오세요!")
            return

        if not PLAYWRIGHT_AVAILABLE:
            messagebox.showerror("오류", "Playwright가 설치되지 않았습니다!\n\npip install playwright\nplaywright install chromium")
            return

        # 저장 폴더 선택
        output_dir = filedialog.askdirectory(title="이미지 저장 폴더 선택")
        if not output_dir:
            return

        output_path = Path(output_dir)

        # 진행 상황 창
        progress_win = tb.Toplevel(self.root)
        progress_win.title("이미지 생성 중...")
        progress_win.geometry("400x150")
        progress_win.transient(self.root)
        progress_win.grab_set()

        tb.Label(
            progress_win,
            text="이미지를 생성하고 있습니다...",
            font=("맑은 고딕", 12)
        ).pack(pady=20)

        progress_var = tb.DoubleVar()
        progress_bar = tb.Progressbar(
            progress_win,
            variable=progress_var,
            maximum=len(self.current_students),
            bootstyle="success"
        )
        progress_bar.pack(fill=X, padx=20, pady=10)

        status_label = tb.Label(
            progress_win,
            text="",
            font=("맑은 고딕", 10)
        )
        status_label.pack()

        success_count = 0
        failed_students = []

        for idx, student in enumerate(self.current_students, 1):
            try:
                status_label.config(text=f"{student['student_name']} ({idx}/{len(self.current_students)})")
                progress_var.set(idx)
                progress_win.update()

                # 데이터 준비
                data = self.get_student_data(student)

                # 파일명 생성
                date_str = self.journal_data.get('date', '').replace('-', '')
                filename = f"{date_str}_{student['student_name']}_리포트.png"
                output_file = output_path / filename

                # 이미지 생성 (템플릿 크기에 맞춤)
                TemplateRenderer.render_to_image(self.template_data, data, str(output_file))

                success_count += 1

            except Exception as e:
                failed_students.append(f"{student['student_name']}: {str(e)}")

        progress_win.destroy()

        # 결과 표시
        result_msg = f"✅ 성공: {success_count}개 이미지 생성\n"
        result_msg += f"📁 저장 위치: {output_dir}\n"

        if failed_students:
            result_msg += f"\n❌ 실패: {len(failed_students)}개\n"
            result_msg += "\n".join(failed_students[:5])
            if len(failed_students) > 5:
                result_msg += f"\n... 외 {len(failed_students) - 5}개"

        messagebox.showinfo("완료", result_msg)

        # 저장 폴더 자동 열기
        try:
            os.startfile(output_dir)
        except AttributeError:
            # Windows가 아닌 경우 (macOS, Linux)
            try:
                import subprocess
                if sys.platform == 'darwin':  # macOS
                    subprocess.run(['open', output_dir])
                else:  # Linux
                    subprocess.run(['xdg-open', output_dir])
            except Exception as e:
                print(f"폴더 열기 오류: {e}")
        except Exception as e:
            print(f"폴더 열기 오류: {e}")

    def generate_ai_comment(self, student):
        """AI를 활용한 학부모 문자 자동 생성"""
        # API 키 확인
        if not self.message_generator.api_key:
            result = messagebox.askyesno(
                "API 키 필요",
                "Claude API 키가 설정되지 않았습니다.\nAI 설정 창을 여시겠습니까?"
            )
            if result:
                self.show_ai_settings()
            return

        # 제시어 입력 대화창
        keywords_win = tb.Toplevel(self.root)
        keywords_win.title("🤖 AI 코멘트 생성")
        keywords_win.geometry("600x400")
        keywords_win.transient(self.root)
        keywords_win.grab_set()

        # 제목
        tb.Label(
            keywords_win,
            text=f"📝 {student['student_name']} 학생 - AI 코멘트 생성",
            font=("맑은 고딕", 14, "bold")
        ).pack(pady=15)

        # 학생 정보 요약
        info_frame = tb.LabelFrame(keywords_win, text="📊 학생 정보", padding=10)
        info_frame.pack(fill=X, padx=20, pady=(0, 15))

        # 출결
        attendance_map = {
            'present': '✅ 정시도착',
            'late': '⏰ 지각',
            'absent': '❌ 결석',
            'early_leave': '🏃 조퇴',
            'video_makeup': '📹 영상보강'
        }
        attendance_text = attendance_map.get(student['attendance'], student['attendance'])

        info_text = f"출결: {attendance_text}\n"

        # 과제 완성도
        if student.get('assignments'):
            info_text += "과제: "
            for assignment in student['assignments']:
                name = assignment.get('assignment_name', '')
                grade = assignment.get('grade', '-')
                info_text += f"{name}({grade}) "
            info_text += "\n"

        # 시험 점수
        if student.get('exam_score') is not None:
            info_text += f"시험 점수: {student['exam_score']:.0f}점\n"

        tb.Label(
            info_frame,
            text=info_text,
            font=("맑은 고딕", 10),
            justify=LEFT
        ).pack(anchor=W)

        # 제시어 입력
        tb.Label(
            keywords_win,
            text="💡 강조할 내용 (선택사항):",
            font=("맑은 고딕", 10, "bold")
        ).pack(anchor=W, padx=20, pady=(0, 5))

        tb.Label(
            keywords_win,
            text="예: 다음 시험 준비, 오답노트 필수, 복습 강조 등",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(anchor=W, padx=20, pady=(0, 5))

        keywords_text = tb.Text(
            keywords_win,
            height=3,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        keywords_text.pack(fill=X, padx=20, pady=(0, 15))

        # 버튼
        btn_frame = tb.Frame(keywords_win)
        btn_frame.pack(pady=10)

        def generate():
            """생성 실행"""
            keywords = keywords_text.get(1.0, END).strip()
            keywords_win.destroy()

            # 로딩 메시지
            loading_win = tb.Toplevel(self.root)
            loading_win.title("생성 중...")
            loading_win.geometry("300x100")
            loading_win.transient(self.root)
            loading_win.grab_set()

            tb.Label(
                loading_win,
                text="🤖 AI가 코멘트를 생성하고 있습니다...",
                font=("맑은 고딕", 11)
            ).pack(pady=30)

            loading_win.update()

            # 학생 데이터 준비
            student_data = {
                'student_name': student['student_name'],
                'attendance': student['attendance'],
                'exam_score': student.get('exam_score'),
                'comment': student['comment_text'].get(1.0, END).strip()
            }

            # 과제 데이터 추가
            if student.get('assignments'):
                for assignment in student['assignments']:
                    name = assignment.get('assignment_name', '')
                    grade = assignment.get('grade', '-')

                    if '본 교재' in name or '본교재' in name:
                        student_data['과제1'] = grade
                    elif '개별' in name or '프린트' in name:
                        student_data['과제2'] = grade
                    elif '오답' in name:
                        student_data['과제3'] = grade

            # 말투 불러오기
            speaking_style = self.message_generator.load_speaking_style()

            # 금지어 불러오기
            forbidden_words = self.message_generator.load_forbidden_words()

            # AI 생성
            try:
                message = self.message_generator.generate_message(
                    student_data,
                    keywords,
                    speaking_style,
                    forbidden_words
                )

                loading_win.destroy()

                # 생성된 문자를 코멘트 영역에 삽입
                student['comment_text'].delete(1.0, END)
                student['comment_text'].insert(1.0, message)

                # 에러 메시지가 아닌 경우 성공 알림
                if not message.startswith("❌"):
                    messagebox.showinfo(
                        "완료",
                        "AI 코멘트가 생성되었습니다!\n필요시 수정하여 사용하세요."
                    )
                else:
                    messagebox.showerror("오류", message)

            except Exception as e:
                loading_win.destroy()
                messagebox.showerror("오류", f"AI 코멘트 생성 실패:\n{str(e)}")

        tb.Button(
            btn_frame,
            text="✨ 생성",
            bootstyle="success",
            command=generate,
            width=12
        ).pack(side=LEFT, padx=5)

        tb.Button(
            btn_frame,
            text="취소",
            bootstyle="secondary",
            command=keywords_win.destroy,
            width=12
        ).pack(side=LEFT, padx=5)

    def show_ai_settings(self):
        """AI 설정 창"""
        settings_win = tb.Toplevel(self.root)
        settings_win.title("⚙️ AI 설정")
        settings_win.geometry("700x600")
        settings_win.transient(self.root)
        settings_win.grab_set()

        # 제목
        tb.Label(
            settings_win,
            text="🤖 AI 코멘트 생성 설정",
            font=("맑은 고딕", 16, "bold")
        ).pack(pady=15)

        # API 키 설정
        api_frame = tb.LabelFrame(settings_win, text="🔑 Claude API 키", padding=15)
        api_frame.pack(fill=X, padx=20, pady=(0, 15))

        tb.Label(
            api_frame,
            text="Claude API 키를 입력하세요:",
            font=("맑은 고딕", 10)
        ).pack(anchor=W, pady=(0, 5))

        tb.Label(
            api_frame,
            text="※ API 키는 https://console.anthropic.com에서 발급받을 수 있습니다.",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(anchor=W, pady=(0, 10))

        api_key_entry = tb.Entry(
            api_frame,
            font=("맑은 고딕", 10),
            show="*",
            width=60
        )
        api_key_entry.pack(fill=X, pady=(0, 5))

        # 기존 API 키 불러오기
        current_key = self.message_generator.load_api_key()
        if current_key:
            api_key_entry.insert(0, current_key)

        # 말투 설정
        style_frame = tb.LabelFrame(settings_win, text="💬 선생님 말투 설정", padding=15)
        style_frame.pack(fill=BOTH, expand=True, padx=20, pady=(0, 10))

        tb.Label(
            style_frame,
            text="평소 학부모님께 보내시는 문자 예시를 입력해주세요 (2~3개 권장):",
            font=("맑은 고딕", 10)
        ).pack(anchor=W, pady=(0, 5))

        tb.Label(
            style_frame,
            text="※ AI가 이 말투를 정확히 학습하여 동일한 스타일로 문자를 생성합니다.",
            font=("맑은 고딕", 9),
            bootstyle="info"
        ).pack(anchor=W, pady=(0, 10))

        style_text = tb.Text(
            style_frame,
            height=8,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        style_text.pack(fill=BOTH, expand=True)

        # 기존 말투 불러오기
        current_style = self.message_generator.load_speaking_style()
        if current_style:
            style_text.insert(1.0, current_style)
        else:
            # 기본 예시
            style_text.insert(1.0,
                              "안녕하세요 학부모님, 오늘 수업 잘 마쳤습니다.\n\n민수 학생이 오늘 수업에 정시 출석하여 열심히 참여했습니다. 본 교재 과제는 '상'으로 잘 완성했으나, 오답노트 과제는 미완성 상태입니다. 다음 수업까지 꼭 완성해 오도록 지도 부탁드립니다.\n\n궁금하신 점 있으시면 언제든 연락주세요. 감사합니다.")

        # 금지어 설정 추가
        forbidden_frame = tb.LabelFrame(settings_win, text="❌ 사용 금지 표현", padding=15)
        forbidden_frame.pack(fill=X, padx=20, pady=(0, 15))

        tb.Label(
            forbidden_frame,
            text="문자에서 절대 사용하지 말아야 할 단어나 표현을 입력하세요:",
            font=("맑은 고딕", 10)
        ).pack(anchor=W, pady=(0, 5))

        tb.Label(
            forbidden_frame,
            text="예: 너무, 완전, 대박, 진짜, ㅋㅋ, 이모티콘 등",
            font=("맑은 고딕", 9),
            bootstyle="secondary"
        ).pack(anchor=W, pady=(0, 10))

        forbidden_text = tb.Text(
            forbidden_frame,
            height=3,
            font=("맑은 고딕", 10),
            wrap=WORD
        )
        forbidden_text.pack(fill=X)

        # 기존 금지어 불러오기
        current_forbidden = self.message_generator.load_forbidden_words()
        if current_forbidden:
            forbidden_text.insert(1.0, current_forbidden)

        # 저장 버튼
        btn_frame = tb.Frame(settings_win)
        btn_frame.pack(pady=15)

        def save_settings():
            """설정 저장"""
            api_key = api_key_entry.get().strip()
            speaking_style = style_text.get(1.0, END).strip()
            forbidden_words = forbidden_text.get(1.0, END).strip()

            if not api_key:
                messagebox.showwarning("경고", "API 키를 입력해주세요.")
                return

            # API 키 저장
            if self.message_generator.save_api_key(api_key):
                # 말투 저장
                self.message_generator.save_speaking_style(speaking_style)
                # 금지어 저장
                self.message_generator.save_forbidden_words(forbidden_words)

                messagebox.showinfo("완료", "설정이 저장되었습니다!")
                settings_win.destroy()
            else:
                messagebox.showerror("오류", "설정 저장에 실패했습니다.")

        tb.Button(
            btn_frame,
            text="💾 저장",
            bootstyle="success",
            command=save_settings,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            btn_frame,
            text="취소",
            bootstyle="secondary",
            command=settings_win.destroy,
            width=15
        ).pack(side=LEFT, padx=5)

    def send_to_kakao(self):
        """카카오톡 PC로 이미지 전송"""
        if not self.current_students:
            messagebox.showwarning("경고", "먼저 수업일지를 선택하세요!")
            return

        if not self.template_data:
            messagebox.showwarning("경고", "먼저 템플릿을 불러오세요!")
            return

        if not PLAYWRIGHT_AVAILABLE:
            messagebox.showerror("오류", "Playwright가 설치되지 않았습니다!\n\npip install playwright\nplaywright install chromium")
            return

        if not KAKAO_AVAILABLE:
            messagebox.showerror("오류", "카카오톡 전송 모듈을 불러올 수 없습니다!\n\nmodules/kakao_sender.py 파일을 확인하세요.")
            return

        # 전송 대상 선택 창
        send_dialog = tb.Toplevel(self.root)
        send_dialog.title("📤 카카오톡 전송")
        send_dialog.geometry("600x700")
        send_dialog.transient(self.root)
        send_dialog.grab_set()

        # 제목
        tb.Label(
            send_dialog,
            text="📤 카카오톡 이미지 전송",
            font=("맑은 고딕", 16, "bold")
        ).pack(pady=15)

        # 안내 메시지
        info_frame = tb.LabelFrame(send_dialog, text="ℹ️ 전송 방법", padding=15)
        info_frame.pack(fill=X, padx=20, pady=(0, 15))

        info_text = """
1️⃣ 카카오톡 PC 버전이 실행 중이어야 합니다
2️⃣ 학부모와의 1:1 채팅방이 이미 존재해야 합니다
3️⃣ 이미지가 자동으로 붙여넣어지면, 직접 Enter를 눌러 전송하세요
4️⃣ 다음 학생으로 자동 이동합니다 (2초 간격)

⚠️ 주의: 전송 중 다른 작업을 하지 마세요!
        """

        tb.Label(
            info_frame,
            text=info_text,
            font=("맑은 고딕", 9),
            justify=LEFT
        ).pack(anchor=W)

        # 학생 선택 리스트
        list_frame = tb.LabelFrame(send_dialog, text="📋 전송할 학생 선택", padding=15)
        list_frame.pack(fill=BOTH, expand=True, padx=20, pady=(0, 15))

        # 전체 선택/해제 버튼
        select_frame = tb.Frame(list_frame)
        select_frame.pack(fill=X, pady=(0, 10))

        def select_all():
            for _, var, _ in student_vars:
                var.set(True)

        def deselect_all():
            for _, var, _ in student_vars:
                var.set(False)

        tb.Button(
            select_frame,
            text="전체 선택",
            bootstyle="info",
            command=select_all,
            width=10
        ).pack(side=LEFT, padx=5)

        tb.Button(
            select_frame,
            text="전체 해제",
            bootstyle="info",
            command=deselect_all,
            width=10
        ).pack(side=LEFT, padx=5)

        # 스크롤 가능한 학생 목록
        canvas = tk.Canvas(list_frame, height=300)
        scrollbar = tb.Scrollbar(list_frame, orient=VERTICAL, command=canvas.yview)
        scrollable_frame = tb.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor=tk.NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        # 학생별 체크박스 및 카카오톡 이름 입력
        student_vars = []

        for student in self.current_students:
            row_frame = tb.Frame(scrollable_frame)
            row_frame.pack(fill=X, pady=2)

            var = tk.BooleanVar(value=True)

            # 체크박스
            cb = tb.Checkbutton(
                row_frame,
                text=f"{student['student_name']}",
                variable=var,
                bootstyle="success-round-toggle"
            )
            cb.pack(side=LEFT, padx=5)

            # 카카오톡 이름 입력 (학부모명)
            tb.Label(
                row_frame,
                text="→ 카톡:",
                font=("맑은 고딕", 9)
            ).pack(side=LEFT, padx=(10, 5))

            kakao_name_entry = tb.Entry(
                row_frame,
                font=("맑은 고딕", 9),
                width=20
            )
            kakao_name_entry.pack(side=LEFT)

            # DB에서 저장된 카카오톡 이름 불러오기 (없으면 학생 이름 사용)
            saved_kakao_name = None
            try:
                # student_id로 DB에서 parent_kakao_name 조회
                result = self.db.get_student_by_id(student['student_id'])
                if result:
                    saved_kakao_name = result.get('parent_kakao_name')
            except:
                pass

            default_kakao_name = saved_kakao_name if saved_kakao_name else f"{student['student_name']}"
            kakao_name_entry.insert(0, default_kakao_name)

            student_vars.append((student, var, kakao_name_entry))

        # 전송 설정
        settings_frame = tb.LabelFrame(send_dialog, text="⚙️ 전송 설정", padding=15)
        settings_frame.pack(fill=X, padx=20, pady=(0, 15))

        tb.Label(
            settings_frame,
            text="학생 간 전송 간격 (초):",
            font=("맑은 고딕", 10)
        ).pack(side=LEFT, padx=(0, 10))

        delay_var = tk.DoubleVar(value=2.0)
        delay_spinbox = tb.Spinbox(
            settings_frame,
            from_=1.0,
            to=10.0,
            increment=0.5,
            textvariable=delay_var,
            width=10
        )
        delay_spinbox.pack(side=LEFT)

        # 자동 전송 옵션 (위험하므로 기본 False)
        auto_send_var = tk.BooleanVar(value=False)
        auto_send_cb = tb.Checkbutton(
            settings_frame,
            text="⚠️ 자동 전송 (Enter까지 자동)",
            variable=auto_send_var,
            bootstyle="danger-round-toggle"
        )
        auto_send_cb.pack(side=LEFT, padx=(20, 0))

        # 전송 시작 버튼
        btn_frame = tb.Frame(send_dialog)
        btn_frame.pack(pady=15)

        def start_send():
            """전송 시작"""
            # 선택된 학생 필터링
            selected = [(s, e.get().strip()) for s, v, e in student_vars if v.get() and e.get().strip()]

            if not selected:
                messagebox.showwarning("경고", "전송할 학생을 선택하고 카카오톡 이름을 입력하세요!")
                return

            delay = delay_var.get()
            auto_send = auto_send_var.get()

            # 확인
            confirm_msg = f"{len(selected)}명의 학부모에게 리포트를 전송하시겠습니까?\n\n"
            confirm_msg += f"전송 간격: {delay}초\n"
            confirm_msg += f"자동 전송: {'예 (위험)' if auto_send else '아니오 (수동 Enter)'}\n\n"
            confirm_msg += "⚠️ 전송 중 다른 작업을 하지 마세요!"

            if not messagebox.askyesno("확인", confirm_msg):
                return

            send_dialog.destroy()

            # 임시 폴더 생성
            import tempfile
            temp_dir = Path(tempfile.gettempdir()) / "daily_report_kakao"
            temp_dir.mkdir(exist_ok=True)

            # 진행 상황 창
            progress_win = tb.Toplevel(self.root)
            progress_win.title("📤 카카오톡 전송 중...")
            progress_win.geometry("600x300")
            progress_win.transient(self.root)
            progress_win.grab_set()

            tb.Label(
                progress_win,
                text="📤 카카오톡으로 이미지를 전송하고 있습니다...",
                font=("맑은 고딕", 13, "bold")
            ).pack(pady=15)

            progress_var = tb.DoubleVar()
            progress_bar = tb.Progressbar(
                progress_win,
                variable=progress_var,
                maximum=len(selected),
                bootstyle="warning"
            )
            progress_bar.pack(fill=X, padx=30, pady=10)

            status_label = tb.Label(
                progress_win,
                text="",
                font=("맑은 고딕", 11, "bold")
            )
            status_label.pack(pady=10)

            detail_label = tb.Label(
                progress_win,
                text="",
                font=("맑은 고딕", 10),
                bootstyle="secondary",
                wraplength=500
            )
            detail_label.pack(pady=5)

            # 카카오톡 Sender 초기화
            sender = KakaoTalkSender(delay=0.5)

            success_count = 0
            failed_list = []

            for idx, (student, kakao_name) in enumerate(selected, 1):
                try:
                    status_label.config(text=f"{student['student_name']} ({idx}/{len(selected)})")
                    detail_label.config(text="이미지 생성 중...")
                    progress_var.set(idx - 0.5)
                    progress_win.update()

                    # 이미지 생성
                    data = self.get_student_data(student)
                    date_str = self.journal_data.get('date', '').replace('-', '')
                    temp_image_path = temp_dir / f"{date_str}_{student['student_name']}_temp.png"

                    TemplateRenderer.render_to_image(self.template_data, data, str(temp_image_path))

                    detail_label.config(text=f"카카오톡 전송 중... (받는 사람: {kakao_name})")
                    progress_win.update()

                    # 카카오톡 전송
                    result = sender.send_image(kakao_name, str(temp_image_path), auto_send=auto_send)

                    if result['success']:
                        success_count += 1
                        detail_label.config(text=f"✅ {result['message']}")

                        # 전송 성공 시 카카오톡 이름을 DB에 자동 저장
                        try:
                            self.db.update_student(student['student_id'], parent_kakao_name=kakao_name)
                        except Exception as e:
                            print(f"[Warning] 카카오톡 이름 저장 실패 ({student['student_name']}): {e}")

                        # 자동 전송이 아닌 경우 사용자 확인
                        if not auto_send and idx < len(selected):
                            progress_win.update()
                            import time
                            time.sleep(1.5)  # 사용자가 Enter를 누를 시간

                    else:
                        failed_list.append((student['student_name'], result['message']))
                        detail_label.config(text=f"❌ {result['message']}")

                    progress_var.set(idx)
                    progress_win.update()

                    # 다음 전송 전 대기
                    if idx < len(selected):
                        import time
                        time.sleep(delay)

                except Exception as e:
                    failed_list.append((student['student_name'], str(e)))

            progress_win.destroy()

            # 임시 파일 정리
            try:
                import shutil
                shutil.rmtree(temp_dir)
            except:
                pass

            # 결과 표시
            result_msg = f"✅ 성공: {success_count}명 전송 완료\n\n"

            if failed_list:
                result_msg += f"❌ 실패: {len(failed_list)}명\n\n"
                for name, error in failed_list[:3]:
                    result_msg += f"• {name}: {error}\n"
                if len(failed_list) > 3:
                    result_msg += f"... 외 {len(failed_list) - 3}명\n"

            result_msg += "\n💡 Tip: 이미지가 붙여넣어진 후 내용을 확인하고 Enter로 전송하세요!"

            messagebox.showinfo("전송 완료", result_msg)

        tb.Button(
            btn_frame,
            text="📤 전송 시작",
            bootstyle="success",
            command=start_send,
            width=15
        ).pack(side=LEFT, padx=5)

        tb.Button(
            btn_frame,
            text="취소",
            bootstyle="secondary",
            command=send_dialog.destroy,
            width=15
        ).pack(side=LEFT, padx=5)


def main():
    root = tb.Window(themename="minty")
    app = DailyReportLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()