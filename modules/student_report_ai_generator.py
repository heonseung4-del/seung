# -*- coding: utf-8 -*-
"""
학생 보고서 AI 코멘트 생성기
Claude API를 사용하여 학생별 맞춤형 종합 평가 생성
"""

import os
import json
import anthropic
from typing import Dict, List, Optional


class StudentReportAIGenerator:
    """Claude API를 사용한 학생 보고서 AI 코멘트 생성기"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Parameters:
        -----------
        api_key : str, optional
            Anthropic API 키 (없으면 환경변수에서 가져옴)
        """
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("API 키가 필요합니다. 환경변수 ANTHROPIC_API_KEY를 설정하거나 직접 전달하세요.")

        self.client = anthropic.Anthropic(api_key=self.api_key)

        # 비용 절감을 위해 Haiku 모델 사용
        self.model = "claude-3-5-haiku-20241022"

    def generate_comprehensive_evaluation(self, student_data: Dict) -> str:
        """
        종합 평가 생성

        Parameters:
        -----------
        student_data : dict
            학생 데이터 (이름, 통계 등)

        Returns:
        --------
        str : 생성된 종합 평가 텍스트
        """
        prompt = self._build_comprehensive_prompt(student_data)

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=800,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return message.content[0].text.strip()

        except Exception as e:
            print(f"[WARNING] AI 코멘트 생성 실패: {e}")  # 이모지 제거
            return "AI 코멘트 생성에 실패했습니다."

    def generate_strengths_analysis(self, student_data: Dict) -> str:
        """
        강점 분석 생성

        Parameters:
        -----------
        student_data : dict
            학생 데이터 (시험 성적, 우수 단원 등)

        Returns:
        --------
        str : 생성된 강점 분석 텍스트
        """
        prompt = self._build_strengths_prompt(student_data)

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=600,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return message.content[0].text.strip()

        except Exception as e:
            print(f"[WARNING] 강점 분석 생성 실패: {e}")  # 이모지 제거
            return "강점 분석 생성에 실패했습니다."

    def generate_improvement_areas(self, student_data: Dict) -> str:
        """
        개선 필요 영역 분석 생성

        Parameters:
        -----------
        student_data : dict
            학생 데이터 (취약 키워드, 낮은 점수 단원 등)

        Returns:
        --------
        str : 생성된 개선 영역 분석 텍스트
        """
        prompt = self._build_improvement_prompt(student_data)

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=700,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return message.content[0].text.strip()

        except Exception as e:
            print(f"[WARNING] 개선 영역 분석 생성 실패: {e}")  # 이모지 제거
            return "개선 영역 분석 생성에 실패했습니다."

    def generate_learning_recommendations(self, student_data: Dict) -> str:
        """
        학습 제언 생성

        Parameters:
        -----------
        student_data : dict
            학생 데이터 (전체 통계, 강약점 등)

        Returns:
        --------
        str : 생성된 학습 제언 텍스트
        """
        prompt = self._build_recommendations_prompt(student_data)

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=700,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return message.content[0].text.strip()

        except Exception as e:
            print(f"[WARNING] 학습 제언 생성 실패: {e}")  # 이모지 제거
            return "학습 제언 생성에 실패했습니다."

    def _build_comprehensive_prompt(self, data: Dict) -> str:
        """종합 평가 프롬프트 생성"""
        student_name = data.get('student_name', '학생')
        stats = data.get('statistics', {})
        period = data.get('period', '')

        attendance_rate = stats.get('attendance_rate', 0)
        avg_exam_score = stats.get('avg_exam_score', 0)
        avg_assignment_score = stats.get('avg_assignment_score', 0)
        total_classes = stats.get('total_classes', 0)

        prompt = f"""당신은 고등학교 수학 선생님입니다. 학생의 학습 데이터를 바탕으로 **따뜻하고 격려하는 톤**으로 종합 평가를 작성해주세요.

<학생 정보>
- 이름: {student_name}
- 분석 기간: {period}
- 출석률: {attendance_rate:.1f}%
- 평균 시험 점수: {avg_exam_score:.1f}점
- 평균 과제 완성도: {avg_assignment_score:.1f}점
- 총 수업 참여: {total_classes}회

<작성 요구사항>
0. 과도한 칭찬, 화려한 수식어구는 사용하지 않음. 덤덤한 말투로 작성
1. 3-4문단으로 작성 (각 문단 2-3줄)
2. 출석률, 시험 성적, 과제 성실도를 종합적으로 평가
3. 학생의 노력을 인정하고 긍정적인 면을 먼저 언급
4. 개선이 필요한 부분은 부드럽게 표현
5. 격식체 사용 ("~습니다", "~입니다")
6. 학부모님이 읽기에 적절한 문체

<예시 톤>
"{student_name} 학생은 이번 기간 동안 꾸준히 수업에 참여하며 성실한 모습을 보여주었습니다..."

종합 평가를 작성해주세요:"""

        return prompt

    def _build_strengths_prompt(self, data: Dict) -> str:
        """강점 분석 프롬프트 생성"""
        student_name = data.get('student_name', '학생')
        strong_units = data.get('strong_units', [])
        high_accuracy_keywords = data.get('high_accuracy_keywords', [])
        exam_trend = data.get('exam_trend', '')  # '상승', '유지', '하락'

        prompt = f"""당신은 고등학교 수학 선생님입니다. 학생의 강점을 분석하여 **격려와 칭찬**의 톤으로 작성해주세요.

<학생 정보>
- 이름: {student_name}
- 우수한 단원: {', '.join(strong_units) if strong_units else '데이터 부족'}
- 잘하는 키워드: {', '.join(high_accuracy_keywords[:5]) if high_accuracy_keywords else '데이터 부족'}
- 시험 성적 추이: {exam_trend}

<작성 요구사항>
0. 과도한 칭찬, 화려한 수식어구는 사용하지 않음. 덤덤한 말투로 작성
1. 2-3문단으로 작성
2. 구체적인 단원명이나 키워드를 언급하며 칭찬
3. 학생의 노력과 성과를 인정
4. "특히 ~에서 뛰어난 이해력을 보였습니다" 같은 구체적 표현 사용
5. 격식체 사용

강점 분석을 작성해주세요:"""

        return prompt

    def _build_improvement_prompt(self, data: Dict) -> str:
        """개선 영역 프롬프트 생성"""
        student_name = data.get('student_name', '학생')
        weak_units = data.get('weak_units', [])
        weak_keywords = data.get('weak_keywords', [])
        attendance_issues = data.get('attendance_issues', False)
        assignment_issues = data.get('assignment_issues', False)

        prompt = f"""당신은 고등학교 수학 선생님입니다. 개선이 필요한 영역을 **부드럽고 건설적인 톤**으로 작성해주세요.

<학생 정보>
- 이름: {student_name}
- 약한 단원: {', '.join(weak_units[:3]) if weak_units else '없음'}
- 취약 키워드: {', '.join(weak_keywords[:5]) if weak_keywords else '없음'}
- 출석 문제: {'있음' if attendance_issues else '없음'}
- 과제 제출 문제: {'있음' if assignment_issues else '없음'}

<작성 요구사항>
0. 과도한 칭찬, 화려한 수식어구는 사용하지 않음. 덤덤한 말투로 작성
1. 2-3문단으로 작성
2. 비난하지 않고, "조금 더 노력하면" 같은 긍정적 표현 사용
3. 구체적인 단원/키워드를 언급하되 너무 많이 나열하지 않음
4. **선생님이 제공할 지원 방안** 제시 (예: "이 부분에 대한 복습 문제와 유사 문제를 과제로 제공할 예정", "수업 중 집중 연습 예정")
5. 격식체 사용

<중요: 톤 가이드>
- 학생에게 "스스로 ~하세요"라고 강요하지 말 것
- 선생님이 문제를 제공하고 지도할 것이며, 학생은 수업과 과제에 성실히 참여하면 된다는 톤
- 예시: "앞으로 이 부분에 대한 복습 문제와 유사 문제를 과제로 제공할 예정이니 함께 열심히 해봅시다"

개선 필요 영역 분석을 작성해주세요:"""

        return prompt

    def _build_recommendations_prompt(self, data: Dict) -> str:
        """학습 제언 프롬프트 생성"""
        student_name = data.get('student_name', '학생')
        overall_level = data.get('overall_level', '보통')  # '상', '중상', '보통', '중하', '하'
        focus_areas = data.get('focus_areas', [])

        prompt = f"""당신은 고등학교 수학 선생님입니다. 향후 학습 방향을 **구체적이고 실천 가능하게** 제언해주세요.

<학생 정보>
- 이름: {student_name}
- 전반적 수준: {overall_level}
- 집중해야 할 영역: {', '.join(focus_areas) if focus_areas else '전반적 복습'}

<작성 요구사항>
0. 과도한 칭찬, 화려한 수식어구는 사용하지 않음. 덤덤한 말투로 작성
1. 3-4문단으로 작성
2. **학원 수업과 과제 중심**으로 제언 (예: "수업 시간에 꾸준히 참여", "주어진 과제를 성실히 수행", "선생님과 상담하며 필요한 문제 받아 풀기")
3. 학부모님께는 **학원 수업과 과제에 충실히 따라오도록 격려** 요청
4. 긍정적이고 희망적인 마무리
5. 격식체 사용

<중요: 톤 가이드>
- 학생에게 "스스로 ~하세요"라고 강요하지 말 것
- 선생님이 수업과 과제를 통해 지도할 것이며, 학생은 착실히 따라오기만 하면 된다는 톤
- 예시: "수업에 착실히 참여하고 주어진 과제를 열심히 해온다면 충분히 나아질 것입니다. 필요시 선생님과 상담하며 추가 문제를 받아 풀어봅시다"
- 학부모 요청 예시: "가정에서는 학원 수업에 빠지지 않고 참여하도록, 그리고 과제를 성실히 해오도록 격려해 주시면 감사하겠습니다"

학습 제언을 작성해주세요:"""

        return prompt


