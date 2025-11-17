"""
Problem Analyzer Module
강사 풀이 가이드 기반 단계별 문제 분석

이 모듈은 강사가 입력한 풀이 가이드를 바탕으로
AI가 각 단계별 상세 설명을 생성합니다.
"""

import anthropic
from typing import List, Dict, Optional


class ProblemAnalyzer:
    """문제 분석기 - 강사 가이드 기반 단계별 분석"""

    def __init__(self, api_key: str, model_name: str = "claude-sonnet-4-20250514"):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
        """
        self.api_key = api_key
        self.model_name = model_name
        self.client = anthropic.Anthropic(api_key=api_key)

    def analyze_problem_with_guide(self,
                                   problem_latex: str,
                                   explanation_latex: str,
                                   instructor_guide: str) -> Optional[List[Dict[str, str]]]:
        """
        강사 가이드를 바탕으로 문제를 단계별로 분석

        Args:
            problem_latex: 문제 LaTeX
            explanation_latex: 해설 LaTeX
            instructor_guide: 강사 풀이 가이드 (예: "1단계: 식 정리, 2단계: 대입, 3단계: 계산")

        Returns:
            [
                {"step": 1, "title": "식 정리", "content": "...상세 설명..."},
                {"step": 2, "title": "대입", "content": "...상세 설명..."},
                ...
            ]
        """
        try:
            prompt = f"""당신은 수학 문제 풀이를 단계별로 설명하는 전문가입니다.

주어진 문제와 해설, 그리고 강사의 풀이 가이드를 바탕으로
각 단계별로 상세한 설명을 작성해주세요.

### 문제:
{problem_latex}

### 해설:
{explanation_latex}

### 강사 풀이 가이드:
{instructor_guide}

### 요구사항:
1. 강사 가이드에 명시된 단계 순서를 정확히 따를 것
2. 각 단계마다 다음 내용 포함:
   - 해당 단계에서 무엇을 하는지 (목표)
   - 구체적인 계산 과정 (LaTeX 수식 포함)
   - 왜 이렇게 하는지 (이론적 배경)
   - 주의할 점이나 팁
3. 수식은 LaTeX 형식 사용 ($...$ 또는 $$...$$)
4. 학생이 각 단계를 명확히 이해할 수 있도록 자세히 작성

### 출력 형식 (JSON):
```json
[
  {{
    "step": 1,
    "title": "첫 번째 단계 제목",
    "content": "이 단계에서는 ...\\n\\n수식: $x = ...$\\n\\n이유: ..."
  }},
  {{
    "step": 2,
    "title": "두 번째 단계 제목",
    "content": "..."
  }}
]
```

JSON만 출력하고, 추가 설명이나 마크다운 코드 블록(```)은 제외하세요."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=4000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            result_text = message.content[0].text.strip()

            # JSON 파싱
            import json
            # ```json ... ``` 형태로 올 경우 처리
            if result_text.startswith("```json"):
                result_text = result_text[7:]  # ```json 제거
            if result_text.startswith("```"):
                result_text = result_text[3:]  # ``` 제거
            if result_text.endswith("```"):
                result_text = result_text[:-3]

            steps = json.loads(result_text.strip())
            print(f"✅ 문제 분석 완료: {len(steps)}단계")
            return steps

        except Exception as e:
            import traceback
            print(f"❌ 문제 분석 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def refine_step(self, step_data: Dict[str, str], feedback: str) -> Optional[str]:
        """
        특정 단계를 피드백 기반으로 수정

        Args:
            step_data: 수정할 단계 데이터
            feedback: 강사 피드백

        Returns:
            수정된 content
        """
        try:
            prompt = f"""다음 풀이 단계를 강사 피드백에 따라 수정해주세요.

### 현재 단계:
제목: {step_data.get('title', '')}
내용:
{step_data.get('content', '')}

### 강사 피드백:
{feedback}

### 요구사항:
- 피드백을 반영하여 내용을 수정
- 수식은 LaTeX 형식 유지
- 더 명확하고 이해하기 쉽게 작성

수정된 내용만 출력하세요 (JSON이나 마크다운 없이)."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            refined_content = message.content[0].text.strip()
            print(f"✅ 단계 수정 완료")
            return refined_content

        except Exception as e:
            import traceback
            print(f"❌ 단계 수정 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None


# 테스트 코드
if __name__ == "__main__":
    print("Problem Analyzer 모듈 로드 완료")
    print("실제 사용은 UI에서 API 키와 함께 초기화하여 사용합니다.")
