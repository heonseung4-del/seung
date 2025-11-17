# -*- coding: utf-8 -*-
"""
database_manager.py의 get_exam_class_average() 메서드 개선 버전
student_id가 NULL이어도 student_name으로 매칭하여 반 평균 계산
"""


def get_exam_class_average(self, session_id, class_name):
    """
    특정 시험의 반 평균 계산 (개선 버전)

    변경 사항:
    - student_id가 NULL이어도 student_name으로 매칭
    - LEFT JOIN 사용하여 매칭 실패 시에도 계산
    - class_name이 NULL이거나 빈 문자열이면 전체 평균 반환

    Parameters:
    -----------
    session_id : int
        세션 ID
    class_name : str
        반 이름

    Returns:
    --------
    float : 반 평균 점수 (백분율)
    """

    # class_name이 없으면 전체 평균 반환
    if not class_name or class_name.strip() == '':
        cursor = self.conn.execute("""
            SELECT AVG(percentage) as avg_score
            FROM omr_student_results
            WHERE session_id = ?
        """, (session_id,))

        result = cursor.fetchone()
        return result['avg_score'] if result['avg_score'] else 0

    # 방법 1: student_id로 JOIN (기존 방식)
    cursor = self.conn.execute("""
        SELECT AVG(osr.percentage) as avg_score
        FROM omr_student_results osr
        JOIN students s ON osr.student_id = s.id
        WHERE osr.session_id = ? AND s.class_name = ?
    """, (session_id, class_name))

    result = cursor.fetchone()

    # student_id JOIN이 성공했으면 반환
    if result['avg_score'] is not None and result['avg_score'] > 0:
        return result['avg_score']

    # 방법 2: student_name으로 JOIN (대안)
    cursor = self.conn.execute("""
        SELECT AVG(osr.percentage) as avg_score
        FROM omr_student_results osr
        LEFT JOIN students s ON osr.student_name = s.name
        WHERE osr.session_id = ? 
        AND (s.class_name = ? OR ? IS NULL)
    """, (session_id, class_name, class_name))

    result = cursor.fetchone()

    # name JOIN이 성공했으면 반환
    if result['avg_score'] is not None and result['avg_score'] > 0:
        return result['avg_score']

    # 방법 3: 반 구분 없이 전체 평균 (최후의 수단)
    cursor = self.conn.execute("""
        SELECT AVG(percentage) as avg_score
        FROM omr_student_results
        WHERE session_id = ?
    """, (session_id,))

    result = cursor.fetchone()
    return result['avg_score'] if result['avg_score'] else 0


# ============================================================
# 추가: get_student_exam_results_by_period도 개선 필요
# ============================================================

def get_student_exam_results_by_period(self, student_id, start_date=None, end_date=None):
    """
    특정 학생의 기간별 시험 결과 조회 (개선 버전)

    변경 사항:
    - student_id가 NULL인 경우 student_name으로 매칭
    - 두 가지 방법을 시도하여 결과 통합
    """

    # 1. student_id로 조회 (기본)
    query = """
        SELECT 
            osr.*,
            ogs.session_name,
            ogs.grading_date,
            e.exam_name,
            e.id as exam_id
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        LEFT JOIN exams e ON ogs.exam_id = e.id
        WHERE osr.student_id = ?
    """
    params = [student_id]

    if start_date:
        query += " AND ogs.grading_date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND ogs.grading_date <= ?"
        params.append(end_date)

    query += " ORDER BY ogs.grading_date DESC"

    cursor = self.conn.execute(query, params)
    columns = [description[0] for description in cursor.description]
    results = [dict(zip(columns, row)) for row in cursor.fetchall()]

    # 결과가 있으면 반환
    if results:
        return results

    # 2. student_name으로 조회 (대안)
    # 먼저 student_id로 이름 찾기
    student = self.conn.execute("""
        SELECT name FROM students WHERE id = ?
    """, (student_id,)).fetchone()

    if not student:
        return []

    student_name = student['name']

    query = """
        SELECT 
            osr.*,
            ogs.session_name,
            ogs.grading_date,
            e.exam_name,
            e.id as exam_id
        FROM omr_student_results osr
        JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
        LEFT JOIN exams e ON ogs.exam_id = e.id
        WHERE osr.student_name = ?
    """
    params = [student_name]

    if start_date:
        query += " AND ogs.grading_date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND ogs.grading_date <= ?"
        params.append(end_date)

    query += " ORDER BY ogs.grading_date DESC"

    cursor = self.conn.execute(query, params)
    columns = [description[0] for description in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


# ============================================================
# 사용 방법
# ============================================================
"""
database_manager.py 파일에서:

1. get_exam_class_average() 메서드를 위 코드로 교체
2. get_student_exam_results_by_period() 메서드도 위 코드로 교체

또는:

새 메서드를 추가:
- get_exam_class_average_v2()
- get_student_exam_results_by_period_v2()

그리고 student_report_launcher.py에서 v2 메서드 호출
"""


# ============================================================
# 완전히 새로운 접근: student_id 자동 연결
# ============================================================

def auto_link_student_ids(self):
    """
    OMR 결과의 student_id를 자동으로 연결
    채점 시마다 실행하면 좋음
    """

    updated = 0

    # student_id가 NULL인 결과 찾기
    null_results = self.conn.execute("""
        SELECT id, student_name
        FROM omr_student_results
        WHERE student_id IS NULL
    """).fetchall()

    for result in null_results:
        result_id = result['id']
        student_name = result['student_name']

        # students 테이블에서 찾기
        student = self.conn.execute("""
            SELECT id FROM students
            WHERE name = ? AND is_active = 1
            LIMIT 1
        """, (student_name,)).fetchone()

        if student:
            # student_id 업데이트
            self.conn.execute("""
                UPDATE omr_student_results
                SET student_id = ?
                WHERE id = ?
            """, (student['id'], result_id))
            updated += 1

    if updated > 0:
        self.conn.commit()
        print(f"[OK] {updated}건의 student_id 자동 연결 완료")  # 이모지 제거

    return updated


# ============================================================
# DatabaseManager __init__에 추가할 옵션
# ============================================================
"""
class DatabaseManager:
    def __init__(self, db_path=None, auto_link_students=False):
        # ... 기존 코드 ...
        self.auto_link_students = auto_link_students

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

        # 외래 키 활성화
        self.conn.execute("PRAGMA foreign_keys = ON")

        self.cursor = self.conn.cursor()

        # student_id 자동 연결 (옵션)
        if self.auto_link_students:
            self.auto_link_student_ids()

        return self
"""