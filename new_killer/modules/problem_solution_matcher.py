"""
문제-해설 매칭 모듈
문제 PDF와 해설 PDF의 문제 번호를 매칭
"""

import re
from typing import List, Dict


class ProblemSolutionMatcher:
    """문제 PDF와 해설 PDF 자동 매칭"""

    def __init__(self):
        pass

    def match_problems_and_solutions(self,
                                    problem_structures: List[Dict],
                                    solution_structures: List[Dict]) -> List[Dict]:
        """
        문제와 해설을 번호로 매칭

        Args:
            problem_structures: AutoProblemSplitter로 추출한 문제 목록
            solution_structures: AutoProblemSplitter로 추출한 해설 목록

        Returns:
            매칭된 목록
            [
                {
                    "problem_number": "1",
                    "problem_data": {...},
                    "solution_data": {...},
                    "match_confidence": 0.95  # 0~1
                },
                ...
            ]
        """
        matched_results = []

        # 문제 번호로 인덱싱
        problem_dict = self._index_by_number(problem_structures)
        solution_dict = self._index_by_number(solution_structures)

        # 모든 문제 번호
        all_numbers = set(problem_dict.keys()) | set(solution_dict.keys())

        for num in sorted(all_numbers, key=self._natural_sort_key):
            problem_data = problem_dict.get(num)
            solution_data = solution_dict.get(num)

            # 신뢰도 계산
            if problem_data and solution_data:
                confidence = 1.0  # 둘 다 있으면 완벽한 매칭
            elif problem_data:
                confidence = 0.5  # 문제만 있음 (해설 없음)
            elif solution_data:
                confidence = 0.5  # 해설만 있음 (문제 없음)
            else:
                continue  # 둘 다 없으면 스킵

            matched_results.append({
                "problem_number": num,
                "problem_data": problem_data,
                "solution_data": solution_data,
                "match_confidence": confidence
            })

        print(f"[OK] Matched {len(matched_results)} problems with solutions")
        return matched_results

    def _index_by_number(self, structures: List[Dict]) -> Dict:
        """문제 구조를 번호로 인덱싱"""
        indexed = {}
        for struct in structures:
            num = struct.get("problem_number", "")
            normalized_num = self._normalize_problem_number(num)
            if normalized_num:
                indexed[normalized_num] = struct
        return indexed

    def _normalize_problem_number(self, number_str: str) -> str:
        """
        문제 번호 정규화

        Examples:
            "1." -> "1"
            "1번" -> "1"
            "①" -> "1"
            "(1)" -> "1"
            "문제 1" -> "1"
        """
        if not number_str:
            return ""

        # 한글 원문자 변환 (①②③...)
        circle_nums = {
            '①': '1', '②': '2', '③': '3', '④': '4', '⑤': '5',
            '⑥': '6', '⑦': '7', '⑧': '8', '⑨': '9', '⑩': '10',
            '⑪': '11', '⑫': '12', '⑬': '13', '⑭': '14', '⑮': '15',
            '⑯': '16', '⑰': '17', '⑱': '18', '⑲': '19', '⑳': '20'
        }

        for circle, num in circle_nums.items():
            if circle in number_str:
                return num

        # 숫자만 추출
        digits = re.findall(r'\d+', number_str)
        if digits:
            return digits[0]

        return ""

    def _natural_sort_key(self, text: str):
        """자연스러운 정렬 (1, 2, 10 순서)"""
        try:
            return int(text)
        except ValueError:
            return text

    def extract_problem_number(self, text: str) -> str:
        """
        텍스트에서 문제 번호 추출

        Args:
            text: LaTeX 또는 일반 텍스트

        Returns:
            정규화된 문제 번호
        """
        # 정규식 패턴
        patterns = [
            r'문제\s*(\d+)',      # 문제 1
            r'(\d+)\s*번',        # 1번
            r'(\d+)\.',           # 1.
            r'\((\d+)\)',         # (1)
            r'[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]',  # 원문자
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if pattern == patterns[-1]:  # 원문자
                    return self._normalize_problem_number(match.group(0))
                else:
                    return match.group(1)

        return ""


# 사용 예시
if __name__ == "__main__":
    # 테스트 데이터
    problem_structures = [
        {"problem_number": "1", "page": 0, "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300}},
        {"problem_number": "2", "page": 0, "problem_bbox": {"x": 50, "y": 450, "w": 500, "h": 350}},
        {"problem_number": "3", "page": 1, "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300}},
    ]

    solution_structures = [
        {"problem_number": "1번", "page": 0, "solution_bbox": {"x": 50, "y": 100, "w": 500, "h": 200}},
        {"problem_number": "2.", "page": 0, "solution_bbox": {"x": 50, "y": 350, "w": 500, "h": 250}},
        {"problem_number": "3번", "page": 1, "solution_bbox": {"x": 50, "y": 100, "w": 500, "h": 300}},
    ]

    matcher = ProblemSolutionMatcher()
    matched = matcher.match_problems_and_solutions(problem_structures, solution_structures)

    print(f"\n[MATCHED RESULTS]")
    for m in matched:
        print(f"  Problem #{m['problem_number']}: confidence={m['match_confidence']}")
        if m['problem_data']:
            print(f"    - Problem on page {m['problem_data']['page'] + 1}")
        if m['solution_data']:
            print(f"    - Solution on page {m['solution_data']['page'] + 1}")
