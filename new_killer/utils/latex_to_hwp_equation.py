"""
LaTeX to HWP Equation Converter
LaTeX 수식을 한글 수식 문법으로 변환
"""

import re


class LatexToHwpConverter:
    """LaTeX 수식을 한글 수식 문법으로 변환하는 클래스"""

    def __init__(self):
        # 그리스 문자 매핑
        self.greek_letters = {
            r'\\alpha': 'alpha',
            r'\\beta': 'beta',
            r'\\gamma': 'gamma',
            r'\\delta': 'delta',
            r'\\epsilon': 'epsilon',
            r'\\zeta': 'zeta',
            r'\\eta': 'eta',
            r'\\theta': 'theta',
            r'\\iota': 'iota',
            r'\\kappa': 'kappa',
            r'\\lambda': 'lambda',
            r'\\mu': 'mu',
            r'\\nu': 'nu',
            r'\\xi': 'xi',
            r'\\pi': 'pi',
            r'\\rho': 'rho',
            r'\\sigma': 'sigma',
            r'\\tau': 'tau',
            r'\\upsilon': 'upsilon',
            r'\\phi': 'phi',
            r'\\chi': 'chi',
            r'\\psi': 'psi',
            r'\\omega': 'omega',
            # 대문자
            r'\\Gamma': 'GAMMA',
            r'\\Delta': 'DELTA',
            r'\\Theta': 'THETA',
            r'\\Lambda': 'LAMBDA',
            r'\\Xi': 'XI',
            r'\\Pi': 'PI',
            r'\\Sigma': 'SIGMA',
            r'\\Phi': 'PHI',
            r'\\Psi': 'PSI',
            r'\\Omega': 'OMEGA',
        }

        # 수학 연산자
        self.operators = {
            r'\\times': '×',
            r'\\div': '÷',
            r'\\pm': '±',
            r'\\mp': '∓',
            r'\\leq': '≤',
            r'\\le': '≤',
            r'\\geq': '≥',
            r'\\ge': '≥',
            r'\\neq': '≠',
            r'\\ne': '≠',
            r'\\approx': '≈',
            r'\\equiv': '≡',
            r'\\cdot': '·',
            r'\\cdots': '⋯',
            r'\\ldots': '…',
            r'\\infty': '∞',
            r'\\rightarrow': '→',
            r'\\to': '→',
            r'\\leftarrow': '←',
            r'\\leftrightarrow': '↔',
        }

    def convert(self, latex_expr):
        """
        LaTeX 수식을 한글 수식으로 변환

        Args:
            latex_expr: LaTeX 수식 문자열 ($ 제외)

        Returns:
            한글 수식 문법 문자열
        """
        if not latex_expr:
            return ""

        # $ 기호 제거
        expr = latex_expr.strip()
        if expr.startswith('$') and expr.endswith('$'):
            expr = expr[1:-1].strip()

        # 디스플레이 수식 ($$ ... $$)
        if expr.startswith('$$') and expr.endswith('$$'):
            expr = expr[2:-2].strip()

        # 변환 순서가 중요함!
        expr = self._convert_functions(expr)
        expr = self._convert_limits(expr)
        expr = self._convert_integrals(expr)
        expr = self._convert_summations(expr)
        expr = self._convert_fractions(expr)
        expr = self._convert_sqrt(expr)
        expr = self._convert_scripts(expr)  # 지수/아래첨자
        expr = self._convert_brackets(expr)
        expr = self._convert_greek(expr)
        expr = self._convert_operators(expr)
        expr = self._convert_parentheses(expr)  # 일반 괄호 변환 (추가)
        expr = self._cleanup(expr)

        return expr

    def _convert_fractions(self, expr):
        """분수 변환: \frac{a}{b} → {a} over {b}"""
        # \frac{...}{...} 패턴 찾기
        pattern = r'\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'

        def replacer(match):
            numerator = match.group(1)
            denominator = match.group(2)
            return f"{{{numerator}}} over {{{denominator}}}"

        # 중첩 분수를 위해 여러 번 반복
        for _ in range(5):
            new_expr = re.sub(pattern, replacer, expr)
            if new_expr == expr:
                break
            expr = new_expr

        return expr

    def _convert_sqrt(self, expr):
        r"""루트 변환: \sqrt{x} → sqrt {x}, \sqrt[n]{x} → root {n} of {x}"""
        # n차 루트: \sqrt[n]{x}
        pattern_n = r'\\sqrt\[([^\]]+)\]\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'
        expr = re.sub(pattern_n, lambda m: f"root {{{m.group(1)}}} of {{{m.group(2)}}}", expr)

        # 일반 루트: \sqrt{x}
        pattern = r'\\sqrt\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'
        for _ in range(5):
            new_expr = re.sub(pattern, lambda m: f"sqrt {{{m.group(1)}}}", expr)
            if new_expr == expr:
                break
            expr = new_expr

        return expr

    def _convert_scripts(self, expr):
        """
        지수와 아래첨자 변환
        x^2 → x^{2}
        x_i → x_{i}
        x^{2}_i → x_{i}^{2}
        """
        # 단일 문자 지수를 중괄호로 감싸기 (적분 등의 _는 제외)
        expr = re.sub(r'(?<!\\int)\^([a-zA-Z0-9+\-])\b', r'^{\1}', expr)
        expr = re.sub(r'(?<!\\int)_([a-zA-Z0-9+\-])\b', r'_{\1}', expr)

        return expr

    def _convert_limits(self, expr):
        r"""극한 변환: \lim_{x \to a} → lim from {x→a}"""
        # \lim_{x \to a}
        pattern = r'\\lim_\{([^{}]*(?:\\to|\\rightarrow)[^{}]*)\}'
        expr = re.sub(pattern, lambda m: f"lim from {{{m.group(1)}}}", expr)

        # \lim (아래첨자 없음)
        expr = re.sub(r'\\lim\b', 'lim', expr)

        return expr

    def _convert_integrals(self, expr):
        r"""적분 변환: \int_a^b f(x) dx → int _{a} ^{b} f(x) dx"""
        # 정적분: \int_{a}^{b} (중괄호 있음)
        pattern1 = r'\\int_\{([^{}]+)\}\^\{([^{}]+)\}'
        expr = re.sub(pattern1, lambda m: f"int _{{{m.group(1)}}} ^{{{m.group(2)}}}", expr)

        pattern2 = r'\\int\^\{([^{}]+)\}_\{([^{}]+)\}'
        expr = re.sub(pattern2, lambda m: f"int _{{{m.group(2)}}} ^{{{m.group(1)}}}", expr)

        # 혼합 형식: \int_a^{b} 또는 \int_{a}^b
        pattern_mixed1 = r'\\int_([a-zA-Z0-9])\^\{([^{}]+)\}'
        expr = re.sub(pattern_mixed1, lambda m: f"int _{{{m.group(1)}}} ^{{{m.group(2)}}}", expr)

        pattern_mixed2 = r'\\int_\{([^{}]+)\}\^([a-zA-Z0-9])'
        expr = re.sub(pattern_mixed2, lambda m: f"int _{{{m.group(1)}}} ^{{{m.group(2)}}}", expr)

        # 정적분: \int_a^b (중괄호 없음 - 단일 문자)
        pattern3 = r'\\int_([a-zA-Z0-9])\^([a-zA-Z0-9])'
        expr = re.sub(pattern3, lambda m: f"int _{{{m.group(1)}}} ^{{{m.group(2)}}}", expr)

        pattern4 = r'\\int\^([a-zA-Z0-9])_([a-zA-Z0-9])'
        expr = re.sub(pattern4, lambda m: f"int _{{{m.group(2)}}} ^{{{m.group(1)}}}", expr)

        # 부정적분: \int
        expr = re.sub(r'\\int\b', 'int', expr)

        return expr

    def _convert_summations(self, expr):
        r"""합 변환: \sum_{i=1}^{n} → sum _{i=1} ^{n}"""
        # \sum_{...}^{...}
        pattern1 = r'\\sum_\{([^{}]+)\}\^\{([^{}]+)\}'
        expr = re.sub(pattern1, lambda m: f"sum _{{{m.group(1)}}} ^{{{m.group(2)}}}", expr)

        # \sum^{...}_{...}
        pattern2 = r'\\sum\^\{([^{}]+)\}_\{([^{}]+)\}'
        expr = re.sub(pattern2, lambda m: f"sum _{{{m.group(2)}}} ^{{{m.group(1)}}}", expr)

        # \sum_{...} (아래첨자만)
        pattern3 = r'\\sum_\{([^{}]+)\}'
        expr = re.sub(pattern3, lambda m: f"sum _{{{m.group(1)}}}", expr)

        # \sum
        expr = re.sub(r'\\sum\b', 'sum', expr)

        return expr

    def _convert_functions(self, expr):
        """삼각함수 등 함수 변환"""
        functions = [
            'sin', 'cos', 'tan', 'cot', 'sec', 'csc',
            'arcsin', 'arccos', 'arctan',
            'sinh', 'cosh', 'tanh',
            'log', 'ln', 'exp',
            'max', 'min', 'sup', 'inf',
        ]

        for func in functions:
            expr = re.sub(rf'\\{func}\b', func, expr)

        return expr

    def _convert_brackets(self, expr):
        r"""괄호 변환: \left( \right) 등"""
        # 소괄호: \left( ... \right) → LEFT ( ... RIGHT )
        expr = re.sub(r'\\left\s*\(', ' LEFT (', expr)
        expr = re.sub(r'\\right\s*\)', ' RIGHT )', expr)

        # 중괄호: \left\{ ... \right\} → LEFT { ... RIGHT }
        expr = re.sub(r'\\left\s*\\?\{', ' LEFT {', expr)
        expr = re.sub(r'\\right\s*\\?\}', ' RIGHT }', expr)

        # 대괄호: \left[ ... \right] → LEFT [ ... RIGHT ]
        expr = re.sub(r'\\left\s*\[', ' LEFT [', expr)
        expr = re.sub(r'\\right\s*\]', ' RIGHT ]', expr)

        # 절댓값: \lvert, \rvert
        expr = re.sub(r'\\lvert', ' LEFT |', expr)
        expr = re.sub(r'\\rvert', ' RIGHT |', expr)

        # \left, \right 남은 것 제거 (다른 형태)
        expr = re.sub(r'\\left\s*', '', expr)
        expr = re.sub(r'\\right\s*', '', expr)

        # 명시적 대괄호 명령
        expr = re.sub(r'\\lbrack', '[', expr)
        expr = re.sub(r'\\rbrack', ']', expr)

        return expr

    def _convert_greek(self, expr):
        """그리스 문자 변환"""
        for latex, hwp in self.greek_letters.items():
            expr = re.sub(latex, hwp, expr)

        return expr

    def _convert_operators(self, expr):
        """수학 연산자 변환"""
        for latex, symbol in self.operators.items():
            expr = re.sub(latex, symbol, expr)

        return expr

    def _convert_parentheses(self, expr):
        """
        일반 소괄호 처리 (최소한의 변환만 수행)

        LaTeX의 \left, \right는 이미 _convert_brackets()에서 처리됨.
        일반 괄호 ()는 한글 수식에서 자동으로 처리되므로 그대로 유지.

        참고:
        - LaTeX에서 \left( \right)를 명시한 경우 → LEFT ( ... RIGHT ) (자동 크기)
        - 일반 괄호 ()는 그대로 → ( ... ) (일반 크기)
        """
        # 일반 괄호는 한글 수식에서 자동으로 처리되므로 변환하지 않음
        # 이미 _convert_brackets()에서 \left, \right는 처리 완료

        return expr

    def _cleanup(self, expr):
        """정리 작업"""
        # 불필요한 공백 제거
        expr = re.sub(r'\s+', ' ', expr)

        # LaTeX 명령어 남은 것 제거/변환
        expr = re.sub(r'\\text\{([^{}]+)\}', r'\1', expr)
        expr = re.sub(r'\\mathrm\{([^{}]+)\}', r'\1', expr)
        expr = re.sub(r'\\mathbb\{([^{}]+)\}', r'\1', expr)  # 블랙보드 볼드 (예: \mathbb{R})
        expr = re.sub(r'\\mathcal\{([^{}]+)\}', r'\1', expr)  # 캘리그래피 (예: \mathcal{F})
        expr = re.sub(r'\\mathbf\{([^{}]+)\}', r'\1', expr)  # 볼드
        expr = re.sub(r'\\mathit\{([^{}]+)\}', r'\1', expr)  # 이탤릭

        # 공백 명령어
        expr = re.sub(r'\\,', ' ', expr)  # 얇은 공백
        expr = re.sub(r'\\:', ' ', expr)  # 중간 공백
        expr = re.sub(r'\\;', '  ', expr) # 넓은 공백
        expr = re.sub(r'\\quad', '    ', expr)  # quad 공백
        expr = re.sub(r'\\qquad', '        ', expr)  # qquad 공백
        expr = re.sub(r'\\\\', '', expr)  # 줄바꿈

        # 특수 문자
        expr = re.sub(r'\\%', '%', expr)  # 퍼센트
        expr = re.sub(r'\\_', '_', expr)  # 언더스코어

        # 남아있는 백슬래시 제거 (알 수 없는 명령어)
        # expr = re.sub(r'\\([a-zA-Z]+)', r'\1', expr)  # 조심스럽게 사용

        return expr.strip()


