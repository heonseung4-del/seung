"""
OpenDataLoader-PDF 통합 테스트 스크립트
"""

import os
import sys

# 경로 설정
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from new_killer.utils.pdf_structure_extractor import get_extractor
from new_killer.core.settings_manager import SettingsManager


def test_java_availability():
    """Java 설치 확인 테스트"""
    print("=" * 60)
    print("1. Java 설치 확인")
    print("=" * 60)

    import subprocess
    try:
        result = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print("[OK] Java is installed")
            # stderr에 버전 정보가 출력됨
            print(result.stderr.split('\n')[0])
            return True
        else:
            print("[FAIL] Java command failed")
            return False
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        print(f"[FAIL] Java not found: {e}")
        print("\nJava 11+ 설치 필요:")
        print("https://www.oracle.com/java/technologies/downloads/")
        return False


def test_opendataloader_package():
    """OpenDataLoader-PDF 패키지 설치 확인"""
    print("\n" + "=" * 60)
    print("2. OpenDataLoader-PDF 패키지 확인")
    print("=" * 60)

    try:
        import opendataloader_pdf
        print("[OK] opendataloader-pdf package is installed")
        print(f"    Version: {getattr(opendataloader_pdf, '__version__', 'unknown')}")
        return True
    except ImportError:
        print("[FAIL] opendataloader-pdf not installed")
        print("\n설치 명령:")
        print("pip install opendataloader-pdf")
        return False


def test_structure_extractor():
    """PDF 구조 추출기 테스트"""
    print("\n" + "=" * 60)
    print("3. PDF 구조 추출기 테스트")
    print("=" * 60)

    extractor = get_extractor()

    available, msg = extractor.is_available()
    print(f"사용 가능: {available}")
    print(f"메시지: {msg}")

    if not available:
        print("\n[FAIL] PDF Structure Extractor not available")
        return False

    print("[OK] PDF Structure Extractor is ready")
    return True


def test_with_sample_pdf():
    """샘플 PDF로 실제 구조 추출 테스트"""
    print("\n" + "=" * 60)
    print("4. 샘플 PDF 구조 추출 테스트")
    print("=" * 60)

    # 테스트 PDF 경로 찾기
    test_pdf_candidates = [
        r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_papers\test\고1 test\고1 함수 part4 함수 종합.pdf",
        r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_bank\*.pdf",
    ]

    test_pdf = None
    for candidate in test_pdf_candidates:
        if "*" in candidate:
            # 와일드카드 처리
            import glob
            matches = glob.glob(candidate)
            if matches:
                test_pdf = matches[0]
                break
        elif os.path.exists(candidate):
            test_pdf = candidate
            break

    if not test_pdf:
        print("[SKIP] No test PDF found. Provide a PDF path to test.")
        print("테스트할 PDF를 다음 위치에 배치하세요:")
        for c in test_pdf_candidates:
            print(f"  - {c}")
        return None

    print(f"[INFO] Testing with: {os.path.basename(test_pdf)}")

    extractor = get_extractor()
    result = extractor.extract_structure(test_pdf, page_num=0)

    if not result.get("success"):
        print(f"[FAIL] Structure extraction failed: {result.get('error', 'Unknown')}")
        return False

    print(f"[OK] Structure extracted successfully")
    print(f"  - Headings: {len(result.get('headings', []))}")
    print(f"  - Paragraphs: {len(result.get('paragraphs', []))}")
    print(f"  - Tables: {len(result.get('tables', []))}")

    # 제목 출력
    headings = result.get("headings", [])
    if headings:
        print(f"\n  제목 목록 (최대 5개):")
        for h in headings[:5]:
            print(f"    - Level {h['level']}: {h['text'][:30]}...")

    # 문제 경계 추정
    page_height = 1500  # 임시 높이
    boundaries = extractor.find_problem_boundaries(result, page_height)

    if boundaries:
        print(f"\n  문제 경계 추정 ({len(boundaries)}개):")
        for b in boundaries[:5]:
            print(f"    - {b['problem_number']}: Y={b['start_y']}~{b['end_y']}")
    else:
        print(f"\n  [INFO] No problem boundaries detected (no problem-like headings)")

    # 구조 힌트 생성
    hint = extractor.create_structure_hint(result, 0)
    if hint:
        print(f"\n  생성된 구조 힌트:")
        print(hint)

    return True


