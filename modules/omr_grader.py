# -*- coding: utf-8 -*-
"""
OMR 자동 채점 모듈
복수 정답 지원 버전
"""

import cv2
import numpy as np
import pandas as pd
import os
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from PIL import Image, ImageTk
from datetime import datetime

# ==================== 설정 및 상수 ====================

CONFIG = {
    "bubble_radius": 20,
    "threshold": {"intensity": 180}
}

USER_DEFINED_POINTS = {
    "name_char1_consonant": [(153, 1403), (153, 1483), (153, 1560), (153, 1630), (153, 1710), (153, 1787), (153, 1863),
                             (153, 1937), (153, 2017), (153, 2087), (153, 2167), (153, 2240), (153, 2320), (153, 2393)],
    "name_char1_vowel": [(216, 1403), (216, 1480), (216, 1557), (216, 1630), (216, 1707), (216, 1783), (216, 1863),
                         (216, 1937), (216, 2017), (216, 2093), (216, 2163), (216, 2240), (216, 2323), (216, 2397),
                         (216, 2473), (216, 2547), (216, 2627), (216, 2707), (216, 2777)],
    "name_char1_final": [(283, 1403), (283, 1483), (283, 1560), (283, 1630), (283, 1710), (283, 1787), (283, 1863),
                         (283, 1937), (283, 2017), (283, 2087), (283, 2167), (283, 2240), (283, 2320), (283, 2393)],
    "name_char2_consonant": [(356, 1403), (356, 1483), (356, 1560), (356, 1630), (356, 1710), (356, 1787), (356, 1863),
                             (356, 1937), (356, 2017), (356, 2087), (356, 2167), (356, 2240), (356, 2320), (356, 2393)],
    "name_char2_vowel": [(423, 1403), (423, 1480), (423, 1557), (423, 1630), (423, 1707), (423, 1783), (423, 1863),
                         (423, 1937), (423, 2017), (423, 2093), (423, 2163), (423, 2240), (423, 2323), (423, 2397),
                         (423, 2473), (423, 2547), (423, 2627), (423, 2707), (423, 2777)],
    "name_char2_final": [(486, 1403), (486, 1483), (486, 1560), (486, 1630), (486, 1710), (486, 1787), (486, 1863),
                         (486, 1937), (486, 2017), (486, 2087), (486, 2167), (486, 2240), (486, 2320), (486, 2393)],
    "name_char3_consonant": [(566, 1403), (566, 1483), (566, 1560), (566, 1630), (566, 1710), (566, 1787), (566, 1863),
                             (566, 1937), (566, 2017), (566, 2087), (566, 2167), (566, 2240), (566, 2320), (566, 2393)],
    "name_char3_vowel": [(630, 1403), (630, 1480), (630, 1557), (630, 1630), (630, 1707), (630, 1783), (630, 1863),
                         (630, 1937), (630, 2017), (630, 2093), (630, 2163), (630, 2240), (630, 2323), (630, 2397),
                         (630, 2473), (630, 2547), (630, 2627), (630, 2707), (630, 2777)],
    "name_char3_final": [(700, 1403), (700, 1483), (700, 1560), (700, 1630), (700, 1710), (700, 1787), (700, 1863),
                         (700, 1937), (700, 2017), (700, 2087), (700, 2167), (700, 2240), (700, 2320), (700, 2393)],
    "answers": {
        "1": [(1820, 340), (1886, 340), (1953, 340), (2013, 340), (2076, 340)],
        "2": [(1820, 463), (1886, 463), (1953, 463), (2013, 463), (2076, 463)],
        "3": [(1820, 593), (1886, 593), (1953, 593), (2013, 593), (2076, 593)],
        "4": [(1820, 720), (1886, 720), (1953, 720), (2013, 720), (2076, 720)],
        "5": [(1820, 843), (1886, 843), (1953, 843), (2013, 843), (2076, 843)],
        "6": [(1820, 970), (1886, 970), (1953, 970), (2013, 970), (2076, 970)],
        "7": [(1820, 1100), (1886, 1100), (1953, 1100), (2013, 1100), (2076, 1100)],
        "8": [(1820, 1223), (1886, 1223), (1953, 1223), (2013, 1223), (2076, 1223)],
        "9": [(1820, 1353), (1886, 1353), (1953, 1353), (2013, 1353), (2076, 1353)],
        "10": [(1820, 1480), (1886, 1480), (1953, 1480), (2013, 1480), (2076, 1480)],
        "11": [(1820, 1607), (1886, 1607), (1953, 1607), (2013, 1607), (2076, 1607)],
        "12": [(1820, 1727), (1886, 1727), (1953, 1727), (2013, 1727), (2076, 1727)],
        "13": [(1820, 1857), (1886, 1857), (1953, 1857), (2013, 1857), (2076, 1857)],
        "14": [(1820, 1987), (1886, 1987), (1953, 1987), (2013, 1987), (2076, 1987)],
        "15": [(1820, 2110), (1886, 2110), (1953, 2110), (2013, 2110), (2076, 2110)],
        "16": [(1820, 2237), (1886, 2237), (1953, 2237), (2013, 2237), (2076, 2237)],
        "17": [(1820, 2367), (1886, 2367), (1953, 2367), (2013, 2367), (2076, 2367)],
        "18": [(1820, 2497), (1886, 2497), (1953, 2497), (2013, 2497), (2076, 2497)],
        "19": [(1820, 2617), (1886, 2617), (1953, 2617), (2013, 2617), (2076, 2617)],
        "20": [(1820, 2743), (1886, 2743), (1953, 2743), (2013, 2743), (2076, 2743)],
    },
    "subjective_areas": {
        "1": {"top_left": (2329, 116), "bottom_right": (3376, 397)},
        "2": {"top_left": (2333, 431), "bottom_right": (3376, 742)},
        "3": {"top_left": (2329, 772), "bottom_right": (3379, 1087)},
        "4": {"top_left": (2329, 1117), "bottom_right": (3379, 1428)},
        "5": {"top_left": (2333, 1462), "bottom_right": (3379, 1781)},
    }
}