# 테스트 함수
def test_converter():
    """변환 테스트"""
    converter = LatexToHwpConverter()

    test_cases = [
        # 기본
        ("x^2", "x^{2}"),
        ("x_i", "x_{i}"),
        ("x^{2}", "x^{2}"),

        # 분수
        (r"\frac{a}{b}", "{a} over {b}"),
        (r"\frac{x+1}{x-1}", "{x+1} over {x-1}"),
        (r"\frac{\frac{a}{b}}{c}", "{{a} over {b}} over {c}"),

        # 루트
        (r"\sqrt{x}", "sqrt {x}"),
        (r"\sqrt{x^2+1}", "sqrt {x^{2}+1}"),
        (r"\sqrt[3]{x}", "root {3} of {x}"),
        (r"\sqrt[4]{2}", "root {4} of {2}"),

        # 극한
        (r"\lim_{x \to \infty}", "lim from {x → ∞}"),
        (r"\lim_{x \to 0}", "lim from {x → 0}"),

        # 적분
        (r"\int_0^1 f(x) dx", "int _{0} ^{1} f(x) dx"),
        (r"\int f(x) dx", "int f(x) dx"),

        # 복합
        (r"\frac{\sqrt{x^2-4x+9} - 3}{x-4}", "{sqrt {x^{2}-4x+9} - 3} over {x-4}"),
        (r"\lim_{x \to \infty} \frac{f(x)-2}{x^2-x}", "lim from {x → ∞} {f(x)-2} over {x^{2}-x}"),
    ]

    print("=== LaTeX to HWP Converter Test ===\n")

    for latex, expected in test_cases:
        result = converter.convert(latex)
        status = "[OK]" if result == expected else "[FAIL]"
        print(f"{status} Input:    {latex}")
        print(f"  Expected: {expected}")
        print(f"  Result:   {result}")
        if result != expected:
            print(f"  MISMATCH!")
        print()


if __name__ == "__main__":
    test_converter()
