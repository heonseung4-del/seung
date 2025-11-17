# modules/template_creator.py
"""
오답노트 파일 생성 모듈 (개선 버전)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.hwp_controller import HwpController
from common.excel_reader import ExcelReader
import shutil
import os
import time


class TemplateCreator:
    """오답노트 파일 생성 클래스"""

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

    def create_answer_notes(self, excel_file, sample_file, output_folder,
                            find_text="000", progress_callback=None):
        """
        오답노트 파일 생성

        Parameters:
        -----------
        excel_file : str
            엑셀 파일 경로 (A열에 학생 이름)
        sample_file : str
            Sample 한글 파일 경로
        output_folder : str
            출력 폴더 경로
        find_text : str
            찾을 텍스트 (기본값: "000")
        progress_callback : function, optional
            진행률 콜백 함수 (current, total)

        Returns:
        --------
        dict : {
            'success': int,      # 성공 개수
            'skip': int,         # 스킵 개수
            'fail': int,         # 실패 개수
            'total': int,        # 전체 개수
            'error_students': list  # 실패한 학생 목록
        }
        """

        error_students = []

        try:
            self.log("=" * 60)
            self.log("[NOTE] 오답노트 파일 생성 시작")
            self.log("=" * 60)

            # 1. 입력 검증
            self._validate_inputs(sample_file, excel_file, output_folder)

            # 2. 출력 폴더 생성
            os.makedirs(output_folder, exist_ok=True)
            self.log(f"[OK] 출력 폴더: {output_folder}")

            # 3. 엑셀에서 학생 이름 읽기 (A열)
            self.log("\n[READ] 엑셀 파일 읽기 중...")
            students = self._read_student_names(excel_file)

            self.log(f"[OK] {len(students)}명의 학생 발견")
            if len(students) <= 10:
                self.log(f"   학생 목록: {', '.join(students)}")
            else:
                self.log(f"   학생 목록: {', '.join(students[:10])} ... (외 {len(students) - 10}명)")

            # 4. 한글 초기화
            self.log("\n🖥 한글 프로그램 초기화 중...")
            self.hwp = HwpController()
            self.hwp.initialize()
            self.hwp.show_window(False)  # 창 숨김
            self.log("[OK] 한글 프로그램 실행 완료 (백그라운드 모드)")

            # 5. 학생별 처리
            self.log("\n" + "=" * 60)
            self.log("[START] 파일 생성 시작!\n")

            success_count = 0
            skip_count = 0
            fail_count = 0

            for idx, student_name in enumerate(students, 1):
                try:
                    self.log(f"\n{'=' * 50}")
                    self.log(f"[FILE] [{idx}/{len(students)}] {student_name} 처리 시작...")

                    # 진행률 콜백
                    if progress_callback:
                        progress_callback(idx, len(students))

                    # 파일 생성 (1~6단계 실행)
                    result = self._process_single_student(
                        student_name, sample_file, output_folder, find_text
                    )

                    if result == "success":
                        success_count += 1
                        self.log(f"[OK] {student_name} 처리 완료!")
                    elif result == "skip":
                        skip_count += 1
                        self.log(f" 파일이 이미 존재합니다. 스킵")
                    else:
                        fail_count += 1
                        error_students.append(student_name)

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

            # 6. 최종 결과
            self._print_final_results(success_count, skip_count, fail_count,
                                      len(students), output_folder, error_students)

            return {
                'success': success_count,
                'skip': skip_count,
                'fail': fail_count,
                'total': len(students),
                'error_students': error_students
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

    def _validate_inputs(self, sample_file, excel_file, output_folder):
        """입력 파일 검증"""
        if not os.path.exists(sample_file):
            raise FileNotFoundError(f"Sample 파일이 없습니다: {sample_file}")

        if not os.path.exists(excel_file):
            raise FileNotFoundError(f"엑셀 파일이 없습니다: {excel_file}")

        if not sample_file.lower().endswith(('.hwp', '.hwpx')):
            raise ValueError("Sample 파일은 .hwp 또는 .hwpx 형식이어야 합니다")

    def _read_student_names(self, excel_file):
        """엑셀 A열에서 학생 이름 읽기"""
        with ExcelReader(excel_file) as reader:
            # A열(column=0)에서 2행부터 읽기
            students = reader.get_student_names(
                column=0,  # A열 (0-based index)
                start_row=2,
                skip_empty=True,
                remove_duplicates=True
            )

        if not students:
            raise ValueError("학생 데이터가 없습니다!")

        return students

    def _process_single_student(self, student_name, sample_file, output_folder, find_text):
        """
        단일 학생 파일 처리 (1~6단계)

        1. Sample 파일 복사
        2. 파일 열기
        3. 텍스트 치환 (000 → 학생이름)
        4. Alt+PageDown 실행
        5. 한 줄 아래로 이동
        6. 저장 및 닫기
        """
        # 파일명 생성 (예: 이헌승 오답노트.hwpx)
        filename = f"{student_name} 오답노트.hwpx"
        target_file = os.path.join(output_folder, filename)

        # 이미 존재하면 스킵
        if os.path.exists(target_file):
            return "skip"

        try:
            # 1. Sample 파일 복사
            shutil.copy2(sample_file, target_file)
            self.log(f"  [OK] 1단계: 파일 생성 ({filename})")

            # 2. 파일 열기
            self.hwp.open_file(target_file)
            time.sleep(0.2)
            self.log(f"  [OK] 2단계: 파일 열기 완료")

            # 3. 텍스트 치환 (000 → 학생이름)
            self.hwp.replace_text(find_text, student_name)
            time.sleep(0.5)
            self.log(f"  [OK] 3단계: '{find_text}' → '{student_name}' 치환 완료")

            # 4. Alt+PageDown 실행 (다음 페이지로 이동)
            try:
                # 문서 맨 앞으로 이동
                self.hwp.hwp.HAction.Run("MoveDocBegin")
                time.sleep(0.2)

                # PageDown (Alt 없이)
                self.hwp.hwp.HAction.Run("MovePageDown")
                time.sleep(0.3)
                self.log(f"  [OK] 4단계: PageDown 실행 완료")
            except Exception as e:
                self.log(f"  [WARNING] 4단계: PageDown 실행 실패 - {e}")

            # 5. 한 줄 아래로 이동
            try:
                self.hwp.hwp.HAction.Run("MoveDown")
                time.sleep(0.1)
                self.log(f"  [OK] 5단계: 한 줄 아래로 이동 완료")
            except:
                self.log(f"  [WARNING] 5단계: 한 줄 이동 실패 (무시)")

            # 6. 저장 및 닫기
            self.hwp.save()
            time.sleep(0.2)
            self.log(f"  [OK] 6단계: 저장 완료")

            self.hwp.close_file()
            time.sleep(0.2)
            self.log(f"  [OK] 6단계: 파일 닫기 완료")

            return "success"

        except Exception as e:
            # 오류 시 파일 삭제
            try:
                if os.path.exists(target_file):
                    os.remove(target_file)
            except:
                pass

            raise Exception(f"처리 실패: {e}")

    def _print_final_results(self, success, skip, fail, total, output_folder, error_students):
        """최종 결과 출력"""
        self.log("\n" + "=" * 60)
        self.log("🎉 모든 작업이 완료되었습니다!")
        self.log("=" * 60)
        self.log(f"[OK] 성공: {success}개")
        self.log(f" 건너뜀: {skip}개")
        self.log(f"[ERROR] 실패: {fail}개")
        self.log(f"[STAT] 전체: {total}개")

        if error_students:
            self.log(f"\n[WARNING] 실패한 학생 목록:")
            for student in error_students:
                self.log(f"   - {student}")

        self.log(f"\n[FOLDER] 저장 위치: {output_folder}")


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    """직접 실행 테스트"""


    # 로그 출력 함수
    def print_log(message):
        print(message)


    # 진행률 출력 함수
    def print_progress(current, total):
        print(f"진행률: {current}/{total} ({current / total * 100:.1f}%)")


    # 모듈 생성
    creator = TemplateCreator(log_callback=print_log)

    # 실행
    try:
        result = creator.create_answer_notes(
            excel_file="학생명단.xlsx",
            sample_file="sample_오답노트.hwpx",
            output_folder="./출력파일",
            find_text="000",
            progress_callback=print_progress
        )

        print("\n" + "=" * 60)
        print("최종 결과:")
        print(f"성공: {result['success']}")
        print(f"스킵: {result['skip']}")
        print(f"실패: {result['fail']}")
        print(f"전체: {result['total']}")

        if result['error_students']:
            print(f"\n실패한 학생: {', '.join(result['error_students'])}")

    except Exception as e:
        print(f"오류 발생: {e}")