CHOSUNG_LIST = ['ㄱ', 'ㄴ', 'ㄷ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅅ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']
JUNGSUNG_LIST = ['ㅏ', 'ㅑ', 'ㅓ', 'ㅕ', 'ㅗ', 'ㅛ', 'ㅜ', 'ㅠ', 'ㅡ', 'ㅣ', 'ㅐ', 'ㅒ', 'ㅔ', 'ㅖ', 'ㅘ', 'ㅚ', 'ㅝ', 'ㅟ', 'ㅢ']
JONGSUNG_LIST = ['', 'ㄱ', 'ㄴ', 'ㄷ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅅ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']
UNICODE_CHOSUNG = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']
UNICODE_JUNGSUNG = ['ㅏ', 'ㅐ', 'ㅑ', 'ㅒ', 'ㅓ', 'ㅔ', 'ㅕ', 'ㅖ', 'ㅗ', 'ㅘ', 'ㅙ', 'ㅚ', 'ㅛ', 'ㅜ', 'ㅝ', 'ㅞ', 'ㅟ', 'ㅠ', 'ㅡ', 'ㅢ',
                    'ㅣ']
UNICODE_JONGSUNG = ['', 'ㄱ', 'ㄲ', 'ㄳ', 'ㄴ', 'ㄵ', 'ㄶ', 'ㄷ', 'ㄹ', 'ㄺ', 'ㄻ', 'ㄼ', 'ㄽ', 'ㄾ', 'ㄿ', 'ㅀ', 'ㅁ', 'ㅂ', 'ㅄ', 'ㅅ',
                    'ㅆ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']


# ==================== 이미지 처리 함수 ====================

def order_points(pts):
    pts = pts.reshape(4, 2)
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0], rect[2] = pts[np.argmin(s)], pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1], rect[3] = pts[np.argmin(diff)], pts[np.argmax(diff)]
    return rect


def four_point_transform(image, pts):
    rect = order_points(pts)
    (tl, tr, br, bl) = rect
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))
    dst = np.array([[0, 0], [maxWidth - 1, 0], [maxWidth - 1, maxHeight - 1], [0, maxHeight - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    return cv2.warpPerspective(image, M, (maxWidth, maxHeight))


def find_paper_contour(color_image):
    """개선된 윤곽선 찾기 - 노이즈에 강건함"""
    black_threshold = 220
    lower_black = np.array([0, 0, 0])
    upper_black = np.array([black_threshold, black_threshold, black_threshold])
    mask = cv2.inRange(color_image, lower_black, upper_black)

    # 1. 노이즈 제거를 위한 모폴로지 연산 강화
    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))

    # Opening: 작은 노이즈 제거
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel_open)
    # Closing: 윤곽선 구멍 메우기
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_close)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    # 2. 면적 기준으로 정렬
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    total_area = color_image.shape[0] * color_image.shape[1]
    min_area = total_area * 0.50
    max_area = total_area * 0.95

    for paper_contour in contours:
        contour_area = cv2.contourArea(paper_contour)

        if contour_area > max_area:
            continue
        if contour_area < min_area:
            return None

        # 3. 윤곽선을 사각형으로 근사화
        peri = cv2.arcLength(paper_contour, True)
        approx = cv2.approxPolyDP(paper_contour, 0.02 * peri, True)

        # 4. 4개의 꼭지점이 있는 사각형만 선택
        if len(approx) == 4:
            return approx

        # 5. 4개가 아니면 MinAreaRect 사용
        rect = cv2.minAreaRect(paper_contour)
        box = cv2.boxPoints(rect)

        # 6. 종횡비 검사 (OMR 용지는 대체로 직사각형)
        width = rect[1][0]
        height = rect[1][1]
        aspect_ratio = max(width, height) / min(width, height) if min(width, height) > 0 else 0

        # 종횡비가 너무 이상하면 스킵 (1:1.2 ~ 1:2 정도)
        if 1.0 < aspect_ratio < 2.5:
            return np.intp(box).reshape((4, 1, 2))

    return None


