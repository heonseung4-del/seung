"""
Graph Renderer Module
그래프 렌더링 모듈 - 수학 문제 시각화

이 모듈은 다음 기능을 제공합니다:
1. 함수 그래프 렌더링 (다항함수, 삼각함수, 지수/로그 함수)
2. 기하 도형 렌더링 (삼각형, 원, 다각형)
3. 수직선 렌더링 (부등식, 구간)
4. 좌표평면 렌더링 (점, 벡터, 선분)
"""

import matplotlib
matplotlib.use('Agg')  # GUI 없이 사용
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import sympy as sp
from PIL import Image
import io
import re
from typing import Dict, List, Optional, Tuple


class GraphRenderer:
    """수학 그래프 렌더링 클래스"""

    def __init__(self):
        """초기화 및 한글 폰트 설정"""
        self.setup_korean_font()
        self.default_dpi = 150
        self.default_figsize = (6, 4.5)

    def setup_korean_font(self):
        """한글 폰트 설정"""
        try:
            # Windows 기본 한글 폰트
            plt.rcParams['font.family'] = 'Malgun Gothic'  # 맑은 고딕
            plt.rcParams['axes.unicode_minus'] = False  # 마이너스 기호 깨짐 방지
        except:
            try:
                # 대체 폰트
                plt.rcParams['font.family'] = 'NanumGothic'
            except:
                print("경고: 한글 폰트 설정 실패 - 한글이 깨질 수 있습니다")

    @staticmethod
    def sanitize_latex(text: str) -> str:
        """
        LaTeX 수식을 matplotlib mathtext 호환 형식으로 변환

        Args:
            text: 원본 텍스트 (LaTeX 포함 가능)

        Returns:
            정제된 텍스트
        """
        if not text or not isinstance(text, str):
            return text

        # $$...$$ (display math) → $...$ (inline math) 변환
        # matplotlib mathtext는 display math를 지원하지 않음
        text = re.sub(r'\$\$([^\$]+)\$\$', r'$\1$', text)

        return text

    def render(self, viz_spec: Dict) -> Optional[Image.Image]:
        """
        시각화 사양에 따라 그래프 렌더링

        Args:
            viz_spec: 시각화 사양 딕셔너리

        Returns:
            PIL Image 객체 (실패 시 None)
        """
        if not viz_spec or not isinstance(viz_spec, dict):
            return None

        viz_type = viz_spec.get("type", "").lower()

        try:
            if viz_type == "function_plot":
                return self.render_function_plot(viz_spec)
            elif viz_type == "korean_textbook":
                return self.render_korean_textbook(viz_spec)
            elif viz_type == "geometric":
                return self.render_geometric(viz_spec)
            elif viz_type == "number_line":
                return self.render_number_line(viz_spec)
            elif viz_type == "coordinate":
                return self.render_coordinate(viz_spec)
            else:
                print(f"지원하지 않는 시각화 타입: {viz_type}")
                return None
        except Exception as e:
            print(f"그래프 렌더링 오류 ({viz_type}): {e}")
            import traceback
            traceback.print_exc()
            return None

    def render_korean_textbook(self, spec: Dict) -> Optional[Image.Image]:
        """
        한국 수학 교과서 스타일 그래프 렌더링

        Args:
            spec: {
                "functions": [{"expression": "x**2 - 2*x", "label": "y=f(x)"}],
                "x_range": [-1.5, 4.5],
                "y_range": [-1.5, 3.5],  # 선택사항
                "points": [{"x": 2.5, "y": 0, "label": "a"}],  # x축 위 점들
                "show_origin": True,  # 원점 O 표시 (기본값: True)
                "show_grid": False,  # 격자 표시 (기본값: False)
                "function_label_position": [3.8, 2.5],  # 함수식 위치 (선택)
            }

        Returns:
            PIL Image
        """
        fig, ax = plt.subplots(figsize=(7, 5), dpi=200)

        # X, Y 범위
        x_range = spec.get("x_range", [-2, 5])
        x_values = np.linspace(x_range[0], x_range[1], 1000)

        # 함수 그리기
        functions = spec.get("functions", [])
        for func_data in functions:
            expression = func_data.get("expression", "")
            if not expression:
                continue

            y_values = self.safe_eval_expression(expression, x_values)
            if y_values is None:
                continue

            # 한국 교과서 스타일: 얇고 부드러운 검은 선
            ax.plot(x_values, y_values, 'k-', linewidth=1.2)

            # 함수식 표시
            label = func_data.get("label", "")
            if label:
                # LaTeX 수식 정제 ($$...$$ → $...$)
                label = self.sanitize_latex(label)
                label_pos = spec.get("function_label_position")
                if label_pos:
                    ax.text(label_pos[0], label_pos[1], f'${label}$',
                           fontsize=11, style='italic')
                else:
                    # 자동 위치 (그래프 오른쪽 상단)
                    ax.text(x_range[1] * 0.85, max(y_values) * 0.9, f'${label}$',
                           fontsize=11, style='italic')

        # Y 범위 설정
        if spec.get("y_range"):
            ax.set_ylim(spec["y_range"])

        # 축 스타일 설정 (한국 교과서 스타일)
        ax.spines['left'].set_position('zero')
        ax.spines['bottom'].set_position('zero')
        ax.spines['right'].set_visible(False)
        ax.spines['top'].set_visible(False)
        ax.spines['left'].set_linewidth(0.8)
        ax.spines['bottom'].set_linewidth(0.8)

        # 화살표 추가
        x_lim = ax.get_xlim()
        y_lim = ax.get_ylim()

        arrow_size = 0.015 * (x_lim[1] - x_lim[0])
        ax.annotate('', xy=(x_lim[1], 0), xytext=(x_lim[1] - arrow_size, 0),
                   arrowprops=dict(arrowstyle='->', lw=0.8, color='black'))
        ax.annotate('', xy=(0, y_lim[1]), xytext=(0, y_lim[1] - arrow_size),
                   arrowprops=dict(arrowstyle='->', lw=0.8, color='black'))

        # x, y 레이블
        ax.text(x_lim[1] * 0.98, -0.15 * (y_lim[1] - y_lim[0]), 'x',
               fontsize=11, va='top', ha='right')
        ax.text(-0.08 * (x_lim[1] - x_lim[0]), y_lim[1] * 0.98, 'y',
               fontsize=11, ha='right', va='top')

        # 원점 표시
        if spec.get("show_origin", True):
            ax.plot(0, 0, 'ko', markersize=2)
            ax.text(-0.1 * (x_lim[1] - x_lim[0]), -0.1 * (y_lim[1] - y_lim[0]),
                   'O', fontsize=10, ha='right', va='top')

        # 특정 점 표시 (x축 위의 점들)
        points = spec.get("points", [])
        for point in points:
            x = point.get("x", 0)
            y = point.get("y", 0)
            label = point.get("label", "")

            ax.plot([x], [y], 'ko', markersize=3.5)

            if label:
                # LaTeX 수식 정제
                label = self.sanitize_latex(label)
                offset_y = -0.15 * (y_lim[1] - y_lim[0]) if y == 0 else 0.1 * (y_lim[1] - y_lim[0])
                ax.text(x, offset_y, label, fontsize=10, ha='center', va='top' if y == 0 else 'bottom')

        # 축 눈금 제거 (깔끔한 스타일)
        ax.set_xticks([])
        ax.set_yticks([])

        # 격자 제거 (기본값)
        if spec.get("show_grid", False):
            ax.grid(True, alpha=0.2, linestyle='--')
        else:
            ax.grid(False)

        # 배경 흰색
        ax.set_facecolor('white')
        fig.patch.set_facecolor('white')

        plt.tight_layout()
        return self._fig_to_image(fig)

    def render_function_plot(self, spec: Dict) -> Optional[Image.Image]:
        """
        함수 그래프 렌더링

        Args:
            spec: {
                "functions": [{"expression": "x**2", "color": "blue", "label": "f(x)"}],
                "x_range": [-5, 5],
                "y_range": [-2, 10],  # 선택사항
                "points": [{"x": 0, "y": 0, "label": "원점", "color": "red"}],
                "vertical_lines": [{"x": 2, "style": "dashed", "label": "대칭축"}],
                "horizontal_lines": [{"y": 0, "style": "solid"}],
                "title": "그래프 제목"
            }

        Returns:
            PIL Image
        """
        fig, ax = plt.subplots(figsize=self.default_figsize)

        # X 범위
        x_range = spec.get("x_range", [-5, 5])
        x_values = np.linspace(x_range[0], x_range[1], 500)

        # 함수 그리기
        functions = spec.get("functions", [])
        for func_data in functions:
            expression = func_data.get("expression", "")
            if not expression:
                continue

            y_values = self.safe_eval_expression(expression, x_values)
            if y_values is None:
                continue

            color = func_data.get("color", "blue")
            label = func_data.get("label", "")
            linewidth = func_data.get("linewidth", 2)

            # Shape 검증
            if len(x_values) != len(y_values):
                print(f"Warning: x and y shape mismatch: {len(x_values)} vs {len(y_values)}")
                min_len = min(len(x_values), len(y_values))
                x_values = x_values[:min_len]
                y_values = y_values[:min_len]

            ax.plot(x_values, y_values, color=color, label=label, linewidth=linewidth)

        # Y 범위 설정 (지정되지 않으면 자동)
        if spec.get("y_range"):
            ax.set_ylim(spec["y_range"])

        # 특수 점 표시
        points = spec.get("points", [])
        for point in points:
            x = point.get("x", 0)
            y = point.get("y", 0)
            color = point.get("color", "red")
            size = point.get("size", 100)
            label = point.get("label", "")

            ax.scatter([x], [y], color=color, s=size, zorder=5, edgecolors='black', linewidths=1)

            if label:
                ax.annotate(label, (x, y), xytext=(5, 5), textcoords='offset points',
                           fontsize=10, bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))

        # 수직선 표시
        vertical_lines = spec.get("vertical_lines", [])
        for vline in vertical_lines:
            x = vline.get("x", 0)
            style = vline.get("style", "dashed")
            color = vline.get("color", "gray")
            label = vline.get("label", "")

            ax.axvline(x, linestyle=style, color=color, alpha=0.7, label=label if label else None)

        # 수평선 표시
        horizontal_lines = spec.get("horizontal_lines", [])
        for hline in horizontal_lines:
            y = hline.get("y", 0)
            style = hline.get("style", "solid")
            color = hline.get("color", "gray")
            label = hline.get("label", "")

            ax.axhline(y, linestyle=style, color=color, alpha=0.7, label=label if label else None)

        # 스타일 설정
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.axhline(0, color='black', linewidth=0.8)
        ax.axvline(0, color='black', linewidth=0.8)

        # 범례
        if any(f.get("label") for f in functions) or any(p.get("label") for p in points):
            ax.legend(loc='best', fontsize=9)

        # 제목
        title = spec.get("title", "")
        if title:
            title = self.sanitize_latex(title)
            ax.set_title(title, fontsize=12, fontweight='bold')

        ax.set_xlabel("x", fontsize=10)
        ax.set_ylabel("y", fontsize=10)

        return self._fig_to_image(fig)

    def render_geometric(self, spec: Dict) -> Optional[Image.Image]:
        """
        기하 도형 렌더링

        Args:
            spec: {
                "shapes": [
                    {"shape": "triangle", "vertices": [[0,0], [4,0], [2,3]], "color": "lightblue"},
                    {"shape": "circle", "center": [2,1], "radius": 1.5, "color": "lightyellow"}
                ],
                "points": [{"coords": [0, 0], "label": "A", "color": "red"}],
                "segments": [{"start": [0,0], "end": [4,0], "label": "4", "style": "solid"}],
                "title": "도형 제목"
            }
        """
        fig, ax = plt.subplots(figsize=self.default_figsize)
        ax.set_aspect('equal')

        # 도형 그리기
        shapes = spec.get("shapes", [])
        for shape_data in shapes:
            shape_type = shape_data.get("shape", "").lower()

            if shape_type == "triangle":
                vertices = shape_data.get("vertices", [])
                if len(vertices) >= 3:
                    triangle = patches.Polygon(vertices,
                                              facecolor=shape_data.get("color", "lightblue"),
                                              edgecolor=shape_data.get("edge_color", "blue"),
                                              linewidth=2)
                    ax.add_patch(triangle)

            elif shape_type == "circle":
                center = shape_data.get("center", [0, 0])
                radius = shape_data.get("radius", 1)
                circle = patches.Circle(center, radius,
                                       facecolor=shape_data.get("color", "lightblue"),
                                       edgecolor=shape_data.get("edge_color", "blue"),
                                       linewidth=2)
                ax.add_patch(circle)

            elif shape_type == "rectangle":
                bottom_left = shape_data.get("bottom_left", [0, 0])
                width = shape_data.get("width", 2)
                height = shape_data.get("height", 1)
                rect = patches.Rectangle(bottom_left, width, height,
                                        facecolor=shape_data.get("color", "lightblue"),
                                        edgecolor=shape_data.get("edge_color", "blue"),
                                        linewidth=2)
                ax.add_patch(rect)

            elif shape_type == "polygon":
                vertices = shape_data.get("vertices", [])
                if len(vertices) >= 3:
                    poly = patches.Polygon(vertices,
                                          facecolor=shape_data.get("color", "lightblue"),
                                          edgecolor=shape_data.get("edge_color", "blue"),
                                          linewidth=2)
                    ax.add_patch(poly)

        # 점 표시
        points = spec.get("points", [])
        for point in points:
            coords = point.get("coords", [0, 0])
            color = point.get("color", "red")
            size = point.get("size", 100)
            label = point.get("label", "")

            ax.scatter([coords[0]], [coords[1]], color=color, s=size, zorder=5, edgecolors='black')

            if label:
                ax.annotate(label, coords, xytext=(5, 5), textcoords='offset points',
                           fontsize=11, fontweight='bold')

        # 선분 표시
        segments = spec.get("segments", [])
        for segment in segments:
            start = segment.get("start", [0, 0])
            end = segment.get("end", [1, 1])
            style = segment.get("style", "solid")
            color = segment.get("color", "black")
            label = segment.get("label", "")

            ax.plot([start[0], end[0]], [start[1], end[1]],
                   linestyle=style, color=color, linewidth=2)

            if label:
                # 선분 중점에 레이블
                label = self.sanitize_latex(label)
                mid_x = (start[0] + end[0]) / 2
                mid_y = (start[1] + end[1]) / 2
                ax.text(mid_x, mid_y, label, fontsize=10, ha='center',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))

        # 스타일
        ax.grid(True, alpha=0.3)
        ax.axhline(0, color='black', linewidth=0.5)
        ax.axvline(0, color='black', linewidth=0.5)

        # 축 범위 자동 조정
        ax.autoscale()
        ax.set_xlabel("x", fontsize=10)
        ax.set_ylabel("y", fontsize=10)

        # 제목
        title = spec.get("title", "")
        if title:
            title = self.sanitize_latex(title)
            ax.set_title(title, fontsize=12, fontweight='bold')

        return self._fig_to_image(fig)

    def render_number_line(self, spec: Dict) -> Optional[Image.Image]:
        """
        수직선 렌더링

        Args:
            spec: {
                "range": [-5, 5],
                "intervals": [
                    {"start": -2, "end": 3, "style": "closed-open", "color": "blue"}
                ],
                "points": [{"value": 0, "label": "0", "color": "red"}],
                "title": "수직선 제목"
            }
        """
        fig, ax = plt.subplots(figsize=(8, 2))

        # 범위
        num_range = spec.get("range", [-5, 5])

        # 기본 수직선
        ax.plot(num_range, [0, 0], 'k-', linewidth=2)
        ax.set_ylim(-0.5, 0.5)
        ax.set_xlim(num_range[0] - 0.5, num_range[1] + 0.5)

        # 눈금 표시
        ticks = list(range(int(num_range[0]), int(num_range[1]) + 1))
        for tick in ticks:
            ax.plot([tick, tick], [-0.05, 0.05], 'k-', linewidth=1)
            ax.text(tick, -0.15, str(tick), ha='center', fontsize=9)

        # 구간 표시
        intervals = spec.get("intervals", [])
        for interval in intervals:
            start = interval.get("start", 0)
            end = interval.get("end", 1)
            style = interval.get("style", "closed-closed")
            color = interval.get("color", "blue")

            # 구간 선
            ax.plot([start, end], [0, 0], color=color, linewidth=6, alpha=0.5, zorder=3)

            # 끝점 스타일
            if "closed" in style.split("-")[0]:
                ax.plot([start], [0], 'o', color=color, markersize=10, zorder=4)
            else:
                ax.plot([start], [0], 'o', color=color, markersize=10,
                       markerfacecolor='white', markeredgewidth=2, zorder=4)

            if "closed" in style.split("-")[1] if "-" in style else "closed" in style:
                ax.plot([end], [0], 'o', color=color, markersize=10, zorder=4)
            else:
                ax.plot([end], [0], 'o', color=color, markersize=10,
                       markerfacecolor='white', markeredgewidth=2, zorder=4)

        # 특정 점 표시
        points = spec.get("points", [])
        for point in points:
            value = point.get("value", 0)
            label = point.get("label", "")
            color = point.get("color", "red")

            ax.plot([value], [0], 'o', color=color, markersize=10, zorder=5)

            if label:
                label = self.sanitize_latex(label)
                ax.text(value, 0.25, label, ha='center', fontsize=10, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

        # 스타일
        ax.set_yticks([])
        ax.spines['left'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['top'].set_visible(False)
        ax.spines['bottom'].set_visible(False)

        # 제목
        title = spec.get("title", "")
        if title:
            ax.set_title(title, fontsize=12, fontweight='bold', pad=15)

        return self._fig_to_image(fig)

    def render_coordinate(self, spec: Dict) -> Optional[Image.Image]:
        """
        좌표평면 렌더링

        Args:
            spec: {
                "x_range": [-3, 3],
                "y_range": [-3, 3],
                "points": [{"x": 1, "y": 2, "label": "P", "color": "red"}],
                "vectors": [{"start": [0,0], "end": [2,1], "label": "v", "color": "blue"}],
                "segments": [{"start": [0,0], "end": [3,0], "style": "solid"}],
                "title": "좌표평면"
            }
        """
        fig, ax = plt.subplots(figsize=self.default_figsize)
        ax.set_aspect('equal')

        # 범위
        x_range = spec.get("x_range", [-3, 3])
        y_range = spec.get("y_range", [-3, 3])
        ax.set_xlim(x_range)
        ax.set_ylim(y_range)

        # 점 표시
        points = spec.get("points", [])
        for point in points:
            x = point.get("x", 0)
            y = point.get("y", 0)
            color = point.get("color", "red")
            size = point.get("size", 100)
            label = point.get("label", "")

            ax.scatter([x], [y], color=color, s=size, zorder=5, edgecolors='black')

            if label:
                ax.annotate(label, (x, y), xytext=(5, 5), textcoords='offset points',
                           fontsize=11, fontweight='bold')

        # 벡터 표시
        vectors = spec.get("vectors", [])
        for vector in vectors:
            start = vector.get("start", [0, 0])
            end = vector.get("end", [1, 1])
            color = vector.get("color", "blue")
            label = vector.get("label", "")

            dx = end[0] - start[0]
            dy = end[1] - start[1]

            ax.arrow(start[0], start[1], dx, dy,
                    head_width=0.15, head_length=0.15, fc=color, ec=color,
                    linewidth=2, zorder=4)

            if label:
                label = self.sanitize_latex(label)
                mid_x = (start[0] + end[0]) / 2
                mid_y = (start[1] + end[1]) / 2
                ax.text(mid_x, mid_y, label, fontsize=10, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))

        # 선분 표시
        segments = spec.get("segments", [])
        for segment in segments:
            start = segment.get("start", [0, 0])
            end = segment.get("end", [1, 1])
            style = segment.get("style", "solid")
            color = segment.get("color", "black")

            ax.plot([start[0], end[0]], [start[1], end[1]],
                   linestyle=style, color=color, linewidth=2)

        # 스타일
        ax.grid(True, alpha=0.3)
        ax.axhline(0, color='black', linewidth=0.8)
        ax.axvline(0, color='black', linewidth=0.8)
        ax.set_xlabel("x", fontsize=10)
        ax.set_ylabel("y", fontsize=10)

        # 제목
        title = spec.get("title", "")
        if title:
            title = self.sanitize_latex(title)
            ax.set_title(title, fontsize=12, fontweight='bold')

        return self._fig_to_image(fig)

    def safe_eval_expression(self, expr_str: str, x_values: np.ndarray) -> Optional[np.ndarray]:
        """
        수식 문자열을 안전하게 평가

        Args:
            expr_str: Python 수식 문자열 (예: "x**2 - 4*x + 3")
            x_values: numpy 배열

        Returns:
            계산된 y 값들 (numpy 배열), 실패 시 None
        """
        try:
            # sympy로 파싱 (안전성 검증)
            x = sp.Symbol('x')

            # 기본 함수들 추가
            local_dict = {
                'x': x,
                'sin': sp.sin,
                'cos': sp.cos,
                'tan': sp.tan,
                'exp': sp.exp,
                'log': sp.log,
                'sqrt': sp.sqrt,
                'abs': sp.Abs,
                'pi': sp.pi,
                'e': sp.E
            }

            expr = sp.sympify(expr_str, locals=local_dict)

            # numpy 함수로 변환
            func = sp.lambdify(x, expr, modules=['numpy'])

            # 계산
            return func(x_values)

        except Exception as e:
            print(f"수식 평가 실패: {expr_str}, 오류: {e}")
            return None

    def render_to_file(self, viz_spec: Dict, output_path: str) -> bool:
        """
        그래프를 파일로 직접 저장

        Args:
            viz_spec: 시각화 사양 딕셔너리
            output_path: 출력 파일 경로

        Returns:
            bool: 성공 여부
        """
        try:
            img = self.render(viz_spec)
            if img:
                img.save(output_path, format='PNG', dpi=(300, 300))
                return True
            return False
        except Exception as e:
            print(f"파일 저장 실패: {e}")
            return False

    def _fig_to_image(self, fig) -> Optional[Image.Image]:
        """matplotlib Figure를 PIL Image로 변환"""
        try:
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=self.default_dpi,
                       bbox_inches='tight', facecolor='white')
            plt.close(fig)
            buf.seek(0)
            return Image.open(buf)
        except Exception as e:
            print(f"Figure → Image 변환 실패: {e}")
            plt.close(fig)
            return None


