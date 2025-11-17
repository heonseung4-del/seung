"""
결과 검증 모듈 (Phase 4.1)
AI 분석 결과에 대한 Sanity Check 수행
"""

from typing import List, Dict, Optional
import re


class ResultValidator:
    """분석 결과 검증기"""

    def __init__(self, strict_mode: bool = False):
        """
        Args:
            strict_mode: 엄격 모드 (True면 경고를 에러로 처리)
        """
        self.strict_mode = strict_mode

    def validate_problems(self, problems: List[Dict], page_context: Optional[Dict] = None) -> Dict:
        """
        감지된 문제 리스트 검증

        Args:
            problems: 문제 리스트
            page_context: 페이지 컨텍스트 (선택)

        Returns:
            {
                "valid": bool,
                "warnings": List[str],
                "errors": List[str],
                "corrected_problems": List[Dict]  # 수정된 문제 리스트
            }
        """
        warnings = []
        errors = []
        corrected = problems.copy()

        # 1. 문제 개수 검증
        if page_context:
            expected_count = page_context.get("expected_problem_count", 0)
            actual_count = len(problems)

            if expected_count > 0:
                if actual_count < expected_count:
                    warnings.append(
                        f"Expected {expected_count} problems but found {actual_count}. "
                        f"Missing {expected_count - actual_count} problem(s)."
                    )
                elif actual_count > expected_count * 1.5:  # 50% 이상 많으면 의심
                    warnings.append(
                        f"Expected ~{expected_count} problems but found {actual_count}. "
                        f"Possible false positives."
                    )

        # 2. 문제 번호 시퀀스 검증
        sequence_result = self._validate_problem_number_sequence(problems)
        warnings.extend(sequence_result["warnings"])
        errors.extend(sequence_result["errors"])

        # 3. bbox 중복 및 포함 관계 검증
        overlap_result = self._validate_bbox_overlaps(problems)
        warnings.extend(overlap_result["warnings"])
        errors.extend(overlap_result["errors"])

        # 4. bbox 크기 이상치 검증
        size_result = self._validate_bbox_sizes(problems)
        warnings.extend(size_result["warnings"])

        # 5. 완전성 검증
        completeness_result = self._validate_completeness(problems)
        warnings.extend(completeness_result["warnings"])

        # 6. confidence 검증
        confidence_result = self._validate_confidence_scores(problems)
        warnings.extend(confidence_result["warnings"])

        # strict 모드면 경고를 에러로 전환
        if self.strict_mode and warnings:
            errors.extend([f"[STRICT] {w}" for w in warnings])
            warnings = []

        is_valid = len(errors) == 0

        return {
            "valid": is_valid,
            "warnings": warnings,
            "errors": errors,
            "corrected_problems": corrected
        }

    def _validate_problem_number_sequence(self, problems: List[Dict]) -> Dict:
        """문제 번호 시퀀스 검증"""
        warnings = []
        errors = []

        if not problems:
            return {"warnings": warnings, "errors": errors}

        # 번호 추출 및 정규화
        numbers = []
        for prob in problems:
            num_str = prob.get("problem_number", "unknown")
            if num_str == "unknown":
                warnings.append(f"Problem without number detected at page {prob.get('page', '?')}")
                continue

            # 번호 파싱 (1., ①, (1), 13-1 등)
            normalized = self._normalize_problem_number(num_str)
            if normalized:
                numbers.append((normalized, prob))

        if not numbers:
            warnings.append("No valid problem numbers found")
            return {"warnings": warnings, "errors": errors}

        # 정렬
        numbers.sort(key=lambda x: x[0])

        # 연속성 검증
        prev_num = None
        for num, prob in numbers:
            if prev_num is not None:
                gap = num - prev_num

                if gap > 1:
                    warnings.append(
                        f"Problem number gap detected: {prev_num} → {num} "
                        f"(missing {gap - 1} problem(s))"
                    )
                elif gap == 0:
                    warnings.append(
                        f"Duplicate problem number: {num}"
                    )
                elif gap < 0:
                    warnings.append(
                        f"Problem numbers out of order: {prev_num} → {num}"
                    )

            prev_num = num

        return {"warnings": warnings, "errors": errors}

    def _normalize_problem_number(self, num_str: str) -> Optional[int]:
        """문제 번호 정규화"""
        # 1., (1), ①, 13-1 등을 정수로 변환

        # 숫자만 추출
        digits = re.findall(r'\d+', num_str)
        if not digits:
            return None

        # 첫 번째 숫자를 메인 번호로 사용
        main_num = int(digits[0])

        # 서브 번호가 있으면 소수점으로 표현 (예: 13-1 → 13.1)
        if len(digits) > 1:
            sub_num = int(digits[1])
            return main_num + sub_num * 0.1

        return main_num

    def _validate_bbox_overlaps(self, problems: List[Dict]) -> Dict:
        """bbox 중복 및 포함 관계 검증"""
        warnings = []
        errors = []

        if len(problems) < 2:
            return {"warnings": warnings, "errors": errors}

        # 같은 페이지 내 문제끼리만 비교
        pages = {}
        for prob in problems:
            page_num = prob.get("page", 0)
            if page_num not in pages:
                pages[page_num] = []
            pages[page_num].append(prob)

        for page_num, page_problems in pages.items():
            for i, prob1 in enumerate(page_problems):
                bbox1 = prob1.get("problem_bbox")
                if not bbox1:
                    continue

                for j, prob2 in enumerate(page_problems[i + 1:], start=i + 1):
                    bbox2 = prob2.get("problem_bbox")
                    if not bbox2:
                        continue

                    # IoU 계산
                    iou = self._calculate_iou(bbox1, bbox2)

                    if iou > 0.5:  # 50% 이상 겹침
                        num1 = prob1.get("problem_number", "?")
                        num2 = prob2.get("problem_number", "?")
                        errors.append(
                            f"High overlap (IoU={iou:.2f}) between problem #{num1} and #{num2} on page {page_num + 1}"
                        )
                    elif iou > 0.1:  # 10~50% 겹침
                        num1 = prob1.get("problem_number", "?")
                        num2 = prob2.get("problem_number", "?")
                        warnings.append(
                            f"Partial overlap (IoU={iou:.2f}) between problem #{num1} and #{num2} on page {page_num + 1}"
                        )

        return {"warnings": warnings, "errors": errors}

    def _calculate_iou(self, bbox1: Dict, bbox2: Dict) -> float:
        """IoU (Intersection over Union) 계산"""
        x1_1, y1_1 = bbox1["x"], bbox1["y"]
        x2_1, y2_1 = x1_1 + bbox1["w"], y1_1 + bbox1["h"]

        x1_2, y1_2 = bbox2["x"], bbox2["y"]
        x2_2, y2_2 = x1_2 + bbox2["w"], y1_2 + bbox2["h"]

        # 교집합
        inter_x1 = max(x1_1, x1_2)
        inter_y1 = max(y1_1, y1_2)
        inter_x2 = min(x2_1, x2_2)
        inter_y2 = min(y2_1, y2_2)

        if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
            return 0.0

        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)

        # 합집합
        area1 = bbox1["w"] * bbox1["h"]
        area2 = bbox2["w"] * bbox2["h"]
        union_area = area1 + area2 - inter_area

        if union_area == 0:
            return 0.0

        return inter_area / union_area

    def _validate_bbox_sizes(self, problems: List[Dict]) -> Dict:
        """bbox 크기 이상치 검증"""
        warnings = []

        if not problems:
            return {"warnings": warnings}

        # 면적 계산
        areas = []
        for prob in problems:
            bbox = prob.get("problem_bbox")
            if bbox:
                area = bbox["w"] * bbox["h"]
                areas.append((area, prob))

        if not areas:
            return {"warnings": warnings}

        # 평균 및 표준편차 계산
        import statistics
        area_values = [a for a, _ in areas]
        mean_area = statistics.mean(area_values)
        stdev_area = statistics.stdev(area_values) if len(area_values) > 1 else 0

        # 이상치 탐지 (평균 ± 3σ 벗어남)
        for area, prob in areas:
            num = prob.get("problem_number", "?")
            page = prob.get("page", "?")

            if stdev_area > 0:
                z_score = abs((area - mean_area) / stdev_area)

                if z_score > 3:
                    warnings.append(
                        f"Problem #{num} (page {page + 1}) has unusual size: "
                        f"area={area:.0f} (mean={mean_area:.0f}, z={z_score:.1f})"
                    )

            # 절대적 크기 체크
            if area < 1000:  # 너무 작음
                warnings.append(
                    f"Problem #{num} (page {page + 1}) is very small (area={area:.0f})"
                )
            elif area > 2000000:  # 너무 큼 (예: 2000x1000)
                warnings.append(
                    f"Problem #{num} (page {page + 1}) is very large (area={area:.0f})"
                )

        return {"warnings": warnings}

    def _validate_completeness(self, problems: List[Dict]) -> Dict:
        """문제 완전성 검증"""
        warnings = []

        for prob in problems:
            num = prob.get("problem_number", "?")
            page = prob.get("page", "?")

            if prob.get("incomplete", False):
                warnings.append(
                    f"Problem #{num} (page {page + 1}) is marked as incomplete"
                )

            # boundary_quality 체크
            boundary_q = prob.get("boundary_quality", {})
            if boundary_q:
                cut_edges = [k for k, v in boundary_q.items() if v == "잘림"]
                if cut_edges:
                    warnings.append(
                        f"Problem #{num} (page {page + 1}) has cut edges: {', '.join(cut_edges)}"
                    )

        return {"warnings": warnings}

    def _validate_confidence_scores(self, problems: List[Dict]) -> Dict:
        """confidence 점수 검증"""
        warnings = []

        for prob in problems:
            num = prob.get("problem_number", "?")
            page = prob.get("page", "?")
            confidence = prob.get("confidence", 1.0)

            if confidence < 0.5:
                warnings.append(
                    f"Problem #{num} (page {page + 1}) has low confidence: {confidence:.2f}"
                )

        return {"warnings": warnings}


# 사용 예시
if __name__ == "__main__":
    validator = ResultValidator(strict_mode=False)

    # 테스트 데이터
    test_problems = [
        {
            "problem_number": "1",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
            "confidence": 0.95
        },
        {
            "problem_number": "2",
            "page": 0,
            "problem_bbox": {"x": 50, "y": 450, "w": 500, "h": 350},
            "confidence": 0.90
        },
        {
            "problem_number": "5",  # Gap: 2→5
            "page": 0,
            "problem_bbox": {"x": 50, "y": 850, "w": 500, "h": 200},
            "confidence": 0.40,  # Low confidence
            "incomplete": True
        },
    ]

    test_context = {
        "layout_type": "problems_only",
        "expected_problem_count": 4
    }

    print("[TEST] Validating problems...")
    result = validator.validate_problems(test_problems, test_context)

    print(f"\nValid: {result['valid']}")
    print(f"\nWarnings ({len(result['warnings'])}):")
    for warning in result['warnings']:
        print(f"  - {warning}")

    print(f"\nErrors ({len(result['errors'])}):")
    for error in result['errors']:
        print(f"  - {error}")
