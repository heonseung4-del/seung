# -*- coding: utf-8 -*-
"""
학부모 관리 문자 자동 생성 (Claude API 활용)

학생의 출결, 과제 완성도, 제시어를 기반으로
선생님의 말투로 학부모 문자를 자동 생성합니다.
"""

import anthropic
import json
from pathlib import Path


class ParentMessageGenerator:
    """Claude API를 활용한 학부모 문자 자동 생성"""

    def __init__(self, api_key=None):
        """
        Args:
            api_key: Claude API 키 (없으면 설정 파일에서 로드)
        """
        self.config_file = Path(__file__).parent / "api_config.json"

        if api_key:
            self.api_key = api_key
        else:
            self.api_key = self.load_api_key()

        if self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        else:
            self.client = None

    def load_api_key(self):
        """설정 파일에서 API 키 로드"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('claude_api_key', '')
        except Exception as e:
            print(f"API 키 로드 실패: {e}")
        return ''

    def save_api_key(self, api_key):
        """API 키를 설정 파일에 저장"""
        try:
            config = {}
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)

            config['claude_api_key'] = api_key

            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

            self.api_key = api_key
            self.client = anthropic.Anthropic(api_key=api_key)
            return True
        except Exception as e:
            print(f"API 키 저장 실패: {e}")
            return False

    def save_speaking_style(self, style_text):
        """선생님의 말투 예시 저장"""
        try:
            config = {}
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)

            config['speaking_style'] = style_text

            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            print(f"말투 저장 실패: {e}")
            return False

    def load_speaking_style(self):
        """저장된 말투 예시 로드"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('speaking_style', '')
        except Exception as e:
            print(f"말투 로드 실패: {e}")
        return ''

    def save_forbidden_words(self, forbidden_text):
        """금지어 저장"""
        try:
            config = {}
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)

            config['forbidden_words'] = forbidden_text

            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            print(f"금지어 저장 실패: {e}")
            return False

    def load_forbidden_words(self):
        """저장된 금지어 로드"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('forbidden_words', '')
        except Exception as e:
            print(f"금지어 로드 실패: {e}")
        return ''

    def generate_message(self, student_data, keywords='', speaking_style='', forbidden_words=''):
        """
        학부모 문자 생성

        Args:
            student_data: 학생 데이터 딕셔너리
                - student_name: 학생 이름
                - attendance: 출결 상태 (present, late, absent, early_leave, video_makeup)
                - 과제1, 과제2, 과제3: 과제 완성도
                - exam_score: 시험 점수
                - comment: 기존 코멘트 (있다면)
            keywords: 추가 제시어
            speaking_style: 선생님 말투 예시
            forbidden_words: 사용하지 말아야 할 단어/표현

        Returns:
            생성된 학부모 문자 (str)
        """
        if not self.client:
            return "[ERROR] API 키가 설정되지 않았습니다. 설정에서 API 키를 입력해주세요."

        # 출결 상태 한글 변환
        attendance_map = {
            'present': '정시 출석',
            'late': '지각',
            'absent': '결석',
            'early_leave': '조퇴',
            'video_makeup': '영상 보강'
        }
        attendance_kr = attendance_map.get(student_data.get('attendance', ''), '출석')

        # 프롬프트 구성
        prompt = f"""당신은 학원 강사입니다. 오늘 수업에 참여한 학생의 학부모님께 보낼 관리 문자를 작성해주세요.

## 학생 정보
- 이름: {student_data.get('student_name', '학생')}
- 출결: {attendance_kr}
"""

        # 과제 완성도 - 있는 것만 추가 (빈 값이나 '-'는 제외)
        homework_list = []
        if student_data.get('과제1') not in ['-', '', None]:
            homework_list.append(f"- 과제1 (본 교재): {student_data.get('과제1')}")
        if student_data.get('과제2') not in ['-', '', None]:
            homework_list.append(f"- 과제2 (개별/프린트): {student_data.get('과제2')}")
        if student_data.get('과제3') not in ['-', '', None]:
            homework_list.append(f"- 과제3 (오답노트): {student_data.get('과제3')}")

        if homework_list:
            prompt += "\n".join(homework_list) + "\n"

        # 시험 점수 추가 (있는 경우)
        if student_data.get('exam_score'):
            prompt += f"- 시험 점수: {student_data.get('exam_score')}점\n"

        # 기존 코멘트 추가 (있는 경우)
        if student_data.get('comment'):
            prompt += f"\n## 기존 코멘트\n{student_data.get('comment')}\n"

        # 제시어 추가
        if keywords:
            prompt += f"\n## 강조할 내용\n{keywords}\n"

        # 말투 스타일 - 더 강력하게!
        if speaking_style:
            prompt += f"""