# 모듈 테스트
if __name__ == "__main__":
    renderer = GraphRenderer()

    # 테스트 1: 함수 그래프
    test_func_spec = {
        "type": "function_plot",
        "functions": [
            {"expression": "x**2 - 4*x + 3", "color": "blue", "label": "f(x)"}
        ],
        "x_range": [-1, 5],
        "points": [
            {"x": 2, "y": -1, "label": "정점(2, -1)", "color": "red"}
        ],
        "vertical_lines": [
            {"x": 2, "style": "dashed", "label": "대칭축", "color": "gray"}
        ],
        "title": "이차함수 f(x) = x² - 4x + 3"
    }

    img = renderer.render(test_func_spec)
    if img:
        img.save("test_function_plot.png")
        print("함수 그래프 테스트 성공: test_function_plot.png")

    # 테스트 2: 기하 도형
    test_geo_spec = {
        "type": "geometric",
        "shapes": [
            {"shape": "triangle", "vertices": [[0, 0], [4, 0], [2, 3]],
             "color": "lightblue", "edge_color": "blue"}
        ],
        "points": [
            {"coords": [0, 0], "label": "A"},
            {"coords": [4, 0], "label": "B"},
            {"coords": [2, 3], "label": "C"}
        ],
        "title": "삼각형 ABC"
    }

    img = renderer.render(test_geo_spec)
    if img:
        img.save("test_geometric.png")
        print("기하 도형 테스트 성공: test_geometric.png")
