"""
BBox Visualizer 테스트 스크립트

bbox_visualizer.py의 기능을 테스트합니다.
"""

import os
import sys
import io

# UTF-8 출력 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 모듈 경로 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.bbox_visualizer import BBoxVisualizer


def test_basic_functionality():
    """기본 기능 테스트"""
    print("=" * 60)
    print("BBox Visualizer 기본 기능 테스트")
    print("=" * 60)

    # 임시 테스트 데이터
    test_problem_structures = [
        {
            "problem_number": "1",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
            "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
            "has_diagram": True
        },
        {
            "problem_number": "2",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 450, "w": 500, "h": 250},
            "diagram_bboxes": [],
            "has_diagram": False
        },
        {
            "problem_number": "3",
            "page": 1,
            "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 400},
            "diagram_bboxes": [
                {"x": 50, "y": 150, "w": 200, "h": 150},
                {"x": 300, "y": 150, "w": 200, "h": 150}
            ],
            "has_diagram": True
        }
    ]

    print("\n테스트 데이터:")
    print(f"- 총 {len(test_problem_structures)}개 문제")
    print(f"- 페이지 0: 문제 1, 2")
    print(f"- 페이지 1: 문제 3 (그림 2개)")

    # Visualizer 초기화
    print("\n[1] BBoxVisualizer 초기화...")
    visualizer = BBoxVisualizer()
    print(f"    ✓ 출력 디렉토리: {visualizer.output_dir}")
    print(f"    ✓ 폰트: {visualizer.font}")

    # 실제 PDF가 있다면 테스트
    test_pdf_path = input("\n[2] 테스트할 PDF 파일 경로를 입력하세요 (없으면 Enter): ").strip()

    if test_pdf_path and os.path.exists(test_pdf_path):
        print(f"\n[3] PDF 파일 테스트: {test_pdf_path}")

        try:
            # PDF 페이지를 이미지로 변환 테스트
            print("    - PDF 페이지 0을 이미지로 변환 중...")
            img = visualizer.pdf_page_to_image(test_pdf_path, 0, zoom=2.0)
            print(f"    ✓ 이미지 크기: {img.size}")

            # 검증 이미지 생성 테스트
            print("    - 검증 이미지 생성 중...")
            image_path = visualizer.visualize_problem_structure(
                test_pdf_path,
                0,
                test_problem_structures,
                zoom=2.0
            )
            print(f"    ✓ 생성된 이미지: {image_path}")

            # 여러 페이지 테스트
            print("\n[4] 전체 페이지 검증 이미지 생성 중...")
            image_paths = visualizer.visualize_all_pages(
                test_pdf_path,
                test_problem_structures,
                zoom=2.0,
                max_pages=2
            )
            print(f"    ✓ 총 {len(image_paths)}개 이미지 생성됨")
            for path in image_paths:
                print(f"       - {os.path.basename(path)}")

            print("\n" + "=" * 60)
            print("테스트 성공! ✓")
            print(f"생성된 이미지 폴더: {visualizer.output_dir}")
            print("=" * 60)

        except Exception as e:
            print(f"\n[ERROR] 테스트 실패: {e}")
            import traceback
            traceback.print_exc()

    else:
        print("\n[INFO] PDF 파일이 제공되지 않아 기본 기능만 테스트했습니다.")
        print("       실제 PDF로 테스트하려면 PDF 파일 경로를 입력하세요.")


def test_json_parsing():
    """JSON bbox 파싱 테스트"""
    print("\n" + "=" * 60)
    print("JSON bbox 파싱 테스트")
    print("=" * 60)

    visualizer = BBoxVisualizer()

    # 테스트 케이스
    test_cases = [
        ('{"x": 50, "y": 100, "w": 500, "h": 300}', "JSON 문자열"),
        ({"x": 50, "y": 100, "w": 500, "h": 300}, "딕셔너리"),
        (None, "None"),
        ("", "빈 문자열"),
        ("invalid json", "잘못된 JSON")
    ]

    for bbox_input, description in test_cases:
        result = visualizer._parse_bbox(bbox_input)
        print(f"\n[{description}]")
        print(f"  입력: {bbox_input}")
        print(f"  결과: {result}")


def main():
    """메인 함수"""
    print("\n")
    print("=" * 60)
    print(" " * 15 + "BBox Visualizer 테스트")
    print("=" * 60)

    try:
        # 기본 기능 테스트
        test_basic_functionality()

        # JSON 파싱 테스트
        test_json_parsing()

    except KeyboardInterrupt:
        print("\n\n테스트 중단됨.")
    except Exception as e:
        print(f"\n\n예상치 못한 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
