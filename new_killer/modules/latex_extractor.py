"""
LaTeX Extractor Module
AI Vision을 사용하여 PDF 영역에서 LaTeX 추출

이 모듈은 3개 영역(문제/그림/해설)의 이미지를 Claude Vision API로 분석하여
LaTeX 형식으로 변환합니다.
"""

import anthropic
import io
import base64
from PIL import Image
from typing import Optional, Dict


class LaTeXExtractor:
    """Vision API를 사용한 LaTeX 추출기"""

    def __init__(self, api_key: str, model_name: str = "claude-sonnet-4-20250514"):
        """
        Args:
            api_key: Anthropic API 키
            model_name: 사용할 Claude 모델
        """
        self.api_key = api_key
        self.model_name = model_name
        self.client = anthropic.Anthropic(api_key=api_key)

    def _image_to_base64(self, img: Image.Image) -> str:
        """PIL Image를 base64 문자열로 변환"""
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        return img_base64

    def extract_problem_latex(self, img: Image.Image) -> Optional[str]:
        """
        문제 영역에서 LaTeX 추출

        Args:
            img: 문제 영역 이미지

        Returns:
            LaTeX 형식의 문제 텍스트
        """
        try:
            img_base64 = self._image_to_base64(img)

            prompt = """이 이미지는 수학 문제입니다. 다음 형식으로 LaTeX로 변환해주세요:

요구사항:
1. 문제 번호가 있다면 그대로 포함
2. 모든 수식은 LaTeX 형식으로 변환 (inline: $...$, display: $$...$$)
3. 일반 텍스트와 수식을 자연스럽게 혼합
4. 특수 기호 (≥, ≤, ∫, ∑ 등)는 LaTeX 명령어로 변환
5. 분수는 \\frac{}{}, 루트는 \\sqrt{}, 지수는 ^{}, 아래첨자는 _{}
6. 문제에 조건이 여러 개면 줄바꿈 사용

예시 출력:
문제 1. 함수 $f(x) = x^2 + 2x + 1$에 대하여 다음 물음에 답하시오.
(1) $f'(x)$를 구하시오.
(2) $x \\geq 0$일 때, $f(x)$의 최솟값을 구하시오.

출력은 LaTeX만, 추가 설명이나 마크다운 코드 블록 없이."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": img_base64
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }]
            )

            result = message.content[0].text.strip()
            print(f"✅ 문제 LaTeX 추출 완료")
            return result

        except Exception as e:
            import traceback
            print(f"❌ 문제 LaTeX 추출 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def extract_diagram_graph_spec(self, img: Image.Image) -> Optional[Dict]:
        """
        그림 영역에서 matplotlib graph_spec JSON 추출

        Args:
            img: 그림 영역 이미지

        Returns:
            matplotlib graph_spec 딕셔너리 (JSON 형식)
        """
        try:
            img_base64 = self._image_to_base64(img)

            prompt = """이 이미지는 수학 문제의 그래프/도형입니다. matplotlib로 렌더링할 수 있는 graph_spec JSON 형식으로 변환해주세요.

**지원하는 그래프 타입:**
1. **korean_textbook**: 한국 교과서 스타일 함수 그래프 (깔끔한 화살표 축, 격자 없음)
2. **function_plot**: 일반 함수 그래프 (격자 있음)
3. **geometric**: 기하 도형 (삼각형, 원, 다각형)
4. **number_line**: 수직선 (구간, 부등식)
5. **coordinate**: 좌표평면 (점, 벡터, 선분)

**출력 형식 예시:**

1. 한국 교과서 스타일 함수 그래프:
```json
{
  "type": "korean_textbook",
  "functions": [
    {"expression": "x**2 - 2*x", "label": "y=f(x)"}
  ],
  "x_range": [-1.5, 4.5],
  "y_range": [-1.5, 3.5],
  "points": [
    {"x": 2.5, "y": 0, "label": "a"}
  ],
  "show_origin": true,
  "function_label_position": [3.8, 2.5]
}
```

2. 일반 함수 그래프:
```json
{
  "type": "function_plot",
  "functions": [
    {"expression": "sin(x)", "color": "blue", "label": "y=sin(x)"}
  ],
  "x_range": [-6.3, 6.3],
  "points": [{"x": 0, "y": 0, "label": "원점"}]
}
```

