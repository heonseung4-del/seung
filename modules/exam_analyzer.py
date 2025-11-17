# -*- coding: utf-8 -*-
"""
시험지 AI 분석 모듈 (난이도 1~10 세분화 버전)
Claude API를 사용하여 시험지 이미지를 분석하고
각 문제의 단원, 유형, 난이도(1~10), 키워드를 추출
"""

import anthropic
import base64
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path


class ExamAnalyzer:
    """시험지 분석 클래스"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        초기화

        Parameters:
        -----------
        api_key : str, optional
            Anthropic API 키 (없으면 환경변수에서 가져옴)
        model : str, optional
            사용할 모델명 (기본값: claude-sonnet-4-20250514)
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API 키가 필요합니다.\n"
                "1) 인자로 전달: ExamAnalyzer(api_key='your_key')\n"
                "2) 환경변수 설정: ANTHROPIC_API_KEY"
            )

        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = model or "claude-sonnet-4-20250514"

    def _encode_file(self, file_path: str) -> tuple[str, str, str]:
        """
        파일을 base64로 인코딩 (이미지 또는 PDF)

        Returns:
        --------
        tuple: (base64_data, media_type, content_type)
            content_type: "image" 또는 "document"
        """
        # 파일 확장자로 타입 결정
        ext = Path(file_path).suffix.lower()

        if ext == '.pdf':
            # PDF 파일
            with open(file_path, 'rb') as f:
                file_data = base64.standard_b64encode(f.read()).decode('utf-8')
            return file_data, 'application/pdf', 'document'

        else:
            # 이미지 파일
            media_type_map = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.webp': 'image/webp'
            }
            media_type = media_type_map.get(ext, 'image/jpeg')

            with open(file_path, 'rb') as f:
                file_data = base64.standard_b64encode(f.read()).decode('utf-8')

            return file_data, media_type, 'image'

    def _create_analysis_prompt(self, question_count: Optional[int] = None) -> str:
        """
        분석 프롬프트 생성 (2022 개정 교육과정 기준, 난이도 1~10)

        Parameters:
        -----------
        question_count : int, optional
            문제 개수 (알고 있다면 명시)
        """
        prompt = """당신은 한국 고등학교 수학 교육과정 전문가입니다. 주어진 시험지를 분석하여 각 문제의 메타데이터를 정확하게 추출해주세요.

[분석 절차]
1. 시험지 전체를 먼저 스캔하여 문제 번호와 배치를 파악하세요
2. 각 문제를 개별적으로 분석하되, 문제의 수식, 그래프, 조건을 꼼꼼히 읽으세요
3. 문제에서 요구하는 개념과 풀이 과정을 추론하여 단원을 분류하세요
4. 문제의 복잡도, 필요한 사고 단계, 개념 통합 정도를 고려하여 난이도를 평가하세요

[분석 항목 상세 가이드]

1. 대단원 (major_unit)
   - 형식: "과목명-단원명"
   - 2022 개정 교육과정 기준으로 정확히 분류
   - 예시:
     * "대수-지수함수와 로그함수"
     * "미적분I-미분"
     * "미적분II-적분"
     * "확률과 통계-확률"
     * "기하-공간도형과 공간벡터"

2. 중단원 (middle_unit)
   - 대단원 내의 세부 주제
   - 교과서 목차를 참고하여 정확한 명칭 사용
   - 예시:
     * "지수함수와 로그함수" (대단원: 대수-지수함수와 로그함수)
     * "도함수의 활용" (대단원: 미적분I-미분)
     * "적분법" (대단원: 미적분II-적분)
     * "확률" (대단원: 확률과 통계-확률)

3. 소단원 (minor_unit)
   - 중단원 내의 구체적인 학습 요소
   - 문제가 다루는 핵심 개념이나 정리
   - 예시:
     * "지수함수의 그래프와 성질" (중단원: 지수함수와 로그함수)
     * "함수의 증가와 감소, 극대와 극소" (중단원: 도함수의 활용)
     * "여러 가지 함수의 부정적분" (중단원: 적분법)
     * "조건부확률" (중단원: 확률)

4. 유형 (type)
   - 문제의 풀이 방식과 요구 능력에 따라 분류
   - 가능한 유형:
     * "계산형": 수식 계산, 값 구하기
     * "응용형": 개념을 실생활이나 복합 상황에 적용
     * "증명형": 수학적 명제를 논리적으로 증명
     * "해석형": 그래프나 식을 해석하여 성질 파악
     * "그래프형": 그래프 그리기, 그래프에서 정보 추출
     * "개념형": 개념의 정의나 성질을 직접적으로 묻는 문제
     * "추론형": 주어진 조건에서 논리적으로 결론 도출

