# -*- coding: utf-8 -*-
"""
wrong_questions 데이터 수정 스크립트
'None' 문자열을 빈 문자열로 변경
"""

import sqlite3
import os

# 데이터베이스 경로 (환경에 맞게 수정하세요)
DB_PATH = r"C:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\modules\database\class_management.db"


def fix_wrong_questions_data():
    """wrong_questions에서 'None' 문자열을 빈 문자열로 수정"""

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] 데이터베이스 파일을 찾을 수 없습니다: {DB_PATH}")  # 이모지 제거
        print("[WARNING] DB_PATH 변수를 수정하세요!")  # 이모지 제거
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 1. 'None' 문자열로 저장된 레코드 확인
        cursor.execute("""
            SELECT id, student_name, wrong_questions 
            FROM omr_student_results 
            WHERE wrong_questions = 'None'
        """)

        none_records = cursor.fetchall()

        if not none_records:
            print("[OK] 수정이 필요한 데이터가 없습니다.")  # 이모지 제거
            return

        print(f"[SEARCH] 수정 대상: {len(none_records)}개 레코드")  # 이모지 제거
        for record in none_records:
            print(f"  - ID {record[0]}: {record[1]} (wrong_questions='{record[2]}')")

        # 2. 'None'을 빈 문자열로 업데이트
        cursor.execute("""
            UPDATE omr_student_results 
            SET wrong_questions = '' 
            WHERE wrong_questions = 'None'
        """)

        affected_rows = cursor.rowcount
        conn.commit()

        print(f"\n[OK] {affected_rows}개 레코드를 수정했습니다!")  # 이모지 제거
        print("   'None'  '' (빈 문자열)")  # 이모지 제거

    except Exception as e:
        print(f"[ERROR] 오류 발생: {e}")  # 이모지 제거
        conn.rollback()

    finally:
        conn.close()


if __name__ == "__main__":
    print("=" * 60)
    print("wrong_questions 데이터 수정 스크립트")
    print("=" * 60)
    print()

    fix_wrong_questions_data()

    print()
    print("=" * 60)
    print("완료!")
    print("=" * 60)