def orient_image(image):
    h, w = image.shape[:2]
    if h > w:
        image = cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return image


def preprocess_for_analysis(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def parse_from_points(gray_img, points):
    """단일 정답용 - 가장 어두운 하나만 반환"""
    radius = CONFIG["bubble_radius"]
    marked_index, min_intensity = -1, 255
    for i, (cx, cy) in enumerate(points):
        top_left = (max(0, cx - radius), max(0, cy - radius))
        bottom_right = (min(gray_img.shape[1], cx + radius), min(gray_img.shape[0], cy + radius))
        bubble_roi = gray_img[top_left[1]:bottom_right[1], top_left[0]:bottom_right[0]]
        if bubble_roi.size == 0:
            continue
        avg_intensity = np.mean(bubble_roi)
        if avg_intensity < min_intensity:
            min_intensity, marked_index = avg_intensity, i
    return marked_index if min_intensity < CONFIG["threshold"]["intensity"] else -1


def parse_multiple_from_points(gray_img, points):
    """복수 정답용 - 마킹된 모든 인덱스를 리스트로 반환"""
    radius = CONFIG["bubble_radius"]
    marked_indices = []
    for i, (cx, cy) in enumerate(points):
        top_left = (max(0, cx - radius), max(0, cy - radius))
        bottom_right = (min(gray_img.shape[1], cx + radius), min(gray_img.shape[0], cy + radius))
        bubble_roi = gray_img[top_left[1]:bottom_right[1], top_left[0]:bottom_right[0]]
        if bubble_roi.size == 0:
            continue
        avg_intensity = np.mean(bubble_roi)
        if avg_intensity < CONFIG["threshold"]["intensity"]:
            marked_indices.append(i + 1)
    return marked_indices if marked_indices else []


def compose_hangul(cho_idx, jung_idx, jong_idx):
    if cho_idx == -1 or jung_idx == -1:
        return ""
    cho = CHOSUNG_LIST[cho_idx]
    jung = JUNGSUNG_LIST[jung_idx]
    jong = JONGSUNG_LIST[jong_idx + 1] if jong_idx != -1 else ''
    try:
        cho_unicode_idx = UNICODE_CHOSUNG.index(cho)
        jung_unicode_idx = UNICODE_JUNGSUNG.index(jung)
        jong_unicode_idx = UNICODE_JONGSUNG.index(jong) if jong else 0
        return chr(0xAC00 + cho_unicode_idx * 588 + jung_unicode_idx * 28 + jong_unicode_idx)
    except ValueError:
        return "?"


# ==================== 핵심 처리 함수 ====================

def process_image(image_path):
    """이미지 로드 및 전처리"""
    img_array = np.fromfile(image_path, np.uint8)
    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"이미지를 불러올 수 없습니다: {image_path}")

    oriented_image = orient_image(image)
    paper_contour = find_paper_contour(oriented_image)

    if paper_contour is not None:
        warped_color = four_point_transform(oriented_image, paper_contour)
    else:
        warped_color = oriented_image

    final_image = cv2.resize(warped_color, (3500, 3000))
    analysis_image = preprocess_for_analysis(final_image)

    return final_image, analysis_image


def recognize_name(analysis_image):
    """이름 인식"""
    c1_cho = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char1_consonant"])
    c1_jung = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char1_vowel"])
    c1_jong = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char1_final"])

    c2_cho = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char2_consonant"])
    c2_jung = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char2_vowel"])
    c2_jong = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char2_final"])

    c3_cho = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char3_consonant"])
    c3_jung = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char3_vowel"])
    c3_jong = parse_from_points(analysis_image, USER_DEFINED_POINTS["name_char3_final"])

    name_char1 = compose_hangul(c1_cho, c1_jung, c1_jong)
    name_char2 = compose_hangul(c2_cho, c2_jung, c2_jong)
    name_char3 = compose_hangul(c3_cho, c3_jung, c3_jong)

    student_name = name_char1 + name_char2 + name_char3
    return student_name if student_name else "미입력"


def recognize_objective(analysis_image, objective_count):
    """객관식 답안 인식 (복수 정답 지원)"""
    objective_answers = {}
    for q_num in range(1, objective_count + 1):
        if str(q_num) in USER_DEFINED_POINTS["answers"]:
            choices_coords = USER_DEFINED_POINTS["answers"][str(q_num)]
            answer_list = parse_multiple_from_points(analysis_image, choices_coords)
            objective_answers[q_num] = answer_list if answer_list else ["미입력"]
        else:
            objective_answers[q_num] = ["좌표 없음"]
    return objective_answers


