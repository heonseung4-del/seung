"""
PDF 구조 추출 모듈
OpenDataLoader-PDF를 사용하여 PDF 문서의 구조적 정보 추출
"""

import os
import json
import tempfile
import subprocess
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class PDFStructureExtractor:
    """
    OpenDataLoader-PDF를 사용하여 PDF 문서 구조 추출

    추출 정보:
    - 제목 계층 (Headings): 문제 번호 식별에 활용
    - 문단 경계: 문제 영역 그룹화
    - 표 구조: 답안표, 배점표 인식
    - 읽기 순서: 문제 순서 보장
    """

    def __init__(self):
        self.java_available = self._check_java()
        self.opendataloader_available = self._check_opendataloader()

    def _check_java(self) -> bool:
        """Java 11+ 설치 확인"""
        try:
            result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def _check_opendataloader(self) -> bool:
        """OpenDataLoader-PDF 패키지 설치 확인"""
        try:
            import opendataloader_pdf
            return True
        except ImportError:
            return False

    def is_available(self) -> Tuple[bool, str]:
        """
        사용 가능 여부 확인

        Returns:
            (사용가능여부, 메시지)
        """
        if not self.opendataloader_available:
            return False, "OpenDataLoader-PDF가 설치되지 않았습니다. 'pip install opendataloader-pdf' 실행 필요"

        if not self.java_available:
            return False, (
                "Java 11 이상이 설치되지 않았습니다.\n"
                "다운로드: https://www.oracle.com/java/technologies/downloads/\n"
                "또는 설정에서 'use_opendataloader'를 false로 변경하세요."
            )

        return True, "OpenDataLoader-PDF 사용 가능"

    def extract_structure(
        self,
        pdf_path: str,
        page_num: Optional[int] = None
    ) -> Dict:
        """
        PDF 문서 구조 추출

        Args:
            pdf_path: PDF 파일 경로
            page_num: 특정 페이지만 추출 (None이면 전체)

        Returns:
            {
                "success": bool,
                "error": str (실패 시),
                "headings": [
                    {"level": 2, "text": "1.", "page": 0, "bbox": [x, y, w, h]},
                    ...
                ],
                "paragraphs": [
                    {"text": "...", "page": 0, "bbox": [x, y, w, h]},
                    ...
                ],
                "tables": [
                    {"page": 0, "bbox": [x, y, w, h], "rows": 5, "cols": 3},
                    ...
                ],
                "reading_order": [...],  # 읽기 순서대로 정렬된 요소들
            }
        """
        # 사용 가능 여부 확인
        available, message = self.is_available()
        if not available:
            return {
                "success": False,
                "error": message,
                "headings": [],
                "paragraphs": [],
                "tables": [],
                "reading_order": []
            }

        try:
            import opendataloader_pdf

            # 임시 출력 디렉토리 생성
            with tempfile.TemporaryDirectory() as temp_dir:
                # PDF 처리
                opendataloader_pdf.convert(
                    input_path=[pdf_path],
                    output_dir=temp_dir,
                    format=["json"],  # JSON만 필요
                    keep_line_breaks=True,
                    quiet=True  # 콘솔 출력 억제
                )

                # 생성된 JSON 파일 찾기
                json_files = list(Path(temp_dir).glob("*.json"))
                if not json_files:
                    return {
                        "success": False,
                        "error": "OpenDataLoader-PDF가 출력 파일을 생성하지 못했습니다",
                        "headings": [],
                        "paragraphs": [],
                        "tables": [],
                        "reading_order": []
                    }

                # JSON 파일 읽기
                json_path = json_files[0]
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # 구조 정보 추출 및 정규화
                result = self._parse_structure(data, page_num)
                result["success"] = True
                return result

        except Exception as e:
            return {
                "success": False,
                "error": f"PDF 구조 추출 실패: {str(e)}",
                "headings": [],
                "paragraphs": [],
                "tables": [],
                "reading_order": []
            }

    def _parse_structure(self, data: Dict, target_page: Optional[int] = None) -> Dict:
        """
        OpenDataLoader-PDF JSON 출력을 파싱하여 구조 정보 추출

        Args:
            data: OpenDataLoader-PDF JSON 데이터
            target_page: 특정 페이지만 필터링 (0-based index)

        Returns:
            정규화된 구조 정보
        """
        headings = []
        paragraphs = []
        tables = []
        reading_order = []

        # JSON 구조는 OpenDataLoader-PDF 버전에 따라 다를 수 있음
        # 일반적인 구조: {"pages": [...]} 또는 {"elements": [...]}

        pages = data.get("pages", [])
        if not pages and "elements" in data:
            # 단일 페이지 또는 다른 구조
            pages = [{"elements": data.get("elements", [])}]

        for page_idx, page in enumerate(pages):
            # 특정 페이지만 처리
            if target_page is not None and page_idx != target_page:
                continue

            elements = page.get("elements", [])

            for elem in elements:
                elem_type = elem.get("type", "").lower()
                bbox = elem.get("bbox", [0, 0, 0, 0])  # [x, y, w, h] 또는 [x1, y1, x2, y2]

                # Bbox 정규화 (x, y, w, h 형식으로 통일)
                if len(bbox) == 4:
                    x, y, w, h = bbox
                    # 만약 [x1, y1, x2, y2] 형식이면 변환
                    if w < x or h < y:  # x2, y2가 x1, y1보다 작으면 좌표 형식
                        x1, y1, x2, y2 = bbox
                        bbox = [x1, y1, x2 - x1, y2 - y1]

                base_info = {
                    "page": page_idx,
                    "bbox": bbox
                }

                # 제목 (Heading)
                if elem_type in ["heading", "h1", "h2", "h3", "h4", "h5", "h6"]:
                    level = int(elem_type[-1]) if elem_type[-1].isdigit() else 2
                    headings.append({
                        **base_info,
                        "level": level,
                        "text": elem.get("text", "").strip()
                    })
                    reading_order.append({"type": "heading", "index": len(headings) - 1})

                # 문단 (Paragraph)
                elif elem_type in ["paragraph", "p", "text"]:
                    paragraphs.append({
                        **base_info,
                        "text": elem.get("text", "").strip()
                    })
                    reading_order.append({"type": "paragraph", "index": len(paragraphs) - 1})

                # 표 (Table)
                elif elem_type == "table":
                    tables.append({
                        **base_info,
                        "rows": elem.get("rows", 0),
                        "cols": elem.get("cols", 0),
                        "cells": elem.get("cells", [])
                    })
                    reading_order.append({"type": "table", "index": len(tables) - 1})

        return {
            "headings": headings,
            "paragraphs": paragraphs,
            "tables": tables,
            "reading_order": reading_order
        }

    def find_problem_boundaries(self, structure: Dict, page_height: int = 1000) -> List[Dict]:
        """
        구조 정보로부터 문제 경계 추정

        Args:
            structure: extract_structure() 반환값
            page_height: 페이지 높이 (픽셀)

        Returns:
            [
                {
                    "problem_number": "1",
                    "start_y": 120,
                    "end_y": 580,
                    "heading_bbox": [50, 120, 100, 30],
                    "confidence": 0.9
                },
                ...
            ]
        """
        if not structure.get("success", False):
            return []

        headings = structure.get("headings", [])
        if not headings:
            return []

        # 문제 번호로 보이는 제목 필터링
        problem_headings = []
        for h in headings:
            text = h.get("text", "").strip()
            # 문제 번호 패턴: "1.", "1)", "①", "(1)", "[1]" 등
            if self._is_problem_number(text):
                problem_headings.append(h)

        if not problem_headings:
            return []

        # 각 제목을 문제 시작점으로 간주하고 경계 추정
        boundaries = []
        for i, heading in enumerate(problem_headings):
            bbox = heading.get("bbox", [0, 0, 0, 0])
            start_y = bbox[1]  # Y 좌표

            # 다음 문제의 시작점을 현재 문제의 끝으로 간주
            if i < len(problem_headings) - 1:
                next_bbox = problem_headings[i + 1].get("bbox", [0, 0, 0, 0])
                end_y = next_bbox[1]
            else:
                # 마지막 문제는 페이지 끝까지
                end_y = page_height

            boundaries.append({
                "problem_number": heading.get("text", "").strip(),
                "start_y": start_y,
                "end_y": end_y,
                "heading_bbox": bbox,
                "confidence": 0.8  # 구조 기반이므로 중간 신뢰도
            })

        return boundaries

    def _is_problem_number(self, text: str) -> bool:
        """
        텍스트가 문제 번호인지 판단

        Examples:
            "1." → True
            "1)" → True
            "①" → True
            "(1)" → True
            "[1]" → True
            "13-1" → True
            "문제 1" → True
            "서론" → False
        """
        import re

        # 순수 숫자 + 구두점 패턴
        if re.match(r'^\d+[\.\)\]]*$', text):
            return True

        # 괄호로 감싼 숫자
        if re.match(r'^[\(\[]\d+[\)\]]$', text):
            return True

        # 원 숫자 (①②③...)
        if re.match(r'^[①-⑳]$', text):
            return True

        # 하이픈 포함 숫자 (13-1)
        if re.match(r'^\d+-\d+$', text):
            return True

        # "문제 N" 형식
        if re.match(r'^문제\s*\d+', text):
            return True

        return False

    def create_structure_hint(self, structure: Dict, page_num: int = 0) -> str:
        """
        Claude API에 제공할 구조 힌트 문자열 생성

        Args:
            structure: extract_structure() 반환값
            page_num: 페이지 번호

        Returns:
            프롬프트에 추가할 힌트 문자열
        """
        if not structure.get("success", False):
            return ""

        boundaries = self.find_problem_boundaries(structure)

        if not boundaries:
            headings = structure.get("headings", [])
            if headings:
                positions = ', '.join([f"Y={h['bbox'][1]}" for h in headings[:5]])
                return (
                    f"\n**문서 구조 힌트** (OpenDataLoader-PDF):\n"
                    f"- 이 페이지에서 {len(headings)}개의 제목이 감지되었습니다.\n"
                    f"- 제목 위치: {positions}\n"
                )
            return ""

        hint_lines = [
            f"\n**문서 구조 힌트** (OpenDataLoader-PDF):",
            f"- 이 페이지에는 약 {len(boundaries)}개의 문제가 있을 것으로 예상됩니다."
        ]

        for b in boundaries[:5]:  # 최대 5개만 표시
            hint_lines.append(
                f"  • {b['problem_number']}: Y={b['start_y']}~{b['end_y']}"
            )

        if len(boundaries) > 5:
            hint_lines.append(f"  • ... (총 {len(boundaries)}개)")

        hint_lines.append("- 이 정보를 참고하여 각 문제의 정확한 경계를 찾아주세요.\n")

        return "\n".join(hint_lines)