def test_integration_with_splitter():
    """AutoProblemSplitter와 통합 테스트"""
    print("\n" + "=" * 60)
    print("5. AutoProblemSplitter 통합 테스트")
    print("=" * 60)

    # API 키 확인
    settings = SettingsManager()
    api_key = settings.get_api_key()

    if not api_key:
        print("[SKIP] No API key found in settings.json")
        print("API 키를 설정하면 전체 통합 테스트를 실행할 수 있습니다.")
        return None

    print("[OK] API key found")

    # AutoProblemSplitter 초기화 테스트
    from new_killer.modules.auto_problem_splitter import AutoProblemSplitter

    try:
        splitter = AutoProblemSplitter(
            api_key,
            model_name="claude-opus-4-1-20250805",
            use_opencv_preprocess=True,
            use_opendataloader=True  # OpenDataLoader 활성화
        )
        print("[OK] AutoProblemSplitter initialized with OpenDataLoader support")

        # use_opendataloader 상태 확인
        if hasattr(splitter, 'use_opendataloader'):
            print(f"  - use_opendataloader: {splitter.use_opendataloader}")
        if hasattr(splitter, 'structure_extractor'):
            print(f"  - structure_extractor: {splitter.structure_extractor}")

        return True

    except Exception as e:
        print(f"[FAIL] AutoProblemSplitter initialization failed: {e}")
        return False


def main():
    """전체 테스트 실행"""
    print("\n")
    print("=" * 60)
    print("  OpenDataLoader-PDF Integration Test")
    print("=" * 60)
    print()

    results = {}

    # 1. Java 확인
    results["java"] = test_java_availability()

    # 2. OpenDataLoader 패키지 확인
    results["package"] = test_opendataloader_package()

    # 3. 구조 추출기 확인
    if results["java"] and results["package"]:
        results["extractor"] = test_structure_extractor()
    else:
        print("\n[SKIP] 3. PDF 구조 추출기 테스트 (선행 조건 미충족)")
        results["extractor"] = None

    # 4. 샘플 PDF 테스트
    if results["extractor"]:
        results["sample_pdf"] = test_with_sample_pdf()
    else:
        print("\n[SKIP] 4. 샘플 PDF 구조 추출 테스트 (선행 조건 미충족)")
        results["sample_pdf"] = None

    # 5. Splitter 통합 테스트
    if results["extractor"]:
        results["integration"] = test_integration_with_splitter()
    else:
        print("\n[SKIP] 5. AutoProblemSplitter 통합 테스트 (선행 조건 미충족)")
        results["integration"] = None

    # 결과 요약
    print("\n")
    print("=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)

    for test_name, result in results.items():
        if result is True:
            status = "[OK]   "
        elif result is False:
            status = "[FAIL] "
        else:
            status = "[SKIP] "
        print(f"{status} {test_name}")

    # 전체 상태
    print()
    if all(r in [True, None] for r in results.values()):
        print("[OK] 모든 테스트 통과 또는 스킵")
        print("\n다음 단계:")
        print("1. Java가 없다면 설치: https://www.oracle.com/java/technologies/downloads/")
        print("2. problem_bank_launcher.py 실행하여 실제 PDF 테스트")
        print("3. 문제 경계 인식 정확도 향상 확인")
    else:
        print("[FAIL] 일부 테스트 실패")
        print("\n실패한 항목을 확인하고 수정하세요.")


if __name__ == "__main__":
    main()
