# -*- coding: utf-8 -*-
"""
데이터베이스 마이그레이션 스크립트
attending_days 컬럼 추가
"""

import sqlite3
from pathlib import Path
import shutil
from datetime import datetime


# DB 파일 경로 찾기
def find_db_file():
    """DB 파일 자동 찾기"""
    possible_names = [
        'student_management.db',
        'students.db',
        'database.db',
        'management.db'
    ]

    # 현재 디렉토리와 상위 디렉토리 검색
    search_paths = [Path.cwd(), Path.cwd().parent]

    for search_path in search_paths:
        for name in possible_names:
            db_path = search_path / name
            if db_path.exists():
                return str(db_path)

    return None


def backup_database(db_path):
    """데이터베이스 백업"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = f"{db_path}.backup_{timestamp}"

    try:
        shutil.copy2(db_path, backup_path)
        print(f"[OK] 백업 완료: {backup_path}")  # 이모지 제거
        return True
    except Exception as e:
        print(f"[ERROR] 백업 실패: {e}")  # 이모지 제거
        return False


def migrate_database(db_path):
    """마이그레이션 실행"""
    print(f"\n📂 DB 파일: {db_path}")

    # 백업
    if not backup_database(db_path):
        print("[WARNING]  백업 실패! 계속하려면 'y'를 입력하세요.")  # 이모지 제거
        if input().lower() != 'y':
            return False

    conn = sqlite3.connect(db_path)

    try:
        # 1. class_students 테이블 확인
        cursor = conn.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='class_students'
        """)

        if not cursor.fetchone():
            print("[WARNING]  class_students 테이블이 없습니다.")  # 이모지 제거
            print("    수강 반 관리를 사용하기 전에 먼저 반을 개설해주세요.")
            return False

        # 2. attending_days 컬럼 확인
        cursor = conn.execute("PRAGMA table_info(class_students)")
        columns = [row[1] for row in cursor.fetchall()]

        print(f"\n[LIST] 현재 컬럼 목록: {columns}")  # 이모지 제거

        if 'attending_days' in columns:
            print("\n[OK] attending_days 컬럼이 이미 존재합니다!")  # 이모지 제거
            print("   마이그레이션이 필요 없습니다.")
            return True

        # 3. 컬럼 추가
        print("\n[NOTE] attending_days 컬럼 추가 중...")  # 이모지 제거
        conn.execute("""
            ALTER TABLE class_students 
            ADD COLUMN attending_days TEXT
        """)
        conn.commit()

        # 4. 확인
        cursor = conn.execute("PRAGMA table_info(class_students)")
        new_columns = [row[1] for row in cursor.fetchall()]

        print(f"\n[LIST] 업데이트된 컬럼 목록: {new_columns}")  # 이모지 제거

        if 'attending_days' in new_columns:
            print("\n🎉 마이그레이션 성공!")
            print("   이제 프로그램을 다시 실행해주세요.")
            return True
        else:
            print("\n[ERROR] 마이그레이션 실패!")  # 이모지 제거
            return False

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")  # 이모지 제거
        conn.rollback()
        return False
    finally:
        conn.close()


def main():
    """메인 함수"""
    print("=" * 60)
    print("  [STAT] 데이터베이스 마이그레이션 도구")  # 이모지 제거
    print("  attending_days 컬럼 추가")
    print("=" * 60)

    # DB 파일 찾기
    db_path = find_db_file()

    if not db_path:
        print("\n[ERROR] DB 파일을 찾을 수 없습니다!")  # 이모지 제거
        print("\n수동으로 DB 파일 경로를 입력해주세요:")
        db_path = input("경로: ").strip()

        if not Path(db_path).exists():
            print("[ERROR] 파일이 존재하지 않습니다!")  # 이모지 제거
            return

    # 마이그레이션 실행
    success = migrate_database(db_path)

    if success:
        print("\n" + "=" * 60)
        print("  [OK] 마이그레이션 완료!")  # 이모지 제거
        print("  프로그램을 다시 실행해주세요.")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("  [ERROR] 마이그레이션 실패")  # 이모지 제거
        print("  오류를 확인하고 다시 시도해주세요.")
        print("=" * 60)

    input("\nEnter를 눌러 종료...")


if __name__ == "__main__":
    main()