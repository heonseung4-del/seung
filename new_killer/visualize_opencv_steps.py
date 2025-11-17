"""
OpenCV 처리 단계 시각화 스크립트
PDF 문제 인식 시 OpenCV가 어떻게 처리하는지 각 단계를 확인
"""

import sys
import os

# 프로젝트 루트 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from new_killer.modules.auto_problem_splitter import AutoProblemSplitter
from new_killer.core.settings_manager import SettingsManager
import webbrowser


def visualize_opencv_processing(pdf_path: str, page_num: int = 0):
    """
    OpenCV 처리 단계별 이미지를 생성하고 HTML로 정리하여 확인

    Args:
        pdf_path: 테스트할 PDF 파일 경로
        page_num: 확인할 페이지 번호 (0부터 시작)
    """
    print("=" * 80)
    print("OpenCV 처리 단계 시각화")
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
        print(f"  python {os.path.basename(__file__)} <PDF_FILE_PATH> [PAGE_NUM]")
        return

    print(f"\n[INFO] PDF: {os.path.basename(pdf_path)}")
    print(f"[INFO] Page: {page_num + 1}")
    print(f"[INFO] Debug mode: ON (단계별 이미지 저장)")

    # AutoProblemSplitter 초기화 (디버그 모드)
    splitter = AutoProblemSplitter(
        api_key,
        model_name="claude-opus-4-1-20250805",
        use_opencv_preprocess=True,
        debug_mode=True  # ← 단계별 이미지 저장
    )

    print(f"\n[INFO] Analyzing page {page_num + 1}...")

    # PDF 분석 (단일 페이지만)
    import fitz
    doc = fitz.open(pdf_path)

    if page_num >= len(doc):
        print(f"[ERROR] Page {page_num + 1} does not exist. Total pages: {len(doc)}")
        doc.close()
        return

    page = doc[page_num]
    page_image = splitter._page_to_image(page, zoom=1.5)

    # OpenCV 분석 실행 (디버그 모드로 단계별 이미지 자동 저장)
    problems = splitter._analyze_with_opencv(page_image, page_num, pdf_path)

    doc.close()

    print(f"\n[OK] Detected {len(problems)} problems on page {page_num + 1}")
    for prob in problems:
        print(f"  - Problem #{prob['problem_number']} (confidence: {prob.get('confidence', 0):.2f})")

    # 단계별 이미지가 저장된 경로
    steps_dir = os.path.join(os.path.dirname(pdf_path), "debug_opencv", f"page_{page_num + 1}_steps")

    if not os.path.exists(steps_dir):
        print(f"\n[WARNING] Steps directory not found: {steps_dir}")
        return

    # 단계별 이미지 목록
    step_files = sorted([f for f in os.listdir(steps_dir) if f.endswith('.png')])

    if not step_files:
        print(f"\n[WARNING] No step images found in: {steps_dir}")
        return

    print(f"\n[OK] Found {len(step_files)} processing steps")

    # HTML 리포트 생성
    html_path = os.path.join(steps_dir, "visualization.html")
    generate_html_report(steps_dir, step_files, html_path, page_num + 1, os.path.basename(pdf_path))

    print(f"\n[OK] HTML report generated: {html_path}")
    print(f"[INFO] Opening in browser...")

    # 브라우저에서 열기
    webbrowser.open(f"file:///{os.path.abspath(html_path)}")

    print("\n" + "=" * 80)
    print("시각화 완료!")
    print("=" * 80)
    print(f"\n단계별 이미지:")
    for step_file in step_files:
        print(f"  - {step_file}")
    print(f"\n📁 폴더: {steps_dir}")
    print(f"🌐 HTML: {html_path}")


