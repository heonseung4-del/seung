# modules/endnote_layout_processor.py
"""
미주 레이아웃 자동 조정 모듈 (최적화 버전)
- 간격 일정하게 유지 + 2개씩 단 나누기
- 단 나눈 후 남은 미주 개수로 반복 제어
"""

import sys
from pathlib import Path
import time
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.hwp_controller import HwpController


class EndnoteLayoutProcessor:
    """미주 레이아웃 처리 클래스"""

    def __init__(self, log_callback=None):
        self.log_callback = log_callback
        self.hwp = None

    def log(self, message):
        """로그 출력"""
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def process_layouts(self, student_folder, spacing=15, progress_callback=None):
        """폴더 내 모든 한글 파일의 미주 레이아웃 조정"""
        error_files = []

        try:
            self.log("=" * 70)
            self.log("📐 미주 레이아웃 자동 조정 시작")
            self.log("=" * 70)

            hwp_files = self._get_hwp_files(student_folder)
            if not hwp_files:
                raise ValueError(f"폴더에 한글 파일이 없습니다: {student_folder}")

            self.log(f"[OK] {len(hwp_files)}개 파일 발견")
            self.log(f"[FOLDER] 폴더: {student_folder}")
            self.log(f"📏 미주 간격: {spacing}줄\n")

            self.log("🖥 한글 프로그램 초기화 중...")
            self.hwp = HwpController()
            self.hwp.initialize()
            time.sleep(0.3)

            self.hwp.show_window(False)
            time.sleep(0.1)

            try:
                self.hwp.hwp.SetMessageBoxMode(0x00010001)
            except:
                pass

            self.log("[OK] 한글 실행 완료\n")

            success_count = 0
            skip_count = 0
            fail_count = 0

            for idx, file_path in enumerate(hwp_files, 1):
                try:
                    filename = os.path.basename(file_path)
                    self.log(f"\n{'=' * 60}")
                    self.log(f"[FILE] [{idx}/{len(hwp_files)}] {filename}")
                    self.log(f"{'=' * 60}")

                    if progress_callback:
                        progress_callback(idx, len(hwp_files))

                    result = self._process_single_file(file_path, spacing)

                    if result == "success":
                        success_count += 1
                        self.log(f"[OK] 완료!")
                    elif result == "skip":
                        skip_count += 1
                    else:
                        fail_count += 1
                        error_files.append(filename)

                except Exception as e:
                    self.log(f"[ERROR] 처리 실패: {e}")
                    fail_count += 1
                    error_files.append(filename)

                    try:
                        if self.hwp and self.hwp.is_document_open():
                            self.hwp.close_file(save_changes=False)
                    except:
                        pass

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
            self.log(f"\n[ERROR] 치명적 오류: {e}")
            raise

        finally:
            if self.hwp:
                try:
                    self.log("\n🚪 한글 종료 중...")
                    self.hwp.quit(force=True)
                    time.sleep(0.1)
                    self.log("[OK] 종료 완료")
                except Exception as e:
                    self.log(f"[WARNING] 종료 오류: {e}")

    def _get_hwp_files(self, folder_path):
        """폴더 내 한글 파일 목록 추출"""
        hwp_files = []
        for file in os.listdir(folder_path):
            if file.lower().endswith(('.hwp', '.hwpx')):
                hwp_files.append(os.path.join(folder_path, file))
        return sorted(hwp_files)

    def _process_single_file(self, file_path, spacing):
        """단일 파일 처리"""
        try:
            self.log("  🔓 파일 열기...")
            self.hwp.open_file(file_path)
            time.sleep(0.1)

            try:
                self.hwp.hwp.SetMessageBoxMode(0x00010001)
            except:
                pass

            self.hwp.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.1)

            endnote_count = self._count_total_endnotes()

            if endnote_count < 2:
                self.log(f"   미주 {endnote_count}개 - 건너뜀")
                self.hwp.close_file(save_changes=False)
                return "skip"

            self.log(f"  [OK] 미주 {endnote_count}개 발견")

            # 1단계: 간격 조정
            self._adjust_spacing(spacing, endnote_count)

            # 2단계: 레이아웃 조정
            self._macro2_layout(endnote_count)

            self.log("  [SAVE] 저장 중...")
            self.hwp.save()
            time.sleep(0.1 )

            self.hwp.close_file()
            time.sleep(0.1)

            return "success"

        except Exception as e:
            raise Exception(f"파일 처리 실패: {e}")

    def _count_total_endnotes(self):
        """미주 개수 세기"""
        try:
            count = 0
            ctrl = self.hwp.hwp.HeadCtrl

            while ctrl:
                if ctrl.CtrlID == "en":
                    pos = ctrl.GetAnchorPos(0)
                    if pos.Item("List") == 0:
                        count += 1
                ctrl = ctrl.Next

            return count

        except Exception as e:
            self.log(f"  [WARNING] 미주 개수 확인 오류: {e}")
            return 0

    def _adjust_spacing(self, target_lines, endnote_count):
        """1단계: 미주 간격 조정 (마지막 미주 포함)"""
        self.log(f"\n  [1단계] 미주 간격 {target_lines}줄로 조정")

        try:
            self.hwp.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.1)

            # 미주 컨트롤 수집
            endnotes = []
            ctrl = self.hwp.hwp.HeadCtrl

            while ctrl:
                if ctrl.CtrlID == "en":
                    pos = ctrl.GetAnchorPos(0)
                    if pos.Item("List") == 0:
                        endnotes.append(ctrl)
                ctrl = ctrl.Next

            adjustments = 0

            # [OK] 1. 미주 사이 간격 조정 (기존 로직)
            for i in range(len(endnotes) - 1):
                current = endnotes[i]
                next_note = endnotes[i + 1]

                current_para = current.GetAnchorPos(1).Item("Para")
                next_para = next_note.GetAnchorPos(0).Item("Para")
                current_gap = next_para - current_para

                if current_gap < target_lines:
                    lines_to_add = target_lines - current_gap

                    # 다음 미주 위치로 이동
                    pos = next_note.GetAnchorPos(0)
                    self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
                    time.sleep(0.1)

                    self.hwp.hwp.HAction.Run("MoveParaBegin")
                    time.sleep(0.1)

                    # 빈 줄 추가
                    for j in range(lines_to_add):
                        self.hwp.hwp.HAction.Run("BreakPara")
                        self.hwp.hwp.HAction.Run("MovePrevPara")

                    adjustments += 1

            # [OK] 2. 마지막 미주 뒤 여백 추가 (신규 로직)
            if len(endnotes) > 0:
                last_endnote = endnotes[-1]
                self.log(f"   마지막 미주 뒤 여백 추가 중...")

                # 마지막 미주 시작 위치로 이동
                pos = last_endnote.GetAnchorPos(0)
                self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
                time.sleep(0.1)

                # 줄 시작으로 이동
                self.hwp.hwp.HAction.Run("MoveLineBegin")
                time.sleep(0.1)

                # 다음 줄로 이동 (미주 내용 건너뛰기)
                self.hwp.hwp.HAction.Run("MoveDown")
                time.sleep(0.1)

                # 마지막 미주의 끝 위치 찾기
                pos_last_end = self._find_pos_with_end_detection()

                if pos_last_end:
                    para_last_end = pos_last_end.Item("Para")
                    self.log(f"    마지막 미주 끝: para={para_last_end}")

                    # 끝 위치로 이동
                    self.hwp.hwp.SetPosBySet(pos_last_end)
                    time.sleep(0.1)

                    # target_lines만큼 빈 줄 추가
                    for j in range(target_lines):
                        self.hwp.hwp.HAction.Run("BreakPara")

                    self.log(f"    [OK] 마지막 미주 뒤 {target_lines}줄 추가")
                    adjustments += 1
                else:
                    self.log(f"    [WARNING] 마지막 미주 끝 찾기 실패")

            self.log(f"  [OK] [1단계] 완료 - {adjustments}개 구간 조정")

        except Exception as e:
            raise Exception(f"간격 조정 실패: {e}")

    def _macro2_layout(self, endnote_count):
        """2단계: 2개씩 단 나누기 (수정 버전)"""
        self.log(f"\n  [2단계] 2개씩 단 나누기")

        try:
            # 한 번만 수집
            endnote_ctrls = self._collect_endnote_ctrls()
            self.log(f"  [OK] {len(endnote_ctrls)}개 미주 수집")

            pair_num = 1
            i = 0

            while i < len(endnote_ctrls) - 1:
                self.log(f"\n  [{pair_num}번째 쌍] {i + 1}번, {i + 2}번 미주 처리")

                # pos_a, pos_b 찾기
                pos_a, pos_b = self._find_first_problem_positions(endnote_ctrls[i])
                if not pos_b:
                    self.log(f"  [WARNING] pos_b 찾기 실패 - 건너뜀")
                    i += 2
                    pair_num += 1
                    continue

                para_a = pos_a.Item("Para")  # [OK] 추가
                para_b = pos_b.Item("Para")

                # pos_c, pos_d 찾기
                pos_c, pos_d = self._find_second_problem_positions(endnote_ctrls[i + 1])
                if not pos_d:
                    self.log(f"  [WARNING] pos_d 찾기 실패 - 건너뜀")
                    i += 2
                    pair_num += 1
                    continue

                para_c = pos_c.Item("Para")
                para_d = pos_d.Item("Para")

                # pos_e 찾기
                self.hwp.hwp.MovePos(0, pos_a.Item("Para"), 0)
                time.sleep(0.1)
                self.hwp.hwp.HAction.Run("MoveColumnEnd")
                time.sleep(0.1)
                pos_e = self.hwp.hwp.GetPosBySet()
                para_e = pos_e.Item("Para")

                # 간격 계산
                gap_cb = para_c - para_b
                gap_ed = para_e - para_d
                total_gap = gap_cb + gap_ed

                # [OK] 위치 정보 추가
                self.log(f"    위치: a={para_a}, b={para_b}, c={para_c}, d={para_d}, e={para_e}")
                self.log(f"    간격: b→c={gap_cb}, d→e={gap_ed}, 총={total_gap}")

                # 상황별 처리 + 인덱스 증가량 결정
                index_increment = 2  # 기본값

                if para_d - para_c <= 0:
                    self.log(f"    [상황1] 2번 문제 단 넘어감 → pos_b에서 분리")
                    break_position = self._handle_situation1(pos_b, pos_c)
                    index_increment = 1

                elif total_gap <= 8:
                    self.log(f"    [상황2] 총 간격 부족 → pos_b에서 분리")
                    break_position = self._handle_situation2(pos_b, pos_c)
                    index_increment = 1

                elif gap_cb > gap_ed:
                    self.log(f"    [상황3-1] c-b 간격이 큼 → 조정 후 pos_d에서 분리")
                    break_position = self._handle_situation3_1(pos_b, pos_d, gap_cb, gap_ed, endnote_ctrls[i + 1])
                    index_increment = 2

                else:
                    self.log(f"    [상황3-2] d-e 간격이 큼 → 조정 후 pos_d에서 분리")
                    break_position = self._handle_situation3_2(pos_b, pos_d, gap_cb, gap_ed, endnote_ctrls[i + 1])
                    index_increment = 2

                # 남은 미주 확인
                remaining_count = self._count_remaining_endnotes(break_position)
                self.log(f"  [OK] [{pair_num}번째 쌍] 완료 - 남은 미주: {remaining_count}개")

                if remaining_count >= 2:
                    self._cleanup_next_section_simple(break_position)
                    i += index_increment
                    pair_num += 1
                elif remaining_count == 1:
                    self._cleanup_next_section_simple(break_position)
                    self.log(f"  ℹ 미주 1개 남음 - 2단계 종료")
                    break
                else:
                    self.log(f"  ℹ 남은 미주 없음 - 2단계 종료")
                    break

            self.log(f"\n  [OK] [2단계] 완료")

        except Exception as e:
            self.log(f"  [ERROR] 2단계 실패: {e}")
            import traceback
            self.log(traceback.format_exc())
            raise

    def _collect_endnote_ctrls(self):
        """미주 컨트롤 수집"""
        endnote_ctrls = []
        ctrl = self.hwp.hwp.HeadCtrl

        while ctrl:
            if ctrl.CtrlID == "en":
                pos = ctrl.GetAnchorPos(0)
                if pos.Item("List") == 0:
                    endnote_ctrls.append(ctrl)
            ctrl = ctrl.Next

        return endnote_ctrls

    def _find_first_problem_positions(self, endnote):
        """1번 문제의 pos_a, pos_b 찾기"""
        pos = endnote.GetAnchorPos(0)
        self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
        time.sleep(0.1)

        self.hwp.hwp.HAction.Run("MoveLineBegin")
        time.sleep(0.1)
        pos_a = self.hwp.hwp.GetPosBySet()
        pos_b = self._find_pos_with_end_detection()

        return pos_a, pos_b

    def _find_second_problem_positions(self, endnote):
        """2번 문제의 pos_c, pos_d 찾기"""
        pos = endnote.GetAnchorPos(0)
        self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
        time.sleep(0.1)

        self.hwp.hwp.HAction.Run("MoveLineBegin")
        time.sleep(0.1)
        pos_c = self.hwp.hwp.GetPosBySet()
        pos_d = self._find_pos_with_end_detection()

        return pos_c, pos_d

    def _find_pos_with_end_detection(self):
        """끝 위치 찾기"""
        try:
            no_change_count = 0
            max_attempts = 100

            for attempt in range(max_attempts):
                before_pos = self.hwp.hwp.GetPosBySet()
                before_para = before_pos.Item("Para")
                before_p = before_pos.Item("Pos")

                self.hwp.hwp.HAction.Run("MoveLineEnd")

                after_pos = self.hwp.hwp.GetPosBySet()
                after_para = after_pos.Item("Para")
                after_p = after_pos.Item("Pos")

                if after_para != before_para or after_p != before_p:
                    self.hwp.hwp.HAction.Run("MoveRight")
                    no_change_count = 0
                else:
                    no_change_count += 1
                    if no_change_count >= 2:
                        return after_pos
                    self.hwp.hwp.HAction.Run("MoveDown")

            return self.hwp.hwp.GetPosBySet()

        except Exception as e:
            self.log(f"    [WARNING] 끝 위치 찾기 오류: {e}")
            return None

    def _count_remaining_endnotes(self, break_position):
        """단 나눈 후 남은 미주 개수 세기"""
        try:
            if not break_position:
                return 0

            break_para = break_position.Item("Para")
            count = 0
            ctrl = self.hwp.hwp.HeadCtrl

            while ctrl:
                if ctrl.CtrlID == "en":
                    pos = ctrl.GetAnchorPos(0)
                    if pos.Item("List") == 0 and pos.Item("Para") > break_para:
                        count += 1
                ctrl = ctrl.Next

            return count

        except Exception as e:
            self.log(f"    [WARNING] 남은 미주 세기 오류: {e}")
            return 0

    def _cleanup_next_section_simple(self, break_position):
        """단 나눈 후 다음 단 정리 (간소화 버전)"""
        try:
            # break_position이 현재 위치 (pos_h)
            pos_h = break_position
            para_h = pos_h.Item("Para")

            # 다음 미주 찾기
            next_para = None
            ctrl = self.hwp.hwp.HeadCtrl

            while ctrl:
                if ctrl.CtrlID == "en":
                    pos = ctrl.GetAnchorPos(0)
                    if pos.Item("List") == 0 and pos.Item("Para") > para_h:
                        next_para = pos.Item("Para")
                        break
                ctrl = ctrl.Next

            if not next_para:
                # 남은 미주 없음 - 단 끝까지 정리
                self.hwp.hwp.HAction.Run("MoveColumnEnd")
                time.sleep(0.1)
                pos_end = self.hwp.hwp.GetPosBySet()
                del_count = pos_end.Item("Para") - para_h
            else:
                # 다음 미주까지 정리
                del_count = next_para - para_h - 1

            if del_count > 0:
                self.hwp.hwp.SetPosBySet(pos_h)
                time.sleep(0.1)

                for _ in range(del_count):
                    self.hwp.hwp.HAction.Run("Delete")

                self.log(f"    정리: {del_count}줄 삭제")

        except Exception as e:
            self.log(f"    [WARNING] 정리 오류: {e}")

    def _handle_situation1(self, pos_b, pos_c):
        """상황1: pos_b에서 단 나누기"""
        self.hwp.hwp.SetPosBySet(pos_b)
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("BreakColumn")
        time.sleep(0.1)
        return self.hwp.hwp.GetPosBySet()

    def _handle_situation2(self, pos_b, pos_c):
        """상황2: pos_b에서 단 나누기"""
        self.hwp.hwp.SetPosBySet(pos_b)
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("BreakColumn")
        time.sleep(0.1)
        return self.hwp.hwp.GetPosBySet()

    def _handle_situation3_1(self, pos_b, pos_d_initial, gap_cb, gap_ed, second_endnote):
        """상황3-1: 간격 조정 후 pos_d에서 단 나누기"""
        diff = gap_cb - gap_ed
        del_count = round(diff / 2)

        # pos_b에서 줄 삭제
        self.hwp.hwp.SetPosBySet(pos_b)
        time.sleep(0.1)

        for _ in range(del_count):
            self.hwp.hwp.HAction.Run("Delete")

        self.log(f"      {del_count}줄 삭제")

        # pos_d 재측정
        pos = second_endnote.GetAnchorPos(0)
        self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("MoveLineBegin")
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("MoveDown")
        time.sleep(0.1)

        pos_d = self._find_pos_with_end_detection()
        if not pos_d:
            pos_d = pos_d_initial

        # pos_d에서 단 나누기
        self.hwp.hwp.SetPosBySet(pos_d)
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("BreakColumn")
        time.sleep(0.1)

        return self.hwp.hwp.GetPosBySet()

    def _handle_situation3_2(self, pos_b, pos_d_initial, gap_cb, gap_ed, second_endnote):
        """상황3-2: 간격 조정 후 pos_d에서 단 나누기"""
        diff = gap_ed - gap_cb
        enter_count = round(diff / 2)

        # pos_b에 줄 추가
        self.hwp.hwp.SetPosBySet(pos_b)
        time.sleep(0.1)

        for _ in range(enter_count):
            self.hwp.hwp.HAction.Run("BreakPara")

        self.log(f"      {enter_count}줄 추가")

        # pos_d 재측정
        pos = second_endnote.GetAnchorPos(0)
        self.hwp.hwp.SetPos(pos.Item("List"), pos.Item("Para"), pos.Item("Pos"))
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("MoveLineBegin")
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("MoveDown")
        time.sleep(0.1)

        pos_d = self._find_pos_with_end_detection()
        if not pos_d:
            pos_d = pos_d_initial

        # pos_d에서 단 나누기
        self.hwp.hwp.SetPosBySet(pos_d)
        time.sleep(0.1)
        self.hwp.hwp.HAction.Run("BreakColumn")
        time.sleep(0.1)

        return self.hwp.hwp.GetPosBySet()

    def _print_final_results(self, success, skip, fail, total, error_files):
        """최종 결과 출력"""
        self.log("\n" + "=" * 70)
        self.log("🎉 미주 레이아웃 조정 완료!")
        self.log("=" * 70)
        self.log(f"[OK] 성공: {success}개")
        self.log(f" 건너뜀: {skip}개")
        self.log(f"[ERROR] 실패: {fail}개")
        self.log(f"[STAT] 전체: {total}개")

        if error_files:
            self.log(f"\n[WARNING] 실패 파일:")
            for file in error_files:
                self.log(f"   - {file}")


if __name__ == "__main__":
    """직접 실행 테스트"""


    def print_log(message):
        print(message)


    def print_progress(current, total):
        print(f"진행률: {current}/{total} ({current / total * 100:.1f}%)")


    processor = EndnoteLayoutProcessor(log_callback=print_log)

    try:
        result = processor.process_layouts(
            student_folder="./출력파일",
            spacing=15,
            progress_callback=print_progress
        )

        print("\n최종 결과:")
        print(f"성공: {result['success']}")
        print(f"스킵: {result['skip']}")
        print(f"실패: {result['fail']}")

    except Exception as e:
        print(f"오류 발생: {e}")