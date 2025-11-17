# -*- coding: utf-8 -*-
"""
카카오톡 PC 자동 이미지 전송 모듈

[주의사항]
1. 카카오톡 PC 버전이 실행 중이어야 함
2. 학부모와의 1:1 채팅방이 이미 존재해야 함
3. 과도한 자동 전송은 계정 제재 위험
4. Enter 전송은 사용자가 직접 하도록 권장 (auto_send=False)

[사용 예시]
    from modules.kakao_sender import KakaoTalkSender

    sender = KakaoTalkSender(delay=0.5)
    result = sender.send_image("홍길동 학부모", "report.png", auto_send=False)

    if result['success']:
        print(result['message'])
    else:
        print(f"Error: {result['message']}")
"""

import win32gui
import win32con
import win32clipboard
import time
import os
import psutil
import pyperclip
from PIL import Image
from io import BytesIO


class KakaoTalkSender:
    """카카오톡 PC 자동 전송 클래스"""

    def __init__(self, delay=0.5):
        """
        Args:
            delay: 각 동작 간 대기 시간 (초) - 기본값 0.5초
        """
        self.delay = delay
        self.last_error = None

    def is_kakao_running(self):
        """
        카카오톡이 실행 중인지 확인

        Returns:
            bool: 카카오톡 실행 여부
        """
        try:
            for proc in psutil.process_iter(['name']):
                proc_name = proc.info['name']
                if proc_name and 'KakaoTalk' in proc_name:
                    return True
            return False
        except Exception as e:
            self.last_error = f"프로세스 확인 오류: {str(e)}"
            return False

    def find_kakao_window(self):
        """
        카카오톡 윈도우 핸들 찾기

        Returns:
            int: 윈도우 핸들 (찾지 못하면 None)
        """
        try:
            # 방법 1: 정확한 윈도우 제목으로 찾기
            hwnd = win32gui.FindWindow(None, "KakaoTalk")
            if hwnd:
                return hwnd

            # 방법 2: 부분 매칭으로 찾기
            def callback(hwnd, hwnds):
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd)
                    if title and ("KakaoTalk" in title or "카카오톡" in title):
                        hwnds.append(hwnd)
                return True

            hwnds = []
            win32gui.EnumWindows(callback, hwnds)

            if hwnds:
                return hwnds[0]

            return None

        except Exception as e:
            self.last_error = f"윈도우 찾기 오류: {str(e)}"
            return None

    def activate_kakao(self):
        """
        카카오톡 윈도우 활성화 (최소화 해제 및 포커스)

        Returns:
            int: 윈도우 핸들 (실패 시 None)
        """
        try:
            import win32com.client
            import pyautogui

            hwnd = self.find_kakao_window()
            if not hwnd:
                self.last_error = "카카오톡 윈도우를 찾을 수 없습니다"
                return None

            # 방법 1: 최소화 해제
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.3)

            # 방법 2: 최상위로 올리기
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            time.sleep(0.3)

            # 방법 3: BringWindowToTop으로 확실하게 최상위로
            try:
                win32gui.BringWindowToTop(hwnd)
                time.sleep(0.2)
            except:
                pass

            # 방법 4: SetForegroundWindow 시도 (여러 번 시도)
            for attempt in range(3):
                try:
                    # 현재 포커스를 해제하기 위해 Alt 키 누름
                    if attempt > 0:
                        shell = win32com.client.Dispatch("WScript.Shell")
                        shell.SendKeys('%')
                        time.sleep(0.1)

                    win32gui.SetForegroundWindow(hwnd)
                    time.sleep(0.2)

                    # 성공적으로 활성화되었는지 확인
                    if win32gui.GetForegroundWindow() == hwnd:
                        break
                except:
                    if attempt == 2:
                        pass  # 마지막 시도에서도 실패하면 다음 단계로
                    time.sleep(0.1)

            time.sleep(0.3)

            # 방법 5: 카카오톡 창 중앙 클릭으로 확실한 포커스 (가장 강력한 방법)
            try:
                # 카카오톡 창의 좌표 가져오기
                rect = win32gui.GetWindowRect(hwnd)
                x = (rect[0] + rect[2]) // 2  # 중앙 X
                y = (rect[1] + rect[3]) // 2  # 중앙 Y

                # 카카오톡 창 중앙 클릭 (2번 클릭으로 확실하게)
                pyautogui.click(x, y)
                time.sleep(0.2)
                pyautogui.click(x, y)
                time.sleep(0.3)
            except Exception as e:
                self.last_error = f"클릭 활성화 오류: {str(e)}"
                pass

            # 방법 6: SetFocus로 키보드 포커스 확보
            try:
                win32gui.SetFocus(hwnd)
                time.sleep(0.2)
            except:
                pass

            # 최종 확인: 정말로 활성화되었는지 체크
            current_foreground = win32gui.GetForegroundWindow()
            if current_foreground != hwnd:
                # 마지막 시도: 강제로 한 번 더 클릭
                try:
                    rect = win32gui.GetWindowRect(hwnd)
                    x = (rect[0] + rect[2]) // 2
                    y = (rect[1] + rect[3]) // 2
                    pyautogui.click(x, y)
                    time.sleep(0.5)
                except:
                    pass

            return hwnd

        except Exception as e:
            self.last_error = f"윈도우 활성화 오류: {str(e)}"
            return None

    def copy_image_to_clipboard(self, image_path):
        """
        이미지 파일을 클립보드에 복사 (고화질 유지)

        Args:
            image_path: 이미지 파일 경로

        Returns:
            bool: 성공 여부
        """
        try:
            if not os.path.exists(image_path):
                self.last_error = f"이미지 파일을 찾을 수 없습니다: {image_path}"
                return False

            # 이미지 로드
            image = Image.open(image_path)

            # BMP 형식으로 변환 (클립보드용)
            output = BytesIO()
            image.convert("RGB").save(output, "BMP")
            data = output.getvalue()[14:]  # BMP 헤더 14바이트 제거
            output.close()

            # 클립보드에 복사
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            win32clipboard.CloseClipboard()

            return True

        except Exception as e:
            self.last_error = f"클립보드 복사 오류: {str(e)}"
            try:
                win32clipboard.CloseClipboard()
            except:
                pass
            return False

    def send_image(self, recipient_name, image_path, auto_send=False):
        """
        카카오톡으로 이미지 전송 (반자동)

        Args:
            recipient_name: 받는 사람 이름 (카카오톡 검색용)
            image_path: 전송할 이미지 파일 경로
            auto_send: True면 자동으로 Enter까지 누름 (기본값 False - 권장)

        Returns:
            dict: {
                'success': bool,
                'message': str,
                'recipient': str,
                'image_path': str
            }
        """
        try:
            import pyautogui

            # 1. 카카오톡 실행 여부 확인
            if not self.is_kakao_running():
                return {
                    'success': False,
                    'message': '카카오톡이 실행되지 않았습니다. 카카오톡을 먼저 실행해주세요.',
                    'recipient': recipient_name,
                    'image_path': image_path
                }

            # 2. 이미지 파일 존재 확인
            if not os.path.exists(image_path):
                return {
                    'success': False,
                    'message': f'이미지 파일을 찾을 수 없습니다: {image_path}',
                    'recipient': recipient_name,
                    'image_path': image_path
                }

            # 3. 카카오톡 윈도우 활성화
            if not self.activate_kakao():
                return {
                    'success': False,
                    'message': self.last_error or '카카오톡 윈도우를 활성화할 수 없습니다',
                    'recipient': recipient_name,
                    'image_path': image_path
                }

            # 3-1. 카카오톡이 완전히 활성화될 때까지 추가 대기
            time.sleep(0.8)

            # 4. 검색창 열기 (Ctrl+F)
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(self.delay * 1.5)  # 검색창이 열릴 시간 충분히 확보

            # 5. 기존 검색어 지우기 (Ctrl+A 후 Delete)
            pyautogui.hotkey('ctrl', 'a')
            time.sleep(0.1)
            pyautogui.press('delete')
            time.sleep(0.3)

            # 6. 받는 사람 검색 (한글 클립보드 사용)
            # pyautogui.write()는 한글을 지원하지 않으므로 클립보드 사용
            pyperclip.copy(recipient_name)
            time.sleep(0.1)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(self.delay)

            # 7. 첫 번째 검색 결과 선택 (Enter)
            pyautogui.press('enter')
            time.sleep(self.delay * 2)  # 채팅방 로딩 대기

            # 8. 이미지를 클립보드에 복사
            if not self.copy_image_to_clipboard(image_path):
                return {
                    'success': False,
                    'message': self.last_error or '이미지를 클립보드에 복사할 수 없습니다',
                    'recipient': recipient_name,
                    'image_path': image_path
                }

            time.sleep(self.delay)

            # 9. 채팅 입력창에 포커스 (안전을 위해 한 번 클릭)
            # 참고: 좌표 기반 클릭은 불안정할 수 있으므로 생략

            # 10. 붙여넣기 (Ctrl+V)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(self.delay * 2)  # 이미지 미리보기 로딩 대기

            # 11. 전송 여부 결정
            if auto_send:
                pyautogui.press('enter')
                return {
                    'success': True,
                    'message': f'✅ {recipient_name}님께 자동 전송 완료',
                    'recipient': recipient_name,
                    'image_path': image_path
                }
            else:
                return {
                    'success': True,
                    'message': f'📋 {recipient_name}님 채팅방에 이미지 붙여넣기 완료\n👉 Enter를 눌러 직접 전송해주세요',
                    'recipient': recipient_name,
                    'image_path': image_path
                }

        except ImportError:
            return {
                'success': False,
                'message': 'pyautogui 라이브러리가 설치되지 않았습니다',
                'recipient': recipient_name,
                'image_path': image_path
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'전송 중 오류 발생: {str(e)}',
                'recipient': recipient_name,
                'image_path': image_path
            }

    def send_image_batch(self, recipient_image_list, auto_send=False, delay_between_sends=2.0,
                        progress_callback=None):
        """
        여러 학부모에게 이미지 순차 전송

        Args:
            recipient_image_list: [(받는사람, 이미지경로), ...] 튜플 리스트
            auto_send: 자동 전송 여부 (기본값 False)
            delay_between_sends: 각 전송 간 대기 시간 (초, 기본값 2.0)
            progress_callback: 진행 상황 콜백 함수 (current, total, recipient, result)

        Returns:
            dict: {
                'total': int,
                'success': int,
                'failed': int,
                'success_list': [받는사람, ...],
                'failed_list': [(받는사람, 오류메시지), ...]
            }
        """
        total = len(recipient_image_list)
        success_list = []
        failed_list = []

        for idx, (recipient_name, image_path) in enumerate(recipient_image_list, 1):
            # 진행 상황 콜백
            if progress_callback:
                progress_callback(idx, total, recipient_name, None)

            # 전송 시도
            result = self.send_image(recipient_name, image_path, auto_send=auto_send)

            # 결과 기록
            if result['success']:
                success_list.append(recipient_name)
            else:
                failed_list.append((recipient_name, result['message']))

            # 진행 상황 콜백 (결과 포함)
            if progress_callback:
                progress_callback(idx, total, recipient_name, result)

            # 다음 전송 전 대기 (마지막 전송이 아닌 경우)
            if idx < total:
                time.sleep(delay_between_sends)

        return {
            'total': total,
            'success': len(success_list),
            'failed': len(failed_list),
            'success_list': success_list,
            'failed_list': failed_list
        }

    def get_last_error(self):
        """마지막 오류 메시지 반환"""
        return self.last_error