def generate_html_report(steps_dir: str, step_files: list, output_path: str,
                        page_num: int, pdf_name: str):
    """
    처리 단계별 이미지를 정리한 HTML 리포트 생성

    Args:
        steps_dir: 단계 이미지가 저장된 폴더
        step_files: 단계 이미지 파일명 리스트
        output_path: HTML 저장 경로
        page_num: 페이지 번호
        pdf_name: PDF 파일명
    """
    # 단계별 설명
    step_descriptions = {
        "1_original": "원본 이미지 - PDF에서 추출한 페이지 이미지",
        "2_grayscale": "그레이스케일 변환 - 색상 정보 제거, 흑백으로 변환",
        "3_binary": "이진화 (Otsu) - 텍스트 영역을 검은색으로, 배경을 흰색으로 분리",
        "4_dilated_horizontal": "수평 팽창 - 가까운 글자들을 하나로 연결 (단어 → 문장)",
        "5_dilated_vertical": "수직 팽창 - 줄들을 하나로 연결 (문장 → 문제 단위)",
        "6_contours": "윤곽선 검출 - 연결된 영역의 경계선 찾기",
        "7_candidates_final": "최종 후보 영역 - 필터링된 문제 후보 영역 (크기, 종횡비, 위치 필터 적용)"
    }

    html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>OpenCV 처리 단계 시각화 - Page {page_num}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #0066cc;
            padding-bottom: 10px;
        }}
        .info {{
            background-color: #e7f3ff;
            padding: 15px;
            border-left: 4px solid #0066cc;
            margin: 20px 0;
        }}
        .step {{
            margin: 30px 0;
            padding: 20px;
            background-color: #fafafa;
            border-radius: 8px;
        }}
        .step-title {{
            font-size: 1.3em;
            font-weight: bold;
            color: #0066cc;
            margin-bottom: 10px;
        }}
        .step-description {{
            color: #666;
            margin-bottom: 15px;
            line-height: 1.6;
        }}
        .step-image {{
            width: 100%;
            max-width: 1200px;
            border: 2px solid #ddd;
            border-radius: 5px;
            cursor: pointer;
            transition: transform 0.2s;
        }}
        .step-image:hover {{
            transform: scale(1.02);
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            text-align: center;
            color: #999;
        }}
        .summary {{
            background-color: #f0f8ff;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
        }}
        .summary h3 {{
            margin-top: 0;
            color: #0066cc;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 OpenCV 처리 단계 시각화</h1>

        <div class="info">
            <strong>📄 PDF:</strong> {pdf_name}<br>
            <strong>📑 페이지:</strong> {page_num}<br>
            <strong>⚙️ 처리 단계:</strong> {len(step_files)}개<br>
            <strong>📌 목적:</strong> PDF에서 수학 문제 영역을 자동으로 검출하는 과정 시각화
        </div>

        <div class="summary">
            <h3>📊 처리 흐름 요약</h3>
            <p>
                <strong>1단계:</strong> PDF 페이지 → 이미지 변환<br>
                <strong>2단계:</strong> 그레이스케일 변환 (색상 제거)<br>
                <strong>3단계:</strong> 이진화 (텍스트 vs 배경 분리)<br>
                <strong>4단계:</strong> 수평 팽창 (글자 연결 → 단어/문장)<br>
                <strong>5단계:</strong> 수직 팽창 (줄 연결 → 문제 단위)<br>
                <strong>6단계:</strong> 윤곽선 검출 (영역 경계 찾기)<br>
                <strong>7단계:</strong> 필터링 (크기, 비율, 위치 조건 적용) → <span style="color: #0066cc; font-weight: bold;">최종 문제 후보</span>
            </p>
        </div>
"""

    # 각 단계별 이미지 추가
    for idx, step_file in enumerate(step_files, 1):
        step_name = os.path.splitext(step_file)[0]
        description = step_descriptions.get(step_name, "처리 중...")

        html_content += f"""
        <div class="step">
            <div class="step-title">Step {idx}: {step_name.replace('_', ' ').title()}</div>
            <div class="step-description">{description}</div>
            <img src="{step_file}" class="step-image" alt="{step_name}" onclick="window.open('{step_file}', '_blank')">
        </div>
"""

    html_content += """
        <div class="footer">
            <p>Generated by OpenCV Preprocessing Visualizer</p>
            <p>각 이미지를 클릭하면 원본 크기로 볼 수 있습니다</p>
        </div>
    </div>

    <script>
        // 키보드 단축키: 좌우 화살표로 이미지 네비게이션
        document.addEventListener('keydown', function(e) {
            if (e.key === 'ArrowDown') {
                window.scrollBy(0, 300);
            } else if (e.key === 'ArrowUp') {
                window.scrollBy(0, -300);
            }
        });
    </script>
</body>
</html>
"""

    # HTML 파일 저장
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)


if __name__ == "__main__":
    # 테스트 PDF 경로
    if len(sys.argv) > 1:
        test_pdf_path = sys.argv[1]
        page_number = int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 0
    else:
        # 기본 테스트 경로
        test_pdf_path = r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_papers\test\test.pdf"
        page_number = 0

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

    # 시각화 실행
    visualize_opencv_processing(test_pdf_path, page_number)
