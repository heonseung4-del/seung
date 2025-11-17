"""
Exercise Generator Module
단계별 연습문제 생성기

각 풀이 단계에 맞는 연습문제를 AI로 자동 생성합니다.
"""

import anthropic
from typing import Optional


class ExerciseGenerator:
    """단계별 연습문제 생성기"""

    def __init__(self, api_key: str, model_name: str = "claude-sonnet-4-20250514"):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
        """
        self.api_key = api_key
        self.model_name = model_name
        self.client = anthropic.Anthropic(api_key=api_key)

    def generate_exercise(self,
                         original_problem: str,
                         step_number: int,
                         step_title: str,
                         step_content: str,
                         difficulty: str = "medium") -> Optional[str]:
        """
        특정 단계의 연습문제 생성

        Args:
            original_problem: 원본 문제 LaTeX
            step_number: 단계 번호
            step_title: 단계 제목
            step_content: 단계 상세 내용
            difficulty: 난이도 (easy, medium, hard)

        Returns:
            LaTeX 형식의 연습문제 (문제 + 풀이)
        """
        try:
            difficulty_kr = {"easy": "쉬움", "medium": "보통", "hard": "어려움"}.get(difficulty, "보통")

            prompt = f"""당신은 수학 연습문제를 만드는 전문가입니다.

원본 문제의 특정 단계만 집중적으로 연습할 수 있는 문제를 만들어주세요.

### 원본 문제:
{original_problem}

### 연습할 단계 (단계 {step_number}: {step_title}):
{step_content}

### 요구사항:
1. 원본 문제보다 **{step_title} 단계**만 집중적으로 연습하도록 설계
2. 난이도: {difficulty_kr}
3. 숫자나 조건을 바꿔서 새로운 문제 생성
4. 원본과 같은 개념이지만 다른 상황
5. 학생이 해당 단계의 기술을 연습할 수 있도록

### 출력 형식:
**[연습문제]**
문제를 여기에 LaTeX로 작성

**[풀이]**
풀이를 여기에 LaTeX로 작성 (해당 단계 중심으로 상세히)

LaTeX 수식은 $...$ 또는 $$...$$ 사용.
추가 설명이나 마크다운 코드 블록 없이 위 형식만 출력하세요."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=2500,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            result = message.content[0].text.strip()
            print(f"✅ 연습문제 생성 완료 (단계 {step_number}: {step_title})")
            return result

        except Exception as e:
            import traceback
            print(f"❌ 연습문제 생성 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def generate_multiple_exercises(self,
                                   original_problem: str,
                                   step_number: int,
                                   step_title: str,
                                   step_content: str,
                                   count: int = 3) -> list:
        """
        한 단계에 대해 여러 개의 연습문제 생성

        Args:
            original_problem: 원본 문제
            step_number: 단계 번호
            step_title: 단계 제목
            step_content: 단계 내용
            count: 생성할 문제 개수

        Returns:
            연습문제 리스트
        """
        exercises = []
        difficulties = ["easy", "medium", "hard"]

        for i in range(count):
            difficulty = difficulties[i % len(difficulties)]
            print(f"📝 연습문제 {i+1}/{count} 생성 중 (난이도: {difficulty})...")

            exercise = self.generate_exercise(
                original_problem=original_problem,
                step_number=step_number,
                step_title=step_title,
                step_content=step_content,
                difficulty=difficulty
            )

            if exercise:
                exercises.append({
                    "exercise_latex": exercise,
                    "difficulty": difficulty
                })

        return exercises


# 테스트 코드
if __name__ == "__main__":
    print("Exercise Generator 모듈 로드 완료")
    print("실제 사용은 UI에서 API 키와 함께 초기화하여 사용합니다.")
