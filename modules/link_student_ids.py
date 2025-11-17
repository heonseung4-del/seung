#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OMR 결과의 student_id를 students 테이블과 연결
"""

import sqlite3
import sys
from pathlib import Path

def link_student_ids(db_path):
    """student_name을 기준으로 student_id 연결"""

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    print("🔗 student_id 연결 시작...")

    # 1. 백업
    import shutil
    backup_path = str(Path(db_path).with_suffix('.before_link.db'))
    shutil.copy2(db_path, backup_path)
    print(f"[OK] 백업 완료: {backup_path}")  # 이모지 제거

    # 2. student_id가 NULL인 결과 찾기
    null_results = conn.execute("""
        SELECT id, student_name
        FROM omr_student_results
        WHERE student_id IS NULL
    """).fetchall()

    print(f"\n연결할 결과: {len(null_results)}건")

    updated = 0
    failed = []

    # 3. 이름으로 매칭하여 업데이트
    for result in null_results:
        result_id = result['id']
        student_name = result['student_name']

        # students 테이블에서 찾기
        student = conn.execute("""
            SELECT id FROM students
            WHERE name = ? AND is_active = 1
        """, (student_name,)).fetchone()

        if student:
            # student_id 업데이트
            conn.execute("""
                UPDATE omr_student_results
                SET student_id = ?
                WHERE id = ?
            """, (student['id'], result_id))
            updated += 1
        else:
            failed.append(student_name)

    conn.commit()

    print(f"\n[OK] 업데이트 완료: {updated}건")  # 이모지 제거

    if failed:
        print(f"\n[WARNING] 매칭 실패: {len(failed)}건")  # 이모지 제거
        for name in set(failed)[:10]:
            print(f"   - {name}")

    # 4. 검증
    verify = conn.execute("""
        SELECT COUNT(*) as cnt
        FROM omr_student_results
        WHERE student_id IS NULL
    """).fetchone()

    print(f"\n[STAT] 남은 NULL: {verify['cnt']}건")  # 이모지 제거

    conn.close()

    if verify['cnt'] == 0:
        print("\n🎉 모든 student_id 연결 완료!")
    else:
        print("\n[WARNING] 일부 student_id가 아직 NULL입니다")  # 이모지 제거
        print("   students 테이블에 해당 학생을 추가하세요")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python link_student_ids.py <db_path>")
        sys.exit(1)

    db_path = sys.argv[1]

    if not Path(db_path).exists():
        print(f"[ERROR] 파일이 없습니다: {db_path}")  # 이모지 제거
        sys.exit(1)

    response = input("\nstudent_id를 연결하시겠습니까? (yes/no): ").strip().lower()

    if response in ['yes', 'y']:
        link_student_ids(db_path)
    else:
        print("취소되었습니다")