**함수 표현식 규칙:**
- Python 문법 사용: x**2 (제곱), x**3 (세제곱)
- 삼각함수: sin(x), cos(x), tan(x)
- 지수/로그: exp(x), log(x), sqrt(x)
- 절댓값: abs(x)
- 예: "x**3 - 3*x**2 + 2", "sin(2*x)", "exp(-x**2)"

**중요:**
1. 함수는 반드시 Python expression으로 변환 (TikZ 아님)
2. JSON 형식으로만 출력 (설명, 마크다운 코드 블록 제외)
3. 좌표값은 이미지를 보고 추정
4. 한국 교과서 스타일이 가장 일반적 (깔끔함)"""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=3000,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": img_base64
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }]
            )

            result_text = message.content[0].text.strip()

            # JSON 추출 (마크다운 코드 블록 제거)
            import json
            import re

            # ```json ... ``` 형식이면 추출
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', result_text, re.DOTALL)
            if json_match:
                result_text = json_match.group(1)

            # JSON 파싱
            graph_spec = json.loads(result_text)

            print(f"✅ 그래프 spec 추출 완료: type={graph_spec.get('type', 'unknown')}")
            return graph_spec

        except json.JSONDecodeError as e:
            print(f"❌ JSON 파싱 실패: {e}")
            print(f"AI 응답: {result_text[:200]}...")
            return None
        except Exception as e:
            import traceback
            print(f"❌ 그래프 spec 추출 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def extract_explanation_latex(self, img: Image.Image) -> Optional[str]:
        """
        해설 영역에서 LaTeX 추출

        Args:
            img: 해설 영역 이미지

        Returns:
            LaTeX 형식의 해설 텍스트
        """
        try:
            img_base64 = self._image_to_base64(img)

            prompt = """이 이미지는 수학 문제의 해설입니다. LaTeX로 변환해주세요.

요구사항:
1. 모든 수식은 LaTeX 형식으로 변환 (inline: $...$, display: $$...$$)
2. 풀이 단계가 여러 개면 줄바꿈으로 구분
3. 수식과 설명을 자연스럽게 혼합
4. "풀이:", "정답:", "답:" 같은 구분자는 그대로 포함
5. 등호나 부등호로 연결된 식은 align 환경 사용 가능

예시 출력:
풀이:
주어진 함수를 미분하면
$$f'(x) = 2x + 2 = 2(x+1)$$
$f'(x) = 0$이 되는 점은 $x = -1$이다.
$x \\geq 0$에서 $f'(x) > 0$이므로 $f(x)$는 증가함수이다.
따라서 최솟값은 $f(0) = 1$이다.

답: $1$

출력은 LaTeX만, 추가 설명이나 마크다운 코드 블록 없이."""

            message = self.client.messages.create(
                model=self.model_name,
                max_tokens=3000,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": img_base64
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }]
            )

            result = message.content[0].text.strip()
            print(f"✅ 해설 LaTeX 추출 완료")
            return result

        except Exception as e:
            import traceback
            print(f"❌ 해설 LaTeX 추출 실패")
            print(f"에러: {str(e)}")
            print(traceback.format_exc())
            return None

    def extract_all_three(self, problem_img: Optional[Image.Image],
                         diagram_img: Optional[Image.Image],
                         explanation_img: Optional[Image.Image]) -> Dict:
        """
        3개 영역을 모두 추출

        Args:
            problem_img: 문제 영역 이미지
            diagram_img: 그림 영역 이미지
            explanation_img: 해설 영역 이미지

        Returns:
            {
                "problem_latex": str or None,
                "diagram_graph_spec": dict or None,
                "explanation_latex": str or None
            }
        """
        result = {
            "problem_latex": None,
            "diagram_graph_spec": None,
            "explanation_latex": None
        }

        if problem_img:
            print("📸 문제 영역 LaTeX 추출 중...")
            result["problem_latex"] = self.extract_problem_latex(problem_img)

        if diagram_img:
            print("📸 그림 영역 graph_spec 추출 중...")
            result["diagram_graph_spec"] = self.extract_diagram_graph_spec(diagram_img)

        if explanation_img:
            print("📸 해설 영역 LaTeX 추출 중...")
            result["explanation_latex"] = self.extract_explanation_latex(explanation_img)

        return result


# 테스트 코드
if __name__ == "__main__":
    # 간단한 테스트
    print("LaTeX Extractor 모듈 로드 완료")
    print("실제 사용은 UI에서 API 키와 함께 초기화하여 사용합니다.")
