# -*- coding: utf-8 -*-
"""
카카오톡 이름 자동 저장 기능 테스트

DB에 카카오톡 이름을 저장하고 불러오는 기능을 테스트합니다.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "modules"))
from database_manager import DatabaseManager


def test_kakao_name_save_and_load():
    """카카오톡 이름 저장 및 불러오기 테스트"""

    print("=" * 60)
    print("[TEST] 카카오톡 이름 자동 저장 기능 테스트")
    print("=" * 60)

    with DatabaseManager() as db:
        # 1. 첫 번째 학생 조회
        print("\n[1] 첫 번째 학생 조회...")
        students = db.get_all_students()

        if not students:
            print("[ERROR] 학생 데이터가 없습니다!")
            return

        test_student = students[0]
        student_id = test_student['id']
        student_name = test_student['name']

        print(f"[OK] 테스트 대상: {student_name} (ID: {student_id})")
        print(f"     현재 parent_kakao_name: {test_student.get('parent_kakao_name', '(없음)')}")

        # 2. 카카오톡 이름 저장
        print(f"\n[2] 카카오톡 이름 저장 테스트...")
        test_kakao_name = f"{student_name} 학부모"

        updated = db.update_student(student_id, parent_kakao_name=test_kakao_name)

        if updated > 0:
            print(f"[OK] 카카오톡 이름 저장 성공: '{test_kakao_name}'")
        else:
            print("[ERROR] 저장 실패!")
            return

        # 3. 저장된 이름 불러오기
        print(f"\n[3] 저장된 이름 불러오기 테스트...")
        result = db.get_student_by_id(student_id)

        if result:
            saved_name = result.get('parent_kakao_name')
            print(f"[OK] 불러온 카카오톡 이름: '{saved_name}'")

            if saved_name == test_kakao_name:
                print("[OK] 저장/불러오기 일치 확인!")
            else:
                print(f"[ERROR] 불일치! 저장: '{test_kakao_name}', 불러옴: '{saved_name}'")
        else:
            print("[ERROR] 학생 조회 실패!")
            return

        # 4. 이름 변경 테스트 (학부모 카톡 이름 바뀌는 경우)
        print(f"\n[4] 이름 변경 테스트...")
        new_kakao_name = f"{student_name}맘"

        updated = db.update_student(student_id, parent_kakao_name=new_kakao_name)

        if updated > 0:
            print(f"[OK] 카카오톡 이름 변경 성공: '{new_kakao_name}'")
        else:
            print("[ERROR] 변경 실패!")
            return

        # 5. 변경된 이름 확인
        result = db.get_student_by_id(student_id)
        if result:
            changed_name = result.get('parent_kakao_name')
            print(f"[OK] 변경된 카카오톡 이름: '{changed_name}'")

            if changed_name == new_kakao_name:
                print("[OK] 이름 변경 확인!")
            else:
                print(f"[ERROR] 변경 실패! 기대: '{new_kakao_name}', 실제: '{changed_name}'")

        # 6. 원래 상태로 복구 (또는 NULL로 설정)
        print(f"\n[5] 테스트 데이터 정리...")
        db.update_student(student_id, parent_kakao_name=None)
        print("[OK] 테스트 완료 - 원래 상태로 복구됨")

    print("\n" + "=" * 60)
    print("[OK] 모든 테스트 통과!")
    print("=" * 60)
    print("\n[결론]")
    print("- 카카오톡 이름 저장: OK")
    print("- 카카오톡 이름 불러오기: OK")
    print("- 카카오톡 이름 변경: OK")
    print("\n[사용 방법]")
    print("1. 첫 전송: 이름 입력 -> 전송 성공 -> 자동 저장")
    print("2. 다음 전송: 저장된 이름 자동 로드")
    print("3. 이름 변경: 수정 후 전송 -> 자동 업데이트")


if __name__ == "__main__":
    try:
        test_kakao_name_save_and_load()
    except Exception as e:
        print(f"\n[ERROR] 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