##  필수: 선생님 말투 재현
다음은 이 선생님이 평소에 학부모님께 보내는 문자 예시입니다.
이 예시의 말투, 어투, 문장 구조, 표현 방식을 **정확히** 분석하여 동일한 스타일로 작성하세요.

[선생님의 실제 문자 예시]
{speaking_style}

위 예시에서:
- 문장을 어떻게 시작하고 끝내는지
- 어떤 어미를 사용하는지 (예: ~합니다, ~해요, ~네요 등)
- 어떤 표현을 자주 사용하는지
- 문장의 길이와 리듬
- 이모티콘이나 특수문자 사용 여부
- 존댓말의 정도
이 모든 것을 **정확히 따라하세요**.

단순히 참고하는 것이 아니라, 위 선생님이 직접 작성한 것처럼 보여야 합니다.
"""
        else:
            prompt += "\n따뜻하고 전문적인 톤으로 작성해주세요.\n"

        # 금지어 추가
        if forbidden_words:
            prompt += f"""
## [ERROR] 절대 사용 금지
다음 단어나 표현은 **절대로 사용하지 마세요**:
{forbidden_words}

위 표현들은 어떤 형태로든 문자에 포함되어서는 안 됩니다.
"""

        prompt += """
## 작성 지침
1. 인사말이나 서두 없이 바로 본론으로 들어감
2. 학생의 출석과 과제 완성도를 자연스럽게 언급
   - **중요**: 위에 명시된 과제만 언급하고, 정보가 없는 과제는 절대 언급하지 말 것
   - 과제 정보가 없다면 그 학생은 해당 과제를 받지 않은 것이므로 언급 금지
3. **시험 점수 언급 방식**:
   - 점수가 높으면 (80점 이상): 구체적으로 칭찬하고 잘하고 있다고 격려
   - 점수가 낮으면 (80점 미만): 오답노트를 열심히 하자는 긍정적인 응원 메시지 (부정적 표현 지양)
4. 칭찬할 점과 개선이 필요한 점을 균형있게 표현
5. 과도하게 길지 않게 (150-250자 정도)
6. 구체적이고 실질적인 내용 포함
7. 이모지는 사용하지 않음
8. "~님", "~입니다" 등 정중한 표현 사용

"""

        if speaking_style:
            prompt += " **가장 중요**: 위에 제시된 선생님의 말투 예시를 정확히 따라하세요!\n\n"

        prompt += "학부모님께 보낼 문자를 작성해주세요:"

        try:
            # Claude API 호출
            message = self.client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=1000,
                temperature=0.4,  # 더 일관된 출력을 위해 낮춤
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # 응답 텍스트 추출
            response_text = message.content[0].text

            return response_text.strip()

        except anthropic.AuthenticationError:
            return "[ERROR] API 키가 유효하지 않습니다. 설정에서 올바른 API 키를 입력해주세요."
        except anthropic.APIError as e:
            return f"[ERROR] API 오류: {str(e)}"
        except Exception as e:
            return f"[ERROR] 문자 생성 실패: {str(e)}"


def test_generator():
    """테스트 함수"""
    gen = ParentMessageGenerator()

    # 테스트 데이터
    test_data = {
        'student_name': '김민수',
        'attendance': 'present',
        '과제1': '상',
        '과제2': '중',
        '과제3': '하',
        'exam_score': 85,
        'comment': '수업 참여도가 좋습니다.'
    }

    keywords = '다음 시험 준비, 오답노트 숙제'

    message = gen.generate_message(test_data, keywords)
    print("=" * 60)
    print("생성된 학부모 문자:")
    print("=" * 60)
    print(message)
    print("=" * 60)


if __name__ == "__main__":
    test_generator()