def extract_subjective_roi(final_image, subjective_num):
    """주관식 영역 추출"""
    area_idx = str(subjective_num)
    if area_idx not in USER_DEFINED_POINTS["subjective_areas"]:
        return None

    roi_coords = USER_DEFINED_POINTS["subjective_areas"][area_idx]
    x1, y1 = roi_coords["top_left"]
    x2, y2 = roi_coords["bottom_right"]
    roi = final_image[y1:y2, x1:x2]
    return roi


def calculate_objective_score(student_answers, answer_key):
    """객관식 점수 계산"""
    score = 0
    for q_num, student_ans in student_answers.items():
        correct_ans = answer_key.get(q_num, [])
        if "미입력" not in student_ans and "좌표 없음" not in student_ans:
            if set(student_ans) == set(correct_ans):
                score += 1
    return score


def show_subjective_grading_window(all_subjective_data):
    """
    모든 주관식 채점을 하나의 창에서 처리 (minty 테마 적용)

    Parameters:
    -----------
    all_subjective_data : list of dict
        각 항목: {
            'roi_image': numpy array,
            'question_num': int,
            'correct_answer': str,
            'student_name': str
        }

    Returns:
    --------
    dict : {question_num: True/False}
    """
    if not all_subjective_data:
        return {}

    class SubjectiveGrader:
        def __init__(self, data_list):
            self.data_list = data_list
            self.results = {}
            self.current_idx = 0

            # 루트 윈도우 존재 여부 확인
            try:
                root_exists = tk._default_root is not None
            except:
                root_exists = False

            if root_exists:
                # launcher에서 실행: Toplevel 사용 (부모의 테마 상속)
                print("[INFO] launcher에서 실행 감지 - Toplevel 사용")
                self.root = tb.Toplevel()
                self.root.title("주관식 채점")
            else:
                # 직접 실행: Window 생성
                print("[INFO] 직접 실행 감지 - Window 생성")
                self.root = tb.Window(themename="minty")
                self.root.title("주관식 채점")

            self.root.geometry("900x750")

            # 모든 이미지를 미리 PhotoImage로 변환
            print("[INFO] 이미지 변환 중...")
            self.photo_images = self.preload_images()
            print(f"[INFO] {len(self.photo_images)}개 이미지 변환 완료")

            self.create_widgets()
            self.show_current()

        def preload_images(self):
            """모든 이미지를 미리 PhotoImage로 변환"""
            photos = []
            for idx, data in enumerate(self.data_list):
                try:
                    current_roi = data['roi_image']
                    roi_rgb = cv2.cvtColor(current_roi, cv2.COLOR_BGR2RGB)
                    roi_pil = Image.fromarray(roi_rgb)
                    display_width = 850
                    ratio = display_width / roi_pil.width
                    display_height = int(roi_pil.height * ratio)
                    roi_pil = roi_pil.resize((display_width, display_height), Image.Resampling.LANCZOS)

                    photo = ImageTk.PhotoImage(roi_pil, master=self.root)
                    photos.append(photo)
                    print(f"[INFO] 이미지 {idx + 1}/{len(self.data_list)} 변환 완료")
                except Exception as e:
                    print(f"[ERROR] 이미지 {idx + 1} 변환 실패: {e}")
                    photos.append(None)

            return photos

        def create_widgets(self):
            # 상단 프레임 (진행 상황)
            top_frame = tb.Frame(self.root, bootstyle="dark")
            top_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

            self.progress_label = tb.Label(
                top_frame,
                text="",
                font=("맑은 고딕", 14, "bold"),
                bootstyle="inverse-dark"
            )
            self.progress_label.pack(pady=10)

            # 메인 컨테이너
            main_frame = tb.Frame(self.root)
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

            # 학생 정보 프레임
            info_frame = tb.Frame(main_frame, bootstyle="info")
            info_frame.pack(fill=tk.X, pady=(0, 10))

            self.student_label = tb.Label(
                info_frame,
                text="",
                font=("맑은 고딕", 16, "bold"),
                bootstyle="inverse-info"
            )
            self.student_label.pack(pady=10)

            # 이미지 프레임
            image_frame = tb.Frame(main_frame, bootstyle="light")
            image_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

            self.img_label = tb.Label(image_frame)
            self.img_label.pack(pady=10)

            # 정답 표시 프레임
            answer_frame = tb.Frame(main_frame, bootstyle="success")
            answer_frame.pack(fill=tk.X, pady=(0, 15))

            self.answer_label = tb.Label(
                answer_frame,
                text="",
                font=("맑은 고딕", 18, "bold"),
                bootstyle="inverse-success"
            )
            self.answer_label.pack(pady=15)

            # 버튼 프레임
            button_frame = tb.Frame(main_frame)
            button_frame.pack(fill=tk.X)
            button_frame.columnconfigure((0, 1), weight=1)

            # 커스텀 스타일 생성 (버튼 폰트 크기 설정)
            style = tb.Style()
            style.configure('Large.success.TButton', font=('맑은 고딕', 22, 'bold'))
            style.configure('Large.danger.TButton', font=('맑은 고딕', 22, 'bold'))

            # 정답 버튼 (minty의 success 색상)
            correct_btn = tb.Button(
                button_frame,
                text="✓ 정답 (O)",
                command=self.mark_correct,
                bootstyle="success",
                width=20
            )
            correct_btn['style'] = 'Large.success.TButton'
            correct_btn.grid(row=0, column=0, padx=5, sticky="ew", ipady=15)

            # 오답 버튼 (minty의 danger 색상)
            wrong_btn = tb.Button(
                button_frame,
                text="✗ 오답 (X)",
                command=self.mark_wrong,
                bootstyle="danger",
                width=20
            )
            wrong_btn['style'] = 'Large.danger.TButton'
            wrong_btn.grid(row=0, column=1, padx=5, sticky="ew", ipady=15)

            # 키보드 단축키
            self.root.bind('o', lambda e: self.mark_correct())
            self.root.bind('O', lambda e: self.mark_correct())
            self.root.bind('x', lambda e: self.mark_wrong())
            self.root.bind('X', lambda e: self.mark_wrong())

            # 안내 메시지
            hint_label = tb.Label(
                main_frame,
                text="💡 단축키: O (정답) / X (오답)",
                font=("맑은 고딕", 9),
                bootstyle="secondary"
            )
            hint_label.pack(pady=(10, 0))

        def show_current(self):
            """현재 인덱스의 주관식 문제 표시"""
            if self.current_idx >= len(self.data_list):
                print(f"[INFO] 모든 주관식 채점 완료. {len(self.results)}개 결과 저장됨")
                self.root.quit()
                return

            data = self.data_list[self.current_idx]

            # 진행 상황 업데이트
            self.progress_label.config(
                text=f"진행: {self.current_idx + 1} / {len(self.data_list)}"
            )

            # 학생 정보 업데이트
            self.student_label.config(
                text=f"학생: {data['student_name']} | 문제: {data['question_num']}번"
            )

            # 정답 표시 업데이트
            self.answer_label.config(text=f"정답: {data['correct_answer']}")

            # 미리 변환된 이미지 사용
            photo = self.photo_images[self.current_idx]
            if photo:
                self.img_label.config(image=photo)
            else:
                self.img_label.config(text="이미지 로드 실패")

        def mark_correct(self):
            """정답 처리 후 다음 문제로"""
            if self.current_idx < len(self.data_list):
                data = self.data_list[self.current_idx]
                self.results[data['question_num']] = True
                self.current_idx += 1
                self.show_current()

        def mark_wrong(self):
            """오답 처리 후 다음 문제로"""
            if self.current_idx < len(self.data_list):
                data = self.data_list[self.current_idx]
                self.results[data['question_num']] = False
                self.current_idx += 1
                self.show_current()

        def run(self):
            """메인 루프 실행"""
            self.root.lift()
            self.root.focus_force()
            self.root.attributes('-topmost', True)
            self.root.after(100, lambda: self.root.attributes('-topmost', False))

            print("[INFO] 주관식 채점 창을 표시합니다. 창이 보이지 않으면 작업 표시줄을 확인하세요.")

            try:
                self.root.mainloop()
                print("[DEBUG] mainloop 종료됨")
            except Exception as e:
                print(f"[ERROR] mainloop 오류: {e}")
                import traceback
                traceback.print_exc()
            finally:
                try:
                    self.root.destroy()
                    print("[DEBUG] root.destroy() 완료")
                except:
                    pass

            print(f"[INFO] 채점 완료. 총 {len(self.results)}개 문제 채점됨")
            print(f"[DEBUG] 결과 내용: {self.results}")
            return self.results

    # 클래스 인스턴스 생성 및 실행
    grader = SubjectiveGrader(all_subjective_data)
    return grader.run()


