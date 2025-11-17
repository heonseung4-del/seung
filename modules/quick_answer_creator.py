# modules/quick_answer_creator.py
"""
빠른정답 자동 생성 모듈
폴더 내 모든 오답노트 파일에 빠른정답 추가
"""

import sys
from pathlib import Path
import time
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.hwp_controller import HwpController


class QuickAnswerCreator:
    """빠른정답 생성 클래스"""

    def __init__(self, log_callback=None):
        """
        Parameters:
        -----------
        log_callback : function, optional
            로그 출력 콜백 함수
        """
        self.log_callback = log_callback
        self.hwp = None

    def log(self, message):
        """로그 출력"""
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def create_quick_answers(self, student_folder, progress_callback=None):
        """
        폴더 내 모든 한글 파일에 빠른정답 생성

        Parameters:
        -----------
        student_folder : str
            오답노트 파일들이 있는 폴더
        progress_callback : function, optional
            진행률 콜백 함수 (current, total)

        Returns:
        --------
        dict : {
            'success': int,
            'skip': int,
            'fail': int,
            'total': int,
            'error_files': list
        }
        """

        error_files = []

        try:
            self.log("=" * 60)
            self.log("[NOTE] 빠른정답 자동 생성 시작")
            self.log("=" * 60)

            # 1. 한글 파일 목록 가져오기
            hwp_files = self._get_hwp_files(student_folder)

            if not hwp_files:
                raise ValueError(f"폴더에 한글 파일이 없습니다: {student_folder}")

            self.log(f"[OK] {len(hwp_files)}개 파일 발견")
            self.log(f"[FOLDER] 폴더: {student_folder}\n")

            # 2. 한글 초기화
            self.log("🖥 한글 프로그램 초기화 중...")
            self.hwp = HwpController()
            self.hwp.initialize()
            self.hwp.show_window(False)
            self.log("[OK] 한글 프로그램 실행 완료 (백그라운드 모드)")

            # 3. 파일별 처리
            self.log("\n" + "=" * 60)
            self.log("[START] 빠른정답 생성 시작!\n")

            success_count = 0
            skip_count = 0
            fail_count = 0

            for idx, file_path in enumerate(hwp_files, 1):
                try:
                    filename = os.path.basename(file_path)
                    self.log(f"\n{'=' * 50}")
                    self.log(f"[FILE] [{idx}/{len(hwp_files)}] {filename}")
                    self.log("=" * 50)

                    # 진행률 콜백
                    if progress_callback:
                        progress_callback(idx, len(hwp_files))

                    # 파일 처리
                    result = self._process_single_file(file_path)

                    if result == "success":
                        success_count += 1
                        self.log(f"[OK] {filename} 처리 완료!")
                    elif result == "skip":
                        skip_count += 1
                    else:
                        fail_count += 1
                        error_files.append(filename)

                except Exception as e:
                    self.log(f"[ERROR] {filename} 처리 실패: {e}")
                    fail_count += 1
                    error_files.append(filename)

                    # 오류 발생 시 문서 닫기 시도
                    try:
                        if self.hwp and self.hwp.is_document_open():
                            self.hwp.close_file(save_changes=False)
                    except:
                        pass

            # 4. 최종 결과
            self._print_final_results(success_count, skip_count, fail_count,
                                      len(hwp_files), error_files)

            return {
                'success': success_count,
                'skip': skip_count,
                'fail': fail_count,
                'total': len(hwp_files),
                'error_files': error_files
            }

        except Exception as e:
            self.log(f"\n[ERROR] 치명적 오류 발생: {e}")
            raise

        finally:
            # 한글 종료
            if self.hwp:
                try:
                    self.log("\n🚪 한글 프로그램 종료 중...")
                    self.hwp.quit(force=True)
                    self.log("[OK] 한글 프로그램 종료 완료")
                except Exception as e:
                    self.log(f"[WARNING] 한글 종료 중 오류: {e}")

    def _get_hwp_files(self, folder_path):
        """폴더 내 한글 파일 목록 추출"""
        hwp_files = []

        for file in os.listdir(folder_path):
            if file.lower().endswith(('.hwp', '.hwpx')):
                hwp_files.append(os.path.join(folder_path, file))

        return sorted(hwp_files)

    def _process_single_file(self, file_path):
        """단일 파일 처리"""
        try:
            # 파일 열기
            self.hwp.open_file(file_path)
            time.sleep(0.3)
            self.log("  [OK] 파일 열기 완료")

            # 미주 개수 확인
            endnote_count = self._get_endnote_count()

            if endnote_count == 0:
                self.log("  [WARNING] 미주를 찾을 수 없습니다. 건너뜁니다.")
                self.hwp.close_file(save_changes=False)
                return "skip"

            self.log(f"  [OK] 미주 {endnote_count}개 발견")

            # 빠른정답 생성
            self.hwp.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.1)

            success_notes = 0
            for i in range(endnote_count):
                if self._run_quick_answer_macro():
                    success_notes += 1
                else:
                    self.log(f"    [WARNING] {i + 1}번째 미주 처리 실패")
                time.sleep(0.2)

            self.log(f"  [OK] 빠른정답 생성 완료 ({success_notes}/{endnote_count}개)")

            # 저장
            self.hwp.save()
            time.sleep(0.3)
            self.log("  [OK] 저장 완료")

            # 닫기
            self.hwp.close_file()
            time.sleep(0.2)

            return "success"

        except Exception as e:
            raise Exception(f"파일 처리 실패: {e}")

    def _get_endnote_count(self):
        """미주 개수 확인"""
        try:
            self.hwp.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.1)

            endnote_count = 0
            cur_ctrl = self.hwp.hwp.HeadCtrl

            while cur_ctrl:
                try:
                    if cur_ctrl.CtrlID == "en":
                        anchor_pos = cur_ctrl.GetAnchorPos(0)
                        if anchor_pos and anchor_pos.Item("List") == 0:
                            endnote_count += 1
                    cur_ctrl = cur_ctrl.Next
                except:
                    try:
                        cur_ctrl = cur_ctrl.Next
                    except:
                        break

            return endnote_count

        except Exception as e:
            self.log(f"  미주 개수 확인 오류: {e}")
            return 0

    def _run_quick_answer_macro(self):
        """빠른정답 매크로 실행"""
        try:
            # Goto Endnote
            self.hwp.hwp.HAction.GetDefault("Goto", self.hwp.hwp.HParameterSet.HGotoE.HSet)
            self.hwp.hwp.HParameterSet.HGotoE.HSet.SetItem("DialogResult", 31)
            self.hwp.hwp.HParameterSet.HGotoE.SetSelectionIndex = 5
            result = self.hwp.hwp.HAction.Execute("Goto", self.hwp.hwp.HParameterSet.HGotoE.HSet)

            if not result:
                return False

            time.sleep(0.1)

            # @ 기호 삽입
            self.hwp.hwp.HAction.GetDefault("InsertText", self.hwp.hwp.HParameterSet.HInsertText.HSet)
            self.hwp.hwp.HParameterSet.HInsertText.Text = "@"
            self.hwp.hwp.HAction.Execute("InsertText", self.hwp.hwp.HParameterSet.HInsertText.HSet)

            # 미주 편집
            self.hwp.hwp.FindCtrl()
            self.hwp.hwp.HAction.Run("NoteModify")
            time.sleep(0.1)

            # 복사
            self.hwp.hwp.HAction.Run("MoveSelLineEnd")
            self.hwp.hwp.HAction.Run("Copy")
            time.sleep(0.05)
            self.hwp.hwp.HAction.Run("CloseEx")

            # 붙여넣기
            self.hwp.hwp.HAction.Run("MoveTopLevelEnd")
            self.hwp.hwp.HAction.Run("StyleShortcut1")
            self.hwp.hwp.HAction.Run("Paste")
            time.sleep(0.05)
            self.hwp.hwp.HAction.Run("BreakPara")
            self.hwp.hwp.HAction.Run("MoveTopLevelBegin")

            # @ 기호 삭제
            self.hwp.hwp.HAction.GetDefault("RepeatFind", self.hwp.hwp.HParameterSet.HFindReplace.HSet)
            self.hwp.hwp.HParameterSet.HFindReplace.MatchCase = 0
            self.hwp.hwp.HParameterSet.HFindReplace.Direction = self.hwp.hwp.FindDir("Forward")
            self.hwp.hwp.HParameterSet.HFindReplace.FindString = "@"
            self.hwp.hwp.HParameterSet.HFindReplace.ReplaceString = ""
            self.hwp.hwp.HParameterSet.HFindReplace.IgnoreMessage = 1
            self.hwp.hwp.HAction.Execute("RepeatFind", self.hwp.hwp.HParameterSet.HFindReplace.HSet)
            self.hwp.hwp.HAction.Run("Delete")
            self.hwp.hwp.HAction.Run("MoveRight")

            return True

        except Exception as e:
            return False

    def _print_final_results(self, success, skip, fail, total, error_files):
        """최종 결과 출력"""
        self.log("\n" + "=" * 60)
        self.log("🎉 빠른정답 생성 작업 완료!")
        self.log("=" * 60)
        self.log(f"[OK] 성공: {success}개")
        self.log(f" 건너뜀: {skip}개")
        self.log(f"[ERROR] 실패: {fail}개")
        self.log(f"[STAT] 전체: {total}개")

        if error_files:
            self.log(f"\n[WARNING] 실패한 파일 목록:")
            for file in error_files:
                self.log(f"   - {file}")


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    """직접 실행 테스트"""


    def print_log(message):
        print(message)


    def print_progress(current, total):
        print(f"진행률: {current}/{total} ({current / total * 100:.1f}%)")


    creator = QuickAnswerCreator(log_callback=print_log)

    try:
        result = creator.create_quick_answers(
            student_folder="./출력파일",
            progress_callback=print_progress
        )

        print("\n최종 결과:")
        print(f"성공: {result['success']}")
        print(f"스킵: {result['skip']}")
        print(f"실패: {result['fail']}")

    except Exception as e:
        print(f"오류 발생: {e}")