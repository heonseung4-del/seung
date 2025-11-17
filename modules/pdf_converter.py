# modules/pdf_converter.py
"""
한글 파일 PDF 변환 모듈 (5단계)
폴더 내 모든 한글 파일을 PDF로 일괄 변환
"""

import sys
from pathlib import Path
import time
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from common.hwp_controller import HwpController


class PdfConverter:
    """PDF 변환 클래스"""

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

    def convert_to_pdf(self, input_folder, output_folder=None, progress_callback=None):
        """
        폴더 내 모든 한글 파일을 PDF로 변환

        Parameters:
        -----------
        input_folder : str
            한글 파일들이 있는 폴더
        output_folder : str, optional
            PDF 저장 폴더 (기본값: input_folder/PDF)
        progress_callback : function, optional
            진행률 콜백 함수 (current, total)

        Returns:
        --------
        dict : {
            'success': int,
            'skip': int,
            'fail': int,
            'total': int,
            'error_files': list,
            'pdf_folder': str
        }
        """

        error_files = []

        try:
            self.log("=" * 60)
            self.log("[FILE] 한글 → PDF 변환 시작")
            self.log("=" * 60)

            # 1. 출력 폴더 설정
            if output_folder is None:
                output_folder = os.path.join(input_folder, "PDF")

            os.makedirs(output_folder, exist_ok=True)
            self.log(f"[OK] 출력 폴더: {output_folder}")

            # 2. 한글 파일 목록 가져오기
            hwp_files = self._get_hwp_files(input_folder)

            if not hwp_files:
                raise ValueError(f"폴더에 한글 파일이 없습니다: {input_folder}")

            self.log(f"[OK] {len(hwp_files)}개 파일 발견")
            self.log(f"[FOLDER] 입력 폴더: {input_folder}\n")

            # 3. 한글 초기화
            self.log("🖥 한글 프로그램 초기화 중...")
            self.hwp = HwpController()
            self.hwp.initialize()
            self.hwp.show_window(False)

            # 보안 경고 메시지 비활성화
            try:
                self.hwp.hwp.SetMessageBoxMode(0x00010001)
            except:
                pass

            self.log("[OK] 한글 프로그램 실행 완료 (백그라운드 모드)")

            # 4. 파일별 변환
            self.log("\n" + "=" * 60)
            self.log("[START] PDF 변환 시작!\n")

            success_count = 0
            skip_count = 0
            fail_count = 0

            for idx, hwp_path in enumerate(hwp_files, 1):
                try:
                    filename = os.path.basename(hwp_path)
                    self.log(f"\n{'=' * 50}")
                    self.log(f"[FILE] [{idx}/{len(hwp_files)}] {filename}")
                    self.log("=" * 50)

                    # 진행률 콜백
                    if progress_callback:
                        progress_callback(idx, len(hwp_files))

                    # PDF 파일 경로
                    pdf_filename = os.path.splitext(filename)[0] + ".pdf"
                    pdf_path = os.path.join(output_folder, pdf_filename)

                    # 이미 존재하면 스킵
                    if os.path.exists(pdf_path):
                        self.log(f" PDF 파일이 이미 존재합니다. 스킵!")
                        skip_count += 1
                        continue

                    # 파일 변환
                    result = self._convert_single_file(hwp_path, pdf_path)

                    if result == "success":
                        success_count += 1
                        self.log(f"[OK] {filename} → PDF 변환 완료!")
                    elif result == "skip":
                        skip_count += 1
                    else:
                        fail_count += 1
                        error_files.append(filename)

                except Exception as e:
                    self.log(f"[ERROR] 파일 처리 실패: {e}")
                    fail_count += 1
                    error_files.append(os.path.basename(hwp_path))

            # 5. 최종 결과 출력
            self._print_final_results(success_count, skip_count, fail_count,
                                      len(hwp_files), output_folder, error_files)

            return {
                'success': success_count,
                'skip': skip_count,
                'fail': fail_count,
                'total': len(hwp_files),
                'error_files': error_files,
                'pdf_folder': output_folder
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

    def _get_hwp_files(self, folder):
        """폴더 내 모든 한글 파일 경로 가져오기"""
        hwp_files = []

        for filename in os.listdir(folder):
            if filename.lower().endswith(('.hwp', '.hwpx')):
                file_path = os.path.join(folder, filename)
                hwp_files.append(file_path)

        return sorted(hwp_files)

    def _convert_single_file(self, hwp_path, pdf_path):
        """
        단일 한글 파일을 PDF로 변환

        Parameters:
        -----------
        hwp_path : str
            한글 파일 경로
        pdf_path : str
            PDF 저장 경로

        Returns:
        --------
        str : "success", "skip", "fail"
        """
        try:
            # 보안 메시지 비활성화
            try:
                self.hwp.hwp.SetMessageBoxMode(0x00010001)
            except:
                pass

            # 1. 한글 파일 열기
            if not self.hwp.open_file(hwp_path):
                self.log(f"  [ERROR] 파일 열기 실패")
                return "fail"

            time.sleep(0.3)
            self.log(f"  [OK] 파일 열기 완료")

            # 2. PDF로 저장
            # HAction을 사용한 방법 (보안 경고 최소화)
            try:
                # 절대 경로로 변환
                pdf_path_abs = os.path.abspath(pdf_path)

                # PDF 저장 액션 실행
                self.hwp.hwp.HAction.GetDefault("FileSaveAsPdf", self.hwp.hwp.HParameterSet.HFileOpenSave.HSet)
                self.hwp.hwp.HParameterSet.HFileOpenSave.filename = pdf_path_abs
                self.hwp.hwp.HParameterSet.HFileOpenSave.Format = "PDF"
                self.hwp.hwp.HParameterSet.HFileOpenSave.Attributes = 0

                result = self.hwp.hwp.HAction.Execute("FileSaveAsPdf", self.hwp.hwp.HParameterSet.HFileOpenSave.HSet)

                if result:
                    self.log(f"  [OK] PDF 저장 완료 (HAction)")
                else:
                    # 실패 시 대체 방법 시도
                    raise Exception("HAction 방법 실패")

            except Exception as e1:
                try:
                    # 방법 2: SaveAsPDF 메서드
                    self.hwp.hwp.SaveAsPDF(pdf_path)
                    self.log(f"  [OK] PDF 저장 완료 (SaveAsPDF)")
                except Exception as e2:
                    try:
                        # 방법 3: SaveAs 메서드
                        self.hwp.hwp.SaveAs(pdf_path, "PDF")
                        self.log(f"  [OK] PDF 저장 완료 (SaveAs)")
                    except Exception as e3:
                        self.log(f"  [ERROR] 모든 PDF 저장 방법 실패")
                        self.log(f"      방법1: {e1}")
                        self.log(f"      방법2: {e2}")
                        self.log(f"      방법3: {e3}")
                        return "fail"

            time.sleep(0.3)

            # 3. 파일 닫기
            self.hwp.close_file()
            time.sleep(0.2)

            # 4. PDF 파일 생성 확인
            if os.path.exists(pdf_path):
                return "success"
            else:
                self.log(f"  [ERROR] PDF 파일이 생성되지 않았습니다")
                return "fail"

        except Exception as e:
            self.log(f"  [ERROR] 변환 실패: {e}")

            # 파일 닫기 시도
            try:
                self.hwp.close_file()
            except:
                pass

            return "fail"

    def _print_final_results(self, success, skip, fail, total, output_folder, error_files):
        """최종 결과 출력"""
        self.log("\n" + "=" * 60)
        self.log("[STAT] 최종 결과")
        self.log("=" * 60)
        self.log(f"[OK] 성공: {success}개")
        self.log(f" 스킵: {skip}개")
        self.log(f"[ERROR] 실패: {fail}개")
        self.log(f"[NOTE] 전체: {total}개")
        self.log(f"[FOLDER] 저장 위치: {output_folder}")

        if error_files:
            self.log("\n[WARNING] 실패한 파일 목록:")
            for filename in error_files:
                self.log(f"  - {filename}")

        self.log("\n" + "=" * 60)
        if fail == 0:
            self.log("🎉 모든 파일 변환 완료!")
        else:
            self.log("[WARNING] 일부 파일 변환 실패. 위 목록을 확인하세요.")
        self.log("=" * 60)


# 테스트 코드
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("사용법: python pdf_converter.py <한글파일폴더>")
        sys.exit(1)

    input_folder = sys.argv[1]

    converter = PdfConverter()
    result = converter.convert_to_pdf(input_folder)

    print(f"\n변환 결과: {result}")