def collect_subjective_data(final_image, subjective_answers, student_name):
    """주관식 ROI 데이터 수집"""
    subjective_data = []

    for idx, (q_str, correct_ans) in enumerate(subjective_answers.items(), 1):
        q_num = int(q_str)
        roi_image = extract_subjective_roi(final_image, idx)

        if roi_image is not None:
            subjective_data.append({
                'roi_image': roi_image,
                'question_num': q_num,
                'correct_answer': correct_ans,
                'student_name': student_name
            })

    return subjective_data


# ==================== 메인 함수 ====================

def get_image_files(folder_path):
    """폴더 내 이미지 파일 목록 추출"""
    extensions = ['.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG']
    image_files = []

    for file in os.listdir(folder_path):
        if any(file.endswith(ext) for ext in extensions):
            image_files.append(os.path.join(folder_path, file))

    return sorted(image_files)


def grade_single_omr(image_path, answer_key, subjective_answers=None):
    """단일 OMR 채점"""
    print(f"  처리 중: {os.path.basename(image_path)}")

    # 이미지 처리
    final_image, analysis_image = process_image(image_path)

    # 이름 인식
    student_name = recognize_name(analysis_image)

    # 객관식 채점
    objective_count = len(answer_key)
    objective_answers = recognize_objective(analysis_image, objective_count)
    obj_score = calculate_objective_score(objective_answers, answer_key)

    # 주관식 데이터 수집
    subjective_data = []
    if subjective_answers:
        subjective_data = collect_subjective_data(
            final_image,
            subjective_answers,
            student_name
        )

    # 결과 정리
    result = {
        "student_name": student_name,
        "image_file": os.path.basename(image_path),
        "objective_answers": objective_answers,
        "objective_score": obj_score,
        "objective_total": objective_count,
        "subjective_data": subjective_data,
        "subjective_total": len(subjective_answers) if subjective_answers else 0,
        "total_questions": objective_count + (len(subjective_answers) if subjective_answers else 0)
    }

    return result


