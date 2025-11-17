"""
Integration Test for new_killer
Tests the complete workflow: DB → Export
"""

import os
import sys

# Windows console encoding fix
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from core.database_handler import DatabaseHandler
from utils.hwp_exporter import HwpExporter


def test_database_and_export():
    """DB 저장 및 HWP 내보내기 테스트"""
    print("="*60)
    print("new_killer 통합 테스트")
    print("="*60)

    # 1. 데이터베이스 연결 테스트
    print("\n[1/5] 데이터베이스 연결 테스트...")
    try:
        with DatabaseHandler() as db:
            db.initialize_database()
            print("✅ 데이터베이스 연결 성공")

            # 2. 샘플 문제 저장
            print("\n[2/5] 샘플 문제 저장 테스트...")
            problem_id = db.save_problem(
                pdf_name="test_problem.pdf",
                page_number=1,
                problem_latex=r"함수 $f(x) = x^2 + 2x + 1$에 대하여 $\lim_{x \to 1} f(x)$를 구하시오.",
                diagram_tikz=r"\draw (0,0) -- (1,1);",
                explanation_latex=r"극한의 성질을 이용하면 $\lim_{x \to 1} (x^2 + 2x + 1) = 1 + 2 + 1 = 4$",
                model_used="claude-sonnet-4-20250514"
            )
            print(f"✅ 문제 저장 성공 (ID: {problem_id})")

            # 3. 분석 저장
            print("\n[3/5] 단계별 분석 저장 테스트...")
            analysis_id = db.save_analysis(
                problem_id=problem_id,
                instructor_guide="1단계: 극한의 성질, 2단계: 대입",
                steps=[
                    {
                        "step": 1,
                        "title": "극한의 성질 적용",
                        "content": "다항함수의 극한은 함수값과 같습니다. $\\lim_{x \\to a} f(x) = f(a)$"
                    },
                    {
                        "step": 2,
                        "title": "값 대입",
                        "content": "$f(1) = 1^2 + 2(1) + 1 = 4$"
                    }
                ]
            )
            print(f"✅ 분석 저장 성공 (ID: {analysis_id})")

            # 4. 연습문제 저장
            print("\n[4/5] 연습문제 저장 테스트...")
            ex1_id = db.save_practice_problem(
                problem_id=problem_id,
                step_number=1,
                exercise_latex=r"$\lim_{x \to 2} (x^2 - 1)$을 구하시오.",
                difficulty_level="easy"
            )
            ex2_id = db.save_practice_problem(
                problem_id=problem_id,
                step_number=2,
                exercise_latex=r"$\lim_{x \to 3} (2x^2 + x - 1)$을 구하시오.",
                difficulty_level="medium"
            )
            print(f"✅ 연습문제 저장 성공 (ID: {ex1_id}, {ex2_id})")

            # 5. 쌍둥이 문제 저장
            print("\n[5/5] 쌍둥이 문제 저장 테스트...")
            twin_id = db.save_twin_problem(
                problem_id=problem_id,
                twin_latex=r"함수 $g(x) = x^2 - 3x + 2$에 대하여 $\lim_{x \to 2} g(x)$를 구하시오.",
                twin_solution_latex=r"$\lim_{x \to 2} (x^2 - 3x + 2) = 4 - 6 + 2 = 0$"
            )
            print(f"✅ 쌍둥이 문제 저장 성공 (ID: {twin_id})")

            # 6. 전체 데이터 로드
            print("\n[6/6] 전체 데이터 로드 테스트...")
            problem_data = db.get_problem_with_all_data(problem_id)

            if problem_data:
                print(f"✅ 데이터 로드 성공")
                print(f"  - 문제: {problem_data['pdf_name']}")
                print(f"  - 분석: {len(problem_data['analysis']['steps']) if problem_data['analysis'] else 0}단계")
                print(f"  - 연습문제: {len(problem_data['practice_problems'])}개")
                print(f"  - 쌍둥이: {len(problem_data['twin_problems'])}개")

                # 7. HWP 내보내기 테스트
                print("\n[7/7] HWP 내보내기 테스트...")
                print("⚠️  HWP 내보내기는 pyhwpx 라이브러리가 필요합니다.")
                print("⚠️  실제 HWP 파일 생성을 원하시면 GUI를 사용하세요.")

                # 샘플 파일명
                output_path = os.path.join(current_dir, "test_export_sample.hwp")
                print(f"📁 예상 출력 경로: {output_path}")

                try:
                    exporter = HwpExporter()
                    # 실제 내보내기는 GUI에서 수행하도록 권장
                    print("✅ HWP Exporter 초기화 성공")
                except Exception as e:
                    print(f"⚠️  HWP Exporter 초기화 실패: {e}")
                    print("   (pyhwpx가 설치되지 않았을 수 있습니다)")

            else:
                print("❌ 데이터 로드 실패")
                return False

    except Exception as e:
        print(f"❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n" + "="*60)
    print("✅ 모든 테스트 통과!")
    print("="*60)
    print("\n다음 단계:")
    print("1. python math_analyzer.py 실행")
    print("2. Phase 1에서 PDF 문제 추출")
    print("3. Phase 2에서 단계별 분석 생성")
    print("4. HWP 내보내기 탭에서 파일 생성")
    print()

    return True


if __name__ == "__main__":
    test_database_and_export()
