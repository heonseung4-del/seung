"""
문제 0개 검출 긴급 디버깅 스크립트
왜 문제가 검출되지 않는지 단계별로 상세 분석
"""

import sys
import os

# 프로젝트 루트 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from new_killer.modules.opencv_preprocessor import OpenCVPreprocessor
from new_killer.modules.auto_problem_splitter import AutoProblemSplitter
from new_killer.core.settings_manager import SettingsManager
from PIL import Image
import fitz
import cv2
import numpy as np


def diagnose_zero_detection(pdf_path: str, page_num: int = 0):
    """
    문제 0개 검출 원인 진단

    Args:
        pdf_path: 문제의 PDF 파일 경로
        page_num: 확인할 페이지 번호 (0부터 시작)
    """
    print("=" * 80)
    print("문제 0개 검출 긴급 진단")
    print("=" * 80)

    if not os.path.exists(pdf_path):
        print(f"[ERROR] PDF file not found: {pdf_path}")
        return

    print(f"\n[INFO] PDF: {os.path.basename(pdf_path)}")
    print(f"[INFO] Page: {page_num + 1}")

    # PDF 열기
    doc = fitz.open(pdf_path)

    if page_num >= len(doc):
        print(f"[ERROR] Page {page_num + 1} does not exist. Total pages: {len(doc)}")
        doc.close()
        return

    # 페이지를 이미지로 변환
    page = doc[page_num]

    print("\n" + "=" * 80)
    print("Step 1: PDF 페이지 정보 확인")
    print("=" * 80)

    page_rect = page.rect
    print(f"페이지 크기: {page_rect.width} x {page_rect.height} pt")

    # 텍스트 추출 시도
    text = page.get_text()
    print(f"추출된 텍스트 길이: {len(text)} 문자")
    if len(text) > 0:
        print(f"텍스트 샘플: {text[:200]}...")
    else:
        print("[WARNING] 텍스트가 없습니다. 이미지 기반 PDF일 수 있습니다.")

    # 이미지 개수 확인
    images = page.get_images()
    print(f"페이지 내 이미지 개수: {len(images)}")

    # 여러 zoom 레벨로 테스트
    zoom_levels = [1.5, 2.0, 3.0]

    print("\n" + "=" * 80)
    print("Step 2: 다양한 해상도로 변환 테스트")
    print("=" * 80)

    best_zoom = None
    best_candidates = []

    for zoom in zoom_levels:
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        print(f"\n[TEST] Zoom {zoom}x -> 이미지 크기: {img.size[0]} x {img.size[1]} px")

        # OpenCV 전처리 테스트 (기본 파라미터)
        preprocessor = OpenCVPreprocessor(
            min_problem_area=10000,
            min_aspect_ratio=0.2,
            max_aspect_ratio=5.0,
            morph_kernel_h=(50, 3),
            morph_kernel_v=(3, 30),
            dilate_iterations=2
        )

        # 단계별 이미지 저장
        debug_dir = os.path.join(os.path.dirname(pdf_path), "debug_zero_detection",
                                 f"zoom_{zoom}_default")
        candidates = preprocessor.detect_problem_candidates(
            img,
            save_steps=True,
            output_dir=debug_dir
        )

        print(f"  -> 검출된 후보: {len(candidates)}개")
        if len(candidates) > 0:
            print(f"  -> 후보 영역 크기: {[c['area'] for c in candidates[:3]]}")
            if len(candidates) > best_candidates:
                best_zoom = zoom
                best_candidates = candidates

    doc.close()

    # 기본 파라미터로 검출 실패 시
    if len(best_candidates) == 0:
        print("\n" + "=" * 80)
        print("Step 3: 완화된 파라미터로 재시도")
        print("=" * 80)

        # 다시 열기
        doc = fitz.open(pdf_path)
        page = doc[page_num]

        # 가장 높은 해상도로
        mat = fitz.Matrix(3.0, 3.0)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        relaxed_params = [
            {
                "name": "최소 영역 대폭 감소",
                "min_problem_area": 3000,  # 10000 → 3000
                "min_aspect_ratio": 0.1,
                "max_aspect_ratio": 10.0,
                "morph_kernel_h": (50, 3),
                "morph_kernel_v": (3, 30),
                "dilate_iterations": 2
            },
            {
                "name": "모폴로지 커널 증가",
                "min_problem_area": 10000,
                "min_aspect_ratio": 0.2,
                "max_aspect_ratio": 5.0,
                "morph_kernel_h": (100, 5),  # 증가
                "morph_kernel_v": (5, 60),    # 증가
                "dilate_iterations": 3        # 증가
            },
            {
                "name": "초완화 모드 (모든 제약 제거)",
                "min_problem_area": 1000,
                "min_aspect_ratio": 0.05,
                "max_aspect_ratio": 20.0,
                "morph_kernel_h": (100, 5),
                "morph_kernel_v": (5, 60),
                "dilate_iterations": 4
            }
        ]

        for idx, params in enumerate(relaxed_params):
            print(f"\n[TEST {idx+1}] {params['name']}")
            param_name = params.pop("name")

            preprocessor = OpenCVPreprocessor(**params)

            debug_dir = os.path.join(os.path.dirname(pdf_path), "debug_zero_detection",
                                     f"relaxed_{idx+1}")
            candidates = preprocessor.detect_problem_candidates(
                img,
                save_steps=True,
                output_dir=debug_dir
            )

            print(f"  -> 검출된 후보: {len(candidates)}개")
            if len(candidates) > 0:
                print(f"  -> 후보 영역:")
                for i, c in enumerate(candidates[:5]):
                    bbox = c["bbox"]
                    print(f"      #{i+1}: x={bbox['x']}, y={bbox['y']}, "
                          f"w={bbox['w']}, h={bbox['h']}, area={c['area']}")

                if len(candidates) > len(best_candidates):
                    best_candidates = candidates
                    print(f"  ✓ 최고 결과 업데이트!")

        doc.close()

    # 최종 진단
    print("\n" + "=" * 80)
    print("진단 결과")
    print("=" * 80)

    if len(best_candidates) == 0:
        print("\n❌ 모든 파라미터로 시도했지만 후보 영역을 찾지 못했습니다.")
        print("\n가능한 원인:")
        print("1. PDF가 완전히 빈 페이지이거나 텍스트가 없음")
        print("2. PDF가 특수한 형식으로 인코딩됨 (암호화, 보호 등)")
        print("3. 스캔 품질이 극도로 낮음")
        print("4. 텍스트가 이미지로 내장되어 있고 대비가 매우 낮음")
        print("\n권장 조치:")
        print("- PDF를 이미지로 변환 후 육안으로 확인")
        print("- 다른 PDF 뷰어에서 열어보기")
        print("- PDF 재생성 고려")

    else:
        print(f"\n✓ 총 {len(best_candidates)}개 후보 영역 검출!")
        print(f"\n검출된 후보 영역:")
        for i, c in enumerate(best_candidates):
            bbox = c["bbox"]
            print(f"  #{i+1}: x={bbox['x']}, y={bbox['y']}, "
                  f"w={bbox['w']}, h={bbox['h']}, area={c['area']:,}")

        print(f"\n다음 단계:")
        print("1. debug_zero_detection/ 폴더에서 단계별 이미지 확인")
        print("2. 가장 많은 후보를 검출한 파라미터 확인")
        print("3. 해당 파라미터를 opencv_preprocessor.py에 적용")

        # AI 검증 테스트
        print("\n" + "=" * 80)
        print("Step 4: AI 검증 테스트 (첫 3개 후보)")
        print("=" * 80)

        settings = SettingsManager()
        api_key = settings.get_api_key()

        if api_key and len(best_candidates) > 0:
            print("\n[INFO] AI로 후보 영역 검증 중...")

            # 다시 이미지 로드
            doc = fitz.open(pdf_path)
            page = doc[page_num]
            mat = fitz.Matrix(best_zoom or 3.0, best_zoom or 3.0)
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            splitter = AutoProblemSplitter(
                api_key,
                use_opencv_preprocess=False  # AI만 사용
            )

            preprocessor = OpenCVPreprocessor()

            for idx, candidate in enumerate(best_candidates[:3]):
                print(f"\n[AI TEST] 후보 #{idx+1}")

                # ROI 추출
                roi = preprocessor.extract_roi(img, candidate["bbox"], padding=20)
                print(f"  ROI 크기: {roi.size}")

                # AI 검증
                result = splitter._ai_verify_single_candidate(roi, idx+1, candidate["bbox"])

                is_problem = result.get("is_problem", False)
                problem_num = result.get("problem_number", "?")
                confidence = result.get("confidence", 0.0)

                print(f"  AI 판단: {'✓ 문제' if is_problem else '✗ 문제 아님'}")
                print(f"  문제 번호: {problem_num}")
                print(f"  신뢰도: {confidence}")

                if not is_problem:
                    print(f"  ⚠️  AI가 이 영역을 문제로 인식하지 못했습니다.")

            doc.close()

        else:
            print("[SKIP] API 키가 없어 AI 검증을 건너뜁니다.")

    # 디버그 폴더 안내
    print("\n" + "=" * 80)
    print("디버그 이미지 저장 위치")
    print("=" * 80)
    debug_root = os.path.join(os.path.dirname(pdf_path), "debug_zero_detection")
    print(f"\n📁 {debug_root}/")
    print("   ├─ zoom_1.5_default/")
    print("   ├─ zoom_2.0_default/")
    print("   ├─ zoom_3.0_default/")
    print("   ├─ relaxed_1/")
    print("   ├─ relaxed_2/")
    print("   └─ relaxed_3/")
    print("\n각 폴더에 7단계 처리 이미지가 저장되어 있습니다.")
    print("7_candidates_final.png를 확인하여 검출 결과를 확인하세요.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python debug_zero_detection.py <PDF_FILE_PATH> [PAGE_NUM]")
        print("\n예시:")
        print("  python debug_zero_detection.py 문제.pdf 1")
        sys.exit(1)

    pdf_file = sys.argv[1]
    page = int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 0

    diagnose_zero_detection(pdf_file, page)
