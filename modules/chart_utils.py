# -*- coding: utf-8 -*-
"""
차트 생성 공통 유틸리티
student_report.py와 student_report_pdf_generator.py에서 공통으로 사용
"""

import matplotlib.pyplot as plt
import numpy as np
from collections import defaultdict

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False


class GradeConverter:
    """등급 변환 유틸리티"""

    GRADE_SCORES = {
        'S': 100, 'A': 80, 'B': 60, 'D': 40, 'E': 20, 'F': 0
    }

    @staticmethod
    def grade_to_score(grade):
        """등급을 점수로 변환"""
        if not grade or grade.strip() == '':
            return None
        grade = grade.strip().upper()
        base_grade = grade[0] if grade else None
        if base_grade not in GradeConverter.GRADE_SCORES:
            return None
        score = GradeConverter.GRADE_SCORES[base_grade]
        if len(grade) > 1:
            if grade[1] == '+':
                score += 10
            elif grade[1] == '-':
                score -= 10
        return score

    @staticmethod
    def score_to_grade(score):
        """점수를 등급으로 변환"""
        if score is None:
            return None
        if score >= 95:
            return 'S'
        elif score >= 90:
            return 'A+'
        elif score >= 85:
            return 'A'
        elif score >= 75:
            return 'A-'
        elif score >= 70:
            return 'B+'
        elif score >= 65:
            return 'B'
        elif score >= 55:
            return 'B-'
        elif score >= 50:
            return 'D+'
        elif score >= 45:
            return 'D'
        elif score >= 35:
            return 'D-'
        elif score >= 30:
            return 'E+'
        elif score >= 25:
            return 'E'
        elif score >= 15:
            return 'E-'
        elif score >= 10:
            return 'F+'
        else:
            return 'F'


class ChartGenerator:
    """차트 생성 유틸리티 클래스"""

    @staticmethod
    def create_assignment_performance_chart(dates, student_scores, class_scores, figsize=(10, 5)):
        """
        과제 완성도 추이 차트 생성

        Parameters:
        -----------
        dates : list
            수업 날짜 리스트
        student_scores : list
            학생의 날짜별 점수 리스트
        class_scores : list
            반 평균 점수 리스트
        figsize : tuple
            그래프 크기

        Returns:
        --------
        fig : matplotlib.figure.Figure
            생성된 차트 Figure 객체
        """
        fig, ax = plt.subplots(figsize=figsize)
        x_pos = np.arange(len(dates))

        # 반 평균 막대그래프
        ax.bar(x_pos, class_scores, alpha=0.6, color='lightblue',
               label='반 평균', width=0.6)

        # 학생 꺾은선 그래프
        ax.plot(x_pos, student_scores, marker='o', color='red',
                linewidth=2, markersize=8, label='학생 기록')

        # 그래프 설정
        ax.set_xlabel('수업 날짜', fontsize=11)
        ax.set_ylabel('과제 완성도 (점수)', fontsize=11)
        ax.set_title('과제 완성도 추이 (반 평균 vs 학생)', fontsize=13, fontweight='bold')
        ax.set_xticks(x_pos)
        ax.set_xticklabels([d[5:] for d in dates], rotation=0, ha='center')  # MM-DD 형식
        ax.set_ylim(0, 110)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3, linestyle='--')

        plt.tight_layout()
        return fig

    @staticmethod
    def create_exam_trend_chart(exam_names, student_scores, all_students_averages,
                                student_name='학생', figsize=(10, 6)):
        """
        시험별 성적 추이 차트 생성

        Parameters:
        -----------
        exam_names : list
            시험 이름 리스트
        student_scores : list
            학생의 시험별 점수 리스트
        all_students_averages : list
            전체 평균 점수 리스트
        student_name : str
            학생 이름 (레이블용)
        figsize : tuple
            그래프 크기

        Returns:
        --------
        fig : matplotlib.figure.Figure
            생성된 차트 Figure 객체
        """
        fig, ax = plt.subplots(figsize=figsize)
        x_pos = np.arange(len(exam_names))

        # 전체 평균 막대그래프
        ax.bar(x_pos, all_students_averages, alpha=0.6, color='lightblue',
               label='전체 평균', width=0.6)

        # 학생 점수 꺾은선 그래프
        ax.plot(x_pos, student_scores, marker='o', color='red',
                linewidth=2, markersize=8, label=student_name)

        # 그래프 설정
        ax.set_xlabel('시험', fontsize=12)
        ax.set_ylabel('점수 (%)', fontsize=12)
        ax.set_title('시험별 성적 추이', fontsize=14, fontweight='bold')
        ax.set_xticks(x_pos)
        ax.set_xticklabels(exam_names, rotation=45, ha='right', fontsize=10)
        ax.set_ylim(0, 110)
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(True, alpha=0.3, linestyle='--')

        plt.tight_layout()
        return fig

    @staticmethod
    def create_unit_radar_chart(units, student_values, all_students_values,
                                unit_name='소단원', figsize=(8, 8)):
        """
        단원별 정답률 레이더 차트 생성

        Parameters:
        -----------
        units : list
            단원 이름 리스트
        student_values : list
            학생의 단원별 정답률 리스트
        all_students_values : list
            전체 평균 정답률 리스트
        unit_name : str
            단원 유형 이름 (소단원/중단원)
        figsize : tuple
            그래프 크기

        Returns:
        --------
        fig : matplotlib.figure.Figure
            생성된 차트 Figure 객체
        """
        # 각도 계산
        angles = np.linspace(0, 2 * np.pi, len(units), endpoint=False).tolist()
        student_values_closed = student_values + student_values[:1]  # 원형으로 닫기
        all_students_values_closed = all_students_values + all_students_values[:1]
        angles_closed = angles + angles[:1]

        # 그래프 생성
        fig, ax = plt.subplots(figsize=figsize, subplot_kw=dict(projection='polar'))

        # 전체 평균 (채우기)
        ax.plot(angles_closed, all_students_values_closed, 'o-',
                linewidth=2, label='전체 평균', color='lightblue')
        ax.fill(angles_closed, all_students_values_closed, alpha=0.25, color='lightblue')

        # 학생 (선)
        ax.plot(angles_closed, student_values_closed, 'o-',
                linewidth=2, label='학생', color='red')
        ax.fill(angles_closed, student_values_closed, alpha=0.25, color='red')

        # 축 설정
        ax.set_xticks(angles)
        ax.set_xticklabels(units, fontsize=9)
        ax.set_ylim(0, 100)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels(['20%', '40%', '60%', '80%', '100%'], fontsize=8)
        ax.set_title(f'{unit_name}별 정답률\n(선택한 시험 기준)',
                     fontsize=11, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)
        ax.grid(True)

        plt.tight_layout()
        return fig

    @staticmethod
    def create_unit_bar_chart(units, student_values, all_students_values,
                              unit_name='소단원', figsize=(10, 6)):
        """
        단원별 정답률 막대 차트 생성 (레이더 차트 대체용)

        Parameters:
        -----------
        units : list
            단원 이름 리스트
        student_values : list
            학생의 단원별 정답률 리스트
        all_students_values : list
            전체 평균 정답률 리스트
        unit_name : str
            단원 유형 이름 (소단원/중단원)
        figsize : tuple
            그래프 크기

        Returns:
        --------
        fig : matplotlib.figure.Figure
            생성된 차트 Figure 객체
        """
        fig, ax = plt.subplots(figsize=figsize)
        x_pos = np.arange(len(units))
        width = 0.35

        ax.bar(x_pos - width / 2, all_students_values, width,
               label='전체 평균', alpha=0.7, color='lightblue')
        ax.bar(x_pos + width / 2, student_values, width,
               label='학생', alpha=0.7, color='red')

        ax.set_ylabel('정답률 (%)', fontsize=12)
        ax.set_title(f'{unit_name}별 정답률', fontsize=14, fontweight='bold')
        ax.set_xticks(x_pos)
        ax.set_xticklabels(units, fontsize=10)
        ax.legend(fontsize=10)
        ax.set_ylim(0, 110)
        ax.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()

        return fig