# 싱글톤 인스턴스
_extractor = None

def get_extractor() -> PDFStructureExtractor:
    """PDFStructureExtractor 싱글톤 인스턴스 반환"""
    global _extractor
    if _extractor is None:
        _extractor = PDFStructureExtractor()
    return _extractor


if __name__ == "__main__":
    # 테스트 코드
    extractor = PDFStructureExtractor()

    available, msg = extractor.is_available()
    print(f"사용 가능: {available}")
    print(f"메시지: {msg}")

    if available:
        # 테스트 PDF로 구조 추출
        test_pdf = r"c:\Users\이헌승\Dropbox\Management Program\python\PythonProject\omr_scan\module\resources\test_papers\test\고1 test\고1 함수 part4 함수 종합.hml"
        if os.path.exists(test_pdf):
            result = extractor.extract_structure(test_pdf)
            print(f"\n구조 추출 결과:")
            print(f"- 성공: {result['success']}")
            if result['success']:
                print(f"- 제목 개수: {len(result['headings'])}")
                print(f"- 문단 개수: {len(result['paragraphs'])}")
                print(f"- 표 개수: {len(result['tables'])}")

                # 문제 경계 추정
                boundaries = extractor.find_problem_boundaries(result)
                print(f"\n문제 경계 추정:")
                for b in boundaries:
                    print(f"  {b['problem_number']}: Y={b['start_y']}~{b['end_y']}")

                # 힌트 문자열 생성
                hint = extractor.create_structure_hint(result)
                print(f"\n생성된 힌트:\n{hint}")
            else:
                print(f"- 오류: {result.get('error', 'Unknown')}")