def save_to_excel(results, answer_key, subjective_answers, output_file):
    """결과를 엑셀로 저장"""

    # 1. 요약 시트 데이터
    summary_data = []
    for r in results:
        if "error" in r:
            summary_data.append({
                "이름": r.get("student_name", "오류"),
                "파일명": r.get("image_file", "-"),
                "객관식": "-",
                "주관식": "-",
                "총점": "-",
                "백분율": "-",
                "비고": r.get("error", ""),
                "틀린문제": "-"
            })
        else:
            # 틀린 문제 번호 찾기
            wrong_questions = []

            # 객관식 틀린 문제
            for q_num, student_ans in r["objective_answers"].items():
                correct_ans = answer_key.get(q_num, [])
                if "미입력" not in student_ans and "좌표 없음" not in student_ans:
                    if set(student_ans) != set(correct_ans):
                        wrong_questions.append(q_num)
                else:
                    wrong_questions.append(q_num)

            # 주관식 틀린 문제
            for q_num, is_correct in r["subjective_results"].items():
                if not is_correct:
                    wrong_questions.append(q_num)

            # 틀린 문제 번호를 문자열로 변환
            wrong_str = ",".join(map(str, sorted(wrong_questions))) if wrong_questions else "없음"

            summary_data.append({
                "이름": r["student_name"],
                "파일명": r["image_file"],
                "객관식": f"{r['objective_score']}/{r['objective_total']}",
                "주관식": f"{r['subjective_score']}/{r['subjective_total']}",
                "총점": f"{r['total_score']}/{r['total_questions']}",
                "백분율": f"{r['percentage']}%",
                "비고": "",
                "틀린문제": wrong_str
            })

    df_summary = pd.DataFrame(summary_data)

    # 2. 상세 답안 시트 데이터
    detail_data = []
    for r in results:
        if "error" not in r:
            row = {"이름": r["student_name"], "파일명": r["image_file"]}

            # 객관식 답안
            for q_num in sorted(r["objective_answers"].keys()):
                student_ans = r["objective_answers"][q_num]
                correct_ans = answer_key.get(q_num, [])

                is_correct = False
                if "미입력" not in student_ans and "좌표 없음" not in student_ans:
                    is_correct = set(student_ans) == set(correct_ans)

                student_str = ",".join(map(str, student_ans))
                correct_str = ",".join(map(str, correct_ans))

                row[f"{q_num}번_학생답안"] = student_str
                row[f"{q_num}번_정답"] = correct_str
                row[f"{q_num}번_결과"] = "O" if is_correct else "X"

            # 주관식 결과
            if subjective_answers:
                for q_str, correct_ans in subjective_answers.items():
                    q_num = int(q_str)
                    is_correct = r["subjective_results"].get(q_num, False)
                    row[f"{q_num}번_정답"] = correct_ans
                    row[f"{q_num}번_결과"] = "O" if is_correct else "X"

            detail_data.append(row)

    df_detail = pd.DataFrame(detail_data)

    # 3. 통계 시트 데이터
    if results and "error" not in results[0]:
        valid_results = [r for r in results if "error" not in r]
        total_students = len(valid_results)

        obj_scores = [r["objective_score"] for r in valid_results]
        subj_scores = [r["subjective_score"] for r in valid_results]
        total_scores = [r["total_score"] for r in valid_results]
        percentages = [r["percentage"] for r in valid_results]

        # 기본 통계 데이터
        basic_stats = {
            "구분": ["객관식 평균", "주관식 평균", "총점 평균", "백분율 평균", "응시 인원"],
            "값": [
                f"{np.mean(obj_scores):.1f}/{results[0]['objective_total']}",
                f"{np.mean(subj_scores):.1f}/{results[0]['subjective_total']}",
                f"{np.mean(total_scores):.1f}/{results[0]['total_questions']}",
                f"{np.mean(percentages):.1f}%",
                str(total_students)
            ]
        }
        df_basic_stats = pd.DataFrame(basic_stats)

        # 문항별 정답률 데이터
        question_stats = []

        # 객관식 문항별 정답률
        for q_num in sorted(answer_key.keys()):
            correct_count = 0
            for r in valid_results:
                student_ans = r["objective_answers"].get(q_num, ["미입력"])
                correct_ans = answer_key.get(q_num, [])

                if "미입력" not in student_ans and "좌표 없음" not in student_ans:
                    if set(student_ans) == set(correct_ans):
                        correct_count += 1

            correct_rate = (correct_count / total_students * 100) if total_students > 0 else 0
            question_stats.append({
                "문항": f"{q_num}번",
                "유형": "객관식",
                "정답률": f"{correct_rate:.1f}%",
                "정답인원": f"{correct_count}/{total_students}"
            })

        # 주관식 문항별 정답률
        if subjective_answers:
            for q_str in sorted(subjective_answers.keys(), key=int):
                q_num = int(q_str)
                correct_count = 0
                for r in valid_results:
                    if r["subjective_results"].get(q_num, False):
                        correct_count += 1

                correct_rate = (correct_count / total_students * 100) if total_students > 0 else 0
                question_stats.append({
                    "문항": f"{q_num}번",
                    "유형": "주관식",
                    "정답률": f"{correct_rate:.1f}%",
                    "정답인원": f"{correct_count}/{total_students}"
                })

        df_question_stats = pd.DataFrame(question_stats)

    else:
        df_basic_stats = pd.DataFrame()
        df_question_stats = pd.DataFrame()

    # 4. 엑셀 저장
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_summary.to_excel(writer, sheet_name='채점결과', index=False)
        df_detail.to_excel(writer, sheet_name='상세답안', index=False)

        # 기본 통계 저장
        if not df_basic_stats.empty:
            df_basic_stats.to_excel(writer, sheet_name='통계', index=False)

        # 문항별 정답률 저장 (기본 통계 아래에 추가)
        if not df_question_stats.empty:
            # 기본 통계가 있으면 그 아래에 추가
            if not df_basic_stats.empty:
                startrow = len(df_basic_stats) + 3  # 기본 통계 + 빈 행 2개
                df_question_stats.to_excel(writer, sheet_name='통계',
                                           startrow=startrow, index=False)
            else:
                df_question_stats.to_excel(writer, sheet_name='통계', index=False)

    print(f"\n[OK] 엑셀 파일 저장 완료: {output_file}")  # 이모지 제거
    return output_file