def test_ai_generator():
    """AI 생성기 테스트"""
    # 테스트 데이터
    test_data = {
        'student_name': '김철수',
        'period': '2024년 9월 ~ 11월',
        'statistics': {
            'attendance_rate': 95.0,
            'avg_exam_score': 82.5,
            'avg_assignment_score': 88.0,
            'total_classes': 24
        },
        'strong_units': ['문학 - 현대시', '문법 - 품사'],
        'high_accuracy_keywords': ['비유', '상징', '심상', '주제'],
        'exam_trend': '상승',
        'weak_units': ['문학 - 고전소설', '문법 - 문장 성분'],
        'weak_keywords': ['한자어', '속담', '관용어'],
        'attendance_issues': False,
        'assignment_issues': False,
        'overall_level': '중상',
        'focus_areas': ['고전 문학 이해력', '어휘력 향상']
    }

    try:
        generator = StudentReportAIGenerator()

        print("=" * 60)
        print("[NOTE] 종합 평가")  # 이모지 제거
        print("=" * 60)
        evaluation = generator.generate_comprehensive_evaluation(test_data)
        print(evaluation)
        print()

        print("=" * 60)
        print("💪 강점 분석")
        print("=" * 60)
        strengths = generator.generate_strengths_analysis(test_data)
        print(strengths)
        print()

        print("=" * 60)
        print("[WARNING] 개선 필요 영역")  # 이모지 제거
        print("=" * 60)
        improvements = generator.generate_improvement_areas(test_data)
        print(improvements)
        print()

        print("=" * 60)
        print("[STUDENT] 학습 제언")  # 이모지 제거
        print("=" * 60)
        recommendations = generator.generate_learning_recommendations(test_data)
        print(recommendations)

    except Exception as e:
        print(f"[ERROR] 테스트 실패: {e}")  # 이모지 제거
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_ai_generator()