# -*- coding: utf-8 -*-
"""
학급 관리 데이터베이스 매니저 (간소화 버전)
필수 정보만 담은 실용적인 버전
✨ 경로 문제 해결: 절대 경로 자동 계산
"""

import sqlite3
import os
from datetime import datetime
import shutil


class DatabaseManager:
    """학급 관리 데이터베이스 매니저"""

    def __init__(self, db_path=None):
        # ✨ 프로젝트 루트 기준 경로로 변경
        if db_path is None:
            # 프로젝트 루트 찾기
            # database_manager.py 위치: module/modules/database_manager.py
            # 목표: module/data/database/class_management.db
            current_file = os.path.abspath(__file__)  # module/modules/database_manager.py
            modules_dir = os.path.dirname(current_file)  # module/modules/
            project_root = os.path.dirname(modules_dir)  # module/
            db_path = os.path.join(project_root, "data", "database", "class_management.db")

        self.db_path = db_path
        # print(f"📁 DB 경로: {self.db_path}")  # 이모지 에러 방지
        self._ensure_directory()
        self.conn = None
        self.cursor = None

    def _ensure_directory(self):
        """데이터베이스 디렉토리 생성"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)

        backup_dir = os.path.join(db_dir, "backups")
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

    def connect(self):
        """데이터베이스 연결"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        return self

    def close(self):
        """데이터베이스 연결 종료"""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self.connect()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def initialize_database(self):
        """데이터베이스 초기화"""
        schema = """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL,
            grade VARCHAR(10),
            class_name VARCHAR(20),
            school VARCHAR(100),
            student_phone VARCHAR(20),
            parent_phone VARCHAR(20),
            memo TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_name ON students(name);
        CREATE INDEX IF NOT EXISTS idx_grade_class ON students(grade, class_name);

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date DATE NOT NULL,
            status VARCHAR(10) NOT NULL,
            reason TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            UNIQUE(student_id, date)
        );

        CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title VARCHAR(200) NOT NULL,
            subject VARCHAR(50),
            description TEXT,
            due_date DATE,
            is_active BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS homework_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            homework_id INTEGER NOT NULL,
            status VARCHAR(20) DEFAULT '미제출',
            score REAL,
            checked_at DATETIME,
            note TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY (homework_id) REFERENCES homework(id) ON DELETE CASCADE,
            UNIQUE(student_id, homework_id)
        );

        CREATE TABLE IF NOT EXISTS sms_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            phone VARCHAR(20) NOT NULL,
            message TEXT NOT NULL,
            message_type VARCHAR(20),
            status VARCHAR(20),
            sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE SET NULL
        );

        -- 시험지 정보 테이블
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_name VARCHAR(200) NOT NULL UNIQUE,
            exam_date DATE,
            subject VARCHAR(50),
            grade VARCHAR(10),
            total_questions INTEGER,
            objective_questions INTEGER,
            subjective_questions INTEGER,
            description TEXT,
            image_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_exam_name ON exams(exam_name);
        CREATE INDEX IF NOT EXISTS idx_exam_date ON exams(exam_date);

        -- 문제 정보 테이블
        CREATE TABLE IF NOT EXISTS exam_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            question_number VARCHAR(10) NOT NULL,
            major_unit VARCHAR(100),
            middle_unit VARCHAR(100),
            minor_unit VARCHAR(100),
            question_type VARCHAR(50),
            difficulty INTEGER,
            keywords TEXT,
            solution_strategy TEXT,
            correct_answer VARCHAR(10),
            points INTEGER,
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE,
            UNIQUE(exam_id, question_number)
        );

        CREATE INDEX IF NOT EXISTS idx_question_exam ON exam_questions(exam_id);
        CREATE INDEX IF NOT EXISTS idx_question_unit ON exam_questions(major_unit, middle_unit);

        -- OMR 채점 세션 테이블
        CREATE TABLE IF NOT EXISTS omr_grading_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER,
            session_name VARCHAR(200) NOT NULL,
            grading_date DATE,
            total_students INTEGER DEFAULT 0,
            objective_questions INTEGER DEFAULT 0,
            subjective_questions INTEGER DEFAULT 0,
            excel_file_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_session_exam ON omr_grading_sessions(exam_id);
        CREATE INDEX IF NOT EXISTS idx_session_date ON omr_grading_sessions(grading_date);

        -- OMR 학생별 채점 결과 테이블
        CREATE TABLE IF NOT EXISTS omr_student_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            student_id INTEGER,
            student_name VARCHAR(50) NOT NULL,
            image_file VARCHAR(200),
            objective_score INTEGER DEFAULT 0,
            objective_total INTEGER DEFAULT 0,
            subjective_score INTEGER DEFAULT 0,
            subjective_total INTEGER DEFAULT 0,
            total_score INTEGER DEFAULT 0,
            total_questions INTEGER DEFAULT 0,
            percentage REAL DEFAULT 0,
            wrong_questions TEXT,
            notes TEXT,
            FOREIGN KEY (session_id) REFERENCES omr_grading_sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_result_session ON omr_student_results(session_id);
        CREATE INDEX IF NOT EXISTS idx_result_student ON omr_student_results(student_id);

        -- OMR 문제별 답안 테이블
        CREATE TABLE IF NOT EXISTS omr_question_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            result_id INTEGER NOT NULL,
            question_number VARCHAR(10) NOT NULL,
            question_type VARCHAR(20),
            student_answer TEXT,
            correct_answer TEXT,
            is_correct BOOLEAN DEFAULT 0,
            FOREIGN KEY (result_id) REFERENCES omr_student_results(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_answer_result ON omr_question_answers(result_id);
        """

        self.cursor.executescript(schema)
        self.conn.commit()

    # ========================================
    # 학생 관리
    # ========================================

    def add_student(self, name, grade=None, class_name=None, school=None,
                    student_phone=None, parent_phone=None, memo=None):
        """
        학생 추가 (동명이인 허용)

        중복 체크 조건:
        - 이름 + 학년 + 반 + 학교 + 학생전화번호 + 부모님전화번호가 모두 같으면 중복
        """

        # 같은 이름의 학생들만 먼저 조회
        cursor = self.conn.execute("""
            SELECT id, name, grade, class_name, school, student_phone, parent_phone
            FROM students 
            WHERE name = ? AND is_active = 1
        """, (name,))

        existing_students = cursor.fetchall()

        # 동명이인이 있을 경우 상세 정보로 중복 체크
        for student in existing_students:
            # 6가지 항목을 하나씩 비교
            same_grade = student['grade'] == grade
            same_class = student['class_name'] == class_name
            same_school = student['school'] == school
            same_student_phone = student['student_phone'] == student_phone
            same_parent_phone = student['parent_phone'] == parent_phone

            # 디버깅용 출력 (나중에 제거 가능)
            # print(f"중복 체크: {name}")  # 이모지 에러 방지
            # print(f"  - 학년: {student['grade']} vs {grade}  {same_grade}")  # 이모지 제거
            # print(f"  - 반: {student['class_name']} vs {class_name}  {same_class}")  # 이모지 제거
            # print(f"  - 학교: {student['school']} vs {school}  {same_school}")  # 이모지 제거
            # print(f"  - 학생전화: {student['student_phone']} vs {student_phone}  {same_student_phone}")  # 이모지 제거
            # print(f"  - 부모전화: {student['parent_phone']} vs {parent_phone}  {same_parent_phone}")  # 이모지 제거

            # 모든 항목이 같으면 중복
            if (same_grade and same_class and same_school and
                    same_student_phone and same_parent_phone):

                # print(f"중복 발견!")  # 이모지 에러 방지
                raise ValueError(
                    f"[WARNING] 이미 등록된 학생입니다!\n\n"  # 이모지 제거
                    f"이름: {name}\n"
                    f"학년: {grade if grade else '미입력'}\n"
                    f"반: {class_name if class_name else '미입력'}\n"
                    f"학교: {school if school else '미입력'}\n"
                    f"학생 전화번호: {student_phone if student_phone else '미입력'}\n"
                    f"부모님 전화번호: {parent_phone if parent_phone else '미입력'}"
                )
            else:
                # print(f"중복 아님 (다른 정보 있음)")  # 이모지 에러 방지
                pass

        # 중복이 아니면 추가
        cursor = self.conn.execute("""
            INSERT INTO students (name, grade, class_name, school, 
                                student_phone, parent_phone, memo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, grade, class_name, school, student_phone, parent_phone, memo,
              datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        self.conn.commit()
        # print(f"학생 추가 완료: {name} (ID: {cursor.lastrowid})")  # 이모지 에러 방지
        return cursor.lastrowid

    def get_student_by_id(self, student_id):
        """ID로 학생 조회"""
        query = "SELECT * FROM students WHERE id = ?"
        cursor = self.conn.execute(query, (student_id,))
        row = cursor.fetchone()

        # ✅ dict로 변환해서 반환
        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_student_by_name(self, name):
        """이름으로 학생 조회"""
        query = "SELECT * FROM students WHERE name = ? AND is_active = 1"
        self.cursor.execute(query, (name,))
        return self.cursor.fetchone()

    def get_all_students(self, grade=None, class_name=None, active_only=True):
        """
        전체 학생 목록 조회

        Parameters:
        -----------
        grade : str, optional
            특정 학년만 조회
        class_name : str, optional
            특정 반만 조회
        active_only : bool
            재학생만 조회
        """
        query = "SELECT * FROM students WHERE 1=1"
        params = []

        if active_only:
            query += " AND is_active = 1"

        if grade:
            query += " AND grade = ?"
            params.append(grade)

        if class_name:
            query += " AND class_name = ?"
            params.append(class_name)

        query += " ORDER BY grade, class_name, name"

        cursor = self.conn.execute(query, params)

        # ✅ sqlite3.Row를 dict로 변환
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def update_student(self, student_id, **kwargs):
        """
        학생 정보 수정

        Example:
        --------
        db.update_student(1, name="홍길동", parent_phone="010-1234-5678")
        """
        fields = []
        values = []

        for key, value in kwargs.items():
            fields.append(f"{key} = ?")
            values.append(value)

        if not fields:
            return 0

        values.append(student_id)
        query = f"UPDATE students SET {', '.join(fields)} WHERE id = ?"
        self.cursor.execute(query, values)
        self.conn.commit()
        return self.cursor.rowcount

    def delete_student(self, student_id):
        """학생 삭제 (비활성화)"""
        query = "UPDATE students SET is_active = 0 WHERE id = ?"
        self.cursor.execute(query, (student_id,))
        self.conn.commit()
        return self.cursor.rowcount

    def search_students(self, keyword):
        """학생 검색 (이름, 학교, 메모)"""
        query = """
        SELECT * FROM students 
        WHERE (name LIKE ? OR school LIKE ? OR memo LIKE ?) 
        AND is_active = 1
        ORDER BY grade, class_name, name
        """
        search_term = f"%{keyword}%"
        self.cursor.execute(query, (search_term, search_term, search_term))
        return self.cursor.fetchall()

    # -*- coding: utf-8 -*-
    """
    수강 반 관리 데이터베이스 스키마
    database_manager.py에 추가할 코드
    """

    def initialize_class_tables(self):
        """수강 반 관련 테이블 초기화"""

        # 1. 수강 반 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                textbook TEXT,
                materials TEXT,
                memo TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. 수업 일정 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS class_schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_id INTEGER NOT NULL,
                day_of_week INTEGER NOT NULL,  -- 0=월, 1=화, 2=수, 3=목, 4=금, 5=토, 6=일
                start_time TEXT NOT NULL,      -- HH:MM 형식
                end_time TEXT NOT NULL,        -- HH:MM 형식
                FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
                UNIQUE(class_id, day_of_week)
            )
        """)

        # 3. 반-학생 관계 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS class_students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                enrolled_date DATE DEFAULT CURRENT_DATE,
                status TEXT DEFAULT 'active',  -- active, inactive, graduated
                FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                UNIQUE(class_id, student_id)
            )
        """)

        try:
            self.conn.execute("""
                    ALTER TABLE class_students
                    ADD COLUMN attending_days TEXT
                """)
            # print("attending_days 컬럼 추가 완료")  # 이모지 에러 방지
        except Exception as e:
            # 이미 컬럼이 있으면 에러 무시
            pass

        self.conn.commit()
        # print("수강 반 테이블 초기화 완료")  # 이모지 에러 방지

        self.conn.commit()
        # print("수강 반 테이블 초기화 완료")  # 이모지 에러 방지

    # ===== 반 관리 함수들 =====

    def add_class(self, name, description=None, textbook=None, materials=None, memo=None):
        """반 추가"""
        cursor = self.conn.execute("""
            INSERT INTO classes (name, description, textbook, materials, memo)
            VALUES (?, ?, ?, ?, ?)
        """, (name, description, textbook, materials, memo))
        self.conn.commit()
        return cursor.lastrowid

    def update_class(self, class_id, name=None, description=None, textbook=None, materials=None, memo=None):
        """반 정보 수정"""
        self.conn.execute("""
            UPDATE classes 
            SET name = COALESCE(?, name),
                description = COALESCE(?, description),
                textbook = COALESCE(?, textbook),
                materials = COALESCE(?, materials),
                memo = COALESCE(?, memo),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (name, description, textbook, materials, memo, class_id))
        self.conn.commit()

    def delete_class(self, class_id):
        """반 삭제 (관련 일정 및 학생 배정도 자동 삭제)"""
        self.conn.execute("DELETE FROM classes WHERE id = ?", (class_id,))
        self.conn.commit()

    def get_all_classes(self):
        """모든 반 조회"""
        cursor = self.conn.execute("""
            SELECT c.*, 
                   COUNT(DISTINCT cs.student_id) as student_count,
                   COUNT(DISTINCT csch.id) as schedule_count
            FROM classes c
            LEFT JOIN class_students cs ON c.id = cs.class_id AND cs.status = 'active'
            LEFT JOIN class_schedules csch ON c.id = csch.class_id
            GROUP BY c.id
            ORDER BY c.name
        """)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_class_by_id(self, class_id):
        """특정 반 조회"""
        cursor = self.conn.execute("SELECT * FROM classes WHERE id = ?", (class_id,))
        row = cursor.fetchone()
        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    # ===== 수업 일정 관리 함수들 =====

    def add_class_schedule(self, class_id, day_of_week, start_time, end_time):
        """수업 일정 추가"""
        cursor = self.conn.execute("""
            INSERT OR REPLACE INTO class_schedules (class_id, day_of_week, start_time, end_time)
            VALUES (?, ?, ?, ?)
        """, (class_id, day_of_week, start_time, end_time))
        self.conn.commit()
        return cursor.lastrowid

    def delete_class_schedule(self, class_id, day_of_week):
        """특정 요일의 수업 일정 삭제"""
        self.conn.execute("""
            DELETE FROM class_schedules 
            WHERE class_id = ? AND day_of_week = ?
        """, (class_id, day_of_week))
        self.conn.commit()

    def get_class_schedules(self, class_id):
        """특정 반의 수업 일정 조회"""
        cursor = self.conn.execute("""
            SELECT * FROM class_schedules 
            WHERE class_id = ?
            ORDER BY day_of_week
        """, (class_id,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    # ===== 반-학생 관리 함수들 =====

    def add_student_to_class(self, class_id, student_id, attending_days=None):
        """
        반에 학생 추가

        Args:
            class_id: 반 ID
            student_id: 학생 ID
            attending_days: 수강 요일 (예: "0,6" = 월,토)
        """
        try:
            cursor = self.conn.execute("""
                INSERT INTO class_students (class_id, student_id, status, attending_days)
                VALUES (?, ?, 'active', ?)
            """, (class_id, student_id, attending_days))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # 이미 등록된 학생 - 상태를 active로 변경하고 수강 요일 업데이트
            self.conn.execute("""
                UPDATE class_students 
                SET status = 'active', 
                    enrolled_date = CURRENT_DATE,
                    attending_days = ?
                WHERE class_id = ? AND student_id = ?
            """, (attending_days, class_id, student_id))
            self.conn.commit()
            return None

    def remove_student_from_class(self, class_id, student_id):
        """반에서 학생 제거"""
        self.conn.execute("""
            DELETE FROM class_students 
            WHERE class_id = ? AND student_id = ?
        """, (class_id, student_id))
        self.conn.commit()

    def get_class_students(self, class_id):
        """반의 학생 목록 조회 (수강 요일 포함)"""
        query = """
        SELECT 
            s.id,
            s.name,
            s.grade,
            s.school,
            cs.attending_days  -- ⭐ 이 부분이 있어야 함
        FROM students s
        JOIN class_students cs ON s.id = cs.student_id
        WHERE cs.class_id = ?
        ORDER BY s.name
        """

        cursor = self.conn.execute(query, (class_id,))
        columns = [description[0] for description in cursor.description]

        students = []
        for row in cursor.fetchall():
            students.append(dict(zip(columns, row)))

        return students

    def get_student_classes(self, student_id):
        """특정 학생이 속한 반 목록 조회"""
        cursor = self.conn.execute("""
            SELECT c.*, cs.enrolled_date, cs.status
            FROM classes c
            JOIN class_students cs ON c.id = cs.class_id
            WHERE cs.student_id = ? AND cs.status = 'active'
            ORDER BY c.name
        """, (student_id,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_students_not_in_class(self, class_id):
        """특정 반에 속하지 않은 학생 목록 조회"""
        cursor = self.conn.execute("""
            SELECT s.*
            FROM students s
            WHERE s.id NOT IN (
                SELECT student_id 
                FROM class_students 
                WHERE class_id = ? AND status = 'active'
            )
            ORDER BY s.grade, s.class_name, s.name
        """, (class_id,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def search_classes(self, keyword):
        """반 검색"""
        cursor = self.conn.execute("""
            SELECT c.*, 
                   COUNT(DISTINCT cs.student_id) as student_count
            FROM classes c
            LEFT JOIN class_students cs ON c.id = cs.class_id AND cs.status = 'active'
            WHERE c.name LIKE ? OR c.description LIKE ? OR c.textbook LIKE ?
            GROUP BY c.id
            ORDER BY c.name
        """, (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def migrate_database(self):
        """데이터베이스 마이그레이션 - 기존 DB에 새로운 컬럼 추가"""
        try:
            # 1. class_students 테이블에 attending_days 컬럼이 있는지 확인
            cursor = self.conn.execute("PRAGMA table_info(class_students)")
            columns = [row[1] for row in cursor.fetchall()]

            if 'attending_days' not in columns:
                # print("attending_days 컬럼 추가 중...")  # 이모지 에러 방지
                self.conn.execute("""
                    ALTER TABLE class_students
                    ADD COLUMN attending_days TEXT
                """)
                self.conn.commit()
                # print("attending_days 컬럼 추가 완료!")  # 이모지 에러 방지
            else:
                # print("attending_days 컬럼이 이미 존재합니다.")  # 이모지 에러 방지
                pass

        except Exception as e:
            # print(f"마이그레이션 오류: {e}")  # 이모지 에러 방지
            pass

    def update_student_attending_days(self, class_id, student_id, attending_days):
        """학생의 수강 요일 수정"""
        self.conn.execute("""
            UPDATE class_students 
            SET attending_days = ?
            WHERE class_id = ? AND student_id = ?
        """, (attending_days, class_id, student_id))
        self.conn.commit()

    def get_students_by_day(self, class_id, day_of_week):
        """
        특정 반의 특정 요일 수강생 조회

        Args:
            class_id: 반 ID
            day_of_week: 요일 번호 (0=월, 1=화, ..., 6=일)

        Returns:
            해당 요일에 수강하는 학생 목록
        """
        cursor = self.conn.execute("""
            SELECT s.*, cs.attending_days
            FROM students s
            JOIN class_students cs ON s.id = cs.student_id
            WHERE cs.class_id = ? 
              AND cs.status = 'active'
              AND (cs.attending_days IS NULL OR cs.attending_days LIKE ?)
            ORDER BY s.grade, s.class_name, s.name
        """, (class_id, f"%{day_of_week}%"))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def initialize_journal_tables(self):
        """수업일지 관련 테이블 초기화"""

        # 1. 수업일지 기본 정보 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS class_journals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                class_id INTEGER NOT NULL,
                class_name TEXT NOT NULL,

                -- 진도 기록
                progress_book TEXT,
                progress_chapter TEXT,
                progress_pages TEXT,

                -- 다음 수업 과제
                next_assignment TEXT,

                -- 시험 정보
                exam_file_path TEXT,
                exam_average REAL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE,
                UNIQUE(date, class_id)
            )
        """)

        # 2. 수업일지 학생별 정보 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS journal_students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                journal_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                student_name TEXT NOT NULL,

                -- 출결
                attendance TEXT NOT NULL DEFAULT 'present',  -- present, late, absent, early_leave

                -- 개별 코멘트
                comment TEXT,

                -- 시험 점수
                exam_score REAL,

                FOREIGN KEY (journal_id) REFERENCES class_journals(id) ON DELETE CASCADE,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                UNIQUE(journal_id, student_id)
            )
        """)

        # 3. 과제 완성도 테이블
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS journal_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                journal_student_id INTEGER NOT NULL,
                assignment_name TEXT NOT NULL,
                grade TEXT,  -- S, A, B, C, D, E, F

                FOREIGN KEY (journal_student_id) REFERENCES journal_students(id) ON DELETE CASCADE
            )
        """)

        self.conn.commit()

    # ===== 수업일지 관리 함수들 =====

    def create_journal(self, date, class_id, class_name, progress_book='',
                       progress_chapter='', progress_pages='', next_assignment='',
                       exam_file_path='', exam_average=None):
        """수업일지 생성"""
        cursor = self.conn.execute("""
            INSERT INTO class_journals 
            (date, class_id, class_name, progress_book, progress_chapter, 
             progress_pages, next_assignment, exam_file_path, exam_average)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (date, class_id, class_name, progress_book, progress_chapter,
              progress_pages, next_assignment, exam_file_path, exam_average))
        self.conn.commit()
        return cursor.lastrowid

    def update_journal(self, journal_id, **kwargs):
        """수업일지 수정"""
        fields = []
        values = []

        for key, value in kwargs.items():
            fields.append(f"{key} = ?")
            values.append(value)

        if not fields:
            return 0

        values.append(journal_id)
        query = f"UPDATE class_journals SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
        self.conn.execute(query, values)
        self.conn.commit()
        return self.conn.total_changes

    def get_journal_by_id(self, journal_id):
        """수업일지 조회"""
        cursor = self.conn.execute("""
            SELECT * FROM class_journals WHERE id = ?
        """, (journal_id,))
        row = cursor.fetchone()
        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_journal_by_date_and_class(self, date, class_id):
        """특정 날짜와 반의 수업일지 조회"""
        cursor = self.conn.execute("""
            SELECT * FROM class_journals 
            WHERE date = ? AND class_id = ?
        """, (date, class_id))
        row = cursor.fetchone()
        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_all_journals(self, limit=100):
        """모든 수업일지 조회 (최근순)"""
        cursor = self.conn.execute("""
            SELECT j.*, 
                   COUNT(js.id) as student_count
            FROM class_journals j
            LEFT JOIN journal_students js ON j.id = js.journal_id
            GROUP BY j.id
            ORDER BY j.date DESC, j.class_name
            LIMIT ?
        """, (limit,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def search_journals(self, keyword='', start_date='', end_date=''):
        """수업일지 검색"""
        query = """
            SELECT j.*, 
                   COUNT(js.id) as student_count
            FROM class_journals j
            LEFT JOIN journal_students js ON j.id = js.journal_id
            WHERE 1=1
        """
        params = []

        if keyword:
            query += " AND (j.class_name LIKE ? OR j.progress_book LIKE ? OR j.next_assignment LIKE ?)"
            search_term = f"%{keyword}%"
            params.extend([search_term, search_term, search_term])

        if start_date:
            query += " AND j.date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND j.date <= ?"
            params.append(end_date)

        query += " GROUP BY j.id ORDER BY j.date DESC, j.class_name"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def delete_journal(self, journal_id):
        """수업일지 삭제"""
        self.conn.execute("DELETE FROM class_journals WHERE id = ?", (journal_id,))
        self.conn.commit()

    # ===== 수업일지 학생 관리 함수들 =====

    def add_journal_student(self, journal_id, student_id, student_name,
                            attendance='present', comment='', exam_score=None):
        """수업일지에 학생 추가"""
        cursor = self.conn.execute("""
            INSERT INTO journal_students 
            (journal_id, student_id, student_name, attendance, comment, exam_score)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (journal_id, student_id, student_name, attendance, comment, exam_score))
        self.conn.commit()
        return cursor.lastrowid

    def update_journal_student(self, journal_student_id, **kwargs):
        """수업일지 학생 정보 수정"""
        fields = []
        values = []

        for key, value in kwargs.items():
            fields.append(f"{key} = ?")
            values.append(value)

        if not fields:
            return 0

        values.append(journal_student_id)
        query = f"UPDATE journal_students SET {', '.join(fields)} WHERE id = ?"
        self.conn.execute(query, values)
        self.conn.commit()
        return self.conn.total_changes

    def get_journal_students(self, journal_id):
        """수업일지의 모든 학생 조회"""
        cursor = self.conn.execute("""
            SELECT * FROM journal_students 
            WHERE journal_id = ?
            ORDER BY student_name
        """, (journal_id,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def delete_journal_student(self, journal_student_id):
        """수업일지에서 학생 제거"""
        self.conn.execute("DELETE FROM journal_students WHERE id = ?", (journal_student_id,))
        self.conn.commit()

    # ===== 과제 완성도 관리 함수들 =====

    def add_journal_assignment(self, journal_student_id, assignment_name, grade=''):
        """과제 완성도 추가"""
        cursor = self.conn.execute("""
            INSERT INTO journal_assignments 
            (journal_student_id, assignment_name, grade)
            VALUES (?, ?, ?)
        """, (journal_student_id, assignment_name, grade))
        self.conn.commit()
        return cursor.lastrowid

    def update_journal_assignment(self, assignment_id, grade):
        """과제 완성도 수정"""
        self.conn.execute("""
            UPDATE journal_assignments 
            SET grade = ?
            WHERE id = ?
        """, (grade, assignment_id))
        self.conn.commit()

    def get_journal_assignments(self, journal_student_id):
        """학생의 과제 목록 조회"""
        cursor = self.conn.execute("""
            SELECT * FROM journal_assignments 
            WHERE journal_student_id = ?
            ORDER BY id
        """, (journal_student_id,))
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def delete_journal_assignment(self, assignment_id):
        """과제 삭제"""
        self.conn.execute("DELETE FROM journal_assignments WHERE id = ?", (assignment_id,))
        self.conn.commit()

    def delete_journal_assignments_by_name(self, journal_id, assignment_name):
        """특정 수업일지의 특정 과제명을 가진 모든 과제 삭제"""
        self.conn.execute("""
            DELETE FROM journal_assignments 
            WHERE journal_student_id IN (
                SELECT id FROM journal_students WHERE journal_id = ?
            ) AND assignment_name = ?
        """, (journal_id, assignment_name))
        self.conn.commit()

    def rename_journal_assignments(self, journal_id, old_name, new_name):
        """특정 수업일지의 과제명 변경"""
        self.conn.execute("""
            UPDATE journal_assignments 
            SET assignment_name = ?
            WHERE journal_student_id IN (
                SELECT id FROM journal_students WHERE journal_id = ?
            ) AND assignment_name = ?
        """, (new_name, journal_id, old_name))
        self.conn.commit()

    # ===== 통합 조회 함수 =====

    def get_journal_with_students(self, journal_id):
        """수업일지와 학생 정보를 모두 조회"""
        journal = self.get_journal_by_id(journal_id)
        if not journal:
            return None

        students = self.get_journal_students(journal_id)

        # 각 학생의 과제 정보도 함께 조회
        for student in students:
            student['assignments'] = self.get_journal_assignments(student['id'])

        journal['students'] = students
        return journal

    # ===== 학생 보고서 관련 함수들 =====

    def get_student_journal_history(self, student_id, start_date=None, end_date=None):
        """
        특정 학생의 기간 내 수업일지 기록 조회

        Parameters:
        -----------
        student_id : int
            학생 ID
        start_date : str, optional
            시작 날짜 (YYYY-MM-DD)
        end_date : str, optional
            종료 날짜 (YYYY-MM-DD)

        Returns:
        --------
        list : 수업일지 기록 리스트
        """
        query = """
            SELECT 
                j.date,
                j.class_name,
                j.progress_book,
                j.progress_chapter,
                j.progress_pages,
                js.attendance,
                js.exam_score,
                js.comment
            FROM journal_students js
            JOIN class_journals j ON js.journal_id = j.id
            WHERE js.student_id = ?
        """
        params = [student_id]

        if start_date and start_date.strip():
            query += " AND j.date >= ?"
            params.append(start_date)

        if end_date and end_date.strip():
            query += " AND j.date <= ?"
            params.append(end_date)

        query += " ORDER BY j.date DESC, j.class_name"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_student_assignments_history(self, student_id, start_date=None, end_date=None):
        """
        특정 학생의 기간 내 과제 기록 조회

        Returns:
        --------
        list : 과제 기록 리스트
        """
        query = """
            SELECT 
                j.date,
                j.class_name,
                ja.assignment_name,
                ja.grade
            FROM journal_assignments ja
            JOIN journal_students js ON ja.journal_student_id = js.id
            JOIN class_journals j ON js.journal_id = j.id
            WHERE js.student_id = ?
        """
        params = [student_id]

        if start_date and start_date.strip():
            query += " AND j.date >= ?"
            params.append(start_date)

        if end_date and end_date.strip():
            query += " AND j.date <= ?"
            params.append(end_date)

        query += " ORDER BY j.date DESC, ja.assignment_name"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_student_statistics(self, student_id, start_date=None, end_date=None):
        """
        특정 학생의 기간 내 통계 정보

        Returns:
        --------
        dict : 통계 정보
            - total_classes: 총 수업 수
            - present_count: 출석 횟수
            - late_count: 지각 횟수
            - absent_count: 결석 횟수
            - attendance_rate: 출석률 (%)
            - avg_exam_score: 평균 시험 점수
            - assignment_grades: 과제 등급별 개수
        """
        query_base = """
            FROM journal_students js
            JOIN class_journals j ON js.journal_id = j.id
            WHERE js.student_id = ?
        """
        params = [student_id]

        if start_date and start_date.strip():
            query_base += " AND j.date >= ?"
            params.append(start_date)

        if end_date and end_date.strip():
            query_base += " AND j.date <= ?"
            params.append(end_date)

        stats = {}

        # 총 수업 수
        cursor = self.conn.execute(f"SELECT COUNT(*) {query_base}", params)
        stats['total_classes'] = cursor.fetchone()[0]

        # 출결 통계
        cursor = self.conn.execute(f"""
            SELECT attendance, COUNT(*) as count
            {query_base}
            GROUP BY attendance
        """, params)

        attendance_counts = dict(cursor.fetchall())
        stats['present_count'] = attendance_counts.get('present', 0)
        stats['late_count'] = attendance_counts.get('late', 0)
        stats['absent_count'] = attendance_counts.get('absent', 0)
        stats['early_leave_count'] = attendance_counts.get('early_leave', 0)
        stats['video_count'] = attendance_counts.get('video', 0)

        # 출석률 계산
        if stats['total_classes'] > 0:
            stats['attendance_rate'] = (stats['present_count'] / stats['total_classes']) * 100
        else:
            stats['attendance_rate'] = 0

        # 평균 시험 점수
        cursor = self.conn.execute(f"""
            SELECT AVG(exam_score)
            {query_base}
            AND js.exam_score IS NOT NULL
        """, params)

        avg_score = cursor.fetchone()[0]
        stats['avg_exam_score'] = round(avg_score, 2) if avg_score else None

        # 과제 등급별 통계
        assignment_query = f"""
            SELECT ja.grade, COUNT(*) as count
            FROM journal_assignments ja
            JOIN journal_students js ON ja.journal_student_id = js.id
            JOIN class_journals j ON js.journal_id = j.id
            WHERE js.student_id = ?
        """
        assignment_params = [student_id]

        if start_date and start_date.strip():
            assignment_query += " AND j.date >= ?"
            assignment_params.append(start_date)

        if end_date and end_date.strip():
            assignment_query += " AND j.date <= ?"
            assignment_params.append(end_date)

        assignment_query += " GROUP BY ja.grade"

        cursor = self.conn.execute(assignment_query, assignment_params)
        stats['assignment_grades'] = dict(cursor.fetchall())

        return stats

    # ===== 일일 리포트 관련 함수들 =====

    def get_daily_report_data(self, journal_id):
        """특정 수업일지의 일일 리포트 데이터 조회"""
        journal = self.get_journal_by_id(journal_id)
        if not journal:
            return None

        students = self.get_journal_students(journal_id)

        for student in students:
            # 과제 정보
            student['assignments'] = self.get_journal_assignments(student['id'])

            # 학생 기본 정보 조회 (안전하게)
            try:
                # ✅ get_student_by_id가 dict를 반환하도록 수정
                cursor = self.conn.execute(
                    "SELECT * FROM students WHERE id = ?",
                    (student['student_id'],)
                )
                row = cursor.fetchone()

                if row:
                    # sqlite3.Row를 dict로 변환
                    columns = [description[0] for description in cursor.description]
                    student_info = dict(zip(columns, row))

                    student['parent_phone'] = student_info.get('parent_phone', '')
                    student['student_phone'] = student_info.get('student_phone', '')
                else:
                    student['parent_phone'] = ''
                    student['student_phone'] = ''
            except Exception as e:
                print(f"학생 정보 조회 오류: {e}")
                student['parent_phone'] = ''
                student['student_phone'] = ''

        journal['students'] = students
        return journal

    def save_daily_report_comment(self, journal_student_id, auto_comment):
        """
        일일 리포트용 자동생성 코멘트 저장

        Parameters:
        -----------
        journal_student_id : int
            수업일지 학생 ID
        auto_comment : str
            자동생성된 코멘트
        """
        self.update_journal_student(
            journal_student_id=journal_student_id,
            comment=auto_comment
        )

    def update_student_homework(self, journal_student_id, homework_text):
        """
        학생별 숙제 내용 업데이트 (개별 수정용)

        Note: journal_students 테이블에 homework 컬럼이 없으면 추가 필요
        """
        # homework 컬럼이 없다면 ALTER TABLE 필요
        try:
            self.conn.execute("""
                ALTER TABLE journal_students 
                ADD COLUMN homework TEXT
            """)
            self.conn.commit()
        except:
            pass  # 이미 존재하면 무시

        self.update_journal_student(
            journal_student_id=journal_student_id,
            homework=homework_text
        )

    # ========================================
    # Excel 연동
    # ========================================

    def import_from_excel(self, filename):
        """Excel에서 학생 가져오기"""
        import openpyxl

        wb = openpyxl.load_workbook(filename)
        sheet = wb.active

        result = {'success': 0, 'skip': 0, 'fail': 0}

        for row in sheet.iter_rows(min_row=2, values_only=True):
            try:
                # 🔥 핵심: 빈 문자열을 None으로 변환!
                name = str(row[0]).strip() if row[0] else None
                grade = str(row[1]).strip() if row[1] and str(row[1]).strip() else None
                class_name = str(row[2]).strip() if row[2] and str(row[2]).strip() else None
                school = str(row[3]).strip() if row[3] and str(row[3]).strip() else None
                student_phone = str(row[4]).strip() if row[4] and str(row[4]).strip() else None
                parent_phone = str(row[5]).strip() if row[5] and str(row[5]).strip() else None
                memo = str(row[6]).strip() if len(row) > 6 and row[6] and str(row[6]).strip() else None

                if not name:  # 이름이 없으면 스킵
                    result['fail'] += 1
                    continue

                self.add_student(
                    name=name,
                    grade=grade,
                    class_name=class_name,
                    school=school,
                    student_phone=student_phone,
                    parent_phone=parent_phone,
                    memo=memo
                )
                result['success'] += 1

            except ValueError as e:  # 중복
                result['skip'] += 1
                print(f"중복 스킵: {row[0]}")

            except Exception as e:
                result['fail'] += 1
                print(f"실패: {row[0]} - {e}")

        wb.close()
        return result

    def export_to_excel(self, output_file, grade=None, class_name=None):
        """
        학생 명단을 Excel로 내보내기
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill

            students = self.get_all_students(grade=grade, class_name=class_name)

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "학생명단"

            # 헤더
            headers = ['이름', '학년', '반', '학교', '학생 전화번호', '학부모 전화번호', '메모']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col)
                cell.value = header
                cell.font = Font(bold=True, size=11)
                cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                cell.alignment = Alignment(horizontal="center")
                cell.font = Font(bold=True, color="FFFFFF")

            # 데이터
            for row_idx, student in enumerate(students, 2):
                ws.cell(row=row_idx, column=1).value = student['name']
                ws.cell(row=row_idx, column=2).value = student['grade']
                ws.cell(row=row_idx, column=3).value = student['class_name']
                ws.cell(row=row_idx, column=4).value = student['school']
                ws.cell(row=row_idx, column=5).value = student['student_phone']
                ws.cell(row=row_idx, column=6).value = student['parent_phone']
                ws.cell(row=row_idx, column=7).value = student['memo']

            # 열 너비 자동 조정
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

            wb.save(output_file)
            return True

        except Exception as e:
            raise Exception(f"Excel 내보내기 실패: {e}")

    # ========================================
    # 문자 발송용 메서드
    # ========================================

    def get_parent_phones(self, grade=None, class_name=None):
        """
        학부모 전화번호 목록 조회 (문자 발송용)

        Returns:
        --------
        list : [(student_id, name, parent_phone), ...]
        """
        query = """
        SELECT id, name, parent_phone 
        FROM students 
        WHERE is_active = 1 AND parent_phone IS NOT NULL AND parent_phone != ''
        """
        params = []

        if grade:
            query += " AND grade = ?"
            params.append(grade)

        if class_name:
            query += " AND class_name = ?"
            params.append(class_name)

        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def log_sms(self, student_id, phone, message, message_type='SMS', status='성공'):
        """문자 발송 기록 저장"""
        query = """
        INSERT INTO sms_logs (student_id, phone, message, message_type, status)
        VALUES (?, ?, ?, ?, ?)
        """
        self.cursor.execute(query, (student_id, phone, message, message_type, status))
        self.conn.commit()

    # ========================================
    # 백업
    # ========================================

    def backup(self, backup_name=None):
        """데이터베이스 백업"""
        if not backup_name:
            backup_name = datetime.now().strftime("%Y%m%d_%H%M%S.db")

        backup_dir = os.path.join(os.path.dirname(self.db_path), "backups")
        backup_path = os.path.join(backup_dir, backup_name)

        was_connected = self.conn is not None
        if was_connected:
            self.close()

        shutil.copy2(self.db_path, backup_path)

        if was_connected:
            self.connect()

        return backup_path

    def get_statistics(self):
        """통계 정보"""
        stats = {}

        # 총 학생 수
        self.cursor.execute("SELECT COUNT(*) FROM students WHERE is_active = 1")
        stats['total_students'] = self.cursor.fetchone()[0]

        # 학년별 학생 수
        self.cursor.execute("""
            SELECT grade, COUNT(*) as count 
            FROM students 
            WHERE is_active = 1 
            GROUP BY grade
            ORDER BY grade
        """)
        stats['by_grade'] = dict(self.cursor.fetchall())

        # 반별 학생 수
        self.cursor.execute("""
            SELECT class_name, COUNT(*) as count 
            FROM students 
            WHERE is_active = 1 
            GROUP BY class_name
            ORDER BY class_name
        """)
        stats['by_class'] = dict(self.cursor.fetchall())

        return stats

    # ===== 일일 리포트 관련 함수들 (맨 아래에 추가) =====

    def get_daily_report_data(self, journal_id):
        """특정 수업일지의 일일 리포트 데이터 조회"""
        journal = self.get_journal_by_id(journal_id)
        if not journal:
            return None

        students = self.get_journal_students(journal_id)

        for student in students:
            student['assignments'] = self.get_journal_assignments(student['id'])

            student_info = self.get_student_by_id(student['student_id'])
            if student_info:
                student['parent_phone'] = student_info['parent_phone']
                student['student_phone'] = student_info['student_phone']

        journal['students'] = students
        return journal

    def save_daily_report_comment(self, journal_student_id, auto_comment):
        """일일 리포트 코멘트 저장"""
        self.update_journal_student(
            journal_student_id=journal_student_id,
            comment=auto_comment
        )

    def update_student_homework(self, journal_student_id, homework_text):
        """학생별 숙제 업데이트"""
        try:
            self.conn.execute("""
                ALTER TABLE journal_students 
                ADD COLUMN homework TEXT
            """)
            self.conn.commit()
        except:
            pass

        self.update_journal_student(
            journal_student_id=journal_student_id,
            homework=homework_text
        )

    # ========================================
    # 시험지 관리
    # ========================================

    def save_exam(self, exam_name, exam_date=None, subject=None, grade=None,
                  total_questions=None, objective_questions=None, subjective_questions=None,
                  description=None, image_path=None):
        """
        시험지 정보 저장

        Parameters:
        -----------
        exam_name : str
            시험지 이름 (고유 식별자)
        exam_date : str, optional
            시험 날짜 (YYYY-MM-DD)
        subject : str, optional
            과목명
        grade : str, optional
            학년
        total_questions : int, optional
            전체 문항 수
        objective_questions : int, optional
            객관식 문항 수
        subjective_questions : int, optional
            주관식 문항 수
        description : str, optional
            시험 설명
        image_path : str, optional
            시험지 이미지 경로

        Returns:
        --------
        int : 시험지 ID
        """
        # 중복 체크
        cursor = self.conn.execute(
            "SELECT id FROM exams WHERE exam_name = ?",
            (exam_name,)
        )
        existing = cursor.fetchone()

        if existing:
            # 기존 시험지 업데이트
            exam_id = existing[0]
            self.conn.execute("""
                UPDATE exams 
                SET exam_date = ?, subject = ?, grade = ?, 
                    total_questions = ?, objective_questions = ?, subjective_questions = ?,
                    description = ?, image_path = ?, 
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (exam_date, subject, grade, total_questions, objective_questions, subjective_questions,
                  description, image_path, exam_id))
        else:
            # 새 시험지 추가
            cursor = self.conn.execute("""
                INSERT INTO exams (exam_name, exam_date, subject, grade, 
                                 total_questions, objective_questions, subjective_questions,
                                 description, image_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (exam_name, exam_date, subject, grade, total_questions, objective_questions, subjective_questions,
                  description, image_path))
            exam_id = cursor.lastrowid

        self.conn.commit()
        return exam_id

    def save_exam_questions(self, exam_id, questions_data):
        """
        시험지의 문제 정보 저장

        Parameters:
        -----------
        exam_id : int
            시험지 ID
        questions_data : dict
            문제 번호를 키로 하는 문제 정보 딕셔너리
            예: {
                "1": {
                    "major_unit": "미적분I-미분",
                    "middle_unit": "도함수의 활용",
                    "minor_unit": "극값",
                    "type": "응용형",
                    "difficulty": 4,
                    "keywords": ["극값", "도함수"],
                    "solution_strategy": "도함수의 부호로 극값 판정",
                    "correct_answer": "3",
                    "points": 5
                }
            }
        """
        # 기존 문제 정보 삭제
        self.conn.execute("DELETE FROM exam_questions WHERE exam_id = ?", (exam_id,))

        # 새 문제 정보 삽입
        for question_num, q_data in questions_data.items():
            keywords_str = ','.join(q_data.get('keywords', []))

            self.conn.execute("""
                INSERT INTO exam_questions (
                    exam_id, question_number, major_unit, middle_unit, 
                    minor_unit, question_type, difficulty, keywords,
                    solution_strategy, correct_answer, points
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                exam_id,
                question_num,
                q_data.get('major_unit'),
                q_data.get('middle_unit'),
                q_data.get('minor_unit'),
                q_data.get('type'),
                q_data.get('difficulty'),
                keywords_str,
                q_data.get('solution_strategy'),
                q_data.get('correct_answer'),
                q_data.get('points')
            ))

        self.conn.commit()

    def get_exam_by_name(self, exam_name):
        """
        시험지 이름으로 조회

        Returns:
        --------
        dict : 시험지 정보 (없으면 None)
        """
        cursor = self.conn.execute(
            "SELECT * FROM exams WHERE exam_name = ?",
            (exam_name,)
        )
        row = cursor.fetchone()

        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_exam_by_id(self, exam_id):
        """
        시험지 ID로 조회

        Parameters:
        -----------
        exam_id : int
            시험지 ID

        Returns:
        --------
        dict : 시험지 정보 (없으면 None)
        """
        cursor = self.conn.execute(
            "SELECT * FROM exams WHERE id = ?",
            (exam_id,)
        )
        row = cursor.fetchone()

        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_exam_questions(self, exam_id):
        """
        시험지의 문제 정보 조회

        Returns:
        --------
        dict : 문제 번호를 키로 하는 문제 정보 딕셔너리
        """
        cursor = self.conn.execute("""
            SELECT * FROM exam_questions 
            WHERE exam_id = ? 
            ORDER BY CAST(question_number AS INTEGER)
        """, (exam_id,))

        questions = {}
        for row in cursor.fetchall():
            columns = [description[0] for description in cursor.description]
            q_data = dict(zip(columns, row))

            # keywords를 리스트로 변환
            keywords_str = q_data.get('keywords', '')
            q_data['keywords'] = [k.strip() for k in keywords_str.split(',') if k.strip()]

            questions[q_data['question_number']] = q_data

        return questions

    def get_all_exams(self, subject=None, grade=None):
        """
        전체 시험지 목록 조회

        Parameters:
        -----------
        subject : str, optional
            과목 필터
        grade : str, optional
            학년 필터

        Returns:
        --------
        list : 시험지 정보 리스트
        """
        query = "SELECT * FROM exams WHERE 1=1"
        params = []

        if subject:
            query += " AND subject = ?"
            params.append(subject)

        if grade:
            query += " AND grade = ?"
            params.append(grade)

        query += " ORDER BY exam_date DESC, exam_name"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def delete_exam(self, exam_id):
        """
        시험지 삭제 (문제 정보도 함께 삭제됨 - CASCADE)

        Parameters:
        -----------
        exam_id : int
            시험지 ID
        """
        self.conn.execute("DELETE FROM exams WHERE id = ?", (exam_id,))
        self.conn.commit()

    def search_questions_by_unit(self, major_unit=None, middle_unit=None):
        """
        단원별로 문제 검색

        Parameters:
        -----------
        major_unit : str, optional
            대단원 (예: "미적분I-미분")
        middle_unit : str, optional
            중단원 (예: "도함수의 활용")

        Returns:
        --------
        list : 문제 정보 리스트
        """
        query = """
            SELECT eq.*, e.exam_name, e.exam_date 
            FROM exam_questions eq
            JOIN exams e ON eq.exam_id = e.id
            WHERE 1=1
        """
        params = []

        if major_unit:
            query += " AND eq.major_unit = ?"
            params.append(major_unit)

        if middle_unit:
            query += " AND eq.middle_unit = ?"
            params.append(middle_unit)

        query += " ORDER BY e.exam_date DESC, eq.question_number"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    # ========================================
    # OMR 채점 결과 관리
    # ========================================

    def save_omr_grading_session(self, session_name, grading_date=None, exam_id=None,
                                 total_students=0, objective_questions=0,
                                 subjective_questions=0, excel_file_path=None):
        """
        OMR 채점 세션 정보 저장

        Parameters:
        -----------
        session_name : str
            채점 세션 이름 (예: "2024년 1학기 중간고사 채점")
        grading_date : str, optional
            채점 날짜 (YYYY-MM-DD)
        exam_id : int, optional
            연결된 시험지 ID
        total_students : int
            채점한 학생 수
        objective_questions : int
            객관식 문제 수
        subjective_questions : int
            주관식 문제 수
        excel_file_path : str, optional
            생성된 엑셀 파일 경로

        Returns:
        --------
        int : 세션 ID
        """
        cursor = self.conn.execute("""
            INSERT INTO omr_grading_sessions (
                exam_id, session_name, grading_date, total_students,
                objective_questions, subjective_questions, excel_file_path
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (exam_id, session_name, grading_date, total_students,
              objective_questions, subjective_questions, excel_file_path))

        self.conn.commit()
        return cursor.lastrowid

    def save_omr_student_result(self, session_id, student_name, image_file=None,
                                objective_score=0, objective_total=0,
                                subjective_score=0, subjective_total=0,
                                total_score=0, total_questions=0,
                                percentage=0, wrong_questions=None,
                                notes=None, student_id=None):
        """
        학생별 OMR 채점 결과 저장

        Parameters:
        -----------
        session_id : int
            채점 세션 ID
        student_name : str
            학생 이름
        image_file : str, optional
            OMR 이미지 파일명
        objective_score : int
            객관식 득점
        objective_total : int
            객관식 총점
        subjective_score : int
            주관식 득점
        subjective_total : int
            주관식 총점
        total_score : int
            총 득점
        total_questions : int
            총 문제 수
        percentage : float
            득점률 (%)
        wrong_questions : str, optional
            틀린 문제 번호 (쉼표로 구분)
        notes : str, optional
            비고
        student_id : int, optional
            학생 데이터베이스 ID

        Returns:
        --------
        int : 결과 ID
        """
        cursor = self.conn.execute("""
            INSERT INTO omr_student_results (
                session_id, student_id, student_name, image_file,
                objective_score, objective_total, subjective_score, subjective_total,
                total_score, total_questions, percentage, wrong_questions, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (session_id, student_id, student_name, image_file,
              objective_score, objective_total, subjective_score, subjective_total,
              total_score, total_questions, percentage, wrong_questions, notes))

        self.conn.commit()
        return cursor.lastrowid

    def save_omr_question_answer(self, result_id, question_number, question_type,
                                 student_answer, correct_answer, is_correct):
        """
        문제별 답안 저장

        Parameters:
        -----------
        result_id : int
            학생 결과 ID
        question_number : str
            문제 번호
        question_type : str
            문제 유형 ("객관식" 또는 "주관식")
        student_answer : str
            학생 답안
        correct_answer : str
            정답
        is_correct : bool
            정답 여부
        """
        self.conn.execute("""
            INSERT INTO omr_question_answers (
                result_id, question_number, question_type,
                student_answer, correct_answer, is_correct
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (result_id, question_number, question_type,
              student_answer, correct_answer, is_correct))

        self.conn.commit()

    def save_omr_results_batch(self, session_id, results, answer_key, subjective_answers=None):
        """
        OMR 채점 결과 일괄 저장 (omr_grader.py의 결과 형식과 호환)

        Parameters:
        -----------
        session_id : int
            채점 세션 ID
        results : list
            omr_grader.py의 all_results 리스트
        answer_key : dict
            정답 딕셔너리 {문제번호: [정답리스트]}
        subjective_answers : dict, optional
            주관식 정답 딕셔너리 {문제번호: 정답}
        """
        for result in results:
            if "error" in result:
                # 오류 발생한 경우
                self.save_omr_student_result(
                    session_id=session_id,
                    student_name=result.get("student_name", "오류"),
                    image_file=result.get("image_file", "-"),
                    notes=result.get("error", "")
                )
                continue

            # 학생 ID 찾기 (이름으로 검색)
            student_info = self.get_student_by_name(result["student_name"])
            student_id = student_info['id'] if student_info else None

            # 주관식 처리
            subjective_score = 0
            subjective_total = 0
            subjective_results = {}

            if subjective_answers and "subjective_data" in result:
                subjective_total = len(subjective_answers)
                subjective_data = result["subjective_data"]

                # subjective_data가 딕셔너리인 경우
                if isinstance(subjective_data, dict):
                    for q_num, is_correct in subjective_data.items():
                        subjective_results[q_num] = is_correct
                        if is_correct:
                            subjective_score += 1
                # subjective_data가 리스트인 경우
                elif isinstance(subjective_data, list):
                    for item in subjective_data:
                        if isinstance(item, dict):
                            q_num = item.get("question_number")
                            is_correct = item.get("is_correct", False)
                            subjective_results[q_num] = is_correct
                            if is_correct:
                                subjective_score += 1

            # 틀린 문제 번호 수집
            wrong_questions = []

            # 객관식 틀린 문제
            for q_num, student_ans in result["objective_answers"].items():
                correct_ans = answer_key.get(q_num, [])
                if "미입력" not in student_ans and "좌표 없음" not in student_ans:
                    if set(student_ans) != set(correct_ans):
                        wrong_questions.append(str(q_num))
                else:
                    wrong_questions.append(str(q_num))

            # 주관식 틀린 문제
            for q_num, is_correct in subjective_results.items():
                if not is_correct:
                    wrong_questions.append(str(q_num))

            wrong_str = ",".join(sorted(wrong_questions, key=lambda x: int(x))) if wrong_questions else ""

            # 총점 및 정답률 계산
            objective_score = result.get("objective_score", 0)
            objective_total = result.get("objective_total", len(answer_key))

            total_score = objective_score + subjective_score
            total_questions = objective_total + subjective_total
            percentage = (total_score / total_questions * 100) if total_questions > 0 else 0

            # 학생 결과 저장
            result_id = self.save_omr_student_result(
                session_id=session_id,
                student_id=student_id,
                student_name=result["student_name"],
                image_file=result.get("image_file", "-"),
                objective_score=objective_score,
                objective_total=objective_total,
                subjective_score=subjective_score,
                subjective_total=subjective_total,
                total_score=total_score,
                total_questions=total_questions,
                percentage=percentage,
                wrong_questions=wrong_str
            )

            # 객관식 답안 저장
            for q_num, student_ans in result["objective_answers"].items():
                correct_ans = answer_key.get(q_num, [])

                is_correct = False
                if "미입력" not in student_ans and "좌표 없음" not in student_ans:
                    is_correct = set(student_ans) == set(correct_ans)

                student_str = ",".join(map(str, student_ans))
                correct_str = ",".join(map(str, correct_ans))

                self.save_omr_question_answer(
                    result_id=result_id,
                    question_number=str(q_num),
                    question_type="객관식",
                    student_answer=student_str,
                    correct_answer=correct_str,
                    is_correct=is_correct
                )

            # 주관식 답안 저장
            if subjective_answers:
                for q_num, correct_ans in subjective_answers.items():
                    is_correct = subjective_results.get(q_num, False)

                    self.save_omr_question_answer(
                        result_id=result_id,
                        question_number=str(q_num),
                        question_type="주관식",
                        student_answer="[수기답안]" if not is_correct else "[수기답안-정답]",
                        correct_answer=correct_ans,
                        is_correct=is_correct
                    )

        self.conn.commit()

    def get_omr_session(self, session_id):
        """
        OMR 채점 세션 조회

        Returns:
        --------
        dict : 세션 정보
        """
        cursor = self.conn.execute(
            "SELECT * FROM omr_grading_sessions WHERE id = ?",
            (session_id,)
        )
        row = cursor.fetchone()

        if row:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, row))
        return None

    def get_all_omr_sessions(self, exam_id=None):
        """
        전체 OMR 채점 세션 목록 조회

        Parameters:
        -----------
        exam_id : int, optional
            특정 시험지의 세션만 조회

        Returns:
        --------
        list : 세션 정보 리스트
        """
        query = "SELECT * FROM omr_grading_sessions WHERE 1=1"
        params = []

        if exam_id:
            query += " AND exam_id = ?"
            params.append(exam_id)

        query += " ORDER BY grading_date DESC, created_at DESC"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_omr_student_results(self, session_id):
        """
        특정 세션의 전체 학생 결과 조회

        Returns:
        --------
        list : 학생별 결과 리스트
        """
        cursor = self.conn.execute("""
            SELECT * FROM omr_student_results 
            WHERE session_id = ?
            ORDER BY percentage DESC, student_name
        """, (session_id,))

        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_omr_question_answers(self, result_id):
        """
        특정 학생의 문제별 답안 조회

        Returns:
        --------
        list : 문제별 답안 리스트
        """
        cursor = self.conn.execute("""
            SELECT * FROM omr_question_answers 
            WHERE result_id = ?
            ORDER BY CAST(question_number AS INTEGER)
        """, (result_id,))

        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_student_omr_history(self, student_id):
        """
        특정 학생의 OMR 채점 이력 조회

        Returns:
        --------
        list : 학생의 시험 결과 리스트
        """
        cursor = self.conn.execute("""
            SELECT 
                osr.*,
                ogs.session_name,
                ogs.grading_date,
                e.exam_name
            FROM omr_student_results osr
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            LEFT JOIN exams e ON ogs.exam_id = e.id
            WHERE osr.student_id = ?
            ORDER BY ogs.grading_date DESC
        """, (student_id,))

        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def get_omr_statistics(self, session_id):
        """
        OMR 채점 세션의 통계 정보

        Returns:
        --------
        dict : 통계 정보
        """
        stats = {}

        # 기본 통계
        cursor = self.conn.execute("""
            SELECT 
                COUNT(*) as total_students,
                AVG(percentage) as avg_percentage,
                MAX(percentage) as max_percentage,
                MIN(percentage) as min_percentage,
                AVG(total_score) as avg_score
            FROM omr_student_results
            WHERE session_id = ?
        """, (session_id,))

        row = cursor.fetchone()
        stats['total_students'] = row[0]
        stats['avg_percentage'] = round(row[1], 1) if row[1] else 0
        stats['max_percentage'] = row[2] if row[2] else 0
        stats['min_percentage'] = row[3] if row[3] else 0
        stats['avg_score'] = round(row[4], 1) if row[4] else 0

        # 점수 분포
        cursor = self.conn.execute("""
            SELECT 
                CASE 
                    WHEN percentage >= 90 THEN 'A (90-100)'
                    WHEN percentage >= 80 THEN 'B (80-89)'
                    WHEN percentage >= 70 THEN 'C (70-79)'
                    WHEN percentage >= 60 THEN 'D (60-69)'
                    ELSE 'F (0-59)'
                END as grade,
                COUNT(*) as count
            FROM omr_student_results
            WHERE session_id = ?
            GROUP BY grade
            ORDER BY grade
        """, (session_id,))

        stats['grade_distribution'] = dict(cursor.fetchall())

        return stats

    def delete_omr_session(self, session_id):
        """
        OMR 채점 세션 삭제 (학생 결과도 함께 삭제됨 - CASCADE)

        Parameters:
        -----------
        session_id : int
            세션 ID
        """
        self.conn.execute("DELETE FROM omr_grading_sessions WHERE id = ?", (session_id,))
        self.conn.commit()

    # ========================================
    # 일지용 OMR 결과 조회 메서드
    # ========================================

    def get_all_exams_for_journal(self):
        """
        일지에서 사용할 시험지 목록 조회

        Returns:
        --------
        list : 시험지 목록 [{'id': int, 'exam_name': str, 'exam_date': str, ...}]
        """
        query = """
            SELECT id, exam_name, exam_date, subject, grade
            FROM exams
            ORDER BY exam_date DESC, exam_name
        """
        cursor = self.conn.execute(query)
        return [dict(row) for row in cursor.fetchall()]

    def get_sessions_by_exam(self, exam_id):
        """
        특정 시험의 채점 세션 목록 조회

        Parameters:
        -----------
        exam_id : int
            시험 ID

        Returns:
        --------
        list : 채점 세션 목록 [{'id': int, 'session_name': str, ...}]
        """
        query = """
            SELECT
                id,
                session_name,
                grading_date,
                total_students,
                objective_questions,
                subjective_questions
            FROM omr_grading_sessions
            WHERE exam_id = ?
            ORDER BY grading_date DESC, created_at DESC
        """
        cursor = self.conn.execute(query, (exam_id,))
        return [dict(row) for row in cursor.fetchall()]

    def get_omr_results_for_journal(self, session_id):
        """
        일지용: 특정 채점 세션의 학생별 점수 조회 (Student ID 포함)

        Parameters:
        -----------
        session_id : int
            채점 세션 ID

        Returns:
        --------
        dict : {
            'students': [{'student_id': int, 'student_name': str, 'percentage': float}, ...],
            'average': float
        }
        """
        query = """
            SELECT
                student_id,
                student_name,
                percentage
            FROM omr_student_results
            WHERE session_id = ?
            ORDER BY student_name
        """
        cursor = self.conn.execute(query, (session_id,))
        students = [dict(row) for row in cursor.fetchall()]

        # 반 평균 계산
        if students:
            total_percentage = sum(s['percentage'] for s in students)
            average = total_percentage / len(students)
        else:
            average = 0.0

        return {
            'students': students,
            'average': average
        }

    def map_omr_to_journal(self, journal_id, session_id):
        """
        OMR 채점 결과를 수업일지에 매핑

        Parameters:
        -----------
        journal_id : int
            수업일지 ID
        session_id : int
            OMR 채점 세션 ID

        Returns:
        --------
        dict : {
            'success': int,  # 성공한 학생 수
            'failed': int,   # 실패한 학생 수
            'details': []    # 상세 정보
        }
        """
        # 1단계: OMR 결과 조회
        omr_data = self.get_omr_results_for_journal(session_id)
        omr_students = omr_data['students']
        average = omr_data['average']

        # 2단계: 수업일지의 학생 조회
        journal_students = self.get_journal_students(journal_id)

        # 3단계: Student ID로 매핑
        success_count = 0
        failed_count = 0
        details = []

        # OMR 결과를 student_id로 인덱싱
        omr_by_id = {s['student_id']: s for s in omr_students if s['student_id']}

        for j_student in journal_students:
            student_id = j_student.get('student_id')
            student_name = j_student.get('student_name', '이름없음')

            if student_id and student_id in omr_by_id:
                # Student ID로 매칭 성공
                percentage = omr_by_id[student_id]['percentage']

                try:
                    self.update_journal_student(
                        journal_student_id=j_student['id'],
                        exam_score=percentage
                    )
                    success_count += 1
                    details.append({
                        'student_name': student_name,
                        'status': 'success',
                        'score': percentage
                    })
                except Exception as e:
                    failed_count += 1
                    details.append({
                        'student_name': student_name,
                        'status': 'error',
                        'message': str(e)
                    })
            else:
                # 매칭 실패
                failed_count += 1
                details.append({
                    'student_name': student_name,
                    'status': 'not_found',
                    'message': 'OMR 결과에서 찾을 수 없음'
                })

        # 4단계: 수업일지에 반 평균 업데이트
        if success_count > 0:
            session_info = self.get_omr_session(session_id)
            self.update_journal(
                journal_id=journal_id,
                exam_file_path=session_info.get('session_name', ''),
                exam_average=average
            )

        return {
            'success': success_count,
            'failed': failed_count,
            'average': average,
            'details': details
        }

    def get_student_exam_results_by_period(self, student_id, start_date=None, end_date=None):
        """
        기간 내 학생의 시험 결과 조회 (같은 시험은 최신 것만)

        Parameters:
        -----------
        student_id : int
            학생 ID
        start_date : str, optional
            시작일 (YYYY-MM-DD)
        end_date : str, optional
            종료일 (YYYY-MM-DD)

        Returns:
        --------
        list : 시험 결과 리스트 (exam_id별 최신 결과만)
        """
        query = """
            SELECT 
                osr.*,
                ogs.session_name,
                ogs.grading_date,
                ogs.exam_id,
                e.exam_name,
                e.subject,
                e.grade as exam_grade
            FROM omr_student_results osr
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            LEFT JOIN exams e ON ogs.exam_id = e.id
            WHERE osr.student_id = ?
        """
        params = [student_id]

        if start_date and start_date.strip():
            query += " AND ogs.grading_date >= ?"
            params.append(start_date)

        if end_date and end_date.strip():
            query += " AND ogs.grading_date <= ?"
            params.append(end_date)

        query += " ORDER BY ogs.grading_date DESC"

        cursor = self.conn.execute(query, params)
        columns = [description[0] for description in cursor.description]
        all_results = [dict(zip(columns, row)) for row in cursor.fetchall()]

        # exam_id별로 최신 것만 선택
        seen_exams = set()
        unique_results = []
        for result in all_results:
            exam_id = result.get('exam_id')
            if exam_id and exam_id not in seen_exams:
                seen_exams.add(exam_id)
                unique_results.append(result)
            elif not exam_id:  # exam_id가 없는 경우도 포함
                unique_results.append(result)

        return unique_results

    def get_exam_class_average(self, session_id, class_name):
        """
        특정 시험의 반 평균 계산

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
        cursor = self.conn.execute("""
            SELECT AVG(osr.percentage) as avg_score
            FROM omr_student_results osr
            JOIN students s ON osr.student_id = s.id
            WHERE osr.session_id = ? AND s.class_name = ?
        """, (session_id, class_name))

        result = cursor.fetchone()
        return result['avg_score'] if result['avg_score'] else 0

    def get_student_unit_accuracy(self, student_id, exam_id):
        """
        학생의 단원별 정답률 계산

        Parameters:
        -----------
        student_id : int
            학생 ID
        exam_id : int
            시험 ID

        Returns:
        --------
        dict : {단원명: 정답률}
        """
        cursor = self.conn.execute("""
            SELECT 
                eq.major_unit,
                COUNT(*) as total,
                SUM(CASE WHEN oqa.is_correct = 1 THEN 1 ELSE 0 END) as correct
            FROM omr_question_answers oqa
            JOIN omr_student_results osr ON oqa.result_id = osr.id
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            JOIN exam_questions eq ON ogs.exam_id = eq.exam_id 
                AND oqa.question_number = eq.question_number
            WHERE osr.student_id = ? AND ogs.exam_id = ?
            GROUP BY eq.major_unit
        """, (student_id, exam_id))

        result = {}
        for row in cursor:
            if row['major_unit']:
                accuracy = (row['correct'] / row['total'] * 100) if row['total'] > 0 else 0
                result[row['major_unit']] = accuracy

        return result

    def get_class_unit_accuracy(self, exam_id, class_name):
        """
        반의 단원별 평균 정답률 계산

        Parameters:
        -----------
        exam_id : int
            시험 ID
        class_name : str
            반 이름

        Returns:
        --------
        dict : {단원명: 평균 정답률}
        """
        cursor = self.conn.execute("""
            SELECT 
                eq.major_unit,
                COUNT(*) as total,
                SUM(CASE WHEN oqa.is_correct = 1 THEN 1 ELSE 0 END) as correct
            FROM omr_question_answers oqa
            JOIN omr_student_results osr ON oqa.result_id = osr.id
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            JOIN students s ON osr.student_id = s.id
            JOIN exam_questions eq ON ogs.exam_id = eq.exam_id 
                AND oqa.question_number = eq.question_number
            WHERE ogs.exam_id = ? AND s.class_name = ?
            GROUP BY eq.major_unit
        """, (exam_id, class_name))

        result = {}
        for row in cursor:
            if row['major_unit']:
                accuracy = (row['correct'] / row['total'] * 100) if row['total'] > 0 else 0
                result[row['major_unit']] = accuracy

        return result

    def get_student_wrong_questions_analysis(self, student_id, start_date=None, end_date=None):
        """
        학생이 틀린 문제들의 키워드와 풀이 전략 분석

        Parameters:
        -----------
        student_id : int
            학생 ID
        start_date : str, optional
            시작일
        end_date : str, optional
            종료일

        Returns:
        --------
        list : [{keyword, solution_strategy, count, exams}]
        """
        query = """
            SELECT 
                eq.keywords,
                eq.solution_strategy,
                eq.major_unit,
                eq.middle_unit,
                eq.question_number,
                e.exam_name,
                ogs.grading_date
            FROM omr_question_answers oqa
            JOIN omr_student_results osr ON oqa.result_id = osr.id
            JOIN omr_grading_sessions ogs ON osr.session_id = ogs.id
            JOIN exam_questions eq ON ogs.exam_id = eq.exam_id 
                AND oqa.question_number = eq.question_number
            LEFT JOIN exams e ON ogs.exam_id = e.id
            WHERE osr.student_id = ? AND oqa.is_correct = 0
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
        wrong_questions = [dict(zip(columns, row)) for row in cursor.fetchall()]

        # 키워드별, 풀이전략별 집계
        keyword_count = {}
        strategy_count = {}

        for q in wrong_questions:
            # 키워드 처리
            if q.get('keywords'):
                keywords = [k.strip() for k in q['keywords'].split(',')]
                for keyword in keywords:
                    if keyword:
                        if keyword not in keyword_count:
                            keyword_count[keyword] = {
                                'count': 0,
                                'exams': [],
                                'units': set()
                            }
                        keyword_count[keyword]['count'] += 1
                        if q.get('exam_name'):
                            exam_info = f"{q['exam_name']} ({q['grading_date']})"
                            if exam_info not in keyword_count[keyword]['exams']:
                                keyword_count[keyword]['exams'].append(exam_info)
                        if q.get('major_unit'):
                            keyword_count[keyword]['units'].add(q['major_unit'])

            # 풀이전략 처리
            if q.get('solution_strategy'):
                strategy = q['solution_strategy'].strip()
                if strategy:
                    if strategy not in strategy_count:
                        strategy_count[strategy] = {
                            'count': 0,
                            'exams': [],
                            'units': set()
                        }
                    strategy_count[strategy]['count'] += 1
                    if q.get('exam_name'):
                        exam_info = f"{q['exam_name']} ({q['grading_date']})"
                        if exam_info not in strategy_count[strategy]['exams']:
                            strategy_count[strategy]['exams'].append(exam_info)
                    if q.get('major_unit'):
                        strategy_count[strategy]['units'].add(q['major_unit'])

        # 결과 변환
        keyword_result = []
        for keyword, data in sorted(keyword_count.items(), key=lambda x: x[1]['count'], reverse=True):
            keyword_result.append({
                'type': '키워드',
                'content': keyword,
                'count': data['count'],
                'units': ', '.join(sorted(data['units'])),
                'exams': ', '.join(data['exams'][:3])  # 최대 3개만
            })

        strategy_result = []
        for strategy, data in sorted(strategy_count.items(), key=lambda x: x[1]['count'], reverse=True):
            strategy_result.append({
                'type': '풀이전략',
                'content': strategy,
                'count': data['count'],
                'units': ', '.join(sorted(data['units'])),
                'exams': ', '.join(data['exams'][:3])
            })

        return keyword_result, strategy_result


# ========================================
# 사용 예시
# ========================================
if __name__ == "__main__":
    with DatabaseManager() as db:
        db.initialize_database()

        # 학생 추가
        student_id = db.add_student(
            name="홍길동",
            grade="중1",
            class_name="1반",
            school="서울중학교",
            parent_phone="010-1234-5678",
            memo="수학 특기"
        )
        print(f"학생 추가: ID {student_id}")  # 이모지 제거

        # 전체 학생 조회
        students = db.get_all_students()
        print(f"\n전체 학생: {len(students)}명")  # 이모지 제거
        for s in students:
            print(f"  - {s['name']} ({s['grade']} {s['class_name']})")

        # 통계
        stats = db.get_statistics()
        print(f"\n통계:")  # 이모지 제거
        print(f"  총 학생: {stats['total_students']}명")
        print(f"  학년별: {stats['by_grade']}")
        print(f"  반별: {stats['by_class']}")