5. 난이도 (difficulty) - 반드시 1~10의 정수

   [난이도 평가 기준표]

   난이도를 정확히 평가하기 위해 다음 5가지 요소를 종합적으로 고려하세요:

   A. 풀이 단계 수
   B. 필요한 개념/공식 개수
   C. 사고의 복잡도 (직관적 ↔ 비직관적)
   D. 계산의 복잡도 (단순 ↔ 복잡)
   E. 예상 소요 시간

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   [1단계] 매우 쉬움 - 기초 중의 기초
   • 풀이 단계: 1단계
   • 개념 수: 1개 (기본 공식 직접 대입)
   • 사고: 암기한 내용 그대로 적용
   • 계산: 거의 없거나 매우 단순 (사칙연산 1-2회)
   • 소요 시간: 10초 이내
   • 예상 정답률: 95% 이상
   • 예시:
     - sin(30°)의 값
     - 2³의 값
     - 일차함수의 기울기 읽기 (그래프가 명확히 주어짐)
     - 등차수열 첫째항과 공차가 주어질 때 a₅ 구하기

   [2단계] 쉬움 - 기본 개념 확인
   • 풀이 단계: 1-2단계
   • 개념 수: 1개 (약간의 변형)
   • 사고: 공식에 대입 후 1단계 계산
   • 계산: 단순 (사칙연산 3-5회)
   • 소요 시간: 20-30초
   • 예상 정답률: 85-95%
   • 예시:
     - log₂8 = x 구하기
     - 간단한 이차방정식 풀이
     - 명확한 도함수 구하기 (f(x)=x³+2x)
     - 주어진 값으로 순열/조합 계산

   [3단계] 쉬움+ - 기본 문제 해결
   • 풀이 단계: 2-3단계
   • 개념 수: 1-2개
   • 사고: 공식 선택 후 적용
   • 계산: 약간 복잡 (분수, 근호 포함)
   • 소요 시간: 1분 내외
   • 예상 정답률: 75-85%
   • 예시:
     - 지수방정식 풀이 (밑 맞추기 필요)
     - 간단한 삼각함수 방정식
     - 합성함수 미분 (단순한 형태)
     - 기본 정적분 계산

   [4단계] 보통- - 표준 내신 문제 (하)
   • 풀이 단계: 3-4단계
   • 개념 수: 2개
   • 사고: 어떤 개념을 쓸지 판단 필요
   • 계산: 중간 복잡도 (실수 주의 필요)
   • 소요 시간: 1-2분
   • 예상 정답률: 65-75%
   • 예시:
     - 삼각함수 덧셈정리 활용 문제
     - 간단한 극값 문제
     - 등비급수 수렴 조건
     - 조건부확률 기본 문제

   [5단계] 보통 - 표준 내신 문제 (중)
   • 풀이 단계: 4-5단계
   • 개념 수: 2-3개
   • 사고: 개념 연결 필요
   • 계산: 복잡 (여러 단계 거쳐야 함)
   • 소요 시간: 2-3분
   • 예상 정답률: 55-65%
   • 예시:
     - 함수의 증감 구간과 극값 종합 문제
     - 치환적분 (치환 변수 유도 필요)
     - 로그부등식 (밑의 범위 고려)
     - 중간 난이도 확률 문제

   [6단계] 보통+ - 표준 내신 문제 (상)
   • 풀이 단계: 5-6단계
   • 개념 수: 3개
   • 사고: 문제 변형이나 조건 해석 필요
   • 계산: 상당히 복잡 (중간 검산 필요)
   • 소요 시간: 3-4분
   • 예상 정답률: 45-55%
   • 예시:
     - 도함수 활용 응용 문제 (최댓값 최솟값)
     - 정적분으로 정의된 함수 문제
     - 지수/로그 통합 문제
     - 조합을 이용한 경우의 수 (복합 조건)

   [7단계] 어려움- - 준킬러 문제
   • 풀이 단계: 6-8단계
   • 개념 수: 3-4개
   • 사고: 창의적 접근 필요, 함정 회피
   • 계산: 매우 복잡 (실수 가능성 높음)
   • 소요 시간: 4-6분
   • 예상 정답률: 35-45%
   • 예시:
     - 매개변수 포함 극값 문제
     - 구간별 정적분 합
     - 복잡한 삼각함수 미분
     - 확률 + 경우의 수 복합 문제

   [8단계] 어려움 - 준킬러+ 문제
   • 풀이 단계: 8-10단계
   • 개념 수: 4-5개
   • 사고: 비직관적 아이디어, 여러 케이스 고려
   • 계산: 극도로 복잡 (분기 처리 필요)
   • 소요 시간: 6-8분
   • 예상 정답률: 25-35%
   • 예시:
     - 미분 가능 조건 활용 문제
     - 정적분 방정식
     - 함수 방정식 (함수의 함수)
     - 복잡한 수열 귀납법

   [9단계] 매우 어려움 - 킬러 문제
   • 풀이 단계: 10-15단계
   • 개념 수: 5개 이상
   • 사고: 독창적 문제 해결, 통찰력 필수
   • 계산: 최고 난이도 (손계산 한계)
   • 소요 시간: 8-12분
   • 예상 정답률: 15-25%
   • 예시:
     - 고난도 도함수 활용 종합 문제
     - 적분 부등식 증명
     - 복잡한 함수의 극한
     - 확률 + 수열 복합 문제

   [10단계] 최고 난이도 - 최상위권 변별 문제
   • 풀이 단계: 15단계 이상
   • 개념 수: 6개 이상 (교육과정 경계)
   • 사고: 수학적 통찰, 비정형 접근
   • 계산: 계산기 없이 거의 불가능
   • 소요 시간: 12분 이상
   • 예상 정답률: 5-15%
   • 예시:
     - 수능 킬러 최상위 문제
     - 복잡한 증명 문제 (다단계 논리)
     - 비정형 함수 문제
     - 올림피아드 스타일 문제

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   [난이도 판정 절차]

   Step 1) 문제를 실제로 머릿속으로 풀어보세요
   Step 2) 풀이 단계를 세어보세요 (몇 단계 거쳐야 답이 나오는가?)
   Step 3) 필요한 개념/공식을 나열하세요
   Step 4) 학생이 막힐 만한 지점이 있는가? (사고의 함정)
   Step 5) 계산 실수 가능성은 얼마나 되는가?
   Step 6) 위 5가지 요소를 종합하여 1-10 중 가장 적합한 값 선택

   [중요 원칙]
   • 같은 개념이라도 조건이 복잡하면 +1~2
   • 여러 단원이 섞이면 +1~2
   • 비직관적 아이디어가 필요하면 +1~2
   • 학생 입장에서 평가 (교사/전문가 기준 아님!)
   • 애매하면 보수적으로 판단 (낮은 쪽)

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

6. 키워드 (keywords)
   - 문제의 핵심 개념, 용어, 정리를 3-5개 나열
   - 구체적이고 정확한 수학 용어 사용
   - 문제 풀이에 필수적인 개념 우선
   - 예시:
     * ["극값", "도함수", "증가와 감소"]
     * ["삼각함수", "주기", "진폭"]
     * ["정적분", "넓이", "구간"]

7. 핵심 풀이 방식 (solution_strategy)
   - 이 문제를 풀 때 가장 중요한 사고 과정이나 접근 방법을 간결하게 서술
   - 단순한 계산 절차가 아닌, 문제 해결의 핵심 아이디어를 명시
   - 한 문장으로 명확하게 표현 (30자 내외)
   - 예시:
     * "삼차방정식의 근의 개수를 이용한 그래프 개형 추론"
     * "미분계수의 정의를 극한식으로 변형"
     * "조건부확률의 정의를 이용한 확률 계산"
     * "도함수의 부호 변화로 극값 판정"
     * "치환적분을 통한 복잡한 적분 단순화"
     * "삼각함수의 주기성을 이용한 일반해 도출"
     * "벡터의 내적을 이용한 수직 조건 활용"

[2022 개정 고등학교 수학 교육과정 상세 구조]

공통수학1:
  - 다항식과 방정식: 다항식, 항등식과 나머지정리, 인수분해, 이차방정식과 이차함수
  - 지수와 로그: 지수, 로그
  - 수열: 등차수열과 등비수열, 수열의 합, 수학적 귀납법

공통수학2:
  - 집합과 명제: 집합, 명제
  - 함수와 그래프: 함수, 유리식과 유리함수, 무리식과 무리함수
  - 경우의 수: 순열, 조합

대수:
  - 복소수와 이차방정식: 복소수, 이차방정식과 이차함수
  - 다항식과 다항함수: 나머지정리와 인수분해, 다항함수의 그래프
  - 지수함수와 로그함수: 지수함수, 로그함수

