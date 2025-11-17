# -*- coding: utf-8 -*-
"""
성적 분석 데이터 처리 모듈
시험 데이터를 조회하고 분석 정보를 생성
"""

import sqlite3
from typing import Dict, List, Tuple, Optional
import os


class ExamReportGenerator:
    """성적 분석 보고서 생성기"""

    def __init__(self, db_path: str):
        """
        초기화

        Parameters:
        -----------
        db_path : str
            데이터베이스 파일 경로
        """
        self.db_path = db_path

        if not os.path.exists(db_path):
            raise FileNotFoundError(f"데이터베이스 파일을 찾을 수 없습니다: {db_path}")

    def _get_connection(self):
        """데이터베이스 연결"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all_exams(self) -> List[Dict]:
        """
        전체 시험 목록 조회 (응시 인원 정보 포함)

        Returns:
        --------
        list : 시험 정보 리스트
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # 시험 정보와 응시 인원을 함께 조회
        cursor.execute("""
            SELECT 
                e.id,
                e.exam_name,
                e.exam_date,
                e.subject,
                e.grade,
                e.total_questions,
                COUNT(DISTINCT s.id) as student_count
            FROM exams e
            LEFT JOIN omr_grading_sessions s ON e.id = s.exam_id
            GROUP BY e.id
            ORDER BY e.exam_date DESC, e.exam_name
        """)

        exams = []
        for row in cursor.fetchall():
            exams.append({
                'id': row[0],
                'exam_name': row[1],
                'exam_date': row[2],
                'subject': row[3],
                'grade': row[4],
                'total_questions': row[5],
                'student_count': row[6]
            })

        conn.close()
        return exams

    def get_exam_info(self, exam_id: int) -> Optional[Dict]:
        """
        시험 기본 정보 조회

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        dict : 시험 정보
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM exams WHERE id = ?", (exam_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        exam_info = {
            'id': row['id'],
            'exam_name': row['exam_name'],
            'exam_date': row['exam_date'],
            'subject': row['subject'],
            'grade': row['grade'],
            'total_questions': row['total_questions'],
            'objective_questions': row['objective_questions'],
            'subjective_questions': row['subjective_questions'],
            'description': row['description']
        }

        conn.close()
        return exam_info

    def get_student_results(self, exam_id: int) -> List[Dict]:
        """
        학생별 성적 조회 (중복 제거)

        같은 시험의 같은 이름 학생이 여러 개 있으면
        가장 먼저 채점된 것만 사용 (session의 created_at 기준)

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        list : 학생별 성적 리스트
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # 같은 이름의 학생 중 가장 먼저 채점된 것만 선택
        cursor.execute("""
            SELECT 
                osr.id,
                osr.student_name,
                osr.objective_score,
                osr.objective_total,
                osr.subjective_score,
                osr.subjective_total,
                osr.total_score,
                osr.total_questions,
                osr.percentage,
                osr.wrong_questions
            FROM omr_student_results osr
            INNER JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            INNER JOIN (
                SELECT 
                    osr2.student_name,
                    MIN(ogs2.created_at) as first_grading
                FROM omr_student_results osr2
                INNER JOIN omr_grading_sessions ogs2 ON osr2.session_id = ogs2.id
                WHERE ogs2.exam_id = ?
                GROUP BY osr2.student_name
            ) first_results ON osr.student_name = first_results.student_name 
                           AND ogs.created_at = first_results.first_grading
            WHERE ogs.exam_id = ?
            ORDER BY osr.percentage DESC, osr.student_name
        """, (exam_id, exam_id))

        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row['id'],
                'student_name': row['student_name'],
                'objective_score': row['objective_score'],
                'objective_total': row['objective_total'],
                'subjective_score': row['subjective_score'],
                'subjective_total': row['subjective_total'],
                'total_score': row['total_score'],
                'total_questions': row['total_questions'],
                'percentage': row['percentage'],
                'wrong_questions': row['wrong_questions']
            })

        conn.close()
        return results

    def get_question_statistics(self, exam_id: int) -> List[Dict]:
        """
        문항별 정답률 통계 (중복 제거된 학생 기준)

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        list : 문항별 정답률 리스트
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # 중복 제거된 학생들의 답안만 조회
        cursor.execute("""
            SELECT 
                oqa.question_number,
                oqa.question_type,
                COUNT(*) as total_students,
                SUM(CASE WHEN oqa.is_correct = 1 THEN 1 ELSE 0 END) as correct_count
            FROM omr_question_answers oqa
            INNER JOIN omr_student_results osr ON oqa.result_id = osr.id
            INNER JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            INNER JOIN (
                SELECT 
                    osr2.student_name,
                    MIN(ogs2.created_at) as first_grading
                FROM omr_student_results osr2
                INNER JOIN omr_grading_sessions ogs2 ON osr2.session_id = ogs2.id
                WHERE ogs2.exam_id = ?
                GROUP BY osr2.student_name
            ) first_results ON osr.student_name = first_results.student_name 
                           AND ogs.created_at = first_results.first_grading
            WHERE ogs.exam_id = ?
            GROUP BY oqa.question_number, oqa.question_type
            ORDER BY CAST(oqa.question_number AS INTEGER)
        """, (exam_id, exam_id))

        statistics = []
        for row in cursor.fetchall():
            question_number = row['question_number']
            question_type = row['question_type']
            total = row['total_students']
            correct = row['correct_count']
            accuracy = round((correct / total * 100) if total > 0 else 0, 1)

            statistics.append({
                'question_number': question_number,
                'question_type': question_type,
                'total_students': total,
                'correct_count': correct,
                'accuracy': accuracy
            })

        conn.close()
        return statistics

    def get_score_distribution(self, exam_id: int) -> Dict[str, int]:
        """
        점수 분포 계산 (중복 제거된 학생 기준)

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        dict : 점수 구간별 학생 수
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # 중복 제거된 학생들의 점수만 조회
        cursor.execute("""
            SELECT osr.percentage
            FROM omr_student_results osr
            INNER JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            INNER JOIN (
                SELECT 
                    osr2.student_name,
                    MIN(ogs2.created_at) as first_grading
                FROM omr_student_results osr2
                INNER JOIN omr_grading_sessions ogs2 ON osr2.session_id = ogs2.id
                WHERE ogs2.exam_id = ?
                GROUP BY osr2.student_name
            ) first_results ON osr.student_name = first_results.student_name 
                           AND ogs.created_at = first_results.first_grading
            WHERE ogs.exam_id = ?
        """, (exam_id, exam_id))

        # 점수 구간별 카운트
        distribution = {
            '90-100': 0,
            '80-89': 0,
            '70-79': 0,
            '60-69': 0,
            '50-59': 0,
            '40-49': 0,
            '30-39': 0,
            '20-29': 0,
            '10-19': 0,
            '0-9': 0
        }

        for row in cursor.fetchall():
            percentage = row['percentage']

            if percentage >= 90:
                distribution['90-100'] += 1
            elif percentage >= 80:
                distribution['80-89'] += 1
            elif percentage >= 70:
                distribution['70-79'] += 1
            elif percentage >= 60:
                distribution['60-69'] += 1
            elif percentage >= 50:
                distribution['50-59'] += 1
            elif percentage >= 40:
                distribution['40-49'] += 1
            elif percentage >= 30:
                distribution['30-39'] += 1
            elif percentage >= 20:
                distribution['20-29'] += 1
            elif percentage >= 10:
                distribution['10-19'] += 1
            else:
                distribution['0-9'] += 1

        conn.close()
        return distribution

    def get_statistics(self, exam_id: int) -> Dict:
        """
        전체 통계 계산 (중복 제거된 학생 기준)

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        dict : 통계 정보
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # 중복 제거된 학생들의 점수 통계
        cursor.execute("""
            SELECT 
                COUNT(*) as total_students,
                AVG(osr.percentage) as avg_percentage,
                AVG(osr.total_score) as avg_score,
                MAX(osr.percentage) as max_percentage,
                MIN(osr.percentage) as min_percentage
            FROM omr_student_results osr
            INNER JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            INNER JOIN (
                SELECT 
                    osr2.student_name,
                    MIN(ogs2.created_at) as first_grading
                FROM omr_student_results osr2
                INNER JOIN omr_grading_sessions ogs2 ON osr2.session_id = ogs2.id
                WHERE ogs2.exam_id = ?
                GROUP BY osr2.student_name
            ) first_results ON osr.student_name = first_results.student_name 
                           AND ogs.created_at = first_results.first_grading
            WHERE ogs.exam_id = ?
        """, (exam_id, exam_id))

        row = cursor.fetchone()

        statistics = {
            'total_students': row['total_students'] or 0,
            'avg_percentage': round(row['avg_percentage'], 1) if row['avg_percentage'] else 0,
            'avg_score': round(row['avg_score'], 1) if row['avg_score'] else 0,
            'max_percentage': row['max_percentage'] or 0,
            'min_percentage': row['min_percentage'] or 0
        }

        conn.close()
        return statistics


if __name__ == "__main__":
    # 테스트
    import os
    current_file = os.path.abspath(__file__)  # module/modules/xxx.py
    modules_dir = os.path.dirname(current_file)  # module/modules/
    project_root = os.path.dirname(modules_dir)  # module/
    db_path = os.path.join(project_root, "data", "database", "class_management.db")

    generator = ExamReportGenerator(db_path)

    # 시험 목록 조회
    exams = generator.get_all_exams()
    print(f"[BOOK] 전체 시험: {len(exams)}개")  # 이모지 제거

    for exam in exams[:5]:  # 최근 5개만 출력
        print(f"\n시험: {exam['exam_name']}")
        print(f"응시: {exam['student_count']}명")