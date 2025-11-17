"""
HWP Exporter for Math Analyzer (new_killer)
Exports problem analyses, practice problems, and twin problems to HWP format
Uses LaTeX to HWP native equation conversion
Supports graph image insertion from matplotlib graph_spec
"""

import os
import sys
import re
import time
import tempfile
from typing import Dict, List, Any, Optional

from .latex_to_hwp_equation import LatexToHwpConverter
from .math_renderer import MathRenderer

# pyhwpx import
try:
    from pyhwpx import Hwp
    PYHWPX_AVAILABLE = True
except ImportError:
    PYHWPX_AVAILABLE = False
    print("[WARNING] pyhwpx를 불러올 수 없습니다. HWP 내보내기가 불가능합니다.")

# HwpController import (미주 기능용)
try:
    common_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'common')
    if common_path not in sys.path:
        sys.path.append(common_path)
    from hwp_controller import HwpController
    HWPCONTROLLER_AVAILABLE = True
except ImportError:
    HWPCONTROLLER_AVAILABLE = False
    print("[WARNING] HwpController를 불러올 수 없습니다. 미주 기능이 제한됩니다.")


class HwpExporter:
    """Math Analyzer 결과를 HWP 파일로 내보내는 클래스"""

    def __init__(self):
        self.latex_converter = LatexToHwpConverter()
        self.math_renderer = MathRenderer()

    def export_analysis(self, problem_data: Dict[str, Any], output_path: str,
                       include_options: Dict[str, bool] = None) -> bool:
        """
        문제 분석 결과를 HWP 파일로 저장

        Args:
            problem_data: DatabaseHandler.get_problem_with_all_data() 결과
                - problem_latex, diagram_tikz, explanation_latex
                - analysis: {instructor_guide, steps: [{step, title, content}]}
                - practice_problems: [{step_number, exercise_latex, difficulty_level}]
                - twin_problems: [{twin_latex, twin_solution_latex}]
            output_path: 저장할 파일 경로
            include_options: 포함할 내용 옵션
                - original_problem: 원본 문제
                - original_solution: 원본 해설
                - diagram: 도식/그림
                - step_analysis: 단계별 분석
                - practice_problems: 연습문제
                - twin_problem: 쌍둥이 문제

        Returns:
            성공 여부
        """
        if not PYHWPX_AVAILABLE:
            print("[ERROR] pyhwpx를 사용할 수 없습니다.")
            return False

        # 기본 옵션
        if include_options is None:
            include_options = {
                'original_problem': True,
                'original_solution': True,
                'diagram': True,
                'step_analysis': True,
                'practice_problems': True,
                'twin_problem': True
            }

        hwp = None
        try:
            # HWP 초기화
            hwp = Hwp()

            # 제목
            hwp.insert_text("수학 문제 단계별 분석")
            hwp.BreakPara()
            hwp.insert_text("=" * 60)
            hwp.BreakPara()
            hwp.BreakPara()

            # 메타 정보
            hwp.insert_text(f"📄 출처: {problem_data.get('pdf_name', 'Unknown')}")
            hwp.BreakPara()
            hwp.insert_text(f"📖 페이지: {problem_data.get('page_number', '?')}")
            hwp.BreakPara()
            hwp.insert_text(f"⏰ 생성일: {problem_data.get('created_at', '')}")
            hwp.BreakPara()
            hwp.BreakPara()

            # 원본 문제
            if include_options.get('original_problem') and problem_data.get('problem_latex'):
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("📝 원본 문제")
                hwp.BreakPara()
                hwp.insert_text("-" * 40)
                hwp.BreakPara()
                self._add_text_with_formulas(hwp, problem_data['problem_latex'])
                hwp.BreakPara()
                hwp.BreakPara()

            # 도식/그림 (graph_spec)
            if include_options.get('diagram'):
                # 새로운 graph_spec 처리
                if problem_data.get('diagram_graph_spec'):
                    hwp.insert_text("【도식/그림】")
                    hwp.BreakPara()

                    # graph_spec을 이미지로 렌더링하여 삽입
                    graph_spec = problem_data['diagram_graph_spec']
                    if self._insert_graph_image(hwp, graph_spec):
                        hwp.BreakPara()
                    else:
                        hwp.insert_text("(그래프 렌더링 실패)")
                        hwp.BreakPara()
                    hwp.BreakPara()

                # 기존 TikZ 코드 지원 (하위 호환성)
                elif problem_data.get('diagram_tikz'):
                    hwp.insert_text("【도식/그림】")
                    hwp.BreakPara()
                    hwp.insert_text("(TikZ 코드)")
                    hwp.BreakPara()
                    hwp.insert_text(problem_data['diagram_tikz'])
                    hwp.BreakPara()
                    hwp.BreakPara()

            # 원본 해설
            if include_options.get('original_solution') and problem_data.get('explanation_latex'):
                hwp.insert_text("📖 원본 해설")
                hwp.BreakPara()
                hwp.insert_text("-" * 40)
                hwp.BreakPara()
                self._add_text_with_formulas(hwp, problem_data['explanation_latex'])
                hwp.BreakPara()
                hwp.BreakPara()

            # 단계별 분석
            analysis = problem_data.get('analysis')
            if include_options.get('step_analysis') and analysis:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("🎯 단계별 분석")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                # 강사 가이드
                if analysis.get('instructor_guide'):
                    hwp.insert_text("【강사 가이드】")
                    hwp.BreakPara()
                    hwp.insert_text(analysis['instructor_guide'])
                    hwp.BreakPara()
                    hwp.BreakPara()

                # 각 단계
                steps = analysis.get('steps', [])
                for i, step in enumerate(steps, 1):
                    hwp.insert_text(f"▶ 단계 {i}")
                    hwp.BreakPara()
                    hwp.insert_text("-" * 40)
                    hwp.BreakPara()

                    # 단계 제목
                    if step.get('title'):
                        hwp.insert_text(f"【{step['title']}】")
                        hwp.BreakPara()

                    # 단계 내용
                    if step.get('content'):
                        self._add_text_with_formulas(hwp, step['content'])
                        hwp.BreakPara()

                    hwp.BreakPara()

            # 연습문제
            practice_problems = problem_data.get('practice_problems', [])
            if include_options.get('practice_problems') and practice_problems:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("📚 연습문제")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                # 단계별로 그룹화
                problems_by_step = {}
                for prob in practice_problems:
                    step = prob.get('step_number', 0)
                    if step not in problems_by_step:
                        problems_by_step[step] = []
                    problems_by_step[step].append(prob)

                # 각 단계별 출력
                for step_num in sorted(problems_by_step.keys()):
                    hwp.insert_text(f"▶ 단계 {step_num} 연습문제")
                    hwp.BreakPara()
                    hwp.insert_text("-" * 40)
                    hwp.BreakPara()

                    for idx, prob in enumerate(problems_by_step[step_num], 1):
                        difficulty = prob.get('difficulty_level', 'medium')
                        hwp.insert_text(f"문제 {idx} (난이도: {difficulty})")
                        hwp.BreakPara()
                        self._add_text_with_formulas(hwp, prob.get('exercise_latex', ''))
                        hwp.BreakPara()
                        hwp.BreakPara()

            # 쌍둥이 문제
            twin_problems = problem_data.get('twin_problems', [])
            if include_options.get('twin_problem') and twin_problems:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("👯 쌍둥이 문제")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                for idx, twin in enumerate(twin_problems, 1):
                    if len(twin_problems) > 1:
                        hwp.insert_text(f"쌍둥이 문제 {idx}")
                        hwp.BreakPara()
                        hwp.insert_text("-" * 40)
                        hwp.BreakPara()

                    # 쌍둥이 문제
                    hwp.insert_text("【문제】")
                    hwp.BreakPara()
                    self._add_text_with_formulas(hwp, twin.get('twin_latex', ''))
                    hwp.BreakPara()
                    hwp.BreakPara()

                    # 쌍둥이 풀이
                    hwp.insert_text("【풀이】")
                    hwp.BreakPara()
                    self._add_text_with_formulas(hwp, twin.get('twin_solution_latex', ''))
                    hwp.BreakPara()
                    hwp.BreakPara()

            # 문서 작성 완료 후 대기
            print("[INFO] 문서 작성 완료, 저장 전 대기 중...")
            time.sleep(2)

            # 파일 저장
            hwp.save_as(output_path)
            print(f"[OK] HWP 파일 저장 완료: {output_path}")

            # 저장 후 대기
            time.sleep(1)
            print("[INFO] 저장 완료, HWP 정리 중...")

            # HWP 객체 정리
            try:
                del hwp
                print("[INFO] HWP 객체 정리 완료")
            except:
                pass

            return True

        except Exception as e:
            print(f"[ERROR] HWP 생성 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def export_analysis_with_endnotes(self, problem_data: Dict[str, Any], output_path: str,
                                      include_options: Dict[str, bool] = None) -> bool:
        """
        문제 분석 결과를 미주 방식으로 HWP 파일로 저장
        문제는 본문에, 해설은 미주에 삽입

        Args:
            problem_data: DatabaseHandler.get_problem_with_all_data() 결과
            output_path: 저장할 파일 경로
            include_options: 포함할 내용 옵션

        Returns:
            성공 여부
        """
        if not PYHWPX_AVAILABLE:
            print("[ERROR] pyhwpx를 사용할 수 없습니다.")
            return False

        if not HWPCONTROLLER_AVAILABLE:
            print("[ERROR] HwpController를 사용할 수 없습니다. 미주 기능 사용 불가.")
            return False

        # 기본 옵션
        if include_options is None:
            include_options = {
                'original_problem': True,
                'original_solution': True,
                'diagram': True,
                'step_analysis': True,
                'practice_problems': True,
                'twin_problem': True
            }

        hwp = None
        hwp_ctrl = None
        try:
            # HWP 초기화
            hwp = Hwp()

            # 미주 삽입을 위한 HwpController 초기화
            hwp_ctrl = HwpController()
            hwp_ctrl.hwp = hwp.hwp  # pyhwpx의 hwp 객체 공유
            hwp_ctrl.is_initialized = True

            # 제목
            hwp.insert_text("수학 문제 단계별 분석 (미주 방식)")
            hwp.BreakPara()
            hwp.insert_text("=" * 60)
            hwp.BreakPara()
            hwp.BreakPara()

            # 메타 정보
            hwp.insert_text(f"📄 출처: {problem_data.get('pdf_name', 'Unknown')}")
            hwp.BreakPara()
            hwp.insert_text(f"📖 페이지: {problem_data.get('page_number', '?')}")
            hwp.BreakPara()
            hwp.insert_text(f"⏰ 생성일: {problem_data.get('created_at', '')}")
            hwp.BreakPara()
            hwp.BreakPara()

            # 원본 문제
            if include_options.get('original_problem') and problem_data.get('problem_latex'):
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("📝 원본 문제")
                hwp.BreakPara()
                hwp.insert_text("-" * 40)
                hwp.BreakPara()

                # 원본 해설을 미주로 추가 (문제 전에 미주 번호 생성)
                if include_options.get('original_solution') and problem_data.get('explanation_latex'):
                    explanation = problem_data['explanation_latex']
                    try:
                        def insert_original_solution(hwp_obj):
                            # 헤더
                            hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                            hwp_obj.HParameterSet.HInsertText.Text = "[원본 문제 해설]"
                            hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                            hwp_obj.HAction.Run("BreakPara")

                            # 해설 내용 (LaTeX 수식 포함)
                            self._add_text_with_formulas_to_hwp_object(hwp_obj, explanation)

                        hwp_ctrl.insert_endnote(content_callback=insert_original_solution)
                        time.sleep(0.1)
                    except Exception as e:
                        print(f"[WARNING] 미주 삽입 실패 (원본 해설): {e}")

                # 문제 텍스트
                self._add_text_with_formulas(hwp, problem_data['problem_latex'])
                hwp.BreakPara()
                hwp.BreakPara()

            # 도식/그림 (미주 방식)
            if include_options.get('diagram'):
                # 새로운 graph_spec 처리
                if problem_data.get('diagram_graph_spec'):
                    hwp.insert_text("【도식/그림】")
                    hwp.BreakPara()

                    graph_spec = problem_data['diagram_graph_spec']
                    if self._insert_graph_image(hwp, graph_spec):
                        hwp.BreakPara()
                    else:
                        hwp.insert_text("(그래프 렌더링 실패)")
                        hwp.BreakPara()
                    hwp.BreakPara()

                # 기존 TikZ 코드 지원
                elif problem_data.get('diagram_tikz'):
                    hwp.insert_text("【도식/그림】")
                    hwp.BreakPara()
                    hwp.insert_text("(TikZ 코드)")
                    hwp.BreakPara()
                    hwp.insert_text(problem_data['diagram_tikz'])
                    hwp.BreakPara()
                    hwp.BreakPara()

            # 단계별 분석
            analysis = problem_data.get('analysis')
            if include_options.get('step_analysis') and analysis:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("🎯 단계별 분석")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                # 강사 가이드
                if analysis.get('instructor_guide'):
                    hwp.insert_text("【강사 가이드】")
                    hwp.BreakPara()
                    hwp.insert_text(analysis['instructor_guide'])
                    hwp.BreakPara()
                    hwp.BreakPara()

                # 각 단계 (내용을 미주로)
                steps = analysis.get('steps', [])
                for i, step in enumerate(steps, 1):
                    hwp.insert_text(f"▶ 단계 {i}")
                    if step.get('title'):
                        hwp.insert_text(f": {step['title']}")

                    # 단계 내용을 미주로
                    if step.get('content'):
                        step_content = step['content']
                        try:
                            def insert_step_content(hwp_obj):
                                hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                                hwp_obj.HParameterSet.HInsertText.Text = f"[단계 {i} 설명]"
                                hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                                hwp_obj.HAction.Run("BreakPara")
                                self._add_text_with_formulas_to_hwp_object(hwp_obj, step_content)

                            hwp_ctrl.insert_endnote(content_callback=insert_step_content)
                            time.sleep(0.1)
                        except Exception as e:
                            print(f"[WARNING] 미주 삽입 실패 (단계 {i}): {e}")

                    hwp.BreakPara()
                    hwp.BreakPara()

            # 연습문제
            practice_problems = problem_data.get('practice_problems', [])
            if include_options.get('practice_problems') and practice_problems:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("📚 연습문제")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                # 단계별로 그룹화
                problems_by_step = {}
                for prob in practice_problems:
                    step = prob.get('step_number', 0)
                    if step not in problems_by_step:
                        problems_by_step[step] = []
                    problems_by_step[step].append(prob)

                # 각 단계별 출력
                for step_num in sorted(problems_by_step.keys()):
                    hwp.insert_text(f"▶ 단계 {step_num} 연습문제")
                    hwp.BreakPara()
                    hwp.insert_text("-" * 40)
                    hwp.BreakPara()

                    for idx, prob in enumerate(problems_by_step[step_num], 1):
                        difficulty = prob.get('difficulty_level', 'medium')

                        # 미주 먼저 생성 (연습문제는 해설이 없으므로 난이도 정보만)
                        exercise_latex = prob.get('exercise_latex', '')
                        prob_id_text = f"단계 {step_num}-{idx}"

                        try:
                            def insert_practice_info(hwp_obj):
                                hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                                hwp_obj.HParameterSet.HInsertText.Text = f"[{prob_id_text} 정보]\n난이도: {difficulty}"
                                hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)

                            hwp_ctrl.insert_endnote(content_callback=insert_practice_info)
                            time.sleep(0.1)
                        except Exception as e:
                            print(f"[WARNING] 미주 삽입 실패 (연습문제 {prob_id_text}): {e}")

                        # 문제 텍스트
                        hwp.insert_text(f"문제 {idx}")
                        hwp.BreakPara()
                        self._add_text_with_formulas(hwp, exercise_latex)
                        hwp.BreakPara()
                        hwp.BreakPara()

            # 쌍둥이 문제
            twin_problems = problem_data.get('twin_problems', [])
            if include_options.get('twin_problem') and twin_problems:
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.insert_text("👯 쌍둥이 문제")
                hwp.BreakPara()
                hwp.insert_text("=" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                for idx, twin in enumerate(twin_problems, 1):
                    if len(twin_problems) > 1:
                        hwp.insert_text(f"쌍둥이 문제 {idx}")
                        hwp.BreakPara()
                        hwp.insert_text("-" * 40)
                        hwp.BreakPara()

                    # 쌍둥이 풀이를 미주로
                    if twin.get('twin_solution_latex'):
                        twin_solution = twin['twin_solution_latex']
                        try:
                            def insert_twin_solution(hwp_obj):
                                hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                                hwp_obj.HParameterSet.HInsertText.Text = "[쌍둥이 문제 풀이]"
                                hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                                hwp_obj.HAction.Run("BreakPara")
                                self._add_text_with_formulas_to_hwp_object(hwp_obj, twin_solution)

                            hwp_ctrl.insert_endnote(content_callback=insert_twin_solution)
                            time.sleep(0.1)
                        except Exception as e:
                            print(f"[WARNING] 미주 삽입 실패 (쌍둥이 풀이): {e}")

                    # 쌍둥이 문제 텍스트
                    hwp.insert_text("【문제】")
                    hwp.BreakPara()
                    self._add_text_with_formulas(hwp, twin.get('twin_latex', ''))
                    hwp.BreakPara()
                    hwp.BreakPara()

            # 문서 작성 완료 후 대기
            print("[INFO] 문서 작성 완료, 저장 전 대기 중...")
            time.sleep(2)

            # 파일 저장
            hwp.save_as(output_path)
            print(f"[OK] HWP 파일 저장 완료 (미주 방식): {output_path}")

            # 저장 후 대기
            time.sleep(1)
            print("[INFO] 저장 완료, HWP 정리 중...")

            # HWP 객체 정리
            try:
                if hwp_ctrl:
                    hwp_ctrl.hwp = None
                del hwp
                print("[INFO] HWP 객체 정리 완료")
            except:
                pass

            return True

        except Exception as e:
            print(f"[ERROR] HWP 생성 실패 (미주 방식): {e}")
            import traceback
            traceback.print_exc()
            return False

    def export_multiple_problems(self, problems_data: List[Dict[str, Any]],
                                 output_path: str, include_options: Dict[str, bool] = None) -> bool:
        """
        여러 문제를 하나의 HWP 파일로 내보내기

        Args:
            problems_data: 문제 데이터 리스트
            output_path: 저장할 파일 경로
            include_options: 포함할 내용 옵션

        Returns:
            성공 여부
        """
        if not PYHWPX_AVAILABLE:
            print("[ERROR] pyhwpx를 사용할 수 없습니다.")
            return False

        if include_options is None:
            include_options = {
                'original_problem': True,
                'original_solution': True,
                'diagram': True,
                'step_analysis': True,
                'practice_problems': True,
                'twin_problem': True
            }

        hwp = None
        try:
            hwp = Hwp()

            # 전체 제목
            hwp.insert_text("수학 문제 분석 모음")
            hwp.BreakPara()
            hwp.insert_text("=" * 60)
            hwp.BreakPara()
            hwp.insert_text(f"총 {len(problems_data)}개 문제")
            hwp.BreakPara()
            hwp.BreakPara()

            # 각 문제 처리
            for idx, problem_data in enumerate(problems_data, 1):
                hwp.insert_text("*" * 60)
                hwp.BreakPara()
                hwp.insert_text(f"문제 {idx} / {len(problems_data)}")
                hwp.BreakPara()
                hwp.insert_text("*" * 60)
                hwp.BreakPara()
                hwp.BreakPara()

                # 메타 정보
                hwp.insert_text(f"📄 출처: {problem_data.get('pdf_name', 'Unknown')}")
                hwp.BreakPara()
                hwp.insert_text(f"📖 페이지: {problem_data.get('page_number', '?')}")
                hwp.BreakPara()
                hwp.BreakPara()

                # 원본 문제
                if include_options.get('original_problem') and problem_data.get('problem_latex'):
                    hwp.insert_text("📝 원본 문제")
                    hwp.BreakPara()
                    self._add_text_with_formulas(hwp, problem_data['problem_latex'])
                    hwp.BreakPara()
                    hwp.BreakPara()

                # 단계별 분석
                analysis = problem_data.get('analysis')
                if include_options.get('step_analysis') and analysis:
                    hwp.insert_text("🎯 단계별 분석")
                    hwp.BreakPara()
                    steps = analysis.get('steps', [])
                    for i, step in enumerate(steps, 1):
                        hwp.insert_text(f"  단계 {i}: {step.get('title', '')}")
                        hwp.BreakPara()
                        if step.get('content'):
                            self._add_text_with_formulas(hwp, step['content'])
                            hwp.BreakPara()
                    hwp.BreakPara()

                # 연습문제 (간략히)
                practice_problems = problem_data.get('practice_problems', [])
                if include_options.get('practice_problems') and practice_problems:
                    hwp.insert_text(f"📚 연습문제 ({len(practice_problems)}개)")
                    hwp.BreakPara()
                    for prob in practice_problems[:3]:  # 최대 3개만 표시
                        self._add_text_with_formulas(hwp, prob.get('exercise_latex', ''))
                        hwp.BreakPara()
                    if len(practice_problems) > 3:
                        hwp.insert_text(f"  (외 {len(practice_problems) - 3}개)")
                        hwp.BreakPara()
                    hwp.BreakPara()

                # 문제 구분선
                hwp.BreakPara()

            # 저장
            print("[INFO] 문서 작성 완료, 저장 전 대기 중...")
            time.sleep(2)
            hwp.save_as(output_path)
            print(f"[OK] HWP 파일 저장 완료: {output_path}")
            time.sleep(1)

            try:
                del hwp
            except:
                pass

            return True

        except Exception as e:
            print(f"[ERROR] HWP 생성 실패: {e}")
            import traceback
            traceback.print_exc()
            return False

    def export_multiple_problems_with_endnotes(self, problems_data: List[Dict[str, Any]],
                                               output_path: str, include_options: Dict[str, bool] = None) -> bool:
        """
        여러 문제를 미주 방식으로 HWP 파일로 내보내기
        문제는 본문에, 해설은 미주에 삽입 (문제은행용)

        Args:
            problems_data: 문제 데이터 리스트 (problem_bank_db에서 가져온 데이터)
                - problem_latex: 문제 본문 (LaTeX)
                - solution_latex: 해설 본문 (LaTeX)
                - problem_pdf_name, problem_pdf_page: 출처 정보
                - source: 출처명 (예: "2024 수능 모의평가")
                - difficulty_level: 난이도
                - tags: 태그 리스트
            output_path: 저장할 파일 경로
            include_options: 포함할 내용 옵션
                - original_problem: 문제
                - original_solution: 해설 (미주로)
                - source_info: 출처 정보

        Returns:
            성공 여부
        """
        if not PYHWPX_AVAILABLE:
            print("[ERROR] pyhwpx를 사용할 수 없습니다.")
            return False

        if not HWPCONTROLLER_AVAILABLE:
            print("[ERROR] HwpController를 사용할 수 없습니다. 미주 기능 사용 불가.")
            return False

        # 기본 옵션
        if include_options is None:
            include_options = {
                'original_problem': True,
                'original_solution': True,
                'source_info': True
            }

        hwp = None
        hwp_ctrl = None
        try:
            # HWP 초기화
            hwp = Hwp()

            # 미주 삽입을 위한 HwpController 초기화
            hwp_ctrl = HwpController()
            hwp_ctrl.hwp = hwp.hwp  # pyhwpx의 hwp 객체 공유
            hwp_ctrl.is_initialized = True

            # 전체 제목
            hwp.insert_text("문제은행 출력 (미주 방식)")
            hwp.BreakPara()
            hwp.insert_text("=" * 60)
            hwp.BreakPara()
            hwp.insert_text(f"총 {len(problems_data)}개 문제")
            hwp.BreakPara()
            hwp.BreakPara()

            # 각 문제 처리
            for idx, problem_data in enumerate(problems_data, 1):
                # 문제 번호
                hwp.insert_text(f"{idx}. ")

                # 해설을 미주로 먼저 삽입 (미주 번호가 문제 시작 위치에 표시됨)
                if include_options.get('original_solution') and problem_data.get('solution_latex'):
                    solution = problem_data['solution_latex']
                    try:
                        def insert_solution(hwp_obj):
                            # 헤더
                            hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                            hwp_obj.HParameterSet.HInsertText.Text = f"[문제 {idx} 해설]"
                            hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                            hwp_obj.HAction.Run("BreakPara")

                            # 해설 내용 (LaTeX 수식 포함)
                            self._add_text_with_formulas_to_hwp_object(hwp_obj, solution)

                            # 출처 정보 (미주에 추가)
                            if include_options.get('source_info'):
                                source_info = []
                                if problem_data.get('source'):
                                    source_info.append(f"출처: {problem_data['source']}")
                                elif problem_data.get('problem_pdf_name'):
                                    source_info.append(f"PDF: {problem_data['problem_pdf_name']}")
                                    if problem_data.get('problem_pdf_page'):
                                        source_info[-1] += f" (p.{problem_data['problem_pdf_page']})"

                                if problem_data.get('difficulty_level'):
                                    source_info.append(f"난이도: {problem_data['difficulty_level']}")

                                if source_info:
                                    hwp_obj.HAction.Run("BreakPara")
                                    hwp_obj.HAction.Run("BreakPara")
                                    hwp_obj.HParameterSet.HInsertText.Text = " / ".join(source_info)
                                    hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)

                        hwp_ctrl.insert_endnote(content_callback=insert_solution)
                        time.sleep(0.1)
                    except Exception as e:
                        print(f"[WARNING] 미주 삽입 실패 (문제 {idx}): {e}")

                # 문제 텍스트
                if include_options.get('original_problem') and problem_data.get('problem_latex'):
                    self._add_text_with_formulas(hwp, problem_data['problem_latex'])

                hwp.BreakPara()
                hwp.BreakPara()

            # 문서 작성 완료 후 대기
            print("[INFO] 문서 작성 완료, 저장 전 대기 중...")
            time.sleep(2)

            # 파일 저장
            hwp.save_as(output_path)
            print(f"[OK] HWP 파일 저장 완료 (미주 방식): {output_path}")

            # 저장 후 대기
            time.sleep(1)
            print("[INFO] 저장 완료, HWP 정리 중...")

            # HWP 객체 정리
            try:
                if hwp_ctrl:
                    hwp_ctrl.hwp = None
                del hwp
                print("[INFO] HWP 객체 정리 완료")
            except:
                pass

            return True

        except Exception as e:
            print(f"[ERROR] HWP 생성 실패 (미주 방식): {e}")
            import traceback
            traceback.print_exc()
            return False

    def _add_text_with_formulas(self, hwp, text):
        """
        수식이 포함된 텍스트 추가
        LaTeX 수식을 한글 네이티브 수식으로 변환하여 삽입
        """
        if not text:
            return

        # 줄바꿈으로 분리
        lines = text.split('\n')

        for line_idx, line in enumerate(lines):
            # 빈 줄은 줄바꿈만
            if not line.strip():
                if line_idx < len(lines) - 1:
                    hwp.BreakPara()
                continue

            # 각 줄에서 LaTeX 수식 추출
            parts = self._extract_formulas_from_line(line)

            # 텍스트와 수식 삽입
            for part_type, content in parts:
                if part_type == 'text':
                    if content:
                        hwp.insert_text(content)
                else:  # equation
                    # LaTeX → 한글 수식 변환
                    hwp_eq = self.latex_converter.convert(content)
                    if hwp_eq:
                        self._insert_equation(hwp, hwp_eq)
                    else:
                        # 변환 실패 시 원본 유지
                        hwp.insert_text(f"${content}$")

            # 줄 끝에서 줄바꿈 (마지막 줄 제외)
            if line_idx < len(lines) - 1:
                hwp.BreakPara()

    def _extract_formulas_from_line(self, line):
        """
        한 줄에서 LaTeX 수식 추출

        Returns:
            [('text', content), ('equation', latex), ...] 형태의 리스트
        """
        parts = []
        current_pos = 0

        # $$ ... $$ 먼저 처리 (display math)
        display_pattern = r'\$\$((?:[^$]|\$(?!\$))+?)\$\$'
        for match in re.finditer(display_pattern, line, re.DOTALL):
            # 이전 텍스트
            if match.start() > current_pos:
                parts.append(('text', line[current_pos:match.start()]))

            # 수식
            parts.append(('equation', match.group(1).strip()))
            current_pos = match.end()

        # 남은 텍스트에서 $ ... $ 처리 (inline math)
        remaining_text = line[current_pos:]
        inline_pattern = r'\$([^$]+?)\$'
        last_pos = 0

        for match in re.finditer(inline_pattern, remaining_text):
            # 이전 텍스트
            if match.start() > last_pos:
                parts.append(('text', remaining_text[last_pos:match.start()]))

            # 수식
            parts.append(('equation', match.group(1).strip()))
            last_pos = match.end()

        # 마지막 남은 텍스트
        if last_pos < len(remaining_text):
            parts.append(('text', remaining_text[last_pos:]))

        # 수식이 없으면 전체를 텍스트로
        if not parts:
            parts.append(('text', line))

        return parts

    def _insert_equation(self, hwp, eq_string, size=1200):
        """
        한글 수식 삽입

        Args:
            hwp: Hwp 객체
            eq_string: 한글 수식 문법 문자열
            size: 수식 크기 (1200 = 12pt)
        """
        try:
            pset = hwp.HParameterSet.HEqEdit
            hwp.HAction.GetDefault("EquationCreate", pset.HSet)
            pset.string = eq_string
            pset.BaseUnit = size
            hwp.HAction.Execute("EquationCreate", pset.HSet)
            time.sleep(0.03)  # 수식 렌더링 대기
        except Exception as e:
            print(f"[WARNING] 수식 삽입 실패 ({eq_string}): {e}")
            # 실패 시 텍스트로라도 추가
            hwp.insert_text(f"[{eq_string}]")

    def _add_text_with_formulas_to_hwp_object(self, hwp_obj, text):
        """
        수식이 포함된 텍스트를 raw hwp 객체에 추가
        (미주 편집 모드에서 사용)

        Args:
            hwp_obj: raw HWP COM 객체 (pyhwpx.Hwp의 .hwp)
            text: LaTeX 수식이 포함된 텍스트
        """
        if not text:
            return

        # 줄바꿈으로 분리
        lines = text.split('\n')

        for line_idx, line in enumerate(lines):
            # 빈 줄은 줄바꿈만
            if not line.strip():
                if line_idx < len(lines) - 1:
                    hwp_obj.HAction.Run("BreakPara")
                continue

            # 각 줄에서 LaTeX 수식 추출
            parts = self._extract_formulas_from_line(line)

            # 텍스트와 수식 삽입
            for part_type, content in parts:
                if part_type == 'text':
                    if content:
                        hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                        hwp_obj.HParameterSet.HInsertText.Text = content
                        hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                else:  # equation
                    # LaTeX → 한글 수식 변환
                    hwp_eq = self.latex_converter.convert(content)
                    if hwp_eq:
                        self._insert_equation_to_hwp_object(hwp_obj, hwp_eq)
                    else:
                        # 변환 실패 시 원본 유지
                        hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                        hwp_obj.HParameterSet.HInsertText.Text = f"${content}$"
                        hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)

            # 줄 끝에서 줄바꿈 (마지막 줄 제외)
            if line_idx < len(lines) - 1:
                hwp_obj.HAction.Run("BreakPara")

    def _insert_equation_to_hwp_object(self, hwp_obj, eq_string, size=1200):
        """
        raw hwp 객체에 한글 수식 삽입
        (미주 편집 모드에서 사용)

        Args:
            hwp_obj: raw HWP COM 객체
            eq_string: 한글 수식 문법 문자열
            size: 수식 크기 (1200 = 12pt)
        """
        try:
            pset = hwp_obj.HParameterSet.HEqEdit
            hwp_obj.HAction.GetDefault("EquationCreate", pset.HSet)
            pset.string = eq_string
            pset.BaseUnit = size
            hwp_obj.HAction.Execute("EquationCreate", pset.HSet)
            time.sleep(0.03)
        except Exception as e:
            print(f"[WARNING] 수식 삽입 실패 (미주): {e}")
            # 실패 시 텍스트로라도 추가
            try:
                hwp_obj.HAction.GetDefault("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
                hwp_obj.HParameterSet.HInsertText.Text = f"[{eq_string}]"
                hwp_obj.HAction.Execute("InsertText", hwp_obj.HParameterSet.HInsertText.HSet)
            except:
                pass

    def _insert_graph_image(self, hwp, graph_spec: Dict) -> bool:
        """
        graph_spec을 이미지로 렌더링하여 HWP에 삽입

        Args:
            hwp: Hwp 객체
            graph_spec: matplotlib graph specification 딕셔너리

        Returns:
            성공 여부
        """
        try:
            # graph_spec을 이미지로 렌더링
            img = self.math_renderer.render_graph_from_spec(graph_spec)
            if not img:
                print("[ERROR] 그래프 렌더링 실패")
                return False

            # 임시 파일로 저장
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                tmp_path = tmp_file.name
                img.save(tmp_path, format='PNG')

            # HWP에 이미지 삽입
            try:
                # pyhwpx의 insert_picture 메서드 사용
                hwp.insert_picture(tmp_path, embedded=True)
                print(f"[OK] 그래프 이미지 삽입 완료 (type: {graph_spec.get('type', 'unknown')})")
                success = True
            except Exception as e:
                print(f"[ERROR] HWP 이미지 삽입 실패: {e}")
                success = False
            finally:
                # 임시 파일 삭제
                try:
                    os.remove(tmp_path)
                except:
                    pass

            return success

        except Exception as e:
            print(f"[ERROR] 그래프 이미지 생성 실패: {e}")
            import traceback
            traceback.print_exc()
            return False


# 테스트 함수
def test_hwp_exporter():
    """HWP Exporter 테스트"""
    sample_problem_data = {
        'id': 1,
        'pdf_name': 'test_math_problem.pdf',
        'page_number': 3,
        'problem_latex': r'함수 $f(x) = x^2 + 2x + 1$에 대하여 $\lim_{x \to 1} f(x)$를 구하시오.',
        'diagram_graph_spec': {
            "type": "korean_textbook",
            "functions": [{"expression": "x**2 + 2*x + 1", "label": "y=f(x)"}],
            "x_range": [-3, 2],
            "y_range": [-1, 5],
            "points": [{"x": 1, "y": 4, "label": "(1,4)"}],
            "show_origin": True
        },
        'explanation_latex': r'$\lim_{x \to 1} (x^2 + 2x + 1) = 4$',
        'model_used': 'claude-sonnet-4-20250514',
        'created_at': '2025-01-10 15:30:00',
        'analysis': {
            'instructor_guide': '1단계: 극한의 성질, 2단계: 대입',
            'step_count': 2,
            'steps': [
                {
                    'step': 1,
                    'title': '극한의 성질 적용',
                    'content': '다항함수의 극한은 함수값과 같습니다. $\\lim_{x \\to a} f(x) = f(a)$'
                },
                {
                    'step': 2,
                    'title': '값 대입',
                    'content': '$f(1) = 1^2 + 2(1) + 1 = 4$'
                }
            ]
        },
        'practice_problems': [
            {
                'step_number': 1,
                'exercise_latex': r'$\lim_{x \to 2} (x^2 - 1)$을 구하시오.',
                'difficulty_level': 'easy'
            },
            {
                'step_number': 2,
                'exercise_latex': r'$\lim_{x \to 3} (2x^2 + x - 1)$을 구하시오.',
                'difficulty_level': 'medium'
            }
        ],
        'twin_problems': [
            {
                'twin_latex': r'함수 $g(x) = x^2 - 3x + 2$에 대하여 $\lim_{x \to 2} g(x)$를 구하시오.',
                'twin_solution_latex': r'$\lim_{x \to 2} (x^2 - 3x + 2) = 4 - 6 + 2 = 0$'
            }
        ]
    }

    exporter = HwpExporter()
    output_path = os.path.join(os.path.dirname(__file__), "..", "test_export.hwp")
    success = exporter.export_analysis(sample_problem_data, output_path)

    if success:
        print(f"[OK] HWP 파일 생성 성공: {output_path}")
    else:
        print("[ERROR] HWP 파일 생성 실패")


if __name__ == "__main__":
    test_hwp_exporter()
