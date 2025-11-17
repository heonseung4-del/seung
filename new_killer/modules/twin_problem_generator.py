"""
Twin Problem Generator Module
쌍둥이 문제 생성기

원본 문제와 동일한 유형/난이도의 새로운 문제를 생성합니다.
"""

import anthropic
from typing import Optional


class TwinProblemGenerator:
    """쌍둥이 문제 생성기"""

    def __init__(self, api_key: str, model_name: str = "claude-sonnet-4-20250514"):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
        """
        self.api_key = api_key
        self.model_name = model_name
        self.client = anthropic.Anthropic(api_key=api_key)

    def generate_twin_problem(self,
                             problem_latex: str,
                             explanation_latex: str,
                             diagram_tikz: Optional[str] = None) -> Optional[dict]:
        """
        쌍둥이 문제 생성

        Args:
            problem_latex: 원본 문제 LaTeX
            explanation_latex: 원본 해설 LaTeX
            diagram_tikz: 원본 그림 TikZ (선택)

        Returns:
            {
                "twin_problem": "쌍둥이 문제 LaTeX",
                "twin_solution": "쌍둥이 해설 LaTeX",
                "twin_diagram": "쌍둥이 그림 TikZ (있는 경우)"
            }
        """
        try:
            diagram_info = ""
            if diagram_tikz:
                diagram_info = f"\n### 원본 그림 (TikZ):\n{diagram_tikz}\n"

            prompt = f"""당신은 수학 문제를 만드는 전문가입니다.

주어진 원본 문제와 **동일한 유형, 동일한 난이도**의 새로운 문제를 만들어주세요.
이를 "쌍둥이 문제"라고 합니다.

### 원본 문제:
{problem_latex}

### 원본 해설:
{explanation_latex}
{diagram_info}
### 요구사항:
1. **동일한 수학적 개념과 풀이 방법** 사용
2. **동일한 난이도** 유지
3. **숫자, 변수명, 상황만 변경**하여 새로운 문제 생성
4. 원본과 너무 유사하지 않도록 창의적으로 변형
5. 그림이 있었다면 쌍둥이 문제에도 그림 포함 (TikZ로)
6. 완전한 풀이(해설) 포함

### 출력 형식:
**[쌍둥이 문제]**
새로운 문제를 여기에 LaTeX로 작성

**[쌍둥이 해설]**
완전한 풀이를 여기에 LaTeX로 작성

**[쌍둥이 그림]** (그림이 있는 경우에만)
\\begin{{tikzpicture}}
  % TikZ 코드
\\end{{tikzpicture}}

LaTeX 수식은 $...$ 또는 $$...$$ 사용.
추가 설명이나 마크다운 코드 블록 없이 위 형식만 출력하세요."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=4000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            result_text = message.content[0].text.strip()

            # 결과 파싱
            twin_problem = None
            twin_solution = None
            twin_diagram = None

            # [쌍둥이 문제] 추출
            if "**[쌍둥이 문제]**" in result_text:
                parts = result_text.split("**[쌍둥이 해설]**")
                if len(parts) >= 2:
                    twin_problem = parts[0].replace("**[쌍둥이 문제]**", "").strip()

                    # [쌍둥이 해설] 추출
                    remaining = parts[1]
                    if "**[쌍둥이 그림]**" in remaining:
                        solution_parts = remaining.split("**[쌍둥이 그림]**")
                        twin_solution = solution_parts[0].strip()
                        twin_diagram = solution_parts[1].strip() if len(solution_parts) > 1 else None
                    else:
                        twin_solution = remaining.strip()

            if not twin_problem or not twin_solution:
                print("⚠️ 쌍둥이 문제 파싱 실패, 원본 텍스트 반환")
                twin_problem = result_text
                twin_solution = result_text

            result = {
                "twin_problem": twin_problem,
                "twin_solution": twin_solution,
                "twin_diagram": twin_diagram
            }

            print(f"✅ 쌍둥이 문제 생성 완료")
            return result

        except Exception as e:
            import traceback
            print(f"❌ 쌍둥이 문제 생성 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def generate_multiple_twins(self,
                               problem_latex: str,
                               explanation_latex: str,
                               diagram_tikz: Optional[str] = None,
                               count: int = 3) -> list:
        """
        여러 개의 쌍둥이 문제 생성

        Args:
            problem_latex: 원본 문제
            explanation_latex: 원본 해설
            diagram_tikz: 원본 그림
            count: 생성할 개수

        Returns:
            쌍둥이 문제 리스트
        """
        twins = []

        for i in range(count):
            print(f"🔄 쌍둥이 문제 {i+1}/{count} 생성 중...")
            twin = self.generate_twin_problem(
                problem_latex=problem_latex,
                explanation_latex=explanation_latex,
                diagram_tikz=diagram_tikz
            )

            if twin:
                twins.append(twin)

        return twins


# 테스트 코드
if __name__ == "__main__":
    print("Twin Problem Generator 모듈 로드 완료")
    print("실제 사용은 UI에서 API 키와 함께 초기화하여 사용합니다.")