class DataAggregator:
    """데이터 집계 유틸리티 클래스"""

    @staticmethod
    def aggregate_assignment_by_date(assignments):
        """
        과제 데이터를 날짜별로 집계

        Parameters:
        -----------
        assignments : list
            과제 데이터 리스트 (각 항목은 dict with 'date', 'grade')

        Returns:
        --------
        dates : list
            정렬된 날짜 리스트
        scores : list
            날짜별 평균 점수 리스트
        """
        date_scores = {}
        for assignment in assignments:
            date = assignment['date']
            score = GradeConverter.grade_to_score(assignment.get('grade'))

            if score is not None:
                if date not in date_scores:
                    date_scores[date] = []
                date_scores[date].append(score)

        # 날짜별 평균 계산
        dates = sorted(date_scores.keys())
        scores = [sum(date_scores[date]) / len(date_scores[date]) for date in dates]

        return dates, scores

    @staticmethod
    def calculate_unit_accuracy(questions, wrong_questions, unit_field='minor_unit'):
        """
        문제 데이터에서 단원별 정답률 계산

        Parameters:
        -----------
        questions : dict
            문제 정보 딕셔너리 {문제번호: {unit_field: 단원명, ...}}
        wrong_questions : set
            틀린 문제 번호 집합
        unit_field : str
            단원 필드명 ('minor_unit' 또는 'middle_unit')

        Returns:
        --------
        unit_data : defaultdict
            단원별 정답/총 문제 수 {'단원명': {'correct': n, 'total': m}}
        """
        unit_data = defaultdict(lambda: {'correct': 0, 'total': 0})

        for q_num, q_info in questions.items():
            unit = q_info.get(unit_field, '')
            if not unit:
                continue

            unit_data[unit]['total'] += 1
            if q_num not in wrong_questions:
                unit_data[unit]['correct'] += 1

        return unit_data

    @staticmethod
    def unit_data_to_accuracy_list(unit_data, units):
        """
        단원별 데이터를 정답률 리스트로 변환

        Parameters:
        -----------
        unit_data : dict
            단원별 정답/총 문제 수
        units : list
            단원 이름 리스트 (순서 보장)

        Returns:
        --------
        accuracy_list : list
            단원별 정답률 리스트 (%)
        """
        return [
            (unit_data[u]['correct'] / unit_data[u]['total'] * 100)
            if unit_data[u]['total'] > 0 else 0
            for u in units
        ]