def grade_multiple_omr(folder_path, answer_key, subjective_answers=None,
                       output_folder=None, exam_name=None):
    """
    폴더 내 모든 OMR 이미지를 채점하고 엑셀로 저장

    Parameters:
    -----------
    folder_path : str
        OMR 이미지가 있는 폴더 경로

    answer_key : dict
        객관식 정답 딕셔너리
        형식: {문제번호(int): [정답리스트(int)]}

    subjective_answers : dict, optional
        주관식 정답 딕셔너리
        형식: {문제번호(int): 정답(str)}

    output_folder : str, optional
        출력 폴더 경로 (기본값: 현재 디렉토리)

    exam_name : str, optional
        시험지 이름 (파일명에 사용)

    Returns:
    --------
    tuple : (excel_path, all_results)
        excel_path : str
            저장된 엑셀 파일 경로 (전체 경로)
        all_results : list
            학생별 채점 결과 리스트
    """

    print("=" * 60)
    print("OMR 자동 채점 시작 (복수 정답 지원)")
    print("=" * 60)

    # ========== 출력 경로 처리 ==========

    # 1. 출력 폴더 설정
    if output_folder is None:
        output_folder = os.getcwd()  # 현재 디렉토리

    # 폴더가 없으면 생성
    os.makedirs(output_folder, exist_ok=True)

    # 2. 파일명 생성 (날짜_시험지이름.xlsx)
    timestamp = datetime.now().strftime("%Y%m%d")
    if exam_name:
        filename = f"{timestamp}_{exam_name}.xlsx"
    else:
        filename = f"{timestamp}_채점결과.xlsx"

    # 3. 전체 경로 생성
    output_path = os.path.join(output_folder, filename)

    print(f"\n 출력 위치: {output_folder}")  # 이모지 제거
    print(f"[FILE] 파일명: {filename}")  # 이모지 제거

    # 이미지 파일 목록 가져오기
    image_files = get_image_files(folder_path)

    if not image_files:
        raise ValueError(f"폴더에 이미지 파일이 없습니다: {folder_path}")

    print(f"\n 폴더: {folder_path}")  # 이모지 제거
    print(f"[IMAGE] 이미지 개수: {len(image_files)}개")  # 이모지 제거
    print(f"[NOTE] 객관식: {len(answer_key)}문항")  # 이모지 제거
    print(f"✏  주관식: {len(subjective_answers) if subjective_answers else 0}문항")  # 이모지 제거
    print()

    # Step 1: 객관식 채점 및 주관식 데이터 수집
    print("[ 1단계 ] 객관식 채점 및 주관식 영역 추출 중...")
    all_results = []
    all_subjective_data = []

    for idx, img_path in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}]", end=" ")
        try:
            result = grade_single_omr(img_path, answer_key, subjective_answers)
            all_results.append(result)

            # 주관식 데이터 수집
            if 'subjective_data' in result and result['subjective_data']:
                all_subjective_data.extend(result['subjective_data'])

        except Exception as e:
            print(f"  [ERROR] 오류 발생: {e}")  # 이모지 제거
            all_results.append({
                "student_name": "오류",
                "image_file": os.path.basename(img_path),
                "error": str(e)
            })

    # Step 2: 주관식 일괄 채점
    subjective_results_map = {}
    if all_subjective_data:
        print(f"\n[ 2단계 ] 주관식 채점 중... (총 {len(all_subjective_data)}개)")
        print("[TIP] 주관식 채점 창이 열립니다. O/X 키로 채점해주세요.\n")  # 이모지 제거

        # 문제 번호 순으로 정렬 (같은 문제는 학생 이름 순)
        all_subjective_data_sorted = sorted(
            all_subjective_data,
            key=lambda x: (x['question_num'], x['student_name'])
        )

        try:
            subjective_results_map = show_subjective_grading_window(all_subjective_data_sorted)
            print(f"[ 2단계 완료 ] 주관식 채점 완료. {len(subjective_results_map)}개 결과 받음")
        except Exception as e:
            print(f"[ERROR] 주관식 채점 중 오류: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("\n[ 2단계 생략 ] 주관식 문제 없음")

    # Step 3: 주관식 결과를 각 학생 결과에 반영
    print("\n[ 3단계 ] 점수 계산 중...")
    for result in all_results:
        if "error" not in result:
            subjective_results = {}
            subj_score = 0

            if 'subjective_data' in result:
                for subj_data in result['subjective_data']:
                    q_num = subj_data['question_num']
                    is_correct = subjective_results_map.get(q_num, False)
                    subjective_results[q_num] = is_correct
                    if is_correct:
                        subj_score += 1

            result['subjective_results'] = subjective_results
            result['subjective_score'] = subj_score
            result['total_score'] = result['objective_score'] + subj_score
            result['percentage'] = round(
                result['total_score'] / result['total_questions'] * 100, 1
            ) if result['total_questions'] > 0 else 0

            # subjective_data는 더 이상 필요 없으므로 제거
            if 'subjective_data' in result:
                del result['subjective_data']

    print("[ 3단계 완료 ] 점수 계산 완료")

    # Step 4: 엑셀 저장 (수정된 경로 사용)
    print("\n[ 4단계 ] 엑셀 파일 저장 중...")
    excel_path = save_to_excel(all_results, answer_key, subjective_answers, output_path)

    print("\n" + "=" * 60)
    print("[OK] 채점 완료!")  # 이모지 제거
    print("=" * 60)
    print(f"[STAT] 엑셀 파일: {excel_path}")  # 이모지 제거
    print(f"[LIST] 채점 결과: {len(all_results)}명")  # 이모지 제거

    return excel_path, all_results


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    # 사용 예시

    # 입력 데이터
    answer_key = {
        1: [1, 2],  # 1번 문제: 정답 1번과 2번 (복수 정답)
        2: [3],  # 2번 문제: 정답 3번
        3: [4],  # 3번 문제: 정답 4번
        4: [2, 5],  # 4번 문제: 정답 2번과 5번
        5: [1],
        # ... 15번까지
    }

    subjective_answers = {
        "16": "광합성",
        "17": "서울",
        "18": "1945년",
        "19": "세종대왕",
        "20": "삼권분립"
    }

    # 채점 실행
    result_file = grade_multiple_omr(
        folder_path="../omr_images",
        answer_key=answer_key,
        subjective_answers=subjective_answers,
        output_excel="중간고사_채점결과.xlsx"
    )

    print(f"결과 파일: {result_file}")