"""
Math Renderer Utility
LaTeX 수식 및 그래프를 이미지로 렌더링
"""

import matplotlib
matplotlib.use('Agg')  # GUI 백엔드 사용 안 함
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image
import io
from typing import Dict, Optional


class MathRenderer:
    """LaTeX 수식 및 그래프 렌더링 유틸리티"""

    def __init__(self):
        """초기화 - GraphRenderer도 함께 로드"""
        self._graph_renderer = None

    @property
    def graph_renderer(self):
        """GraphRenderer 지연 로딩"""
        if self._graph_renderer is None:
            from .graph_renderer import GraphRenderer
            self._graph_renderer = GraphRenderer()
        return self._graph_renderer

    @staticmethod
    def render_latex_to_image(latex_text: str, fontsize: int = 14, dpi: int = 150) -> Image.Image:
        """
        LaTeX 텍스트를 이미지로 렌더링

        Args:
            latex_text: LaTeX 형식 텍스트
            fontsize: 폰트 크기
            dpi: 해상도

        Returns:
            PIL Image 객체
        """
        try:
            # Figure 생성
            fig = plt.figure(figsize=(10, 2))
            fig.patch.set_facecolor('white')

            # LaTeX 텍스트 렌더링
            text = fig.text(0.5, 0.5, latex_text,
                          ha='center', va='center',
                          fontsize=fontsize,
                          usetex=False)  # usetex=False로 matplotlib의 내장 렌더러 사용

            # Canvas 생성
            canvas = FigureCanvasAgg(fig)
            canvas.draw()

            # 이미지로 변환
            buf = io.BytesIO()
            canvas.print_png(buf, dpi=dpi, bbox_inches='tight')
            buf.seek(0)
            img = Image.open(buf)

            plt.close(fig)
            return img

        except Exception as e:
            print(f"LaTeX 렌더링 실패: {e}")
            # 실패 시 텍스트만 표시하는 간단한 이미지 생성
            fig = plt.figure(figsize=(10, 2))
            fig.text(0.5, 0.5, "LaTeX 렌더링 실패", ha='center', va='center')
            canvas = FigureCanvasAgg(fig)
            canvas.draw()
            buf = io.BytesIO()
            canvas.print_png(buf, dpi=dpi)
            buf.seek(0)
            img = Image.open(buf)
            plt.close(fig)
            return img

    def render_graph_from_spec(self, graph_spec: Dict) -> Optional[Image.Image]:
        """
        graph_spec 딕셔너리를 받아 그래프 이미지 생성

        Args:
            graph_spec: matplotlib graph specification 딕셔너리
                예: {
                    "type": "korean_textbook",
                    "functions": [{"expression": "x**2", "label": "y=f(x)"}],
                    "x_range": [-2, 4],
                    ...
                }

        Returns:
            PIL Image 객체, 실패 시 None
        """
        try:
            return self.graph_renderer.render(graph_spec)
        except Exception as e:
            print(f"그래프 렌더링 실패: {e}")
            import traceback
            traceback.print_exc()
            return None

    def render_graph_to_file(self, graph_spec: Dict, output_path: str) -> bool:
        """
        graph_spec을 받아 파일로 직접 저장

        Args:
            graph_spec: graph specification 딕셔너리
            output_path: 저장 경로 (PNG)

        Returns:
            bool: 성공 여부
        """
        try:
            return self.graph_renderer.render_to_file(graph_spec, output_path)
        except Exception as e:
            print(f"그래프 파일 저장 실패: {e}")
            return False

    @staticmethod
    def preview_latex(latex_text: str) -> str:
        """
        LaTeX 미리보기용 HTML 생성 (선택적 기능)

        Args:
            latex_text: LaTeX 텍스트

        Returns:
            HTML 문자열
        """
        # MathJax를 사용한 웹 미리보기 (나중에 확장 가능)
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
            <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
        </head>
        <body>
            <div style="padding: 20px; font-size: 16px;">
                {latex_text}
            </div>
        </body>
        </html>
        """
        return html


# 테스트 코드
if __name__ == "__main__":
    renderer = MathRenderer()
    test_latex = r"$f(x) = x^2 + 2x + 1$에서 $f'(x) = 2x + 2$"
    img = renderer.render_latex_to_image(test_latex)
    print(f"렌더링 성공: {img.size}")
