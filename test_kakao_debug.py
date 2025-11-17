# -*- coding: utf-8 -*-
"""
카카오톡 전송 디버깅 스크립트

각 단계를 천천히 실행하면서 문제를 찾습니다.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "modules"))

import pyautogui
import pyperclip
from kakao_sender import KakaoTalkSender


def debug_kakao_search(recipient_name):
    """
    카카오톡 검색 과정을 단계별로 디버깅

    Args:
        recipient_name: 검색할 이름
    """
    print("=" * 70)
    print("[DEBUG] 카카오톡 검색 디버깅 시작")
    print("=" * 70)
    print(f"\n검색할 이름: '{recipient_name}'")
    print("\n[안내] 각 단계마다 Enter를 눌러 진행하세요.")
    print("       카카오톡 화면을 보면서 무슨 일이 일어나는지 확인하세요.\n")

    sender = KakaoTalkSender(delay=0.5)

    # 1. 카카오톡 실행 확인
    input("\n[1단계] 카카오톡 실행 확인 (Enter를 눌러 계속)")
    if sender.is_kakao_running():
        print("[OK] 카카오톡이 실행 중입니다")
    else:
        print("[ERROR] 카카오톡이 실행되지 않았습니다")
        return

    # 2. 카카오톡 활성화
    input("\n[2단계] 카카오톡 윈도우 활성화 (Enter를 눌러 실행)")
    if sender.activate_kakao():
        print("[OK] 카카오톡이 활성화되었습니다")
        print("     → 카카오톡 창이 최상위로 올라왔는지 확인하세요!")
    else:
        print(f"[ERROR] 활성화 실패: {sender.get_last_error()}")
        return

    # 3. 추가 대기
    print("\n[3단계] 카카오톡 안정화 대기 중... (0.8초)")
    time.sleep(0.8)
    print("[OK] 대기 완료")

    # 4. 검색창 열기
    input("\n[4단계] 검색창 열기 (Ctrl+F) - Enter를 눌러 실행")
    pyautogui.hotkey('ctrl', 'f')
    print("[실행] Ctrl+F 키를 눌렀습니다")
    time.sleep(0.75)
    print("     → 검색창이 열렸는지 확인하세요!")

    # 5. 기존 검색어 지우기
    input("\n[5단계] 기존 검색어 지우기 (Ctrl+A → Delete) - Enter를 눌러 실행")
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.1)
    pyautogui.press('delete')
    time.sleep(0.3)
    print("[OK] 검색창이 비워졌습니다")
    print("     → 검색창이 비어있는지 확인하세요!")

    # 6. 이름 붙여넣기
    input(f"\n[6단계] '{recipient_name}' 붙여넣기 - Enter를 눌러 실행")
    pyperclip.copy(recipient_name)
    print(f"[OK] 클립보드에 '{recipient_name}'를 복사했습니다")
    time.sleep(0.1)
    pyautogui.hotkey('ctrl', 'v')
    print("[실행] Ctrl+V로 붙여넣기 완료")
    time.sleep(0.5)
    print(f"     → 검색창에 '{recipient_name}'이 입력되었는지 확인하세요!")
    print("     → 검색 결과가 나타났는지 확인하세요!")

    # 7. 검색 결과 확인 (사용자 입력)
    search_result = input("\n[확인] 검색 결과가 나타났나요? (y/n): ").strip().lower()

    if search_result != 'y':
        print("\n[분석] 검색 결과가 나타나지 않았습니다.")
        print("\n가능한 원인:")
        print("  1. 카카오톡 이름이 정확하지 않음")
        print("  2. 해당 이름의 채팅방이 존재하지 않음")
        print("  3. 검색창에 이름이 제대로 입력되지 않음")
        print("\n해결 방법:")
        print("  - 카카오톡에서 직접 Ctrl+F를 눌러 수동으로 검색해보세요")
        print("  - 정확한 카카오톡 이름을 확인하세요")
        return

    # 8. Enter로 선택
    input("\n[7단계] 첫 번째 검색 결과 선택 (Enter) - Enter를 눌러 실행")
    pyautogui.press('enter')
    print("[실행] Enter 키를 눌렀습니다")
    time.sleep(1.0)
    print("     → 채팅방이 열렸는지 확인하세요!")

    # 9. 채팅방 열림 확인
    chatroom_opened = input("\n[확인] 채팅방이 열렸나요? (y/n): ").strip().lower()

    if chatroom_opened == 'y':
        print("\n" + "=" * 70)
        print("[성공] 채팅방을 성공적으로 찾았습니다!")
        print("=" * 70)
        print("\n이제 실제 전송을 테스트할 수 있습니다.")
        print("daily_report_launcher.py에서 '카톡 전송' 기능을 사용하세요.")
    else:
        print("\n" + "=" * 70)
        print("[실패] 채팅방을 찾지 못했습니다")
        print("=" * 70)
        print("\n문제 해결:")
        print("  1. 카카오톡에서 수동으로 해당 이름을 검색해보세요")
        print("  2. 채팅방이 존재하는지 확인하세요")
        print("  3. 카카오톡 이름 철자를 다시 확인하세요")


if __name__ == "__main__":
    print("\n카카오톡 이름을 입력하세요.")
    print("예: '홍길동', '홍길동 학부모', '길동맘' 등\n")

    name = input("검색할 카카오톡 이름: ").strip()

    if not name:
        print("[ERROR] 이름을 입력하지 않았습니다!")
        exit(1)

    print(f"\n'{name}' 검색을 시작합니다.")
    print("카카오톡이 실행 중이어야 합니다.\n")

    try:
        debug_kakao_search(name)
    except KeyboardInterrupt:
        print("\n\n[중단] 사용자가 테스트를 중단했습니다.")
    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()
