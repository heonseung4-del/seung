"""
OpenCV 전처리 기능 테스트 스크립트
PDF 문제 인식 정확도 개선 검증
"""

import sys
import os

# 프로젝트 루트 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from new_killer.modules.auto_problem_splitter import AutoProblemSplitter
from new_killer.core.settings_manager import SettingsManager
from new_killer.utils.bbox_visualizer import BBoxVisualizer


def test_opencv_preprocessing(pdf_path: str, max_pages: int = 1):
    """
    OpenCV 전처리와 기존 방식 비교 테스트

    Args:
        pdf_path: 테스트할 PDF 파일 경로
        max_pages: 테스트할 최대 페이지 수
    """
    print("=" * 80)
    print("OpenCV 전처리 기능 테스트")
    print("=" * 80)

    # API 키 로드
    settings = SettingsManager()
    api_key = settings.get_api_key()

    if not api_key:
        print("[ERROR] API key not found. Please set it in settings.json")
        return

    if not os.path.exists(pdf_path):
        print(f"[ERROR] PDF file not found: {pdf_path}")
        print("\n사용법:")
        print(f"  python {os.path.basename(__file__)} <PDF_FILE_PATH>")
        return

    print(f"\n[INFO] Testing PDF: {os.path.basename(pdf_path)}")
    print(f"[INFO] Max pages: {max_pages}")

    # 테스트 1: 기존 방식 (AI 단독)
    print("\n" + "-" * 80)
    print("테스트 1: 기존 방식 (AI가 전체 페이지 분석)")
    print("-" * 80)

    splitter_old = AutoProblemSplitter(
        api_key,
        model_name="claude-opus-4-1-20250805",
        use_opencv_preprocess=False,
        debug_mode=False
    )

    import time
    start_time = time.time()
    problems_old = splitter_old.analyze_pdf_structure(pdf_path, max_pages=max_pages)
    time_old = time.time() - start_time

    print(f"\n[결과] 기존 방식:")
    print(f"  - 검출된 문제 수: {len(problems_old)}")
    print(f"  - 소요 시간: {time_old:.2f}초")
    for prob in problems_old:
        print(f"    • 문제 #{prob['problem_number']} (페이지 {prob['page'] + 1})")

    # 테스트 2: 새로운 방식 (OpenCV + AI)
    print("\n" + "-" * 80)
    print("테스트 2: 새로운 방식 (OpenCV 전처리 + AI 검증)")
    print("-" * 80)

    splitter_new = AutoProblemSplitter(
        api_key,
        model_name="claude-opus-4-1-20250805",
        use_opencv_preprocess=True,
        debug_mode=True  # 디버그 이미지 저장
    )

    start_time = time.time()
    problems_new = splitter_new.analyze_pdf_structure(pdf_path, max_pages=max_pages)
    time_new = time.time() - start_time

    print(f"\n[결과] 새로운 방식:")
    print(f"  - 검출된 문제 수: {len(problems_new)}")
    print(f"  - 소요 시간: {time_new:.2f}초")
    for prob in problems_new:
        conf = prob.get('confidence', 0.0)
        print(f"    • 문제 #{prob['problem_number']} (페이지 {prob['page'] + 1}, 신뢰도: {conf:.2f})")

    # 비교 결과
    print("\n" + "=" * 80)
    print("비교 결과")
    print("=" * 80)
    print(f"검출 수 차이: {len(problems_new) - len(problems_old)} (+{len(problems_new) - len(problems_old)}개)")
    print(f"속도 향상: {((time_old - time_new) / time_old * 100):.1f}%")

    if time_new < time_old:
        print(f"  ✓ 새로운 방식이 {time_old - time_new:.2f}초 더 빠름")
    else:
        print(f"  ✗ 기존 방식이 {time_new - time_old:.2f}초 더 빠름")

    # 검증 이미지 생성
    print("\n" + "-" * 80)
    print("검증 이미지 생성")
    print("-" * 80)

    visualizer = BBoxVisualizer()
    output_dir = os.path.join(os.path.dirname(pdf_path), "verification_opencv_test")
    os.makedirs(output_dir, exist_ok=True)

    # 기존 방식 검증 이미지
    visualizer.generate_verification_images(
        pdf_path,
        problems_old,
        output_dir,
        prefix="old_method"
    )
    print(f"[OK] 기존 방식 검증 이미지 저장: {output_dir}/old_method_*.png")

    # 새로운 방식 검증 이미지
    visualizer.generate_verification_images(
        pdf_path,
        problems_new,
        output_dir,
        prefix="new_method"
    )
    print(f"[OK] 새로운 방식 검증 이미지 저장: {output_dir}/new_method_*.png")

    # OpenCV 디버그 이미지 위치 안내
    debug_dir = os.path.join(os.path.dirname(pdf_path), "debug_opencv")
    if os.path.exists(debug_dir):
        print(f"[OK] OpenCV 디버그 이미지: {debug_dir}/")

    print("\n" + "=" * 80)
    print("테스트 완료!")
    print("=" * 80)
    print(f"\n검증 이미지를 확인하여 정확도를 비교하세요:")
    print(f"  폴더: {output_dir}/")
    print(f"  - old_method_*.png: 기존 방식 결과")
    print(f"  - new_method_*.png: OpenCV 전처리 결과 (더 정확할 것으로 예상)")


if __name__ == "__main__":
    # 테스트 PDF 경로
    if len(sys.argv) > 1:
        test_pdf_path = sys.argv[1]
    else:
        # 기본 테스트 경로
        test_pdf_path = r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_papers\test\test.pdf"

        # 다른 가능한 경로들
        possible_paths = [
            r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_bank",
            r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\killer\pdf"
        ]

        # 첫 번째로 발견된 PDF 사용
        for path in possible_paths:
            if os.path.exists(path):
                pdf_files = [f for f in os.listdir(path) if f.endswith('.pdf')]
                if pdf_files:
                    test_pdf_path = os.path.join(path, pdf_files[0])
                    break

    # 테스트 실행
    test_opencv_preprocessing(test_pdf_path, max_pages=1)