미적분I:
  - 함수의 극한: 함수의 극한, 함수의 연속
  - 미분: 미분계수와 도함수, 도함수의 활용

미적분II:
  - 적분: 부정적분과 정적분, 정적분의 활용
  - 미분법: 여러 가지 미분법, 도함수의 활용

확률과 통계:
  - 순열과 조합: 순열, 조합, 이항정리
  - 확률: 확률의 뜻과 활용, 조건부확률
  - 통계: 확률분포, 통계적 추정

기하:
  - 평면좌표: 평면좌표와 직선의 방정식, 원의 방정식
  - 이차곡선: 포물선, 타원, 쌍곡선
  - 평면벡터: 벡터의 연산, 평면벡터의 성분과 내적
  - 공간도형과 공간벡터: 공간도형, 공간좌표, 공간벡터

[출력 형식]
반드시 아래 JSON 형식으로만 출력하세요. 설명, 주석, 마크다운 태그 등은 일절 포함하지 마세요.

{
  "1": {
    "major_unit": "대수-지수함수와 로그함수",
    "middle_unit": "지수함수",
    "minor_unit": "지수함수의 그래프와 성질",
    "type": "그래프형",
    "difficulty": 5,
    "keywords": ["지수함수", "그래프", "점근선", "증가와 감소"],
    "solution_strategy": "지수함수의 밑에 따른 그래프 개형 분석"
  },
  "2": {
    "major_unit": "미적분I-미분",
    "middle_unit": "도함수의 활용",
    "minor_unit": "함수의 증가와 감소, 극대와 극소",
    "type": "응용형",
    "difficulty": 7,
    "keywords": ["극값", "도함수", "함수의 증가와 감소"],
    "solution_strategy": "도함수의 부호 변화로 극값 판정"
  }
}

[중요 규칙]
✓ 문제 번호는 반드시 문자열 형태 ("1", "2", "3", ...)
✓ 객관식과 주관식 모두 분석 대상
✓ 순수 JSON만 출력 (```json 태그, 주석, 설명 절대 금지)
✓ 대단원은 반드시 "과목명-단원명" 형식
✓ 중단원, 소단원은 교과서 정식 명칭 사용
✓ 난이도는 반드시 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 중 하나의 정수
✓ keywords는 반드시 배열(리스트) 형태
✓ 문제가 불명확하면 최선을 다해 추정 (빈 값 금지)
✓ 통합형 문제는 주로 다루는 단원으로 분류
✓ 소문제(예: 13-1, 13-2)가 있으면 각각 별도 문제로 분석

[난이도 평가 시 필수 체크리스트]
□ 풀이 단계를 실제로 세어봤는가?
□ 필요한 개념을 모두 나열했는가?
□ 학생 입장에서 어느 부분에서 막힐지 상상했는가?
□ 계산 실수 가능성을 고려했는가?
□ 비슷한 난이도 문제들과 비교했는가?
□ 1-10 기준표를 참고하여 정확히 매칭했는가?

[분석 시 주의사항]
- 문제의 수식과 조건을 정확히 읽고 어떤 개념을 요구하는지 파악
- 단순히 키워드만 보지 말고 풀이 과정을 상상하여 단원 결정
- 난이도는 고등학생 관점에서 평가 (대학생이나 교사 기준 아님!)
- 애매한 경우 위 5가지 요소(단계, 개념, 사고, 계산, 시간)를 모두 고려
- 그래프나 도표가 있으면 반드시 분석에 반영
- 부분점을 받을 수 있는 문제는 난이도를 약간 낮게 책정"""

        if question_count:
            prompt += f"\n\n[중요 정보] 이 시험지는 총 {question_count}문제입니다. 모든 문제를 빠짐없이 분석하세요."

        return prompt

    def _create_batch_prompt(self, start_question: int, end_question: int) -> str:
        """
        특정 범위의 문제만 분석하는 프롬프트 생성 (난이도 1~10)

        Parameters:
        -----------
        start_question : int
            시작 문제 번호
        end_question : int
            종료 문제 번호
        """
        prompt = f"""당신은 한국 고등학교 수학 교육과정 전문가입니다. 주어진 시험지에서 **{start_question}번부터 {end_question}번 문제만** 분석하여 메타데이터를 정확하게 추출해주세요.

⚠️ 중요: {start_question}번부터 {end_question}번 문제만 분석하고, 다른 문제는 무시하세요!

[분석 절차]
1. 시험지에서 {start_question}번~{end_question}번 문제를 찾으세요
2. 각 문제를 개별적으로 분석하되, 문제의 수식, 그래프, 조건을 꼼꼼히 읽으세요
3. 문제에서 요구하는 개념과 풀이 과정을 추론하여 단원을 분류하세요
4. 문제의 복잡도, 필요한 사고 단계, 개념 통합 정도를 고려하여 난이도를 평가하세요

[난이도 평가 기준 - 1~10단계]

난이도를 정확히 평가하기 위해 다음 5가지 요소를 종합적으로 고려하세요:
A. 풀이 단계 수
B. 필요한 개념/공식 개수
C. 사고의 복잡도 (직관적 ↔ 비직관적)
D. 계산의 복잡도 (단순 ↔ 복잡)
E. 예상 소요 시간

[1단계] 매우 쉬움 - 기초 (예상 정답률 95%+)
- 풀이 1단계, 개념 1개, 암기 내용 직접 적용, 10초 이내
- 예: sin(30°) 값, 2³ 계산

[2단계] 쉬움 - 기본 확인 (예상 정답률 85-95%)
- 풀이 1-2단계, 개념 1개, 공식 대입 후 1단계 계산, 30초 이내
- 예: log₂8 구하기, 간단한 도함수

[3단계] 쉬움+ - 기본 문제 (예상 정답률 75-85%)
- 풀이 2-3단계, 개념 1-2개, 공식 선택 후 적용, 1분 내외
- 예: 지수방정식 풀이, 합성함수 미분

[4단계] 보통- - 표준 내신 하 (예상 정답률 65-75%)
- 풀이 3-4단계, 개념 2개, 개념 선택 판단 필요, 1-2분
- 예: 삼각함수 덧셈정리, 간단한 극값

[5단계] 보통 - 표준 내신 중 (예상 정답률 55-65%)
- 풀이 4-5단계, 개념 2-3개, 개념 연결 필요, 2-3분
- 예: 함수 증감과 극값 종합, 치환적분

[6단계] 보통+ - 표준 내신 상 (예상 정답률 45-55%)
- 풀이 5-6단계, 개념 3개, 조건 해석 필요, 3-4분
- 예: 도함수 활용 응용, 지수로그 통합

[7단계] 어려움- - 준킬러 (예상 정답률 35-45%)
- 풀이 6-8단계, 개념 3-4개, 창의적 접근 필요, 4-6분
- 예: 매개변수 포함 극값, 구간별 정적분

[8단계] 어려움 - 준킬러+ (예상 정답률 25-35%)
- 풀이 8-10단계, 개념 4-5개, 비직관적 아이디어, 6-8분
- 예: 미분 가능 조건, 함수 방정식

[9단계] 매우 어려움 - 킬러 (예상 정답률 15-25%)
- 풀이 10-15단계, 개념 5개+, 독창적 해결, 8-12분
- 예: 고난도 도함수 종합, 적분 부등식 증명

[10단계] 최고 난이도 - 최상위 변별 (예상 정답률 5-15%)
- 풀이 15단계+, 개념 6개+, 수학적 통찰 필수, 12분+
- 예: 수능 최상위 킬러, 올림피아드 스타일

[출력 형식]
반드시 아래 JSON 형식으로만 출력하세요. 설명, 주석, 마크다운 태그 등은 일절 포함하지 마세요.

{{
  "{start_question}": {{
    "major_unit": "...",
    "middle_unit": "...",
    "minor_unit": "...",
    "type": "...",
    "difficulty": 5,
    "keywords": ["...", "...", "..."],
    "solution_strategy": "..."
  }},
  "{start_question + 1}": {{
    ...
  }}
}}

[중요 규칙]
✓ 문제 번호는 반드시 문자열 형태 ("{start_question}", "{start_question + 1}", ...)
✓ {start_question}번부터 {end_question}번까지만 분석 (범위 외 문제는 무시!)
✓ 순수 JSON만 출력 (```json 태그, 주석, 설명 절대 금지)
✓ 난이도는 반드시 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 중 하나의 정수
✓ keywords는 반드시 배열(리스트) 형태
✓ 모든 문자열 값은 완전히 종료되어야 함 (따옴표 누락 금지!)

