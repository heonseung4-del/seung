"""
OpenCV 기반 PDF 문제 영역 전처리 모듈
AI가 정확하게 문제를 인식할 수 있도록 전처리 수행

정확도 개선 전략:
1. 윤곽선 검출로 텍스트 블록 그룹화
2. 문제가 아닌 영역 필터링
3. 겹치는 영역 병합으로 오검출 제거
"""

import cv2
import numpy as np
from typing import List, Dict, Tuple
from PIL import Image


class OpenCVPreprocessor:
    """OpenCV로 문제 후보 영역 검출"""

    def __init__(self,
                 min_problem_area: int = 10000,
                 min_aspect_ratio: float = 0.2,
                 max_aspect_ratio: float = 5.0,
                 morph_kernel_h: Tuple[int, int] = (50, 3),
                 morph_kernel_v: Tuple[int, int] = (3, 30),
                 dilate_iterations: int = 2):
        """
        Args:
            min_problem_area: 최소 문제 영역 크기 (픽셀²)
            min_aspect_ratio: 최소 종횡비 (너무 좁은 영역 제외)
            max_aspect_ratio: 최대 종횡비 (너무 넓은 영역 제외)
            morph_kernel_h: 수평 모폴로지 커널 크기
            morph_kernel_v: 수직 모폴로지 커널 크기
            dilate_iterations: 팽창 연산 반복 횟수
        """
        self.min_problem_area = min_problem_area
        self.min_aspect_ratio = min_aspect_ratio
        self.max_aspect_ratio = max_aspect_ratio
        self.morph_kernel_h = morph_kernel_h
        self.morph_kernel_v = morph_kernel_v
        self.dilate_iterations = dilate_iterations

    def detect_problem_candidates(self, page_image: Image.Image, debug: bool = False,
                                  save_steps: bool = False, output_dir: str = None) -> List[Dict]:
        """
        페이지 이미지에서 문제 후보 영역 검출

        Args:
            page_image: PIL Image 객체
            debug: True면 디버그 이미지 반환
            save_steps: True면 처리 단계별 이미지 저장
            output_dir: 단계별 이미지 저장 경로

        Returns:
            List[Dict]: 문제 후보 영역 리스트
            [
                {
                    "bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
                    "area": 150000,
                    "confidence": 0.7
                },
                ...
            ]
        """
        # PIL → OpenCV (RGB → BGR)
        img_np = np.array(page_image)
        if len(img_np.shape) == 3:
            img_np = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

        # 단계별 이미지 저장용 딕셔너리
        steps_images = {}

        # Step 1: 원본 이미지
        steps_images['1_original'] = img_np.copy()

        # Step 2: 그레이스케일 변환
        if len(img_np.shape) == 3:
            gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
        else:
            gray = img_np
        steps_images['2_grayscale'] = gray.copy()

        # Step 3: 이진화 (Otsu's method - 자동 임계값)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        steps_images['3_binary'] = binary.copy()

        # Step 4: 수평 방향으로 가까운 텍스트 연결 (단어 → 문장)
        kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, self.morph_kernel_h)
        dilated_h = cv2.dilate(binary, kernel_h, iterations=self.dilate_iterations)
        steps_images['4_dilated_horizontal'] = dilated_h.copy()

        # Step 5: 수직 방향으로도 연결 (문장 → 문제 단위)
        kernel_v = cv2.getStructuringElement(cv2.MORPH_RECT, self.morph_kernel_v)
        dilated = cv2.dilate(dilated_h, kernel_v, iterations=self.dilate_iterations)
        steps_images['5_dilated_vertical'] = dilated.copy()

        # Step 6: 윤곽선 검출
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # 윤곽선 표시용 이미지
        contours_img = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        cv2.drawContours(contours_img, contours, -1, (0, 255, 0), 2)
        steps_images['6_contours'] = contours_img

        # 후보 필터링
        candidates = []
        filtered_contours = []
        filter_stats = {
            "total_contours": len(contours),
            "filtered_by_area": 0,
            "filtered_by_aspect_ratio": 0,
            "filtered_by_margin": 0,
            "passed": 0
        }

        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h

            # 1) 크기 필터: 너무 작은 영역 제외
            if area < self.min_problem_area:
                filter_stats["filtered_by_area"] += 1
                continue

            # 2) 종횡비 필터: 너무 가늘거나 넓은 영역 제외
            aspect_ratio = w / h if h > 0 else 0
            if aspect_ratio < self.min_aspect_ratio or aspect_ratio > self.max_aspect_ratio:
                filter_stats["filtered_by_aspect_ratio"] += 1
                continue

            # 3) 페이지 경계 영역 제외 (헤더/푸터 등)
            img_h, img_w = gray.shape
            margin = 30  # 30픽셀 마진
            if y < margin or y + h > img_h - margin:
                filter_stats["filtered_by_margin"] += 1
                continue

            filter_stats["passed"] += 1
            candidates.append({
                "bbox": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
                "area": int(area),
                "confidence": 0.5  # 기본값, AI가 나중에 업데이트
            })
            filtered_contours.append(contour)

        # 필터 통계 출력
        print(f"[OPENCV] Contour filtering:")
        print(f"  Total contours detected: {filter_stats['total_contours']}")
        print(f"  Filtered by area (< {self.min_problem_area}): {filter_stats['filtered_by_area']}")
        print(f"  Filtered by aspect ratio ({self.min_aspect_ratio}-{self.max_aspect_ratio}): {filter_stats['filtered_by_aspect_ratio']}")
        print(f"  Filtered by margin: {filter_stats['filtered_by_margin']}")
        print(f"  ✓ Passed filters: {filter_stats['passed']}")

        # Y 좌표 기준 정렬 (위에서 아래로)
        candidates.sort(key=lambda c: c["bbox"]["y"])

        # Step 7: 필터링된 후보 영역 표시
        candidates_img = img_np.copy()
        for idx, cand in enumerate(candidates):
            bbox = cand["bbox"]
            x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
            cv2.rectangle(candidates_img, (x, y), (x+w, y+h), (0, 255, 0), 3)

            # 문제 번호 표시
            cv2.putText(candidates_img, f"#{idx+1}", (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

            # 영역 정보 표시
            info_text = f"Area:{area//1000}K"
            cv2.putText(candidates_img, info_text, (x, y+h+25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        steps_images['7_candidates_final'] = candidates_img

        # 단계별 이미지 저장
        if save_steps and output_dir:
            import os
            os.makedirs(output_dir, exist_ok=True)

            for step_name, step_img in steps_images.items():
                step_path = os.path.join(output_dir, f"{step_name}.png")
                cv2.imwrite(step_path, step_img)

            print(f"[DEBUG] Saved {len(steps_images)} processing steps to: {output_dir}")

        # 디버그 이미지 생성 (선택적)
        if debug:
            return candidates, candidates_img

        return candidates

    def merge_overlapping_candidates(self, candidates: List[Dict],
                                    overlap_threshold: float = 0.3,
                                    vertical_distance_threshold: int = 50) -> List[Dict]:
        """
        겹치는 후보 영역 병합

        Args:
            candidates: 후보 영역 리스트
            overlap_threshold: IoU 임계값 (이 값 이상이면 병합)
            vertical_distance_threshold: 세로 거리 임계값 (이 값 이내면 같은 문제로 간주)

        Returns:
            병합된 후보 영역 리스트
        """
        if len(candidates) <= 1:
            return candidates

        merged = []
        used = set()

        for i, cand1 in enumerate(candidates):
            if i in used:
                continue

            bbox1 = cand1["bbox"]
            merged_bbox = bbox1.copy()
            merged_indices = [i]

            for j in range(i+1, len(candidates)):
                if j in used:
                    continue

                cand2 = candidates[j]
                bbox2 = cand2["bbox"]

                # IoU 계산
                iou = self._calculate_iou(bbox1, bbox2)

                # 세로 거리 계산 (문제가 세로로 이어진 경우)
                vertical_distance = abs(bbox2["y"] - (bbox1["y"] + bbox1["h"]))

                # 병합 조건: IoU가 높거나 세로로 가까운 경우
                if iou > overlap_threshold or vertical_distance < vertical_distance_threshold:
                    # 병합
                    merged_bbox = self._union_bbox(merged_bbox, bbox2)
                    merged_indices.append(j)
                    used.add(j)

            merged.append({
                "bbox": merged_bbox,
                "area": merged_bbox["w"] * merged_bbox["h"],
                "confidence": 0.5,
                "merged_from": merged_indices  # 디버깅용
            })
            used.add(i)

        return merged

    def _calculate_iou(self, bbox1: Dict, bbox2: Dict) -> float:
        """두 bbox의 IoU (Intersection over Union) 계산"""

        x1_1, y1_1 = bbox1["x"], bbox1["y"]
        x2_1, y2_1 = x1_1 + bbox1["w"], y1_1 + bbox1["h"]

        x1_2, y1_2 = bbox2["x"], bbox2["y"]
        x2_2, y2_2 = x1_2 + bbox2["w"], y1_2 + bbox2["h"]

        # 교집합 영역
        x_left = max(x1_1, x1_2)
        y_top = max(y1_1, y1_2)
        x_right = min(x2_1, x2_2)
        y_bottom = min(y2_1, y2_2)

        if x_right < x_left or y_bottom < y_top:
            return 0.0

        intersection = (x_right - x_left) * (y_bottom - y_top)

        # 합집합 영역
        area1 = bbox1["w"] * bbox1["h"]
        area2 = bbox2["w"] * bbox2["h"]
        union = area1 + area2 - intersection

        return intersection / union if union > 0 else 0.0

    def _union_bbox(self, bbox1: Dict, bbox2: Dict) -> Dict:
        """두 bbox를 포함하는 최소 bbox 계산"""

        x1 = min(bbox1["x"], bbox2["x"])
        y1 = min(bbox1["y"], bbox2["y"])
        x2 = max(bbox1["x"] + bbox1["w"], bbox2["x"] + bbox2["w"])
        y2 = max(bbox1["y"] + bbox1["h"], bbox2["y"] + bbox2["h"])

        return {
            "x": x1,
            "y": y1,
            "w": x2 - x1,
            "h": y2 - y1
        }

    def create_focused_image(self, page_image: Image.Image, bbox: Dict,
                            padding: int = 20) -> Image.Image:
        """
        문제 영역만 남기고 나머지는 흰색으로 마스킹

        Args:
            page_image: 원본 페이지 이미지
            bbox: 문제 영역 좌표
            padding: 영역 주변 패딩 (픽셀)

        Returns:
            마스킹된 이미지 (PIL Image)
        """
        img_np = np.array(page_image)
        h, w = img_np.shape[:2]

        # 전체를 흰색으로 채운 마스크
        if len(img_np.shape) == 3:
            mask = np.ones((h, w, 3), dtype=np.uint8) * 255
        else:
            mask = np.ones((h, w), dtype=np.uint8) * 255

        # 문제 영역만 원본 복사 (패딩 추가)
        x, y, bw, bh = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
        x1 = max(0, x - padding)
        y1 = max(0, y - padding)
        x2 = min(w, x + bw + padding)
        y2 = min(h, y + bh + padding)

        mask[y1:y2, x1:x2] = img_np[y1:y2, x1:x2]

        return Image.fromarray(mask)

    def extract_roi(self, page_image: Image.Image, bbox: Dict,
                   padding: int = 20) -> Image.Image:
        """
        문제 영역만 잘라내기 (crop)

        Args:
            page_image: 원본 페이지 이미지
            bbox: 문제 영역 좌표
            padding: 영역 주변 패딩

        Returns:
            잘라낸 이미지 (PIL Image)
        """
        img_np = np.array(page_image)
        h, w = img_np.shape[:2]

        x, y, bw, bh = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
        x1 = max(0, x - padding)
        y1 = max(0, y - padding)
        x2 = min(w, x + bw + padding)
        y2 = min(h, y + bh + padding)

        roi = img_np[y1:y2, x1:x2]

        return Image.fromarray(roi)


class OpenCVDebugger:
    """OpenCV 전처리 결과 시각화 도구"""

    @staticmethod
    def save_debug_image(page_image: Image.Image, candidates: List[Dict],
                        output_path: str):
        """
        문제 후보 영역이 표시된 디버그 이미지 저장

        Args:
            page_image: 원본 페이지 이미지
            candidates: 검출된 후보 영역 리스트
            output_path: 저장할 파일 경로
        """
        img_np = np.array(page_image)
        if len(img_np.shape) == 3:
            debug_img = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        else:
            debug_img = cv2.cvtColor(img_np, cv2.COLOR_GRAY2BGR)

        # 후보 영역 표시
        for idx, cand in enumerate(candidates):
            bbox = cand["bbox"]
            x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]

            # 사각형 그리기
            cv2.rectangle(debug_img, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # 번호 표시
            cv2.putText(debug_img, f"#{idx+1}", (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            # 신뢰도 표시
            conf = cand.get("confidence", 0.0)
            cv2.putText(debug_img, f"{conf:.2f}", (x, y+h+20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)

        # 저장
        cv2.imwrite(output_path, debug_img)
        print(f"[DEBUG] 디버그 이미지 저장: {output_path}")
