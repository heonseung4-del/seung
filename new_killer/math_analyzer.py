"""
Math Problem Analyzer - Main Entry Point
수학 문제 분석기 메인 실행 파일

독립 실행:
    python math_analyzer.py

임베딩 모드:
    from new_killer.math_analyzer import MathAnalyzerWindow
    analyzer = MathAnalyzerWindow(parent=my_frame, standalone=False)
"""

import os
import sys

# 현재 디렉토리를 path에 추가
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from ui.main_window import MathAnalyzerWindow


def main():
    """메인 실행 함수"""
    print("="*60)
    print("📐 수학 문제 분석기 v1.0")
    print("="*60)
    print("기능:")
    print("  Phase 1: PDF 업로드 → 3개 영역 선택 → LaTeX 추출")
    print("  Phase 2: 강사 가이드 → 단계별 분석 → 연습문제/쌍둥이 문제 생성")
    print("="*60)
    print()

    # API 키 확인 (환경변수 또는 직접 입력)
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("⚠️ ANTHROPIC_API_KEY 환경변수가 설정되지 않았습니다.")
        print("   UI에서 직접 입력하거나, 다음과 같이 설정하세요:")
        print("   Windows: set ANTHROPIC_API_KEY=your-api-key")
        print("   Linux/Mac: export ANTHROPIC_API_KEY=your-api-key")
        print()

    # 앱 실행
    app = MathAnalyzerWindow(standalone=True, api_key=api_key)
    app.run()


if __name__ == "__main__":
    main()