[난이도 판정 절차]
Step 1) 문제를 실제로 머릿속으로 풀어보세요
Step 2) 풀이 단계를 세어보세요 (몇 단계 거쳐야 답이 나오는가?)
Step 3) 필요한 개념/공식을 나열하세요
Step 4) 학생이 막힐 만한 지점이 있는가?
Step 5) 계산 실수 가능성은 얼마나 되는가?
Step 6) 위 5가지 요소를 종합하여 1-10 중 가장 적합한 값 선택
"""
        return prompt

    def analyze_exam_paper(self,
                           image_path: str,
                           question_count: Optional[int] = None,
                           max_tokens: int = 16000,
                           batch_size: int = 40) -> Dict[str, Any]:
        """
        시험지 이미지를 분석하여 문제별 메타데이터 추출 (고등학교 교육과정 기준, 난이도 1~10)

        Parameters:
        -----------
        image_path : str
            시험지 이미지 파일 경로
        question_count : int, optional
            문제 개수 (힌트로 제공)
        max_tokens : int
            최대 토큰 수
        batch_size : int
            배치당 문제 개수

        Returns:
        --------
        dict : 문제별 분석 결과
            {
                "1": {
                    "major_unit": "수학I-지수함수와 로그함수",
                    "middle_unit": "지수함수",
                    "minor_unit": "지수함수의 그래프",
                    "type": "그래프형",
                    "difficulty": 5,
                    "keywords": ["지수함수", "그래프", "점근선"]
                },
                ...
            }
        """
        print(f"[INFO] 시험지 분석 시작: {os.path.basename(image_path)}")  # 이모지 제거

        # 배치 처리 필요 여부 확인
        if question_count and question_count > batch_size:
            # print(f"문제 수가 많아 배치 처리합니다: {question_count}개 -> {batch_size}개씩")  # 이모지 에러 방지
            pass
            return self._analyze_in_batches(image_path, question_count, batch_size, max_tokens)

        # 일반 처리 (배치 불필요)
        return self._analyze_single_batch(image_path, question_count, max_tokens)

    def _analyze_single_batch(self, image_path: str, question_count: Optional[int], max_tokens: int) -> Dict[str, Any]:
        """단일 배치 분석 (내부 메서드)"""
        # 파일 인코딩 (이미지 또는 PDF)
        file_data, media_type, content_type = self._encode_file(image_path)

        # 프롬프트 생성
        prompt = self._create_analysis_prompt(question_count)

        # Claude API 호출
        try:
            # print("Claude API 호출 중...")  # 이모지 에러 방지
            pass

            # content 구성 (파일 타입에 따라)
            if content_type == "document":
                # PDF 파일
                content_item = {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": file_data,
                    }
                }
            else:
                # 이미지 파일
                content_item = {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": file_data,
                    }
                }

            message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=0.4,  # 분류 일관성을 위한 낮은 temperature
                messages=[
                    {
                        "role": "user",
                        "content": [
                            content_item,
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ]
            )

            # 응답 파싱
            response_text = message.content[0].text
            # print("분석 완료")  # 이모지 에러 방지

            # JSON 파싱
            try:
                # ```json 태그가 있으면 제거
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]

                result = json.loads(response_text.strip())

                # 결과 검증
                if not isinstance(result, dict):
                    raise ValueError("응답이 딕셔너리 형태가 아닙니다.")

                # print(f"분석된 문제 수: {len(result)}개")  # 이모지 에러 방지
                return result

            except json.JSONDecodeError as e:
                print(f"[ERROR] JSON 파싱 실패: {e}")  # 이모지 제거
                print(f"원본 응답:\n{response_text[:500]}...")
                raise ValueError(f"API 응답을 JSON으로 파싱할 수 없습니다: {e}")

        except anthropic.APIError as e:
            print(f"[ERROR] API 호출 실패: {e}")  # 이모지 제거
            raise

    def _analyze_in_batches(self, image_path: str, total_questions: int, batch_size: int, max_tokens: int) -> Dict[
        str, Any]:
        """
        문제를 배치로 나누어 분석 (내부 메서드)

        Parameters:
        -----------
        image_path : str
            PDF 파일 경로
        total_questions : int
            전체 문제 개수
        batch_size : int
            배치당 문제 개수
        max_tokens : int
            최대 토큰 수

        Returns:
        --------
        dict : 전체 분석 결과
        """
        # 배치 계산
        num_batches = (total_questions + batch_size - 1) // batch_size
        print(f"[PACKAGE] 총 {num_batches}개 배치로 처리합니다")  # 이모지 제거

        # 파일 인코딩 (한 번만)
        file_data, media_type, content_type = self._encode_file(image_path)

        # content 구성
        if content_type == "document":
            content_item = {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": file_data,
                }
            }
        else:
            content_item = {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": file_data,
                }
            }

        all_results = {}

        for batch_idx in range(num_batches):
            start_q = batch_idx * batch_size + 1
            end_q = min((batch_idx + 1) * batch_size, total_questions)

            print(f"\n[PACKAGE] 배치 {batch_idx + 1}/{num_batches}: 문제 {start_q}-{end_q}번")  # 이모지 제거

            # 배치별 프롬프트 생성
            batch_prompt = self._create_batch_prompt(start_q, end_q)

            try:
                print(f"   [API] API 호출 중...")  # 이모지 제거

                message = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    temperature=0.4,  # 분류 일관성을 위한 낮은 temperature
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                content_item,
                                {
                                    "type": "text",
                                    "text": batch_prompt
                                }
                            ]
                        }
                    ]
                )

                response_text = message.content[0].text
                # print(f"   분석 완료")  # 이모지 에러 방지

                # JSON 파싱
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]

                batch_result = json.loads(response_text.strip())

                # 결과 병합
                all_results.update(batch_result)
                # print(f"   현재까지 {len(all_results)}개 문제 분석됨")  # 이모지 에러 방지

            except Exception as e:
                print(f"   [ERROR] 배치 {batch_idx + 1} 처리 실패: {e}")  # 이모지 제거
                print(f"   [INFO] 다음 배치로 계속 진행합니다...")  # 이모지 제거
                continue

        print(f"\n[INFO] 전체 분석 완료: {len(all_results)}개 문제")  # 이모지 제거
        return all_results

    def save_to_exam_config(self,
                            exam_name: str,
                            analysis_result: Dict[str, Any],
                            config_file: str = "exam_config.json") -> None:
        """
        분석 결과를 exam_config.json에 저장

        Parameters:
        -----------
        exam_name : str
            시험지 이름
        analysis_result : dict
            analyze_exam_paper()의 결과
        config_file : str
            설정 파일 경로
        """
        # 기존 설정 파일 로드
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {}

        # 시험지가 이미 있는지 확인
        if exam_name not in config:
            print(f"[WARNING] '{exam_name}' 시험지가 config에 없습니다. 먼저 시험지를 등록하세요.")  # 이모지 제거
            return

        # question_metadata 추가
        config[exam_name]['question_metadata'] = analysis_result

        # 저장
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

        print(f"[INFO] '{exam_name}' 시험지에 분석 결과 저장 완료")  # 이모지 제거

    def load_question_metadata(self,
                               exam_name: str,
                               config_file: str = "exam_config.json") -> Optional[Dict[str, Any]]:
        """
        저장된 문제 메타데이터 불러오기

        Parameters:
        -----------
        exam_name : str
            시험지 이름
        config_file : str
            설정 파일 경로

        Returns:
        --------
        dict or None : 문제 메타데이터
        """
        if not os.path.exists(config_file):
            return None

        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        if exam_name in config:
            return config[exam_name].get('question_metadata')

        return None

    def estimate_cost(self, image_path: str, question_count: int = 20) -> dict:
        """
        분석 비용 추정 (모델별 요금 반영)

        Parameters:
        -----------
        image_path : str
            이미지 파일 경로
        question_count : int
            예상 문제 개수

        Returns:
        --------
        dict : 비용 추정 정보
        """
        # 이미지 크기 확인
        file_size_mb = os.path.getsize(image_path) / (1024 * 1024)

        # 모델별 요금 (2025년 1월 기준, per million tokens)
        pricing = {
            "claude-sonnet-4-20250514": {"input": 3, "output": 15},
            "claude-opus-4-20250514": {"input": 15, "output": 75},
            "claude-3-5-sonnet-20241022": {"input": 3, "output": 15},
            "claude-3-5-haiku-20241022": {"input": 0.8, "output": 4}
        }

        # 현재 모델의 요금 가져오기
        model_pricing = pricing.get(self.model, {"input": 3, "output": 15})

        # 대략적인 토큰 추정
        image_tokens = int(file_size_mb * 1500)  # 1MB ≈ 1500 tokens (대략)
        prompt_tokens = 300  # 프롬프트 토큰
        output_tokens = question_count * 50  # 문제당 약 50 토큰

        total_input_tokens = image_tokens + prompt_tokens
        total_output_tokens = output_tokens

        # 비용 계산 (달러)
        input_cost = (total_input_tokens / 1_000_000) * model_pricing["input"]
        output_cost = (total_output_tokens / 1_000_000) * model_pricing["output"]
        total_cost = input_cost + output_cost

        return {
            "model": self.model,
            "image_size_mb": round(file_size_mb, 2),
            "estimated_input_tokens": total_input_tokens,
            "estimated_output_tokens": total_output_tokens,
            "input_cost_usd": round(input_cost, 4),
            "output_cost_usd": round(output_cost, 4),
            "total_cost_usd": round(total_cost, 4),
            "total_cost_krw": round(total_cost * 1300, 0)  # 환율 1300원 가정
        }

    def validate_difficulty_distribution(self, result: Dict[str, Any]) -> Dict[int, int]:
        """
        난이도 분포 검증 및 시각화

        Parameters:
        -----------
        result : dict
            analyze_exam_paper()의 결과

        Returns:
        --------
        dict : 난이도별 문제 수 분포 {난이도: 문제수}
        """
        distribution = {i: 0 for i in range(1, 11)}

        for q_data in result.values():
            diff = q_data.get('difficulty', 0)
            if 1 <= diff <= 10:
                distribution[diff] += 1

        # print("\n" + "=" * 60)  # 이모지 에러 방지
        # print("난이도 분포 분석")  # 이모지 에러 방지
        # print("=" * 60)  # 이모지 에러 방지
        pass

        total = sum(distribution.values())
        for level, count in distribution.items():
            if count > 0:
                bar = "█" * count
                percentage = (count / total * 100) if total > 0 else 0
                print(f"  {level:2d}단계: {bar} ({count}문제, {percentage:.1f}%)")

        # 난이도 통계
        difficulties = [q.get('difficulty', 0) for q in result.values() if 1 <= q.get('difficulty', 0) <= 10]
        if difficulties:
            avg_diff = sum(difficulties) / len(difficulties)
            print(f"\n  평균 난이도: {avg_diff:.2f}")
            print(f"  최소 난이도: {min(difficulties)}")
            print(f"  최대 난이도: {max(difficulties)}")

        print("=" * 60 + "\n")

        return distribution

    def print_analysis_result(self, result: Dict[str, Any]) -> None:
        """
        분석 결과를 보기 좋게 출력 (난이도 1~10 버전)

        Parameters:
        -----------
        result : dict
            analyze_exam_paper()의 결과
        """
        # print("\n" + "=" * 60)  # 이모지 에러 방지
        # print("시험지 분석 결과")  # 이모지 에러 방지
        # print("=" * 60)  # 이모지 에러 방지
        pass

        # 난이도 표시용 이모지
        difficulty_emoji = {
            1: "⭐",
            2: "⭐⭐",
            3: "⭐⭐⭐",
            4: "⭐⭐⭐⭐",
            5: "⭐⭐⭐⭐⭐",
            6: "⭐⭐⭐⭐⭐⭐",
            7: "⭐⭐⭐⭐⭐⭐⭐",
            8: "⭐⭐⭐⭐⭐⭐⭐⭐",
            9: "⭐⭐⭐⭐⭐⭐⭐⭐⭐",
            10: "⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐"
        }

        # 이모지 에러 방지 - 전체 출력 함수 주석 처리
        # for q_num in sorted(result.keys(), key=lambda x: int(x)):
        #     q_data = result[q_num]
        #     print(f"\n[{q_num}번 문제]")
        #     print(f"  대단원: {q_data.get('major_unit', '미상')}")
        #     print(f"  중단원: {q_data.get('middle_unit', '미상')}")
        #     print(f"  소단원: {q_data.get('minor_unit', '미상')}")
        #     print(f"  유형: {q_data.get('type', '미상')}")
        #
        #     # 난이도 표시
        #     diff = q_data.get('difficulty', 0)
        #     if diff in difficulty_emoji:
        #         print(f"  난이도: {diff}/10 {difficulty_emoji[diff]}")
        #     else:
        #         print(f"  난이도: {diff}/10")
        #
        #     keywords = q_data.get('keywords', [])
        #     if keywords:
        #         print(f"  키워드: {', '.join(keywords)}")
        #
        #     strategy = q_data.get('solution_strategy', '')
        #     if strategy:
        #         print(f"  풀이 방식: {strategy}")
        #
        # print("\n" + "=" * 60)


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    """
    독립 실행 시 테스트 코드
    """

    # 사용 예시 1: 기본 사용
    print("=" * 60)
    print("시험지 AI 분석 테스트 (난이도 1~10)")
    print("=" * 60)

    # API 키 설정 (실제 사용 시 환경변수나 설정 파일에서 가져오기)
    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        print("\n[WARNING] ANTHROPIC_API_KEY 환경변수가 설정되지 않았습니다.")  # 이모지 제거
        print("\n설정 방법:")
        print("  Windows: set ANTHROPIC_API_KEY=your_api_key")
        print("  Linux/Mac: export ANTHROPIC_API_KEY=your_api_key")
        exit(1)

    # 분석기 초기화
    analyzer = ExamAnalyzer(api_key=api_key)

    # 테스트용 이미지 경로 (실제 사용 시 변경)
    test_image = "test_exam.jpg"

    if not os.path.exists(test_image):
        print(f"\n[WARNING] 테스트 이미지 파일이 없습니다: {test_image}")  # 이모지 제거
        print("\n사용 방법:")
        print("  analyzer = ExamAnalyzer(api_key='your_key')")
        print("  result = analyzer.analyze_exam_paper('시험지.jpg', question_count=20)")
        print("  analyzer.print_analysis_result(result)")
        print("  analyzer.validate_difficulty_distribution(result)")
        exit(1)

    try:
        # 비용 추정
        cost_info = analyzer.estimate_cost(test_image, question_count=20)
        print("\n[INFO] 예상 비용:")  # 이모지 제거
        print(f"  이미지 크기: {cost_info['image_size_mb']} MB")
        print(f"  입력 토큰: ~{cost_info['estimated_input_tokens']:,} tokens")
        print(f"  출력 토큰: ~{cost_info['estimated_output_tokens']:,} tokens")
        print(f"  예상 비용: ${cost_info['total_cost_usd']} (약 {cost_info['total_cost_krw']:,.0f}원)")

        # 분석 실행
        result = analyzer.analyze_exam_paper(
            image_path=test_image,
            question_count=20  # 문제 개수 힌트 (선택)
        )

        # 결과 출력
        analyzer.print_analysis_result(result)

        # 난이도 분포 검증
        analyzer.validate_difficulty_distribution(result)

        # exam_config.json에 저장 (선택)
        # analyzer.save_to_exam_config("중간고사_수학", result)

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")  # 이모지 제거
        import traceback

        traceback.print_exc()


# ==================== UI 컴포넌트 ====================

def create_ai_analysis_frame(parent_window, settings, saved_exams, answer_text, subjective_text,
                             edit_mode=False, exam_name=None, on_api_key_dialog_open=None):
    """
    AI 분석 프레임을 생성하고 반환 (난이도 1~10 버전)

    Args:
        parent_window: 부모 윈도우
        settings: 설정 딕셔너리 (API 키 포함)
        saved_exams: 저장된 시험지 딕셔너리
        answer_text: 객관식 정답 Text 위젯
        subjective_text: 주관식 정답 Text 위젯
        edit_mode: 편집 모드 여부
        exam_name: 편집할 시험지 이름
        on_api_key_dialog_open: API 키 입력 다이얼로그 열기 콜백

    Returns:
        tuple: (ai_frame, question_metadata_dict)
            - ai_frame: 생성된 프레임
            - question_metadata_dict: 분석 결과를 저장할 딕셔너리 (수정 가능하도록 리스트로 감쌈)
    """
    import tkinter as tk
    from tkinter import filedialog
    import ttkbootstrap as tb
    from ttkbootstrap.dialogs import Messagebox

    ai_frame = tb.Labelframe(
        parent_window,
        text="🤖 AI 시험지 분석 (선택) - 난이도 1~10",
        padding=15,
        bootstyle="info"
    )

    # 설명
    tb.Label(
        ai_frame,
        text="시험지 이미지 또는 PDF를 업로드하면 Claude AI가 자동으로 문제를 분석합니다.\n"
             "각 문제의 대단원/중단원/소단원, 유형, 난이도(1-10), 키워드를 추출하여 저장합니다.",
        font=("맑은 고딕", 8),
        bootstyle="secondary",
        justify=tk.LEFT
    ).pack(anchor=tk.W, pady=(0, 10))

    # 이미지/PDF 업로드 상태 표시
    exam_file_path = [None]  # 리스트로 감싸서 내부 함수에서 수정 가능하게
    question_metadata = [{}]

    upload_status_label = tb.Label(
        ai_frame,
        text="📄 업로드된 파일: 없음",
        font=("맑은 고딕", 9),
        bootstyle="secondary"
    )
    upload_status_label.pack(anchor=tk.W, pady=(0, 10))

    # 버튼 프레임
    button_frame = tb.Frame(ai_frame)
    button_frame.pack(fill=tk.X)

    def upload_exam_file():
        """시험지 파일 업로드 (이미지 또는 PDF)"""
        file_path = filedialog.askopenfilename(
            title="시험지 파일 선택",
            filetypes=[
                ("모든 지원 파일", "*.jpg *.jpeg *.png *.gif *.pdf"),
                ("이미지 파일", "*.jpg *.jpeg *.png *.gif"),
                ("PDF 파일", "*.pdf"),
                ("모든 파일", "*.*")
            ]
        )
        if file_path:
            exam_file_path[0] = file_path
            upload_status_label.config(
                text=f"📄 업로드된 파일: {os.path.basename(file_path)}"
            )
            analyze_btn.config(state=tk.NORMAL)

    def open_metadata_editor():
        """AI 분석 결과 확인/수정 창 열기 (난이도 1~10)"""
        if not question_metadata[0]:
            Messagebox.show_warning("AI 분석 결과가 없습니다.\n먼저 분석을 진행해주세요.", "경고")
            return

        # 메타데이터 편집 창
        editor_window = tb.Toplevel(parent_window)
        editor_window.title("AI 분석 결과 확인/수정 (난이도 1~10)")
        editor_window.geometry("900x700")
        editor_window.transient(parent_window)

        # 중앙 배치
        editor_window.update_idletasks()
        x = (editor_window.winfo_screenwidth() // 2) - (900 // 2)
        y = (editor_window.winfo_screenheight() // 2) - (700 // 2)
        editor_window.geometry(f"900x700+{x}+{y}")

        # 헤더
        header_frame = tb.Frame(editor_window, padding=20)
        header_frame.pack(fill=tk.X)

        tb.Label(
            header_frame,
            text="📊 AI 분석 결과 확인 및 수정",
            font=("맑은 고딕", 14, "bold")
        ).pack(anchor=tk.W)

        tb.Label(
            header_frame,
            text=f"총 {len(question_metadata[0])}개 문제 분석됨 (난이도 1~10 척도)",
            font=("맑은 고딕", 10),
            bootstyle="secondary"
        ).pack(anchor=tk.W, pady=(5, 0))

        # 스크롤 가능한 메인 영역
        main_canvas = tk.Canvas(editor_window, bg="#ffffff")
        scrollbar = tb.Scrollbar(editor_window, orient="vertical", command=main_canvas.yview)
        scrollable_frame = tb.Frame(main_canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )

        main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)

        # 마우스 휠 스크롤
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(20, 0), pady=(0, 20))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 20), pady=(0, 20))

        # 각 문제별 편집 폼 생성
        entry_widgets = {}  # {question_number: {field: widget}}

        for q_num in sorted(question_metadata[0].keys(), key=lambda x: int(x)):
            q_data = question_metadata[0][q_num]

            # 문제 프레임
            q_frame = tb.Labelframe(
                scrollable_frame,
                text=f"📝 {q_num}번 문제",
                padding=15,
                bootstyle="primary"
            )
            q_frame.pack(fill=tk.X, pady=(0, 15), padx=10)

            entry_widgets[q_num] = {}

            # 대단원
            row1 = tb.Frame(q_frame)
            row1.pack(fill=tk.X, pady=(0, 10))

            tb.Label(row1, text="📚 대단원:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            major_entry = tb.Entry(row1, font=("맑은 고딕", 9))
            major_entry.insert(0, q_data.get('major_unit', ''))
            major_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
            entry_widgets[q_num]['major_unit'] = major_entry

            # 중단원
            row2 = tb.Frame(q_frame)
            row2.pack(fill=tk.X, pady=(0, 10))

            tb.Label(row2, text="📖 중단원:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            middle_entry = tb.Entry(row2, font=("맑은 고딕", 9))
            middle_entry.insert(0, q_data.get('middle_unit', ''))
            middle_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
            entry_widgets[q_num]['middle_unit'] = middle_entry

            # 소단원
            row3 = tb.Frame(q_frame)
            row3.pack(fill=tk.X, pady=(0, 10))

            tb.Label(row3, text="📝 소단원:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            minor_entry = tb.Entry(row3, font=("맑은 고딕", 9))
            minor_entry.insert(0, q_data.get('minor_unit', ''))
            minor_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
            entry_widgets[q_num]['minor_unit'] = minor_entry

            # 유형 및 난이도
            row4 = tb.Frame(q_frame)
            row4.pack(fill=tk.X, pady=(0, 10))

            # 유형
            tb.Label(row4, text="🎯 유형:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            type_entry = tb.Entry(row4, font=("맑은 고딕", 9), width=15)
            type_entry.insert(0, q_data.get('type', ''))
            type_entry.pack(side=tk.LEFT, padx=(5, 20))
            entry_widgets[q_num]['type'] = type_entry

            # 난이도 (1~10)
            tb.Label(row4, text="⭐ 난이도:", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            difficulty_var = tb.IntVar(value=q_data.get('difficulty', 5))
            difficulty_spin = tb.Spinbox(
                row4,
                from_=1,
                to=10,  # 1~10으로 변경
                textvariable=difficulty_var,
                width=5,
                font=("맑은 고딕", 9)
            )
            difficulty_spin.pack(side=tk.LEFT, padx=(5, 5))
            tb.Label(row4, text="/10", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            entry_widgets[q_num]['difficulty'] = difficulty_var

            # 키워드
            row5 = tb.Frame(q_frame)
            row5.pack(fill=tk.X, pady=(0, 10))

            tb.Label(row5, text="🔑 키워드:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            keywords_entry = tb.Entry(row5, font=("맑은 고딕", 9))
            keywords_str = ', '.join(q_data.get('keywords', []))
            keywords_entry.insert(0, keywords_str)
            keywords_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
            entry_widgets[q_num]['keywords'] = keywords_entry

            # 핵심 풀이 방식
            row6 = tb.Frame(q_frame)
            row6.pack(fill=tk.X)

            tb.Label(row6, text="💡 풀이 방식:", width=12, font=("맑은 고딕", 9)).pack(side=tk.LEFT)
            strategy_entry = tb.Entry(row6, font=("맑은 고딕", 9))
            strategy_entry.insert(0, q_data.get('solution_strategy', ''))
            strategy_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
            entry_widgets[q_num]['solution_strategy'] = strategy_entry

        # 하단 버튼
        bottom_frame = tb.Frame(editor_window, padding=20)
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)

        def save_metadata_changes():
            """수정된 메타데이터 저장"""
            updated_metadata = {}

            for q_num, widgets in entry_widgets.items():
                keywords_str = widgets['keywords'].get().strip()
                keywords_list = [k.strip() for k in keywords_str.split(',') if k.strip()]

                # 난이도 검증 (1~10 범위)
                diff_value = widgets['difficulty'].get()
                if diff_value < 1:
                    diff_value = 1
                elif diff_value > 10:
                    diff_value = 10

                updated_metadata[q_num] = {
                    'major_unit': widgets['major_unit'].get().strip(),
                    'middle_unit': widgets['middle_unit'].get().strip(),
                    'minor_unit': widgets['minor_unit'].get().strip(),
                    'type': widgets['type'].get().strip(),
                    'difficulty': diff_value,
                    'keywords': keywords_list,
                    'solution_strategy': widgets['solution_strategy'].get().strip()
                }

            # 메타데이터 업데이트
            question_metadata[0] = updated_metadata

            editor_window.destroy()
            Messagebox.show_info(
                f"{len(updated_metadata)}개 문제의 메타데이터가 수정되었습니다.\n"
                "시험지 저장 시 함께 저장됩니다.",
                "저장 완료"
            )

            # 상태 업데이트
            upload_status_label.config(
                text=f"✅ 분석 결과 수정됨: {len(updated_metadata)}개 문제"
            )

        tb.Button(
            bottom_frame,
            text="💾 수정 사항 저장",
            command=save_metadata_changes,
            bootstyle="success",
            width=20
        ).pack(side=tk.LEFT, padx=(0, 10))

        tb.Button(
            bottom_frame,
            text="❌ 취소",
            command=editor_window.destroy,
            bootstyle="secondary",
            width=15
        ).pack(side=tk.LEFT)

        # 창 닫을 때 마우스 휠 이벤트 제거
        def on_closing():
            main_canvas.unbind_all("<MouseWheel>")
            editor_window.destroy()

        editor_window.protocol("WM_DELETE_WINDOW", on_closing)

    def analyze_with_ai():
        """Claude API로 시험지 분석 (난이도 1~10)"""
        if not exam_file_path[0]:
            Messagebox.show_warning("시험지 파일을 먼저 업로드하세요.", "경고")
            return

        # API 키 확인 (설정 파일 → 환경변수 순서)
        api_key = settings.get('anthropic_api_key') or os.environ.get("ANTHROPIC_API_KEY")

        if not api_key:
            result = Messagebox.show_question(
                "Anthropic API 키가 설정되지 않았습니다.\n\n"
                "API 키를 입력하시겠습니까?",
                "API 키 필요"
            )
            if result == "Yes" and on_api_key_dialog_open:
                on_api_key_dialog_open()
            return

        # 문제 개수 추정 (객관식 + 주관식)
        answer_input = answer_text.get("1.0", "end-1c").strip()
        subjective_input = subjective_text.get("1.0", "end-1c").strip()

        obj_count = len(answer_input.replace('\n', ' ').split()) if answer_input else 0
        subj_count = len(subjective_input.replace('\n', ' ').split()) if subjective_input else 0
        question_count = obj_count + subj_count

        # 비용 추정 표시
        try:
            # 선택된 모델 가져오기
            selected_model = settings.get('ai_model', "claude-sonnet-4-20250514")

            analyzer = ExamAnalyzer(api_key=api_key, model=selected_model)
            cost_info = analyzer.estimate_cost(exam_file_path[0], question_count if question_count > 0 else 20)

            # 모델명을 읽기 쉽게 변환
            model_names = {
                "claude-sonnet-4-20250514": "Claude Sonnet 4",
                "claude-opus-4-20250514": "Claude Opus 4.1",
                "claude-3-5-sonnet-20241022": "Claude Sonnet 3.5",
                "claude-3-5-haiku-20241022": "Claude Haiku 3.5"
            }
            model_display_name = model_names.get(selected_model, selected_model)

            result = Messagebox.show_question(
                f"AI 분석 비용 안내\n\n"
                f"🤖 모델: {model_display_name}\n"
                f"📁 이미지 크기: {cost_info['image_size_mb']} MB\n"
                f"💰 예상 비용: ${cost_info['total_cost_usd']} "
                f"(약 {cost_info['total_cost_krw']:,.0f}원)\n\n"
                f"난이도는 1~10 척도로 분석됩니다.\n"
                f"분석을 진행하시겠습니까?",
                "비용 확인"
            )

            if result != "Yes":
                return

            # 분석 진행
            analyze_btn.config(state=tk.DISABLED, text="⏳ 분석 중...")
            parent_window.update()

            analysis_result = analyzer.analyze_exam_paper(
                image_path=exam_file_path[0],
                question_count=question_count if question_count > 0 else None
            )

            question_metadata[0] = analysis_result

            # 결과 표시
            result_text = f"✅ 분석 완료! {len(analysis_result)}개 문제 분석됨\n\n"
            preview_count = min(3, len(analysis_result))
            for q_num in sorted(analysis_result.keys(), key=lambda x: int(x))[:preview_count]:
                q_data = analysis_result[q_num]
                result_text += f"{q_num}번: {q_data.get('middle_unit', '?')} | "
                result_text += f"{q_data.get('type', '?')} | "
                result_text += f"난이도 {q_data.get('difficulty', '?')}/10\n"

            if len(analysis_result) > 3:
                result_text += f"... 외 {len(analysis_result) - 3}개 문제"

            Messagebox.show_info(result_text, "분석 완료")

            analyze_btn.config(state=tk.NORMAL, text="🤖 AI 분석")
            upload_status_label.config(
                text=f"✅ 분석 완료: {len(analysis_result)}개 문제"
            )

            # 결과 확인 버튼 활성화
            edit_result_btn.config(state=tk.NORMAL)

        except Exception as e:
            Messagebox.show_error(
                f"분석 중 오류가 발생했습니다:\n\n{str(e)}",
                "오류"
            )
            analyze_btn.config(state=tk.NORMAL, text="🤖 AI 분석")

    # 업로드 버튼
    upload_btn = tb.Button(
        button_frame,
        text="📁 파일 업로드",
        command=upload_exam_file,
        bootstyle="info",
        width=15
    )
    upload_btn.pack(side=tk.LEFT, padx=(0, 5))

    # 분석 버튼
    analyze_btn = tb.Button(
        button_frame,
        text="🤖 AI 분석",
        command=analyze_with_ai,
        bootstyle="success",
        width=15,
        state=tk.DISABLED
    )
    analyze_btn.pack(side=tk.LEFT, padx=(0, 5))

    # 결과 확인/수정 버튼
    edit_result_btn = tb.Button(
        button_frame,
        text="📊 결과 확인/수정",
        command=open_metadata_editor,
        bootstyle="warning",
        width=15,
        state=tk.DISABLED
    )
    edit_result_btn.pack(side=tk.LEFT)

    # 편집 모드일 때 기존 메타데이터 불러오기
    if edit_mode and exam_name and exam_name in saved_exams:
        existing_metadata = saved_exams[exam_name].get('question_metadata', {})
        if existing_metadata:
            question_metadata[0] = existing_metadata
            upload_status_label.config(
                text=f"✅ 저장된 분석 결과: {len(existing_metadata)}개 문제"
            )
            edit_result_btn.config(state=tk.NORMAL)

    return ai_frame, question_metadata