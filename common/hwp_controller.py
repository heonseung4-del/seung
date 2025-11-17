# common/hwp_controller.py
"""
한글 프로그램 제어 공통 모듈 (개선 버전)
"""

import win32com.client as win32
import pythoncom
import time
import os
from pathlib import Path


class HwpController:
    """한글 프로그램 제어 클래스"""

    def __init__(self):
        self.hwp = None
        self.is_initialized = False

    def initialize(self):
        """한글 초기화"""
        if self.is_initialized:
            return True

        try:
            # COM 초기화 (멀티스레드 환경 대응)
            pythoncom.CoInitialize()

            # 한글 실행 - Dispatch 방식 변경
            try:
                # 방법 1: 일반 Dispatch (캐시 사용 안함)
                self.hwp = win32.Dispatch("HWPFrame.HwpObject")
            except:
                # 방법 2: EnsureDispatch (캐시 재생성)
                import win32com.client
                win32com.client.gencache.is_readonly = False
                win32com.client.gencache.GetGeneratePath()
                self.hwp = win32.gencache.EnsureDispatch("HWPFrame.HwpObject")

            # 메시지 박스 숨기기
            self._disable_message_boxes()

            self.is_initialized = True
            return True

        except Exception as e:
            raise Exception(f"한글 초기화 실패: {e}")

    def _clear_com_cache(self):
        """COM 캐시 삭제"""
        try:
            import shutil
            cache_path = os.path.join(
                os.environ.get('LOCALAPPDATA', ''),
                'Temp', 'gen_py'
            )
            if os.path.exists(cache_path):
                shutil.rmtree(cache_path, ignore_errors=True)
        except:
            pass

    def _disable_message_boxes(self):
        """메시지 박스 비활성화"""
        try:
            # 방법 1: SetMessageBoxMode
            self.hwp.SetMessageBoxMode(0x00010000)
        except:
            pass

        try:
            # 방법 2: 개별 설정
            self.hwp.HAction.GetDefault("SetMessageBoxMode",
                                        self.hwp.HParameterSet.HMessageBoxMode.HSet)
            self.hwp.HParameterSet.HMessageBoxMode.Mode = 0x00010000
            self.hwp.HAction.Execute("SetMessageBoxMode",
                                     self.hwp.HParameterSet.HMessageBoxMode.HSet)
        except:
            pass

    def show_window(self, visible=True):
        """한글 창 표시/숨김"""
        if not self.is_initialized:
            self.initialize()

        try:
            if self.hwp.XHwpWindows.Count > 0:
                self.hwp.XHwpWindows.Item(0).Visible = visible
        except:
            pass

    def open_file(self, filepath, readonly=False):
        """
        파일 열기

        Parameters:
        -----------
        filepath : str
            파일 경로
        readonly : bool
            읽기 전용 모드
        """
        if not self.is_initialized:
            self.initialize()

        try:
            # 파일 존재 확인
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"파일이 없습니다: {filepath}")

            # 절대 경로로 변환
            filepath = str(Path(filepath).resolve())

            # 파일 열기
            self.hwp.HAction.GetDefault("FileOpen",
                                        self.hwp.HParameterSet.HFileOpenSave.HSet)
            self.hwp.HParameterSet.HFileOpenSave.filename = filepath
            self.hwp.HParameterSet.HFileOpenSave.Format = "HWP"
            self.hwp.HParameterSet.HFileOpenSave.Attributes = 0x0010 if readonly else 0

            result = self.hwp.HAction.Execute("FileOpen",
                                              self.hwp.HParameterSet.HFileOpenSave.HSet)

            if not result:
                raise Exception(f"파일 열기 실패")

            time.sleep(0.3)  # 파일 로딩 대기
            return True

        except Exception as e:
            raise Exception(f"파일 열기 오류: {e}")

    def insert_endnote(self, content=None, content_callback=None):
        """
        현재 커서 위치에 미주 삽입

        Parameters:
        -----------
        content : str, optional
            미주에 삽입할 텍스트 내용 (단순 텍스트)
        content_callback : callable, optional
            미주 편집 모드에서 호출될 콜백 함수
            콜백 함수는 self.hwp를 인자로 받음
            복잡한 내용(수식, 이미지 등)을 삽입할 때 사용

        Returns:
        --------
        bool
            성공 여부

        Examples:
        ---------
        # 단순 텍스트 삽입
        hwp_ctrl.insert_endnote("간단한 해설")

        # 복잡한 내용 삽입 (수식 포함)
        def insert_complex_content(hwp):
            hwp.HAction.GetDefault("InsertText", hwp.HParameterSet.HInsertText.HSet)
            hwp.HParameterSet.HInsertText.Text = "해설: "
            hwp.HAction.Execute("InsertText", hwp.HParameterSet.HInsertText.HSet)
            # 수식 삽입 등...

        hwp_ctrl.insert_endnote(content_callback=insert_complex_content)
        """
        if not self.is_initialized:
            self.initialize()

        if content is None and content_callback is None:
            raise ValueError("content 또는 content_callback 중 하나는 제공되어야 합니다")

        try:
            # 1. 미주 생성 (자동으로 미주 편집 모드 진입)
            self.hwp.HAction.Run("InsertEndnote")
            time.sleep(0.1)

            # 2. 미주 내용 삽입
            if content_callback:
                # 콜백 함수 실행 (복잡한 내용 삽입)
                content_callback(self.hwp)
            elif content:
                # 단순 텍스트 삽입
                self.hwp.HAction.GetDefault("InsertText", self.hwp.HParameterSet.HInsertText.HSet)
                self.hwp.HParameterSet.HInsertText.Text = content
                self.hwp.HAction.Execute("InsertText", self.hwp.HParameterSet.HInsertText.HSet)
                time.sleep(0.1)

            # 3. 미주 편집 종료 (본문으로 복귀)
            self.hwp.HAction.Run("Close")
            time.sleep(0.1)

            return True

        except Exception as e:
            # 에러 발생 시 미주 편집 모드에서 빠져나오기 시도
            try:
                self.hwp.HAction.Run("Close")
            except:
                pass
            raise Exception(f"미주 삽입 오류: {e}")

    def replace_text(self, find_text, replace_text, match_case=False):
        """텍스트 치환 (모두 바꾸기)"""
        if not self.is_initialized:
            self.initialize()

        try:
            # 커서를 문서 맨 앞으로 이동
            self.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.2)

            # 치환 설정
            self.hwp.HAction.GetDefault("AllReplace", self.hwp.HParameterSet.HFindReplace.HSet)

            self.hwp.HParameterSet.HFindReplace.FindString = find_text
            self.hwp.HParameterSet.HFindReplace.ReplaceString = replace_text
            self.hwp.HParameterSet.HFindReplace.IgnoreMessage = 1  # 결과 보기
            self.hwp.HParameterSet.HFindReplace.MatchCase = 1 if match_case else 0

            # 모두 바꾸기 실행
            result = self.hwp.HAction.Execute("AllReplace", self.hwp.HParameterSet.HFindReplace.HSet)
            time.sleep(0.5)

            return result

        except Exception as e:
            raise Exception(f"텍스트 치환 오류: {e}")

    def save(self, filepath=None):
        """
        파일 저장

        Parameters:
        -----------
        filepath : str, optional
            저장 경로 (None이면 현재 파일에 저장)
        """
        if not self.is_initialized:
            return False

        try:
            if filepath:
                # 다른 이름으로 저장
                filepath = str(Path(filepath).resolve())
                self.hwp.HAction.GetDefault("FileSaveAs",
                                            self.hwp.HParameterSet.HFileOpenSave.HSet)
                self.hwp.HParameterSet.HFileOpenSave.filename = filepath
                self.hwp.HParameterSet.HFileOpenSave.Format = "HWP"
                result = self.hwp.HAction.Execute("FileSaveAs",
                                                  self.hwp.HParameterSet.HFileOpenSave.HSet)
            else:
                # 현재 파일 저장
                result = self.hwp.HAction.Run("FileSave")

            time.sleep(0.3)
            return result

        except Exception as e:
            raise Exception(f"파일 저장 오류: {e}")

    def close_file(self, save_changes=False):
        """
        현재 문서 닫기

        Parameters:
        -----------
        save_changes : bool
            변경사항 저장 여부
        """
        if not self.is_initialized:
            return False

        try:
            if save_changes:
                self.save()

            self.hwp.HAction.Run("FileClose")
            time.sleep(0.3)
            return True

        except Exception as e:
            # 강제 종료 시도
            try:
                self.hwp.Clear(1)  # 1: 저장하지 않고 닫기
            except:
                pass
            return False

    def get_text_from_current_pos(self):
        """현재 커서 위치의 텍스트 가져오기"""
        try:
            self.hwp.HAction.GetDefault("CharShape",
                                        self.hwp.HParameterSet.HCharShape.HSet)
            return self.hwp.GetText()
        except:
            return ""

    def is_document_open(self):
        """문서가 열려있는지 확인"""
        try:
            return self.hwp.XHwpDocuments.Count > 0
        except:
            return False

    def quit(self, force=False):
        """
        한글 프로그램 종료

        Parameters:
        -----------
        force : bool
            강제 종료 여부
        """
        if not self.is_initialized:
            return

        try:
            # 열린 문서가 있으면 모두 닫기
            if self.is_document_open():
                if force:
                    self.hwp.Clear(1)  # 저장하지 않고 모두 닫기
                else:
                    while self.is_document_open():
                        self.close_file()

            # 한글 종료
            self.hwp.Quit()
            time.sleep(0.5)

        except:
            pass
        finally:
            self.is_initialized = False
            self.hwp = None

            # COM 해제
            try:
                pythoncom.CoUninitialize()
            except:
                pass

    def __del__(self):
        """소멸자"""
        self.quit(force=True)

    def __enter__(self):
        """with 문 지원"""
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """with 문 종료 시 자동 정리"""
        self.quit(force=True)