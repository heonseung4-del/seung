# -*- coding: utf-8 -*-
"""
학생 보고서 PDF/Word 생성기
student_report.py의 데이터를 보기 좋은 Word 문서로 변환
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from io import BytesIO
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np
from collections import defaultdict

# python-docx 라이브러리
try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("[WARNING] python-docx가 설치되어 있지 않습니다.")  # 이모지 제거
    print("설치: pip install python-docx")
    sys.exit(1)

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

sys.path.insert(0, str(Path(__file__).parent))
from database_manager import DatabaseManager
from chart_utils import ChartGenerator, DataAggregator, GradeConverter

# AI 코멘트 생성기 (선택적)
try:
    from student_report_ai_generator import StudentReportAIGenerator

    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    print("ℹ AI 코멘트 기능을 사용하려면 anthropic 라이브러리를 설치하세요: pip install anthropic")  # 이모지 제거


# GradeConverter는 chart_utils에서 import하여 사용


class StudentReportGenerator:
    """학생 보고서 문서 생성기"""

    def __init__(self, db_path=None, enable_ai_comments=False, api_key=None):
        """
        Parameters:
        -----------
        db_path : str, optional
            데이터베이스 경로 (없으면 기본 경로 사용)
        enable_ai_comments : bool, optional
            AI 코멘트 생성 활성화 여부 (기본: False)
        api_key : str, optional
            Anthropic API 키 (enable_ai_comments=True일 때 필요)
        """
        if db_path:
            self.db = DatabaseManager(db_path=db_path)
        else:
            self.db = DatabaseManager()
        self.db.connect()

        # AI 코멘트 생성기
        self.enable_ai = enable_ai_comments
        self.ai_generator = None

        if self.enable_ai:
            if not AI_AVAILABLE:
                print("[WARNING] AI 코멘트 기능을 사용할 수 없습니다. anthropic 라이브러리를 설치하세요.")  # 이모지 제거
                self.enable_ai = False
            else:
                try:
                    self.ai_generator = StudentReportAIGenerator(api_key=api_key)
                    print("[OK] AI 코멘트 생성 기능 활성화")  # 이모지 제거
                except Exception as e:
                    print(f"[WARNING] AI 코멘트 생성기 초기화 실패: {e}")  # 이모지 제거
                    self.enable_ai = False

    def generate_report(self, student_id, start_date, end_date, output_path=None):
        """
        학생 보고서 생성

        Parameters:
        -----------
        student_id : int
            학생 ID
        start_date : str
            시작 날짜 (YYYY-MM-DD)
        end_date : str
            종료 날짜 (YYYY-MM-DD)
        output_path : str, optional
            출력 파일 경로 (없으면 자동 생성)

        Returns:
        --------
        str : 생성된 파일 경로
        """
        # 학생 정보 가져오기
        student = self.db.get_student_by_id(student_id)
        if not student:
            raise ValueError(f"학생 ID {student_id}를 찾을 수 없습니다.")

        student_name = student['name']
        print(f"[STAT] {student_name} 학생 보고서 생성 중...")  # 이모지 제거

        # 출력 파일 경로 생성
        if not output_path:
            output_dir = Path.home() / "Documents" / "학생보고서"
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = output_dir / f"{student_name}_보고서_{timestamp}.docx"

        # Word 문서 생성
        doc = Document()

        # 문서 스타일 설정
        self._setup_document_styles(doc)

        # 1. 표지
        self._add_cover_page(doc, student, start_date, end_date)

        # 페이지 나누기
        doc.add_page_break()

        # 2페이지: 기본 정보 및 기록
        # 2-1. 통계 요약
        self._add_statistics_section(doc, student_id, start_date, end_date)

        # 2-2. 과제 완성도 그래프
        self._add_assignment_performance_chart(doc, student_id, student_name, start_date, end_date)

        # 2-3. 수업 기록 (진도, 코멘트 제거 / 출결 상태별 색상)
        self._add_history_section(doc, student_id, start_date, end_date)

        # 2-4. 과제 기록 (등급별 색상)
        self._add_assignment_section(doc, student_id, start_date, end_date)

        # 페이지 나누기
        doc.add_page_break()

        # 3페이지: 시험 분석
        # 3-1. 시험별 성적 추이 그래프
        self._add_exam_trend_chart(doc, student_id, student_name, start_date, end_date)

        # AI 코멘트: 강점 분석
        if self.enable_ai and self.ai_generator:
            self._add_ai_strengths_analysis(doc, student_id, start_date, end_date)

        # 3-2. 소단원별 레이더 차트
        self._add_unit_radar_chart(doc, student_id, start_date, end_date)

        # AI 코멘트: 개선 필요 영역
        if self.enable_ai and self.ai_generator:
            self._add_ai_improvement_areas(doc, student_id, start_date, end_date)

        # 3-3. 취약점 분석 (키워드)
        self._add_weakness_section(doc, student_id, start_date, end_date)

        # AI 코멘트: 학습 제언
        if self.enable_ai and self.ai_generator:
            self._add_ai_learning_recommendations(doc, student_id, start_date, end_date)

        # 문서 저장
        doc.save(str(output_path))
        print(f"[OK] 보고서 생성 완료: {output_path}")  # 이모지 제거

        return str(output_path)

    def _setup_document_styles(self, doc):
        """문서 스타일 설정"""
        # 기본 폰트 설정
        style = doc.styles['Normal']
        font = style.font
        font.name = '맑은 고딕'
        font.size = Pt(10)

        # 제목 스타일
        style = doc.styles['Heading 1']
        font = style.font
        font.name = '맑은 고딕'
        font.size = Pt(16)
        font.bold = True
        font.color.rgb = RGBColor(0, 51, 102)

        # 소제목 스타일
        style = doc.styles['Heading 2']
        font = style.font
        font.name = '맑은 고딕'
        font.size = Pt(14)
        font.bold = True
        font.color.rgb = RGBColor(51, 102, 153)

    def _add_cover_page(self, doc, student, start_date, end_date):
        """표지 추가"""
        # 제목
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run("학생 수강 보고서")
        title_run.font.name = '맑은 고딕'
        title_run.font.size = Pt(28)
        title_run.font.bold = True
        title_run.font.color.rgb = RGBColor(0, 51, 102)

        doc.add_paragraph()  # 공백

        # 학생 정보
        info_para = doc.add_paragraph()
        info_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        student_info = f"{student['name']} 학생\n"
        if student.get('school'):
            student_info += f"{student['school']} {student.get('grade', '')}\n"
        student_info += f"\n보고서 기간: {start_date} ~ {end_date}"

        info_run = info_para.add_run(student_info)
        info_run.font.name = '맑은 고딕'
        info_run.font.size = Pt(14)

        doc.add_paragraph()  # 공백

        # 생성 일시
        date_para = doc.add_paragraph()
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_run = date_para.add_run(f"생성일: {datetime.now().strftime('%Y년 %m월 %d일')}")
        date_run.font.name = '맑은 고딕'
        date_run.font.size = Pt(11)
        date_run.font.color.rgb = RGBColor(128, 128, 128)

    def _add_statistics_section(self, doc, student_id, start_date, end_date):
        """통계 요약 섹션"""
        doc.add_heading('📊 통계 요약', level=1)

        # 통계 데이터 가져오기
        stats = self.db.get_student_statistics(student_id, start_date, end_date)

        # 표 생성 (2열)
        table = doc.add_table(rows=4, cols=2)
        table.style = 'Light Grid Accent 1'

        # 출석 통계
        table.cell(0, 0).text = '출석률'
        table.cell(0, 1).text = f"{stats['attendance_rate']:.1f}% " \
                                f"(출석 {stats['present_count']}회, " \
                                f"지각 {stats['late_count']}회, " \
                                f"결석 {stats['absent_count']}회)"

        # 평균 시험 점수
        table.cell(1, 0).text = '평균 시험 점수'
        table.cell(1, 1).text = f"{stats['avg_exam_score']:.1f}점" if stats['avg_exam_score'] else "데이터 없음"

        # 과제 완성도
        assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)
        avg_score, avg_grade = self._calculate_assignment_average(assignments)

        table.cell(2, 0).text = '과제 평균 완성도'
        if avg_score is not None:
            table.cell(2, 1).text = f"{avg_score:.1f}점 ({avg_grade})"
        else:
            table.cell(2, 1).text = "데이터 없음"

        # 수업 참여 횟수
        table.cell(3, 0).text = '수업 참여 횟수'
        table.cell(3, 1).text = f"{stats['total_classes']}회"

        # 표 스타일 적용
        for row in table.rows:
            for cell in row.cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in paragraph.runs:
                        run.font.name = '맑은 고딕'
                        run.font.size = Pt(10)

        doc.add_paragraph()  # 공백

        # AI 코멘트: 종합 평가
        if self.enable_ai and self.ai_generator:
            self._add_ai_comprehensive_evaluation(doc, student_id, start_date, end_date, stats)

    def _add_assignment_performance_chart(self, doc, student_id, student_name, start_date, end_date):
        """과제 완성도 그래프 섹션 (반 평균 vs 학생) - chart_utils 사용"""
        doc.add_heading('📈 과제 완성도 추이', level=1)

        # 학생 과제 데이터
        student_assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)
        if not student_assignments:
            doc.add_paragraph("표시할 과제 데이터가 없습니다.")
            return

        # 학생의 반 이름 가져오기
        student = self.db.get_student_by_id(student_id)
        class_name = student.get('class_name', '')

        # 반 평균 데이터 가져오기
        class_averages = self._get_class_assignment_averages(class_name, start_date, end_date)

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

        # 이미지로 저장
        img_path = Path.home() / "temp_assignment_chart.png"
        fig.savefig(img_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # 문서에 삽입
        doc.add_picture(str(img_path), width=Inches(6))
        os.remove(img_path)  # 임시 파일 삭제

        doc.add_paragraph()  # 공백

    def _get_class_assignment_averages(self, class_name, start_date, end_date):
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

    def _add_history_section(self, doc, student_id, start_date, end_date):
        """수업 기록 섹션 (진도, 코멘트 제거 / 출결 색상 추가)"""
        doc.add_heading('📝 수업 기록', level=1)

        history = self.db.get_student_journal_history(student_id, start_date, end_date)

        if not history:
            doc.add_paragraph("수업 기록이 없습니다.")
            return

        # 표 생성 (4열: 날짜, 반, 출결, 시험점수)
        table = doc.add_table(rows=len(history) + 1, cols=4)
        table.style = 'Light Grid Accent 1'

        # 헤더
        headers = ['날짜', '반', '출결', '시험점수']
        for i, header in enumerate(headers):
            cell = table.cell(0, i)
            cell.text = header
            # 헤더 스타일
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.name = '맑은 고딕'
                    run.font.size = Pt(10)

        # 데이터
        attendance_map = {
            'present': '출석', 'late': '지각', 'absent': '결석',
            'early_leave': '조퇴', 'video': '영상보강'
        }

        for row_idx, record in enumerate(history, start=1):
            exam_score = f"{record['exam_score']:.1f}" if record.get('exam_score') else ''
            attendance_status = record['attendance']
            attendance_text = attendance_map.get(attendance_status, attendance_status)

            table.cell(row_idx, 0).text = record['date']
            table.cell(row_idx, 1).text = record['class_name']
            table.cell(row_idx, 2).text = attendance_text
            table.cell(row_idx, 3).text = exam_score

            # 출결 상태별 배경색 설정
            attendance_cell = table.cell(row_idx, 2)
            if attendance_status == 'late':
                self._set_cell_background(attendance_cell, 'FFF4CC')  # 연한 노랑
            elif attendance_status == 'absent':
                self._set_cell_background(attendance_cell, 'FFCCCC')  # 연한 빨강

        # 표 스타일 적용
        for row in table.rows:
            for cell in row.cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = '맑은 고딕'
                        run.font.size = Pt(9)

        doc.add_paragraph()  # 공백

    def _add_assignment_section(self, doc, student_id, start_date, end_date):
        """과제 기록 섹션 (등급별 색상)"""
        doc.add_heading('📚 과제 기록', level=1)

        assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)

        if not assignments:
            doc.add_paragraph("과제 기록이 없습니다.")
            return

        # 표 생성
        table = doc.add_table(rows=len(assignments) + 1, cols=4)
        table.style = 'Light Grid Accent 1'

        # 헤더
        headers = ['날짜', '반', '과제명', '등급']
        for i, header in enumerate(headers):
            cell = table.cell(0, i)
            cell.text = header
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.name = '맑은 고딕'
                    run.font.size = Pt(10)

        # 데이터
        for row_idx, record in enumerate(assignments, start=1):
            grade = record.get('grade', '').strip().upper()
            grade_display = grade if grade else '미평가'

            table.cell(row_idx, 0).text = record['date']
            table.cell(row_idx, 1).text = record['class_name']
            table.cell(row_idx, 2).text = record['assignment_name']
            table.cell(row_idx, 3).text = grade_display

            # 등급별 배경색 설정
            grade_cell = table.cell(row_idx, 3)
            if grade:
                base_grade = grade[0] if grade else ''
                if base_grade in ['C', 'D', 'E']:
                    self._set_cell_background(grade_cell, 'FFF4CC')  # 연한 노랑
                elif base_grade == 'F':
                    self._set_cell_background(grade_cell, 'FFCCCC')  # 연한 빨강

        # 표 스타일 적용
        for row in table.rows:
            for cell in row.cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = '맑은 고딕'
                        run.font.size = Pt(9)

        doc.add_paragraph()  # 공백

    def _add_exam_trend_chart(self, doc, student_id, student_name, start_date, end_date):
        """시험별 성적 추이 그래프 (전체 평균 + 학생 점수) - chart_utils 사용"""
        doc.add_heading('📊 시험별 성적 추이', level=1)

        # 시험 결과 가져오기
        exam_results = self.db.get_student_exam_results_by_period(student_id, start_date, end_date)
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        if not exam_results:
            doc.add_paragraph("시험 데이터가 없습니다.")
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

        # 날짜순 정렬 (오래된 것부터)
        unique_exams = sorted(
            exam_dict.values(),
            key=lambda x: x.get('grading_date', '')
        )

        if not unique_exams:
            doc.add_paragraph("시험 데이터가 없습니다.")
            return

        # 데이터 준비
        exam_names = []
        student_scores = []
        all_students_averages = []

        for result in unique_exams:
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
                avg = self._calculate_exam_average(session_id)
                all_students_averages.append(avg)
            else:
                all_students_averages.append(0.0)

        # 차트 생성 (chart_utils 사용)
        fig = ChartGenerator.create_exam_trend_chart(
            exam_names=exam_names,
            student_scores=student_scores,
            all_students_averages=all_students_averages,
            student_name=student_name,
            figsize=(10, 6)
        )

        # 이미지로 저장
        img_path = Path.home() / "temp_exam_trend.png"
        fig.savefig(img_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # 문서에 삽입
        doc.add_picture(str(img_path), width=Inches(6))
        os.remove(img_path)

        doc.add_paragraph()  # 공백

    def _calculate_exam_average(self, session_id):
        """
        특정 세션의 전체 학생 평균 계산
        같은 학생이 여러번 본 경우 가장 최근 기록만 사용
        """
        # 해당 세션의 모든 학생 결과 가져오기
        all_results = self.db.get_omr_student_results(session_id)

        if not all_results:
            return 0.0

        # student_name 기준으로 최신 기록만 선택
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

    def _add_unit_radar_chart(self, doc, student_id, start_date, end_date):
        """소단원별 레이더 차트 (학생 vs 전체 평균) - chart_utils 사용"""
        doc.add_heading('🎯 소단원별 정답률', level=1)

        # 시험 결과 가져오기
        exam_results = self.db.get_student_exam_results_by_period(student_id, start_date, end_date)
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        if not exam_results:
            doc.add_paragraph("시험 데이터가 없습니다.")
            return

        # 소단원별 정답률 집계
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
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            # 학생의 단원별 정답률 집계 (chart_utils 사용)
            student_data = DataAggregator.calculate_unit_accuracy(
                questions=questions,
                wrong_questions=wrong_questions,
                unit_field='minor_unit'  # 소단원
            )

            # 결과를 누적
            for unit, data in student_data.items():
                student_unit_data[unit]['correct'] += data['correct']
                student_unit_data[unit]['total'] += data['total']

            # 전체 학생의 단원별 정답률 집계
            self._aggregate_all_students_unit_accuracy(
                session_id, exam_id, questions, all_students_unit_data, 'minor_unit'
            )

        if not student_unit_data and not all_students_unit_data:
            doc.add_paragraph("소단원 데이터가 없습니다.")
            return

        # 단원 목록 (정렬)
        all_units = set(student_unit_data.keys()) | set(all_students_unit_data.keys())
        units = sorted(all_units)

        # 정답률 계산 (chart_utils 사용)
        student_values = DataAggregator.unit_data_to_accuracy_list(student_unit_data, units)
        all_students_values = DataAggregator.unit_data_to_accuracy_list(all_students_unit_data, units)

        if len(units) < 3:
            # 레이더 차트는 최소 3개 이상의 데이터 필요 -> 막대그래프로 대체
            doc.add_paragraph("소단원이 3개 미만입니다. 막대 그래프로 표시합니다.")

            # 차트 생성 (chart_utils 사용)
            fig = ChartGenerator.create_unit_bar_chart(
                units=units,
                student_values=student_values,
                all_students_values=all_students_values,
                unit_name='소단원',
                figsize=(10, 6)
            )
        else:
            # 레이더 차트 생성 (chart_utils 사용)
            fig = ChartGenerator.create_unit_radar_chart(
                units=units,
                student_values=student_values,
                all_students_values=all_students_values,
                unit_name='소단원',
                figsize=(8, 8)
            )

        # 이미지로 저장
        img_path = Path.home() / "temp_radar_chart.png"
        fig.savefig(img_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        # 문서에 삽입
        doc.add_picture(str(img_path), width=Inches(5.5))
        os.remove(img_path)

        doc.add_paragraph()  # 공백

    def _aggregate_all_students_unit_accuracy(self, session_id, exam_id, questions, unit_data, unit_field='minor_unit'):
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

    def _add_weakness_section(self, doc, student_id, start_date, end_date):
        """취약점 분석 섹션 (키워드만)"""
        doc.add_heading('⚠️ 취약 키워드', level=1)

        # 시험 결과 가져오기
        exam_results = self.db.get_student_exam_results_by_period(student_id, start_date, end_date)
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        if not exam_results:
            doc.add_paragraph("분석할 시험 데이터가 없습니다.")
            return

        # 키워드별 통계 집계
        keyword_stats = defaultdict(lambda: {'total': 0, 'wrong': 0})

        for result in exam_results:
            exam_id = result.get('exam_id')
            if not exam_id:
                continue

            questions = self.db.get_exam_questions(exam_id)
            if not questions:
                continue

            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            for q_num, q_info in questions.items():
                keywords = q_info.get('keywords', [])
                if isinstance(keywords, str):
                    keywords = [kw.strip() for kw in keywords.split(',') if kw.strip()]

                for keyword in keywords:
                    if keyword:
                        keyword_stats[keyword]['total'] += 1
                        if q_num in wrong_questions:
                            keyword_stats[keyword]['wrong'] += 1

        # 정답률 계산 및 필터링
        MIN_ATTEMPTS = 3
        keyword_list = []
        for keyword, stats in keyword_stats.items():
            if stats['total'] >= MIN_ATTEMPTS:
                accuracy = (1 - stats['wrong'] / stats['total']) * 100
                keyword_list.append({
                    'keyword': keyword,
                    'accuracy': accuracy,
                    'total': stats['total'],
                    'wrong': stats['wrong']
                })

        # 정답률 낮은 순으로 정렬
        keyword_list.sort(key=lambda x: x['accuracy'])

        if keyword_list:
            # 상위 15개만 표시
            table = doc.add_table(rows=min(15, len(keyword_list)) + 1, cols=4)
            table.style = 'Light Grid Accent 1'

            # 헤더
            headers = ['키워드', '정답률', '총 시도', '틀린 횟수']
            for i, header in enumerate(headers):
                cell = table.cell(0, i)
                cell.text = header
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True
                        run.font.name = '맑은 고딕'
                        run.font.size = Pt(10)

            # 상위 15개 데이터
            for row_idx, item in enumerate(keyword_list[:15], start=1):
                table.cell(row_idx, 0).text = item['keyword']
                table.cell(row_idx, 1).text = f"{item['accuracy']:.1f}%"
                table.cell(row_idx, 2).text = str(item['total'])
                table.cell(row_idx, 3).text = str(item['wrong'])

                # 정답률에 따라 배경색 설정
                cell = table.cell(row_idx, 1)
                if item['accuracy'] < 50:
                    self._set_cell_background(cell, 'FFCCCC')  # 빨강
                elif item['accuracy'] < 70:
                    self._set_cell_background(cell, 'FFFFCC')  # 노랑
                else:
                    self._set_cell_background(cell, 'CCFFCC')  # 초록

            # 표 스타일 적용
            for row in table.rows:
                for cell in row.cells:
                    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.name = '맑은 고딕'
                            run.font.size = Pt(9)
        else:
            doc.add_paragraph("충분한 데이터가 없습니다 (최소 3회 이상 풀어야 표시).")

    def _calculate_assignment_average(self, assignments):
        """과제 완성도 평균 계산"""
        scores = []
        for assignment in assignments:
            grade = assignment.get('grade', '')
            score = GradeConverter.grade_to_score(grade)
            if score is not None:
                scores.append(score)

        if not scores:
            return None, None

        avg_score = np.mean(scores)
        avg_grade = GradeConverter.score_to_grade(avg_score)

        return avg_score, avg_grade

    def _set_cell_background(self, cell, color):
        """셀 배경색 설정"""
        shading_elm = OxmlElement('w:shd')
        shading_elm.set(qn('w:fill'), color)
        cell._element.get_or_add_tcPr().append(shading_elm)

    def close(self):
        """데이터베이스 연결 종료"""
        if self.db and self.db.conn:
            self.db.close()

    # ==================== AI 코멘트 생성 메서드 ====================

    def _prepare_ai_data(self, student_id, start_date, end_date, stats=None):
        """AI 코멘트 생성을 위한 데이터 준비"""
        student = self.db.get_student_by_id(student_id)
        student_name = student['name']

        # 통계 정보
        if not stats:
            stats = self.db.get_student_statistics(student_id, start_date, end_date)

        # 과제 완성도
        assignments = self.db.get_student_assignments_history(student_id, start_date, end_date)
        avg_score, avg_grade = self._calculate_assignment_average(assignments)

        # 시험 결과
        exam_results = self.db.get_student_exam_results_by_period(student_id, start_date, end_date)
        exam_results = [r for r in exam_results if r.get('exam_id') is not None]

        # 단원별 정답률 분석
        strong_units = []
        weak_units = []

        unit_accuracy = {}
        for result in exam_results:
            exam_id = result.get('exam_id')
            if not exam_id:
                continue

            questions = self.db.get_exam_questions(exam_id)
            if not questions:
                continue

            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            for q_num, q_info in questions.items():
                unit = q_info.get('minor_unit', '')
                if not unit:
                    continue

                if unit not in unit_accuracy:
                    unit_accuracy[unit] = {'correct': 0, 'total': 0}

                unit_accuracy[unit]['total'] += 1
                if q_num not in wrong_questions:
                    unit_accuracy[unit]['correct'] += 1

        # 정답률 계산 및 분류
        for unit, data in unit_accuracy.items():
            if data['total'] >= 3:  # 최소 3문제 이상
                accuracy = (data['correct'] / data['total']) * 100
                if accuracy >= 80:
                    strong_units.append(unit)
                elif accuracy < 60:
                    weak_units.append(unit)

        # 키워드 분석
        keyword_stats = defaultdict(lambda: {'total': 0, 'wrong': 0})

        for result in exam_results:
            exam_id = result.get('exam_id')
            if not exam_id:
                continue

            questions = self.db.get_exam_questions(exam_id)
            if not questions:
                continue

            wrong_questions_str = result.get('wrong_questions', '')
            wrong_questions = set()
            if wrong_questions_str:
                for q in wrong_questions_str.split(','):
                    q = q.strip()
                    if q:
                        wrong_questions.add(q)

            for q_num, q_info in questions.items():
                keywords = q_info.get('keywords', [])
                if isinstance(keywords, str):
                    keywords = [kw.strip() for kw in keywords.split(',') if kw.strip()]

                for keyword in keywords:
                    if keyword:
                        keyword_stats[keyword]['total'] += 1
                        if q_num in wrong_questions:
                            keyword_stats[keyword]['wrong'] += 1

        # 강점/약점 키워드 분류
        high_accuracy_keywords = []
        weak_keywords = []

        for keyword, data in keyword_stats.items():
            if data['total'] >= 3:
                accuracy = (1 - data['wrong'] / data['total']) * 100
                if accuracy >= 80:
                    high_accuracy_keywords.append(keyword)
                elif accuracy < 60:
                    weak_keywords.append(keyword)

        # 시험 추이 분석
        exam_trend = '유지'
        if len(exam_results) >= 2:
            recent_scores = [r.get('score', 0) for r in exam_results[-3:] if r.get('score')]
            if len(recent_scores) >= 2:
                if recent_scores[-1] > recent_scores[0] + 5:
                    exam_trend = '상승'
                elif recent_scores[-1] < recent_scores[0] - 5:
                    exam_trend = '하락'

        # 출석/과제 문제 체크
        attendance_issues = stats.get('attendance_rate', 100) < 85
        assignment_issues = avg_score is not None and avg_score < 70

        # 전반적 수준 판단
        overall_level = '보통'
        if stats.get('avg_exam_score', 0) >= 90:
            overall_level = '상'
        elif stats.get('avg_exam_score', 0) >= 80:
            overall_level = '중상'
        elif stats.get('avg_exam_score', 0) < 60:
            overall_level = '중하'
        elif stats.get('avg_exam_score', 0) < 50:
            overall_level = '하'

        # 집중 영역
        focus_areas = []
        if weak_units:
            focus_areas.extend(weak_units[:2])
        if weak_keywords:
            focus_areas.extend(weak_keywords[:2])
        if not focus_areas:
            focus_areas = ['전반적 복습']

        return {
            'student_name': student_name,
            'period': f"{start_date} ~ {end_date}",
            'statistics': {
                'attendance_rate': stats.get('attendance_rate', 0),
                'avg_exam_score': stats.get('avg_exam_score', 0),
                'avg_assignment_score': avg_score or 0,
                'total_classes': stats.get('total_classes', 0)
            },
            'strong_units': strong_units[:3],
            'high_accuracy_keywords': high_accuracy_keywords[:5],
            'exam_trend': exam_trend,
            'weak_units': weak_units[:3],
            'weak_keywords': weak_keywords[:5],
            'attendance_issues': attendance_issues,
            'assignment_issues': assignment_issues,
            'overall_level': overall_level,
            'focus_areas': focus_areas[:3]
        }

    def _add_ai_comprehensive_evaluation(self, doc, student_id, start_date, end_date, stats):
        """종합 평가 AI 코멘트 추가"""
        print("[AI] AI 종합 평가 생성 중...")  # 이모지 제거

        data = self._prepare_ai_data(student_id, start_date, end_date, stats)
        evaluation = self.ai_generator.generate_comprehensive_evaluation(data)

        # 소제목
        doc.add_heading('📝 종합 평가', level=2)

        # 본문
        para = doc.add_paragraph(evaluation)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in para.runs:
            run.font.name = '맑은 고딕'
            run.font.size = Pt(11)

        doc.add_paragraph()  # 공백

    def _add_ai_strengths_analysis(self, doc, student_id, start_date, end_date):
        """강점 분석 AI 코멘트 추가"""
        print("[AI] AI 강점 분석 생성 중...")  # 이모지 제거

        data = self._prepare_ai_data(student_id, start_date, end_date)
        strengths = self.ai_generator.generate_strengths_analysis(data)

        # 소제목
        doc.add_heading('💪 강점 분석', level=2)

        # 본문
        para = doc.add_paragraph(strengths)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in para.runs:
            run.font.name = '맑은 고딕'
            run.font.size = Pt(11)

        doc.add_paragraph()  # 공백

    def _add_ai_improvement_areas(self, doc, student_id, start_date, end_date):
        """개선 필요 영역 AI 코멘트 추가"""
        print("[AI] AI 개선 영역 분석 생성 중...")  # 이모지 제거

        data = self._prepare_ai_data(student_id, start_date, end_date)
        improvements = self.ai_generator.generate_improvement_areas(data)

        # 소제목
        doc.add_heading('📌 개선이 필요한 영역', level=2)

        # 본문
        para = doc.add_paragraph(improvements)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in para.runs:
            run.font.name = '맑은 고딕'
            run.font.size = Pt(11)

        doc.add_paragraph()  # 공백

    def _add_ai_learning_recommendations(self, doc, student_id, start_date, end_date):
        """학습 제언 AI 코멘트 추가"""
        print("[AI] AI 학습 제언 생성 중...")  # 이모지 제거

        data = self._prepare_ai_data(student_id, start_date, end_date)
        recommendations = self.ai_generator.generate_learning_recommendations(data)

        # 페이지 나누기 (마지막 페이지)
        doc.add_page_break()

        # 소제목
        doc.add_heading('🎓 학습 제언', level=1)

        # 본문
        para = doc.add_paragraph(recommendations)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for run in para.runs:
            run.font.name = '맑은 고딕'
            run.font.size = Pt(11)

        # 마무리 멘트
        doc.add_paragraph()
        closing = doc.add_paragraph()
        closing.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        closing_run = closing.add_run("담당 강사 드림")
        closing_run.font.name = '맑은 고딕'
        closing_run.font.size = Pt(10)
        closing_run.font.italic = True
        closing_run.font.color.rgb = RGBColor(100, 100, 100)


def main():
    """테스트 실행"""
    import argparse

    parser = argparse.ArgumentParser(description='학생 보고서 생성')
    parser.add_argument('--student-id', type=int, required=True, help='학생 ID')
    parser.add_argument('--start-date', required=True, help='시작 날짜 (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='종료 날짜 (YYYY-MM-DD)')
    parser.add_argument('--output', help='출력 파일 경로 (선택)')
    parser.add_argument('--enable-ai', action='store_true', help='AI 코멘트 생성 활성화')
    parser.add_argument('--api-key', help='Anthropic API 키 (선택, 환경변수 우선)')

    args = parser.parse_args()

    try:
        generator = StudentReportGenerator(
            enable_ai_comments=args.enable_ai,
            api_key=args.api_key
        )
        output_path = generator.generate_report(
            student_id=args.student_id,
            start_date=args.start_date,
            end_date=args.end_date,
            output_path=args.output
        )
        print(f"\n[OK] 보고서가 생성되었습니다: {output_path}")  # 이모지 제거
    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")  # 이모지 제거
        import traceback
        traceback.print_exc()
    finally:
        generator.close()


if __name__ == "__main__":
    main()