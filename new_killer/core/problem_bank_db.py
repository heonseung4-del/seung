"""
문제은행 데이터베이스 핸들러
새로운 DB: problem_bank.db
"""

import sqlite3
import json
from typing import List, Dict, Optional, Any
from datetime import datetime
import os


class ProblemBankDB:
    """문제은행 전용 데이터베이스 관리"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            # 기본 경로: new_killer/data/problem_bank.db
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "problem_bank.db")

        self.db_path = db_path
        self.connection = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def connect(self):
        """데이터베이스 연결"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        return self.connection

    def close(self):
        """연결 종료"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def initialize_database(self):
        """데이터베이스 초기화 (테이블 생성)"""
        cursor = self.connection.cursor()

        # 1. 문제 테이블
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            -- 기본 정보
            problem_number TEXT NOT NULL,          -- 원본 문제 번호 (1, 2, 3)
            source TEXT,                           -- 출처 (2024학년도 수능, 모의고사 등)
            topic TEXT,                            -- 단원 (미분, 적분, 확률 등)
            difficulty INTEGER,                    -- 난이도 1~10
            tags TEXT,                             -- JSON 배열 ["극한", "함수의 연속성"]

            -- PDF 원본 정보
            problem_pdf_name TEXT,                 -- 문제 PDF 파일명
            problem_pdf_page INTEGER,              -- 문제가 있는 페이지 번호
            problem_bbox TEXT,                     -- 문제 영역 좌표 JSON

            solution_pdf_name TEXT,                -- 해설 PDF 파일명
            solution_pdf_page INTEGER,             -- 해설이 있는 페이지 번호
            solution_bbox TEXT,                    -- 해설 영역 좌표 JSON

            -- 문제 내용
            problem_latex TEXT,                    -- 문제 본문 (LaTeX)
            solution_latex TEXT,                   -- 해설 본문 (LaTeX)

            -- 그림 정보
            diagram_type TEXT,                     -- "graph_spec" | "image" | "none"
            diagram_graph_spec TEXT,               -- JSON graph specification
            diagram_image_path TEXT,               -- 이미지 파일 경로
            diagram_bbox TEXT,                     -- 그림 영역 좌표 JSON

            -- 난이도 상세 정보
            difficulty_reasoning TEXT,             -- AI가 난이도를 판단한 이유
            concept_difficulty INTEGER,            -- 개념 난이도 1~4
            computation_complexity INTEGER,        -- 계산 복잡도 1~3
            steps_required INTEGER,                -- 필요 단계 수 1~3

            -- AI 정보
            model_used TEXT,                       -- 사용한 AI 모델

            -- 메타데이터
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            usage_count INTEGER DEFAULT 0,         -- 사용 횟수 (시험지 생성시 증가)

            -- 인덱스를 위한 컬럼
            is_active INTEGER DEFAULT 1            -- 활성화 여부 (삭제 대신 비활성화)
        )
        """)

        # 2. 문제집 테이블 (문제들의 그룹)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS problem_sets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            set_name TEXT NOT NULL,                -- 문제집 이름
            description TEXT,                      -- 설명
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # 3. 문제-문제집 관계 테이블
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS problem_set_relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            problem_id INTEGER NOT NULL,
            set_id INTEGER NOT NULL,
            order_in_set INTEGER,                  -- 문제집 내 순서
            FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE,
            FOREIGN KEY (set_id) REFERENCES problem_sets(id) ON DELETE CASCADE
        )
        """)

        # 4. 시험지 생성 히스토리
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS exam_generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_name TEXT NOT NULL,
            problem_ids TEXT NOT NULL,             -- JSON 배열
            output_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # 인덱스 생성
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_topic ON problems(topic)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_difficulty ON problems(difficulty)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON problems(source)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_is_active ON problems(is_active)")

        self.connection.commit()
        print(f"[OK] Database initialized: {self.db_path}")

    # ==================== CRUD: 문제 ====================

    def save_problem(self, problem_data: Dict) -> int:
        """
        문제 저장

        Args:
            problem_data: {
                "problem_number": "1",
                "source": "2024학년도 수능",
                "topic": "미분",
                "difficulty": 7,
                "tags": ["극한", "연속성"],
                "problem_pdf_name": "test.pdf",
                "problem_pdf_page": 1,
                "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
                "solution_pdf_name": "test_sol.pdf",
                "solution_pdf_page": 1,
                "solution_bbox": {...},
                "problem_latex": "...",
                "solution_latex": "...",
                "diagram_type": "graph_spec",
                "diagram_graph_spec": {...},
                "diagram_image_path": None,
                "diagram_bbox": {...},
                "difficulty_reasoning": "...",
                "concept_difficulty": 4,
                "computation_complexity": 3,
                "steps_required": 3,
                "model_used": "claude-opus-4-1-20250805"
            }

        Returns:
            int: 생성된 problem_id
        """
        cursor = self.connection.cursor()

        # JSON 직렬화
        tags_json = json.dumps(problem_data.get("tags", []), ensure_ascii=False)
        problem_bbox_json = json.dumps(problem_data.get("problem_bbox"))
        solution_bbox_json = json.dumps(problem_data.get("solution_bbox"))
        diagram_bbox_json = json.dumps(problem_data.get("diagram_bbox"))
        diagram_graph_spec_json = json.dumps(problem_data.get("diagram_graph_spec")) if problem_data.get("diagram_graph_spec") else None

        cursor.execute("""
        INSERT INTO problems (
            problem_number, source, topic, difficulty, tags,
            problem_pdf_name, problem_pdf_page, problem_bbox,
            solution_pdf_name, solution_pdf_page, solution_bbox,
            problem_latex, solution_latex,
            diagram_type, diagram_graph_spec, diagram_image_path, diagram_bbox,
            difficulty_reasoning, concept_difficulty, computation_complexity, steps_required,
            model_used
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            problem_data.get("problem_number"),
            problem_data.get("source"),
            problem_data.get("topic"),
            problem_data.get("difficulty"),
            tags_json,
            problem_data.get("problem_pdf_name"),
            problem_data.get("problem_pdf_page"),
            problem_bbox_json,
            problem_data.get("solution_pdf_name"),
            problem_data.get("solution_pdf_page"),
            solution_bbox_json,
            problem_data.get("problem_latex"),
            problem_data.get("solution_latex"),
            problem_data.get("diagram_type", "none"),
            diagram_graph_spec_json,
            problem_data.get("diagram_image_path"),
            diagram_bbox_json,
            problem_data.get("difficulty_reasoning"),
            problem_data.get("concept_difficulty"),
            problem_data.get("computation_complexity"),
            problem_data.get("steps_required"),
            problem_data.get("model_used", "claude-opus-4-1-20250805")
        ))

        self.connection.commit()
        return cursor.lastrowid

    def get_problem(self, problem_id: int) -> Optional[Dict]:
        """문제 ID로 조회"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM problems WHERE id = ? AND is_active = 1", (problem_id,))
        row = cursor.fetchone()

        if not row:
            return None

        return self._row_to_dict(row)

    def get_all_problems(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """모든 문제 조회 (페이지네이션)"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT * FROM problems
            WHERE is_active = 1
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))

        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    def search_problems(self, filters: Dict) -> List[Dict]:
        """
        조건으로 문제 검색

        Args:
            filters: {
                "topic": "미분",
                "difficulty_min": 5,
                "difficulty_max": 8,
                "source": "수능",
                "keyword": "극한"  # problem_latex 검색
            }
        """
        cursor = self.connection.cursor()

        query = "SELECT * FROM problems WHERE is_active = 1"
        params = []

        if "topic" in filters and filters["topic"]:
            query += " AND topic = ?"
            params.append(filters["topic"])

        if "difficulty_min" in filters:
            query += " AND difficulty >= ?"
            params.append(filters["difficulty_min"])

        if "difficulty_max" in filters:
            query += " AND difficulty <= ?"
            params.append(filters["difficulty_max"])

        if "source" in filters and filters["source"]:
            query += " AND source LIKE ?"
            params.append(f"%{filters['source']}%")

        if "keyword" in filters and filters["keyword"]:
            query += " AND problem_latex LIKE ?"
            params.append(f"%{filters['keyword']}%")

        query += " ORDER BY created_at DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    def update_problem(self, problem_id: int, updates: Dict):
        """문제 정보 업데이트"""
        cursor = self.connection.cursor()

        # 업데이트할 컬럼 동적 생성
        set_clauses = []
        params = []

        for key, value in updates.items():
            if key in ["tags", "problem_bbox", "solution_bbox", "diagram_bbox", "diagram_graph_spec"]:
                # JSON 직렬화 필요
                value = json.dumps(value, ensure_ascii=False) if value else None
            set_clauses.append(f"{key} = ?")
            params.append(value)

        # updated_at 자동 갱신
        set_clauses.append("updated_at = ?")
        params.append(datetime.now().isoformat())

        params.append(problem_id)

        query = f"UPDATE problems SET {', '.join(set_clauses)} WHERE id = ?"
        cursor.execute(query, params)
        self.connection.commit()

    def delete_problem(self, problem_id: int, soft_delete: bool = True):
        """
        문제 삭제

        Args:
            soft_delete: True면 is_active=0으로 변경, False면 실제 삭제
        """
        cursor = self.connection.cursor()

        if soft_delete:
            cursor.execute("UPDATE problems SET is_active = 0 WHERE id = ?", (problem_id,))
        else:
            cursor.execute("DELETE FROM problems WHERE id = ?", (problem_id,))

        self.connection.commit()

    def increment_usage_count(self, problem_id: int):
        """문제 사용 횟수 증가 (시험지 생성시 호출)"""
        cursor = self.connection.cursor()
        cursor.execute("UPDATE problems SET usage_count = usage_count + 1 WHERE id = ?", (problem_id,))
        self.connection.commit()

    # ==================== 통계 ====================

    def get_statistics(self) -> Dict:
        """문제은행 통계"""
        cursor = self.connection.cursor()

        # 전체 문제 수
        cursor.execute("SELECT COUNT(*) FROM problems WHERE is_active = 1")
        total_count = cursor.fetchone()[0]

        # 단원별 분포
        cursor.execute("""
            SELECT topic, COUNT(*) as count
            FROM problems
            WHERE is_active = 1 AND topic IS NOT NULL
            GROUP BY topic
        """)
        topic_dist = {row[0]: row[1] for row in cursor.fetchall()}

        # 난이도 분포
        cursor.execute("""
            SELECT difficulty, COUNT(*) as count
            FROM problems
            WHERE is_active = 1 AND difficulty IS NOT NULL
            GROUP BY difficulty
            ORDER BY difficulty
        """)
        difficulty_dist = {row[0]: row[1] for row in cursor.fetchall()}

        # 그림 타입 분포
        cursor.execute("""
            SELECT diagram_type, COUNT(*) as count
            FROM problems
            WHERE is_active = 1
            GROUP BY diagram_type
        """)
        diagram_type_dist = {row[0]: row[1] for row in cursor.fetchall()}

        return {
            "total_count": total_count,
            "topic_distribution": topic_dist,
            "difficulty_distribution": difficulty_dist,
            "diagram_type_distribution": diagram_type_dist
        }

    # ==================== 헬퍼 ====================

    def _row_to_dict(self, row: sqlite3.Row) -> Dict:
        """sqlite3.Row를 Dict로 변환 (JSON 파싱 포함)"""
        data = dict(row)

        # JSON 컬럼 파싱
        for json_col in ["tags", "problem_bbox", "solution_bbox", "diagram_bbox", "diagram_graph_spec"]:
            if json_col in data and data[json_col]:
                try:
                    data[json_col] = json.loads(data[json_col])
                except:
                    data[json_col] = None

        return data

    # ==================== 문제집 관리 ====================

    def create_problem_set(self, set_name: str, description: str = "") -> int:
        """문제집 생성"""
        cursor = self.connection.cursor()
        cursor.execute("INSERT INTO problem_sets (set_name, description) VALUES (?, ?)", (set_name, description))
        self.connection.commit()
        return cursor.lastrowid

    def add_problem_to_set(self, problem_id: int, set_id: int, order: int = None):
        """문제를 문제집에 추가"""
        cursor = self.connection.cursor()
        cursor.execute("""
            INSERT INTO problem_set_relations (problem_id, set_id, order_in_set)
            VALUES (?, ?, ?)
        """, (problem_id, set_id, order))
        self.connection.commit()

    def get_problems_in_set(self, set_id: int) -> List[Dict]:
        """문제집의 모든 문제 조회"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT p.* FROM problems p
            INNER JOIN problem_set_relations r ON p.id = r.problem_id
            WHERE r.set_id = ? AND p.is_active = 1
            ORDER BY r.order_in_set
        """, (set_id,))

        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]


# 사용 예시
if __name__ == "__main__":
    # 데이터베이스 초기화
    with ProblemBankDB() as db:
        db.initialize_database()

        # 통계 출력
        stats = db.get_statistics()
        print(f"전체 문제 수: {stats['total_count']}")
        print(f"단원별 분포: {stats['topic_distribution']}")