# 테스트 코드
if __name__ == "__main__":
    """
    테스트 실행 방법:
    1. 카카오톡 PC 실행
    2. 테스트할 채팅방 미리 생성
    3. python kakao_sender.py 실행
    """

    print("=" * 60)
    print("카카오톡 자동 전송 테스트")
    print("=" * 60)

    sender = KakaoTalkSender(delay=0.5)

    # 1. 카카오톡 실행 확인
    print("\n[1] 카카오톡 실행 확인...")
    if sender.is_kakao_running():
        print("[OK] 카카오톡이 실행 중입니다")
    else:
        print("[ERROR] 카카오톡이 실행되지 않았습니다")
        exit(1)

    # 2. 윈도우 찾기 테스트
    print("\n[2] 카카오톡 윈도우 찾기...")
    hwnd = sender.find_kakao_window()
    if hwnd:
        print(f"[OK] 카카오톡 윈도우를 찾았습니다 (핸들: {hwnd})")
    else:
        print("[ERROR] 카카오톡 윈도우를 찾을 수 없습니다")
        exit(1)

    # 3. 활성화 테스트
    print("\n[3] 카카오톡 활성화 테스트...")
    if sender.activate_kakao():
        print("[OK] 카카오톡이 활성화되었습니다")
    else:
        print(f"[ERROR] 활성화 실패: {sender.get_last_error()}")
        exit(1)

    print("\n" + "=" * 60)
    print("[OK] 모든 테스트를 통과했습니다!")
    print("=" * 60)
    print("\n실제 전송 테스트:")
    print("sender.send_image('테스트', 'test.png', auto_send=False)")
    print("\n[주의] 실제 전송 전 테스트 이미지와 채팅방을 준비하세요")
