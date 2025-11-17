# modules/answer_inserter.py
"""
오답 문제 추출 및 삽입 모듈 (개선 버전)
시험지 한글 파일에서 학생별 오답 문제를 추출하여 학생 파일에 삽입
"""

import sys
from pathlib import Path
import time
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.hwp_controller import HwpController
from common.excel_reader import ExcelReader


class AnswerInserter:
    """오답 문제 추출 및 삽입 클래스"""

    def __init__(self, log_callback=None):
        """
        Parameters:
        -----------
        log_callback : function, optional
            로그 출력 콜백 함수
        """
        self.log_callback = log_callback
        self.hwp = None

        # 캐싱 변수
        self.cached_endnote_ctrls = None
        self.cached_section_begin_pos = None
        self.is_single_column = None

    def log(self, message):
        """로그 출력"""
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def insert_answers(self, excel_file, workbook_file, student_folder, progress_callback=None):
        """
        오답 문제 추출 및 삽입

        Parameters:
        -----------
        excel_file : str
            성적 엑셀 파일 경로 (A열: 학생명, H열: 오답번호)
        workbook_file : str
            시험지 한글 파일 경로
        student_folder : str
            학생 오답노트 파일들이 있는 폴더
        progress_callback : function, optional
            진행률 콜백 함수 (current, total)

        Returns:
        --------
        dict : {
            'success': int,
            'skip': int,
            'fail': int,
            'total': int,
            'error_students': list
        }
        """

        error_students = []

        try:
            self.log("=" * 60)
            self.log("[NOTE] 오답 문제 삽입 시작")
            self.log("=" * 60)

            # 1. 입력 검증
            self._validate_inputs(excel_file, workbook_file, student_folder)

            # 2. 엑셀에서 학생 데이터 읽기
            self.log("\n[READ] 엑셀 파일 읽기 중...")
            students = self._load_student_data(excel_file)

            self.log(f"[OK] {len(students)}명의 학생 발견")
            if len(students) <= 10:
                self.log(f"   학생 목록: {', '.join([s['학생명'] for s in students])}")
            else:
                preview = ', '.join([s['학생명'] for s in students[:10]])
                self.log(f"   학생 목록: {preview} ... (외 {len(students) - 10}명)")

            # 3. 한글 초기화
            self.log("\n🖥 한글 프로그램 초기화 중...")
            self.hwp = HwpController()
            self.hwp.initialize()
            self.hwp.show_window(False)
            self.log("[OK] 한글 프로그램 실행 완료 (백그라운드 모드)")

            # 4. 시험지 열기
            if not self._open_workbook(workbook_file):
                raise Exception("시험지 파일 열기 실패")

            # 5. 커서를 문서 처음으로 이동
            self._move_cursor_to_first()

            # 6. 작업용 새 탭 생성
            if not self._create_new_tab():
                raise Exception("작업 탭 생성 실패")

            # 7. 미주 컨트롤 사전 수집 (캐싱)
            self.log("\n=== 문제 정보 사전 수집 중 ===")
            self._switch_tab()  # 시험지 탭으로 이동

            result = self._get_all_endnote_controls()
            if not result:
                raise Exception("문제 정보 수집 실패")

            self._switch_tab()  # 작업 탭으로 복귀
            self.log(f"[OK] 이 {len(self.cached_endnote_ctrls)}개 문제 준비 완료\n")

            # 8. 학생별 처리
            self.log("=" * 60)
            self.log("[START] 오답 문제 삽입 시작!\n")

            success_count = 0
            skip_count = 0
            fail_count = 0

            for idx, student in enumerate(students, 1):
                student_name = student['학생명']
                wrong_numbers = student['오답문항']

                try:
                    self.log(f"\n{'=' * 50}")
                    self.log(f"[FILE] [{idx}/{len(students)}] {student_name} 처리 시작")
                    self.log(f"   오답번호: {wrong_numbers}")
                    self.log(f"{'=' * 50}")

                    # 진행률 콜백
                    if progress_callback:
                        progress_callback(idx, len(students))

                    # 학생 파일 존재 확인
                    student_file = os.path.join(student_folder, f"{student_name} 오답노트.hwpx")
                    if not os.path.exists(student_file):
                        self.log(f"[WARNING] 학생 파일을 찾을 수 없습니다: {student_name} 오답노트.hwpx")
                        skip_count += 1
                        continue

                    # 작업 탭 초기화 (2번째 학생부터)
                    if idx > 1:
                        if not self._clear_work_tab():
                            self.log(f"[ERROR] 작업 탭 초기화 실패 - 건너뜀")
                            fail_count += 1
                            error_students.append(student_name)
                            continue

                    # 오답번호 입력
                    if not self._input_wrong_numbers(wrong_numbers):
                        fail_count += 1
                        error_students.append(student_name)
                        continue

                    # 입력된 텍스트 삭제 (오답번호는 파싱용)
                    self._select_all()
                    self.hwp.hwp.HAction.Run("Delete")

                    # 매크로 로직 (문제 추출)
                    if not self._process_macro_logic(wrong_numbers):
                        fail_count += 1
                        error_students.append(student_name)
                        continue

                    # 전체 선택 후 잘라내기
                    self._select_all()
                    self._cut_selection()

                    # 학생 파일 열기 (새 탭으로)
                    if not self._open_student_file(student_file):
                        fail_count += 1
                        error_students.append(student_name)
                        continue

                    # 붙여넣기
                    self._paste()

                    # 저장 및 닫기
                    if not self._save_and_close():
                        fail_count += 1
                        error_students.append(student_name)
                        continue

                    # [디버깅] 탭 개수 확인
                    try:
                        tab_count = self.hwp.hwp.XHwpDocuments.Count
                        self.log(f"   [탭 개수: {tab_count}개]")
                    except:
                        pass

                    success_count += 1
                    self.log(f"[OK] {student_name} 처리 완료!")

                except Exception as e:
                    self.log(f"[ERROR] {student_name} 처리 실패: {e}")
                    fail_count += 1
                    error_students.append(student_name)

                    # 오류 발생 시 문서 닫기 시도
                    try:
                        if self.hwp and self.hwp.is_document_open():
                            self.hwp.close_file(save_changes=False)
                    except:
                        pass

            # 9. 최종 결과
            self._print_final_results(success_count, skip_count, fail_count,
                                      len(students), error_students)

            return {
                'success': success_count,
                'skip': skip_count,
                'fail': fail_count,
                'total': len(students),
                'error_students': error_students
            }

        except Exception as e:
            self.log(f"\n[ERROR] 치명적 오류 발생: {e}")
            import traceback
            self.log(traceback.format_exc())
            raise

        finally:
            # 한글 종료 (무조건 실행)
            self.log("\n🚪 작업 파일 정리 중...")
            if self.hwp:
                try:
                    self._cleanup_files()
                except Exception as e:
                    self.log(f"[WARNING] 정리 중 오류 (무시): {e}")
            else:
                self.log("   한글이 이미 종료되었습니다.")

            self.log("[OK] 정리 완료!")

    def _validate_inputs(self, excel_file, workbook_file, student_folder):
        """입력 검증"""
        if not os.path.exists(excel_file):
            raise FileNotFoundError(f"엑셀 파일이 없습니다: {excel_file}")

        if not os.path.exists(workbook_file):
            raise FileNotFoundError(f"시험지 파일이 없습니다: {workbook_file}")

        if not os.path.exists(student_folder):
            raise FileNotFoundError(f"학생 파일 폴더가 없습니다: {student_folder}")

    def _load_student_data(self, excel_file):
        """엑셀에서 학생 데이터 읽기"""
        with ExcelReader(excel_file) as reader:
            data = reader.get_student_data(
                name_column=0,  # A열 (0-based)
                wrong_column=7,  # H열 (0-based)
                start_row=2,
                skip_empty_names=True
            )

        if not data:
            raise ValueError("학생 데이터가 없습니다!")

        # 형식 변환
        students = []
        for item in data:
            if item['wrong'] and item['wrong'].lower() not in ['없음', 'none', '-', '0']:
                students.append({
                    '학생명': item['name'],
                    '오답문항': item['wrong']
                })

        return students

    def _open_workbook(self, workbook_file):
        """시험지 파일 열기"""
        try:
            self.log("\n=== 시험지 파일 열기 ===")
            self.hwp.open_file(workbook_file, readonly=True)
            time.sleep(1)
            self.log("[OK] 시험지 파일 열기 완료")
            return True
        except Exception as e:
            self.log(f"[ERROR] 시험지 파일 열기 실패: {e}")
            return False

    def _move_cursor_to_first(self):
        """커서를 문서 처음으로 이동"""
        try:
            self.hwp.hwp.HAction.Run("MoveDocBegin")
            time.sleep(0.2)
            return True
        except Exception as e:
            self.log(f"커서 이동 오류: {e}")
            return False

    def _create_new_tab(self):
        """새 탭 생성"""
        try:
            self.log("=== 작업 탭 생성 ===")
            self.hwp.hwp.HAction.Run("FileNewTab")
            time.sleep(0.2)
            self.log("[OK] 작업 탭 생성 완료")
            return True
        except Exception as e:
            self.log(f"작업 탭 생성 오류: {e}")
            return False

    def _switch_tab(self):
        """탭 전환"""
        try:
            self.hwp.hwp.HAction.Run("WindowNextTab")
            time.sleep(0.1)
            return True
        except Exception as e:
            self.log(f"탭 전환 오류: {e}")
            return False

    def _get_all_endnote_controls(self):
        """미주 컨트롤 수집 (캐싱)"""
        if self.cached_endnote_ctrls is not None:
            return self.cached_endnote_ctrls, self.cached_section_begin_pos

        try:
            endnote_ctrls = []
            secd_ctrl = self._find_nearby_ctrl_at_root_list("secd")

            if not secd_ctrl['prev']:
                self.log("섹션 컨트롤을 찾을 수 없습니다.")
                return None

            cur_section_begin_pos = secd_ctrl['prev'].GetAnchorPos(0)
            cur_ctrl = secd_ctrl['prev']

            # 컬럼 정보 체크
            if self.is_single_column is None:
                cold_ctrl = self._find_nearby_ctrl_at_root_list("cold")
                if cold_ctrl['prev'] and cold_ctrl['prev'].Properties.Item("Count") == 1:
                    self.is_single_column = True
                    self.log("   레이아웃: 단일 컬럼")
                else:
                    self.is_single_column = False
                    self.log("   레이아웃: 다단 컬럼")

            # 미주 수집
            while cur_ctrl:
                if cur_ctrl.CtrlID == "en" and cur_ctrl.GetAnchorPos(0).Item("List") == 0:
                    endnote_ctrls.append(cur_ctrl)
                cur_ctrl = cur_ctrl.Next

            self.cached_endnote_ctrls = endnote_ctrls
            self.cached_section_begin_pos = cur_section_begin_pos

            return endnote_ctrls, cur_section_begin_pos
        except Exception as e:
            self.log(f"미주 컨트롤 수집 오류: {e}")
            return None

    def _find_nearby_ctrl_at_root_list(self, ctrl_id):
        """루트 리스트에서 컨트롤 찾기"""
        try:
            parent_ctrl = self.hwp.hwp.ParentCtrl
            if parent_ctrl:
                caret_pos = parent_ctrl.GetAnchorPos(1)
            else:
                caret_pos = self.hwp.hwp.GetPosBySet()

            caret_para = caret_pos.Item("Para")
            caret_pos_val = caret_pos.Item("Pos")

            found_ctrl = {'prev': None, 'next': None}
            cur_ctrl = self.hwp.hwp.HeadCtrl

            while cur_ctrl:
                if cur_ctrl.CtrlID == ctrl_id:
                    cur_ctrl_pos = cur_ctrl.GetAnchorPos(0)
                    if cur_ctrl_pos.Item("List") == 0:
                        ctrl_para = cur_ctrl_pos.Item("Para")
                        ctrl_pos_val = cur_ctrl_pos.Item("Pos")

                        if (ctrl_para > caret_para) or (ctrl_para == caret_para and ctrl_pos_val >= caret_pos_val):
                            found_ctrl['next'] = cur_ctrl
                            break
                        else:
                            found_ctrl['prev'] = cur_ctrl

                cur_ctrl = cur_ctrl.Next

            return found_ctrl
        except Exception as e:
            self.log(f"컨트롤 검색 오류: {e}")
            return {'prev': None, 'next': None}

    def _input_wrong_numbers(self, wrong_numbers):
        """오답번호 입력"""
        try:
            self.log(f"   오답번호 입력 중... ({wrong_numbers})")
            numbers_str = str(wrong_numbers).replace(' ', '')

            self.hwp.hwp.HAction.GetDefault("InsertText", self.hwp.hwp.HParameterSet.HInsertText.HSet)
            self.hwp.hwp.HParameterSet.HInsertText.Text = numbers_str
            self.hwp.hwp.HAction.Execute("InsertText", self.hwp.hwp.HParameterSet.HInsertText.HSet)

            return True
        except Exception as e:
            self.log(f"[ERROR] 오답번호 입력 오류: {e}")
            return False

    def _select_all(self):
        """전체 선택"""
        self.hwp.hwp.HAction.Run("SelectAll")
        return True

    def _cut_selection(self):
        """잘라내기"""
        self.hwp.hwp.HAction.Run("Cut")
        return True

    def _paste(self):
        """붙여넣기"""
        self.hwp.hwp.HAction.Run("Paste")
        return True

    def _parse_problem_numbers(self, wrong_numbers):
        """오답번호 파싱"""
        try:
            numbers_str = str(wrong_numbers)
            numbers_str = numbers_str.replace('\r', '').replace('\t', '').replace(' ', '')
            numbers_str = numbers_str.replace('\n', ',').replace(',,', ',').strip(',')

            problem_numbers = [int(n) for n in numbers_str.split(',') if n]
            return problem_numbers
        except Exception as e:
            self.log(f"오답번호 파싱 오류: {e}")
            return []

    def _process_macro_logic(self, wrong_numbers):
        """매크로 로직 - 문제 추출"""
        try:
            problem_numbers = self._parse_problem_numbers(wrong_numbers)
            if not problem_numbers:
                return False

            self._switch_tab()  # 시험지 탭으로

            endnote_ctrls, cur_section_begin_pos = self.cached_endnote_ctrls, self.cached_section_begin_pos

            # 범위 체크
            max_problem = max(problem_numbers)
            if max_problem > len(endnote_ctrls):
                self.log(f"   [WARNING] 문제 번호 {max_problem}가 범위를 초과합니다 (최대: {len(endnote_ctrls)})")

            self.log(f"   문제 추출 중... ({len(problem_numbers)}개)")

            for idx, problem_num in enumerate(problem_numbers):
                if problem_num > len(endnote_ctrls):
                    continue

                target_endnote = endnote_ctrls[problem_num - 1]
                next_endnote = endnote_ctrls[problem_num] if problem_num < len(endnote_ctrls) else None

                # 문제 위치로 이동
                target_pos = target_endnote.GetAnchorPos(1)
                self.hwp.hwp.SetPosBySet(target_pos)

                # 문제 선택
                if not self._select_nearby_problem(target_endnote, next_endnote):
                    continue

                # 복사
                self.hwp.hwp.HAction.Run("Copy")

                # 작업 탭으로 전환
                self._switch_tab()

                # 붙여넣기 및 서식
                self.hwp.hwp.HAction.Run("Paste")
                self.hwp.hwp.HAction.Run("MoveParaEnd")
                self.hwp.hwp.HAction.Run("BreakPara")
                self.hwp.hwp.HAction.Run("StyleShortcut1")
                self.hwp.hwp.HAction.Run("StyleShortcut1")
                self.hwp.hwp.HAction.Run("BreakPara")
                self.hwp.hwp.HAction.Run("BreakPara")
                self.hwp.hwp.HAction.Run("BreakPara")
                self.hwp.hwp.HAction.Run("BreakPara")

                # 다시 시험지 탭으로
                self._switch_tab()

            # 시작 위치로 복귀
            self.hwp.hwp.SetPosBySet(cur_section_begin_pos)

            # 작업 탭으로 최종 전환
            self._switch_tab()

            self.log(f"   [OK] 문제 추출 완료")
            return True

        except Exception as e:
            self.log(f"[ERROR] 매크로 로직 오류: {e}")
            import traceback
            self.log(traceback.format_exc())
            return False

    def _select_nearby_problem(self, current_endnote, next_endnote=None):
        """문제 선택 (최적화 버전) - 다음 미주 윗윗줄까지만"""
        try:
            self.hwp.hwp.MovePos(26, 0, 0)
            self.hwp.hwp.HAction.Run("MoveParaEnd")
            cur_caret_pos = self.hwp.hwp.GetPosBySet()

            problem_begin_pos = current_endnote.GetAnchorPos(1)

            if next_endnote:
                next_endnote_pos = next_endnote.GetAnchorPos(1)
            else:
                self.hwp.hwp.HAction.Run("MoveTopLevelEnd")
                next_endnote_pos = self.hwp.hwp.GetPosBySet()

            self.hwp.hwp.SetPosBySet(cur_caret_pos)

            # 컬럼 끝 찾기
            if self.is_single_column:
                self.hwp.hwp.HAction.Run("MovePageEnd")
            else:
                self.hwp.hwp.HAction.Run("MoveColumnEnd")

            column_end_pos = self.hwp.hwp.GetPosBySet()
            self.hwp.hwp.SetPosBySet(cur_caret_pos)

            # 문제 끝 위치 결정
            if column_end_pos.Item("Para") < next_endnote_pos.Item("Para"):
                problem_end_pos = column_end_pos
                self.hwp.hwp.SetPosBySet(problem_end_pos)
                self.hwp.hwp.HAction.Run("MoveParaEnd")
            else:
                problem_end_pos = next_endnote_pos
                self.hwp.hwp.SetPosBySet(problem_end_pos)

                # [NEW] 수정: 윗줄(1번) → 윗윗줄(2번)로 변경
                self.hwp.hwp.HAction.Run("MovePrevParaEnd")
                self.hwp.hwp.HAction.Run("MovePrevParaEnd")  # 한 번 더 위로

            # 빈 문단 건너뛰기
            while self.hwp.hwp.GetPosBySet().Item("Pos") == 0:
                self.hwp.hwp.HAction.Run("MovePrevParaEnd")

            problem_end_pos = self.hwp.hwp.GetPosBySet()

            # 텍스트 선택
            self.hwp.hwp.SelectText(
                problem_begin_pos.Item("Para"), problem_begin_pos.Item("Pos"),
                problem_end_pos.Item("Para"), problem_end_pos.Item("Pos")
            )

            return True
        except Exception as e:
            self.log(f"문제 선택 오류: {e}")
            return False

    def _clear_work_tab(self):
        """작업 탭 내용 지우기"""
        try:
            self._select_all()
            self.hwp.hwp.HAction.Run("Delete")
            return True
        except Exception as e:
            self.log(f"작업 탭 삭제 오류: {e}")
            return False

    def _open_student_file(self, student_file):
        """학생 파일을 새 탭으로 열기 (수정됨)"""
        try:
            student_file = os.path.abspath(student_file)

            # 1단계: 빈 탭 생성 (FileNewTab은 잘 작동함)
            self.log(f"   [FILE] 새 탭 생성 중...")
            self.hwp.hwp.HAction.Run("FileNewTab")
            time.sleep(0.3)
            self.log(f"   [OK] 탭3 생성 완료")

            # 2단계: 현재 탭(방금 만든 빈 탭)에서 학생 파일 열기
            self.log(f"   📂 학생 파일 불러오는 중...")
            self.hwp.hwp.HAction.GetDefault("FileOpen", self.hwp.hwp.HParameterSet.HFileOpenSave.HSet)
            self.hwp.hwp.HParameterSet.HFileOpenSave.filename = student_file
            self.hwp.hwp.HParameterSet.HFileOpenSave.Format = "HWP"
            self.hwp.hwp.HParameterSet.HFileOpenSave.Attributes = 0

            result = self.hwp.hwp.HAction.Execute("FileOpen", self.hwp.hwp.HParameterSet.HFileOpenSave.HSet)

            if not result:
                raise Exception("파일 열기 실패")

            time.sleep(0.5)
            self.log(f"   [OK] 학생 파일 열기 완료")
            return True

        except Exception as e:
            self.log(f"[ERROR] 학생 파일 열기 실패: {e}")
            return False

    def _save_and_close(self):
        """저장 후 현재 탭 닫기 (개선됨)"""
        try:
            # 저장
            self.log(f"   [SAVE] 저장 중...")
            self.hwp.hwp.HAction.Run("FileSave")
            time.sleep(0.5)
            self.log(f"   [OK] 저장 완료")

            # 방법 1: 현재 활성 문서를 직접 닫기 (가장 확실한 방법)
            try:
                self.log(f"   🔒 탭 닫는 중...")

                # 현재 활성 문서 가져오기
                active_doc = self.hwp.hwp.XHwpDocuments.Active_XHwpDocument
                if active_doc:
                    active_doc.Close(False)  # False = 저장하지 않고 닫기 (이미 저장했으므로)
                    time.sleep(0.3)
                    self.log(f"   [OK] 탭 닫기 완료 (Active_XHwpDocument)")
                    return True
                else:
                    raise Exception("활성 문서를 찾을 수 없음")

            except Exception as e1:
                self.log(f"   [WARNING] Active_XHwpDocument 방법 실패: {e1}")

                # 방법 2: FileCloseTab 액션
                try:
                    self.hwp.hwp.HAction.Run("FileCloseTab")
                    time.sleep(0.3)
                    self.log(f"   [OK] 탭 닫기 완료 (FileCloseTab)")
                    return True
                except Exception as e2:
                    self.log(f"   [WARNING] FileCloseTab 실패: {e2}")

                    # 방법 3: FileClose 액션 (마지막 수단)
                    self.hwp.hwp.HAction.Run("FileClose")
                    time.sleep(0.3)
                    self.log(f"   [OK] 파일 닫기 완료 (FileClose)")
                    return True

        except Exception as e:
            self.log(f"[ERROR] 저장/닫기 오류: {e}")
            return False

    def _cleanup_files(self):
        """작업 파일 정리 (강화 버전 - 무조건 종료)"""
        self.log("   정리 작업 시작...")

        # 1단계: 열린 문서 확인 및 닫기
        try:
            doc_count = self.hwp.hwp.XHwpDocuments.Count
            self.log(f"   열려있는 문서: {doc_count}개")

            if doc_count > 0:
                for i in range(doc_count - 1, -1, -1):
                    try:
                        self.hwp.hwp.XHwpDocuments.Item(i).Close(False)
                        self.log(f"   문서 {i + 1} 닫기 완료")
                    except:
                        pass  # 오류 무시

                time.sleep(0.3)
        except Exception as e:
            self.log(f"   문서 닫기 단계 오류 (무시): {e}")

        # 2단계: 한글 프로그램 종료 시도
        try:
            self.log("   한글 종료 시도 중...")
            self.hwp.hwp.Quit()
            time.sleep(0.5)
            self.log("   한글 Quit() 호출 완료")
        except Exception as e:
            self.log(f"   Quit() 오류 (무시): {e}")

        # 3단계: 객체 정리 (강제)
        try:
            self.hwp.hwp = None
            self.hwp.is_initialized = False
            self.log("   객체 정리 완료")
        except:
            pass

        # 4단계: COM 해제 시도
        try:
            import pythoncom
            pythoncom.CoUninitialize()
            self.log("   COM 해제 완료")
        except:
            pass

        return True

    def _print_final_results(self, success, skip, fail, total, error_students):
        """최종 결과 출력"""
        self.log("\n" + "=" * 60)
        self.log("🎉 오답 문제 삽입 작업 완료!")
        self.log("=" * 60)
        self.log(f"[OK] 성공: {success}개")
        self.log(f" 건너뜀: {skip}개")
        self.log(f"[ERROR] 실패: {fail}개")
        self.log(f"[STAT] 전체: {total}개")

        if error_students:
            self.log(f"\n[WARNING] 실패한 학생 목록:")
            for student in error_students:
                self.log(f"   - {student}")


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    """직접 실행 테스트"""


    def print_log(message):
        print(message)


    def print_progress(current, total):
        print(f"진행률: {current}/{total} ({current / total * 100:.1f}%)")


    inserter = AnswerInserter(log_callback=print_log)

    try:
        result = inserter.insert_answers(
            excel_file="채점결과.xlsx",
            workbook_file="시험지.hwpx",
            student_folder="./출력파일",
            progress_callback=print_progress
        )

        print("\n최종 결과:")
        print(f"성공: {result['success']}")
        print(f"스킵: {result['skip']}")
        print(f"실패: {result['fail']}")

    except Exception as e:
        print(f"오류 발생: {e}")