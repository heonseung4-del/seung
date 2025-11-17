"""
그래프 생성 통합 테스트
killer의 GraphRenderer를 new_killer에 통합한 기능을 테스트합니다.
"""

import os
import sys

# 경로 설정
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from utils.graph_renderer import GraphRenderer
from utils.math_renderer import MathRenderer


def test_graph_renderer():
    """GraphRenderer 직접 테스트"""
    print("=" * 60)
    print("1. GraphRenderer 직접 테스트")
    print("=" * 60)

    renderer = GraphRenderer()

    # 테스트 1: 한국 교과서 스타일 그래프
    print("\n[테스트 1] 한국 교과서 스타일 그래프")
    graph_spec = {
        "type": "korean_textbook",
        "functions": [
            {"expression": "x**2 - 2*x", "label": "y=f(x)"}
        ],
        "x_range": [-1.5, 4.5],
        "y_range": [-1.5, 3.5],
        "points": [
            {"x": 2.5, "y": 0, "label": "a"}
        ],
        "show_origin": True
    }

    img = renderer.render(graph_spec)
    if img:
        output_path = os.path.join(current_dir, "test_graph_korean_textbook.png")
        img.save(output_path)
        print(f"[OK] 성공: {output_path}")
        print(f"     크기: {img.size}")
    else:
        print("[FAIL] 실패: 그래프 렌더링 실패")

    # 테스트 2: 삼각함수 그래프
    print("\n[테스트 2] 삼각함수 그래프")
    graph_spec2 = {
        "type": "function_plot",
        "functions": [
            {"expression": "sin(x)", "color": "blue", "label": "y=sin(x)"},
            {"expression": "cos(x)", "color": "red", "label": "y=cos(x)"}
        ],
        "x_range": [-6.3, 6.3],
        "title": "삼각함수 그래프"
    }

    img2 = renderer.render(graph_spec2)
    if img2:
        output_path2 = os.path.join(current_dir, "test_graph_trigonometric.png")
        img2.save(output_path2)
        print(f"[OK] 성공: {output_path2}")
        print(f"     크기: {img2.size}")
    else:
        print("[FAIL] 실패: 그래프 렌더링 실패")


def test_math_renderer_integration():
    """MathRenderer를 통한 그래프 렌더링 테스트"""
    print("\n" + "=" * 60)
    print("2. MathRenderer 통합 테스트")
    print("=" * 60)

    renderer = MathRenderer()

    print("\n[테스트 3] MathRenderer.render_graph_from_spec()")
    graph_spec = {
        "type": "korean_textbook",
        "functions": [
            {"expression": "x**3 - 3*x", "label": "y=f(x)"}
        ],
        "x_range": [-2.5, 2.5],
        "y_range": [-3, 3],
        "points": [
            {"x": -1, "y": 2, "label": "극대"},
            {"x": 1, "y": -2, "label": "극소"}
        ]
    }

    img = renderer.render_graph_from_spec(graph_spec)
    if img:
        output_path = os.path.join(current_dir, "test_graph_via_math_renderer.png")
        img.save(output_path)
        print(f"[OK] 성공: {output_path}")
        print(f"   크기: {img.size}")
    else:
        print("[FAIL] 실패: 그래프 렌더링 실패")

    print("\n[테스트 4] MathRenderer.render_graph_to_file()")
    output_path = os.path.join(current_dir, "test_graph_direct_save.png")
    success = renderer.render_graph_to_file(graph_spec, output_path)
    if success:
        print(f"[OK] 성공: {output_path}")
    else:
        print("[FAIL] 실패: 파일 저장 실패")


def test_various_graph_types():
    """다양한 그래프 타입 테스트"""
    print("\n" + "=" * 60)
    print("3. 다양한 그래프 타입 테스트")
    print("=" * 60)

    renderer = GraphRenderer()

    # 기하 도형
    print("\n[테스트 5] 기하 도형 (삼각형)")
    geo_spec = {
        "type": "geometric",
        "shapes": [
            {
                "shape": "triangle",
                "vertices": [[0, 0], [4, 0], [2, 3]],
                "color": "lightblue",
                "edge_color": "blue"
            }
        ],
        "points": [
            {"coords": [0, 0], "label": "A"},
            {"coords": [4, 0], "label": "B"},
            {"coords": [2, 3], "label": "C"}
        ],
        "title": "삼각형 ABC"
    }

    img = renderer.render(geo_spec)
    if img:
        output_path = os.path.join(current_dir, "test_graph_geometric.png")
        img.save(output_path)
        print(f"[OK] 성공: {output_path}")
    else:
        print("[FAIL] 실패")

    # 수직선
    print("\n[테스트 6] 수직선 (구간)")
    number_line_spec = {
        "type": "number_line",
        "range": [-5, 5],
        "intervals": [
            {"start": -2, "end": 3, "style": "closed-open", "color": "blue"}
        ],
        "points": [
            {"value": 0, "label": "0", "color": "red"}
        ]
    }

    img = renderer.render(number_line_spec)
    if img:
        output_path = os.path.join(current_dir, "test_graph_number_line.png")
        img.save(output_path)
        print(f"[OK] 성공: {output_path}")
    else:
        print("[FAIL] 실패")


def main():
    """메인 테스트 실행"""
    print("\n")
    print("=" * 60)
    print("       그래프 생성 통합 테스트")
    print("=" * 60)
    print()

    try:
        test_graph_renderer()
        test_math_renderer_integration()
        test_various_graph_types()

        print("\n" + "=" * 60)
        print("[OK] 모든 테스트 완료!")
        print("=" * 60)
        print(f"\n생성된 파일 위치: {current_dir}")
        print("\n생성된 파일 목록:")
        for filename in os.listdir(current_dir):
            if filename.startswith("test_graph_") and filename.endswith(".png"):
                print(f"  - {filename}")

    except Exception as e:
        print(f"\n[FAIL] 테스트 실패: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
