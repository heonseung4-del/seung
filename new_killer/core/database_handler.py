"""
Database handler for Math Problem Analyzer
Manages SQLite database operations for problems, analyses, exercises, and twin problems.
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, List, Any
import os


class DatabaseHandler:
    def __init__(self, db_path: str = None):
        """Initialize database handler"""
        if db_path is None:
            # Default to math_analyzer.db in new_killer folder
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(current_dir, "math_analyzer.db")

        self.db_path = db_path
        self.connection = None

    def connect(self):
        """Connect to database"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row  # Enable column access by name
        return self.connection

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

    def initialize_database(self):
        """Create all tables if they don't exist"""
        cursor = self.connection.cursor()

        # Table 1: Problems
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pdf_name TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                problem_latex TEXT,
                diagram_tikz TEXT,
                explanation_latex TEXT,
                model_used TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 2: Problem Analyses
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS problem_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER NOT NULL,
                instructor_guide TEXT,
                step_count INTEGER,
                steps TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
            )
        """)

        # Table 3: Practice Problems
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS practice_problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER NOT NULL,
                step_number INTEGER NOT NULL,
                exercise_latex TEXT,
                difficulty_level TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
            )
        """)

        # Table 4: Twin Problems
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS twin_problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id INTEGER NOT NULL,
                twin_latex TEXT,
                twin_solution_latex TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
            )
        """)

        self.connection.commit()
        print(f"Database initialized: {self.db_path}")

    # ==================== PROBLEMS TABLE ====================

    def save_problem(self, pdf_name: str, page_number: int,
                    problem_latex: str, diagram_tikz: str,
                    explanation_latex: str, model_used: str) -> int:
        """Save a new problem and return its ID"""
        cursor = self.connection.cursor()
        cursor.execute("""
            INSERT INTO problems (pdf_name, page_number, problem_latex,
                                diagram_tikz, explanation_latex, model_used)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (pdf_name, page_number, problem_latex, diagram_tikz,
              explanation_latex, model_used))
        self.connection.commit()
        return cursor.lastrowid

    def get_problem(self, problem_id: int) -> Optional[Dict[str, Any]]:
        """Get problem by ID"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM problems WHERE id = ?", (problem_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_problems(self) -> List[Dict[str, Any]]:
        """Get all problems"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM problems ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]

    def update_problem(self, problem_id: int, **kwargs):
        """Update problem fields"""
        allowed_fields = ['problem_latex', 'diagram_tikz', 'explanation_latex']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not updates:
            return

        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [problem_id]

        cursor = self.connection.cursor()
        cursor.execute(f"UPDATE problems SET {set_clause} WHERE id = ?", values)
        self.connection.commit()

    def delete_problem(self, problem_id: int):
        """Delete problem and all related data (CASCADE)"""
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM problems WHERE id = ?", (problem_id,))
        self.connection.commit()

    # ==================== PROBLEM_ANALYSES TABLE ====================

    def save_analysis(self, problem_id: int, instructor_guide: str,
                     steps: List[Dict[str, Any]]) -> int:
        """Save problem analysis"""
        cursor = self.connection.cursor()
        steps_json = json.dumps(steps, ensure_ascii=False)
        cursor.execute("""
            INSERT INTO problem_analyses (problem_id, instructor_guide,
                                         step_count, steps)
            VALUES (?, ?, ?, ?)
        """, (problem_id, instructor_guide, len(steps), steps_json))
        self.connection.commit()
        return cursor.lastrowid

    def get_analysis(self, problem_id: int) -> Optional[Dict[str, Any]]:
        """Get analysis for a problem"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT * FROM problem_analyses
            WHERE problem_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (problem_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result['steps'] = json.loads(result['steps']) if result['steps'] else []
            return result
        return None

    def update_analysis(self, analysis_id: int, instructor_guide: str = None,
                       steps: List[Dict[str, Any]] = None):
        """Update analysis"""
        cursor = self.connection.cursor()

        if instructor_guide and steps:
            steps_json = json.dumps(steps, ensure_ascii=False)
            cursor.execute("""
                UPDATE problem_analyses
                SET instructor_guide = ?, step_count = ?, steps = ?
                WHERE id = ?
            """, (instructor_guide, len(steps), steps_json, analysis_id))
        elif instructor_guide:
            cursor.execute("""
                UPDATE problem_analyses
                SET instructor_guide = ?
                WHERE id = ?
            """, (instructor_guide, analysis_id))
        elif steps:
            steps_json = json.dumps(steps, ensure_ascii=False)
            cursor.execute("""
                UPDATE problem_analyses
                SET step_count = ?, steps = ?
                WHERE id = ?
            """, (len(steps), steps_json, analysis_id))

        self.connection.commit()

    # ==================== PRACTICE_PROBLEMS TABLE ====================

    def save_practice_problem(self, problem_id: int, step_number: int,
                             exercise_latex: str, difficulty_level: str = "medium") -> int:
        """Save a practice problem for a specific step"""
        cursor = self.connection.cursor()
        cursor.execute("""
            INSERT INTO practice_problems (problem_id, step_number,
                                          exercise_latex, difficulty_level)
            VALUES (?, ?, ?, ?)
        """, (problem_id, step_number, exercise_latex, difficulty_level))
        self.connection.commit()
        return cursor.lastrowid

    def get_practice_problems(self, problem_id: int, step_number: int = None) -> List[Dict[str, Any]]:
        """Get practice problems for a problem (optionally filtered by step)"""
        cursor = self.connection.cursor()

        if step_number is not None:
            cursor.execute("""
                SELECT * FROM practice_problems
                WHERE problem_id = ? AND step_number = ?
                ORDER BY created_at
            """, (problem_id, step_number))
        else:
            cursor.execute("""
                SELECT * FROM practice_problems
                WHERE problem_id = ?
                ORDER BY step_number, created_at
            """, (problem_id,))

        return [dict(row) for row in cursor.fetchall()]

    def delete_practice_problem(self, practice_id: int):
        """Delete a practice problem"""
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM practice_problems WHERE id = ?", (practice_id,))
        self.connection.commit()

    # ==================== TWIN_PROBLEMS TABLE ====================

    def save_twin_problem(self, problem_id: int, twin_latex: str,
                         twin_solution_latex: str) -> int:
        """Save a twin problem"""
        cursor = self.connection.cursor()
        cursor.execute("""
            INSERT INTO twin_problems (problem_id, twin_latex, twin_solution_latex)
            VALUES (?, ?, ?)
        """, (problem_id, twin_latex, twin_solution_latex))
        self.connection.commit()
        return cursor.lastrowid

    def get_twin_problems(self, problem_id: int) -> List[Dict[str, Any]]:
        """Get all twin problems for a problem"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT * FROM twin_problems
            WHERE problem_id = ?
            ORDER BY created_at
        """, (problem_id,))
        return [dict(row) for row in cursor.fetchall()]

    def delete_twin_problem(self, twin_id: int):
        """Delete a twin problem"""
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM twin_problems WHERE id = ?", (twin_id,))
        self.connection.commit()

    # ==================== UTILITY METHODS ====================

    def get_problem_with_all_data(self, problem_id: int) -> Optional[Dict[str, Any]]:
        """Get problem with all related data (analysis, practice, twins)"""
        problem = self.get_problem(problem_id)
        if not problem:
            return None

        problem['analysis'] = self.get_analysis(problem_id)
        problem['practice_problems'] = self.get_practice_problems(problem_id)
        problem['twin_problems'] = self.get_twin_problems(problem_id)

        return problem

    def search_problems(self, keyword: str) -> List[Dict[str, Any]]:
        """Search problems by PDF name or LaTeX content"""
        cursor = self.connection.cursor()
        query = f"%{keyword}%"
        cursor.execute("""
            SELECT * FROM problems
            WHERE pdf_name LIKE ?
               OR problem_latex LIKE ?
               OR explanation_latex LIKE ?
            ORDER BY created_at DESC
        """, (query, query, query))
        return [dict(row) for row in cursor.fetchall()]


# Test the database
if __name__ == "__main__":
    with DatabaseHandler() as db:
        db.initialize_database()
        print("Database tables created successfully!")

        # Test data
        problem_id = db.save_problem(
            pdf_name="test.pdf",
            page_number=1,
            problem_latex=r"$\int x^2 dx = ?$",
            diagram_tikz=r"\draw (0,0) -- (1,1);",
            explanation_latex=r"$\frac{x^3}{3} + C$",
            model_used="claude-sonnet-4-20250514"
        )
        print(f"Created problem ID: {problem_id}")

        # Test analysis
        analysis_id = db.save_analysis(
            problem_id=problem_id,
            instructor_guide="1단계: 적분 공식, 2단계: 계산",
            steps=[
                {"step": 1, "content": "적분 공식 적용"},
                {"step": 2, "content": "상수 더하기"}
            ]
        )
        print(f"Created analysis ID: {analysis_id}")

        # Test retrieval
        full_data = db.get_problem_with_all_data(problem_id)
        print(f"Retrieved data: {full_data}")
