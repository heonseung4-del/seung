"""
난이도 자동 추정 모듈
문제를 분석하여 난이도를 1~10 척도로 AI가 자동 추정
"""

import anthropic
from typing import Dict, Optional
import json
import re


class DifficultyEstimator:
    """문제 난이도 AI 자동 추정 (1~10)"""

    def __init__(self, api_key: str, model_name: str = "claude-opus-4-1-20250805"):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model_name = model_name

    def estimate_difficulty(self,
                          problem_latex: str,
                          solution_latex: str = None,
                          topic: str = None) -> Dict:
        """
        문제 난이도 추정

        Args:
            problem_latex: 문제 본문 (LaTeX)
            solution_latex: 해설 본문 (LaTeX, 선택)
            topic: 단원 (선택)

        Returns:
            {
                "difficulty": 7,  # 1~10
                "reasoning": "다단계 미분과 극한 계산이 필요하며...",
                "breakdown": {
                    "concept_difficulty": 4,  # 개념 난이도 (1~4)
                    "computation_complexity": 3,  # 계산 복잡도 (1~3)
                    "steps_required": 3  # 단계 수 (1~3)
                }
            }
        """
        prompt = self._build_prompt(problem_latex, solution_latex, topic)

        try:
            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=1000,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            response_text = message.content[0].text.strip()

            # JSON 파싱
            result = self._parse_response(response_text)

            return result

        except Exception as e:
            print(f"[ERROR] Failed to estimate difficulty: {e}")
            # 기본값 반환
            return {
                "difficulty": 5,
                "reasoning": "자동 추정 실패 (기본값)",
                "breakdown": {
                    "concept_difficulty": 2,
                    "computation_complexity": 2,
                    "steps_required": 2
                }
            }

    def _build_prompt(self, problem_latex: str, solution_latex: str = None, topic: str = None) -> str:
        """프롬프트 생성"""

        prompt = f"""다음 수학 문제의 난이도를 1~10 척도로 평가해주세요.

**문제**:
{problem_latex}
"""

        if solution_latex:
            prompt += f"""
**해설**:
{solution_latex}
"""

        if topic:
            prompt += f"""
**단원**: {topic}
"""

        prompt += """
**평가 기준**:
1. **개념 난이도 (1~4)**
   - 1: 기본 개념 (정의, 공식 직접 적용)
   - 2: 표준 개념 (교과서 예제 수준)
   - 3: 심화 개념 (교과서 응용 문제)
   - 4: 고급 개념 (수능 킬러, 창의적 사고)

2. **계산 복잡도 (1~3)**
   - 1: 간단한 계산 (사칙연산, 간단한 대입)
   - 2: 중간 계산 (인수분해, 방정식 풀이)
   - 3: 복잡한 계산 (여러 단계의 변형, 복잡한 식 정리)

3. **단계 수 (1~3)**
   - 1: 1~2단계 (바로 답 도출)
   - 2: 3~4단계 (중간 과정 필요)
   - 3: 5단계 이상 (다단계 사고)

**최종 난이도 산정**:
- 난이도 = 개념_난이도 + 계산_복잡도 + 단계_수
- 범위: 3~10점

**출력 형식 (JSON)**:
```json
{
  "difficulty": 7,
  "reasoning": "이 문제는 극한의 성질과 미분을 결합한 문제로, 개념 난이도가 높습니다. 계산 과정에서 여러 단계의 변형이 필요하며, 총 5단계의 사고가 요구됩니다.",
  "breakdown": {
    "concept_difficulty": 4,
    "computation_complexity": 2,
    "steps_required": 3
  }
}
```

JSON만 출력하고 다른 텍스트는 출력하지 마세요.
"""

        return prompt

    def _parse_response(self, response_text: str) -> Dict:
        """응답 JSON 파싱"""

        # 코드 블록 제거
        response_text = re.sub(r'```json\s*', '', response_text)
        response_text = re.sub(r'```\s*$', '', response_text)

        try:
            result = json.loads(response_text)

            # 유효성 검사
            difficulty = result.get("difficulty", 5)
            if not (1 <= difficulty <= 10):
                difficulty = max(1, min(10, difficulty))

            breakdown = result.get("breakdown", {})
            concept = breakdown.get("concept_difficulty", 2)
            computation = breakdown.get("computation_complexity", 2)
            steps = breakdown.get("steps_required", 2)

            # 범위 제한
            concept = max(1, min(4, concept))
            computation = max(1, min(3, computation))
            steps = max(1, min(3, steps))

            # 재계산
            calculated_difficulty = concept + computation + steps

            return {
                "difficulty": calculated_difficulty,
                "reasoning": result.get("reasoning", ""),
                "breakdown": {
                    "concept_difficulty": concept,
                    "computation_complexity": computation,
                    "steps_required": steps
                }
            }

        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse JSON: {e}")
            print(f"Response: {response_text}")
            return {
                "difficulty": 5,
                "reasoning": "JSON 파싱 실패",
                "breakdown": {
                    "concept_difficulty": 2,
                    "computation_complexity": 2,
                    "steps_required": 2
                }
            }


# 사용 예시
if __name__ == "__main__":
    from new_killer.core.settings_manager import SettingsManager

    # API 키 로드
    settings = SettingsManager()
    api_key = settings.get_api_key()

    if not api_key:
        print("[ERROR] API key not found. Please set it in settings.json")
        exit(1)

    # DifficultyEstimator 사용
    estimator = DifficultyEstimator(api_key, model_name="claude-opus-4-1-20250805")

    # 테스트 문제
    problem_latex = r"""
    함수 $f(x) = x^3 - 3x^2 + 2$에 대하여 다음을 구하시오.
    (1) $f'(x)$를 구하시오.
    (2) 함수 $f(x)$의 극값을 구하시오.
    (3) 방정식 $f(x) = 0$의 실근의 개수를 구하시오.
    """

    solution_latex = r"""
    (1) $f'(x) = 3x^2 - 6x = 3x(x - 2)$
    (2) $f'(x) = 0$에서 $x = 0$ 또는 $x = 2$
        - $f(0) = 2$ (극대)
        - $f(2) = -2$ (극소)
    (3) 극대값이 양수, 극소값이 음수이므로 실근은 3개
    """

    result = estimator.estimate_difficulty(
        problem_latex,
        solution_latex,
        topic="미분"
    )

    print(f"\n[DIFFICULTY ESTIMATION RESULT]")
    print(f"  Difficulty: {result['difficulty']}/10")
    print(f"  Reasoning: {result['reasoning']}")
    print(f"  Breakdown:")
    print(f"    - Concept: {result['breakdown']['concept_difficulty']}/4")
    print(f"    - Computation: {result['breakdown']['computation_complexity']}/3")
    print(f"    - Steps: {result['breakdown']['steps_required']}/3")
