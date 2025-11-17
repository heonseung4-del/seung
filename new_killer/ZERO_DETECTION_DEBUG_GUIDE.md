# 문제 0개 검출 디버깅 가이드

## 증상

```
[OK] Detected 0 problems
```

문제 PDF를 분석했는데 아무것도 검출되지 않는 경우의 진단 및 해결 방법입니다.

## 즉시 확인 방법

### 1단계: 긴급 진단 스크립트 실행

```bash
cd new_killer
python debug_zero_detection.py "문제.pdf" 1
```

**이 스크립트가 하는 일:**
- 여러 해상도로 PDF 변환 테스트
- 기본 파라미터로 검출 시도
- 3가지 완화된 파라미터로 재시도
- AI 검증 테스트
- 각 단계별 이미지 저장
- 상세한 진단 결과 출력

**출력 예시:**
```
Step 1: PDF 페이지 정보 확인
페이지 크기: 595 x 842 pt
추출된 텍스트 길이: 1234 문자
페이지 내 이미지 개수: 2

Step 2: 다양한 해상도로 변환 테스트
[TEST] Zoom 1.5x -> 이미지 크기: 892 x 1263 px
[OPENCV] Contour filtering:
  Total contours detected: 8
  Filtered by area (< 10000): 7
  Filtered by aspect ratio (0.2-5.0): 0
  Filtered by margin: 0
  ✓ Passed filters: 1
  -> 검출된 후보: 1개

진단 결과
✓ 총 1개 후보 영역 검출!
```

### 2단계: 디버그 이미지 확인

스크립트 실행 후 자동 생성되는 폴더:

```
PDF 파일 폴더/
  └─ debug_zero_detection/
      ├─ zoom_1.5_default/
      │   ├─ 1_original.png
      │   ├─ 2_grayscale.png
      │   ├─ 3_binary.png
      │   ├─ 4_dilated_horizontal.png
      │   ├─ 5_dilated_vertical.png
      │   ├─ 6_contours.png
      │   └─ 7_candidates_final.png  ← 이것 확인!
      ├─ zoom_2.0_default/
      ├─ zoom_3.0_default/
      ├─ relaxed_1/
      ├─ relaxed_2/
      └─ relaxed_3/
```

**`7_candidates_final.png` 확인:**
- 초록색 박스가 있으면 → OpenCV는 검출 성공, AI 문제일 수 있음
- 박스가 없으면 → OpenCV 파라미터 조정 필요

## 원인별 해결 방법

### 원인 1: 영역이 너무 작아서 필터링됨

**진단:**
```
[OPENCV] Contour filtering:
  Total contours detected: 15
  Filtered by area (< 10000): 14  ← 대부분 크기 필터에 걸림
  ✓ Passed filters: 1
```

**해결:**

[opencv_preprocessor.py](new_killer/modules/opencv_preprocessor.py:36-38) 수정:

```python
# 라인 37 부근
self.min_problem_area = 3000  # 10000 → 3000으로 변경
```

또는 [auto_problem_splitter.py](new_killer/modules/auto_problem_splitter.py:36-43)의 초기화 부분:

```python
self.preprocessor = OpenCVPreprocessor(
    min_problem_area=3000,  # ← 여기 변경
    min_aspect_ratio=0.2,
    max_aspect_ratio=5.0,
    morph_kernel_h=(50, 3),
    morph_kernel_v=(3, 30),
    dilate_iterations=2
)
```

### 원인 2: 모폴로지 팽창이 부족해서 텍스트 연결 안 됨

**진단:**

`5_dilated_vertical.png`를 봤을 때:
- 문제 본문이 여러 조각으로 쪼개져 있음
- 한 문제가 3-4개 덩어리로 분리됨

**해결:**

```python
self.preprocessor = OpenCVPreprocessor(
    min_problem_area=10000,
    min_aspect_ratio=0.2,
    max_aspect_ratio=5.0,
    morph_kernel_h=(70, 5),   # (50, 3) → (70, 5)
    morph_kernel_v=(5, 50),   # (3, 30) → (5, 50)
    dilate_iterations=3        # 2 → 3
)
```

### 원인 3: 종횡비 필터가 너무 엄격함

**진단:**
```
[OPENCV] Contour filtering:
  Total contours detected: 10
  Filtered by area (< 10000): 2
  Filtered by aspect ratio (0.2-5.0): 7  ← 대부분 종횡비에 걸림
  ✓ Passed filters: 1
```

**해결:**

```python
self.preprocessor = OpenCVPreprocessor(
    min_problem_area=10000,
    min_aspect_ratio=0.1,    # 0.2 → 0.1
    max_aspect_ratio=10.0,   # 5.0 → 10.0
    morph_kernel_h=(50, 3),
    morph_kernel_v=(3, 30),
    dilate_iterations=2
)
```

### 원인 4: AI가 모든 후보를 거부함

**진단:**

`7_candidates_final.png`에는 박스가 보이는데 최종 결과는 0개

로그 예시:
```
[INFO] Verifying candidate 1/3...
[SKIP] Candidate 1 rejected by AI
[INFO] Verifying candidate 2/3...
[SKIP] Candidate 2 rejected by AI
```

**해결 A: AI 검증 건너뛰기 (테스트용)**

[auto_problem_splitter.py](new_killer/modules/auto_problem_splitter.py:174-210)의 `_ai_verify_single_candidate` 수정:

```python
# 임시로 모든 후보를 승인하도록 변경 (테스트용)
def _ai_verify_single_candidate(self, roi_image, candidate_num, original_bbox):
    """임시: 모든 후보를 문제로 승인"""
    return {
        "is_problem": True,
        "problem_number": str(candidate_num),
        "has_diagram": False,
        "diagram_bboxes": [],
        "confidence": 0.8
    }
```

**해결 B: 기존 AI 단독 방식으로 전환**

[bank_import_tab.py](new_killer/ui/tabs/bank_import_tab.py:133-137)에서:

```python
# OpenCV 전처리 체크박스를 해제하고 실행
# 또는 코드에서:
splitter = AutoProblemSplitter(
    api_key,
    model_name,
    use_opencv_preprocess=False,  # ← False로 변경
    debug_mode=True
)
```

### 원인 5: PDF 해상도가 너무 낮음

**진단:**

`2_grayscale.png`를 봤을 때 텍스트가 흐릿하거나 읽기 어려움

**해결:**

[auto_problem_splitter.py](new_killer/modules/auto_problem_splitter.py:281-286)의 `_page_to_image` 수정:

```python
def _page_to_image(self, page: fitz.Page, zoom: float = 3.0) -> Image.Image:
    """fitz.Page를 PIL Image로 변환"""
    mat = fitz.Matrix(zoom, zoom)  # 1.5 → 3.0으로 증가
    pix = page.get_pixmap(matrix=mat)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    return img
```

### 원인 6: 완전히 빈 페이지이거나 특수 PDF

**진단:**

진단 스크립트 출력:
```
추출된 텍스트 길이: 0 문자
페이지 내 이미지 개수: 0
❌ 모든 파라미터로 시도했지만 후보 영역을 찾지 못했습니다.
```

**해결:**

1. PDF를 다른 뷰어에서 열어 육안 확인
2. PDF가 암호화/보호되어 있는지 확인
3. PDF를 이미지로 재변환 고려
4. 원본 문서를 다시 스캔/생성

## 자동 Fallback 로직

이제 시스템에 3단계 자동 fallback이 내장되어 있습니다:

```
1단계: 기본 파라미터로 검출 시도
   ↓ (0개 검출 시)
2단계: 완화된 파라미터로 자동 재시도
   ↓ (여전히 0개 시)
3단계: 기존 AI 단독 방식으로 자동 전환
```

**로그 예시:**
```
[INFO] OpenCV detected 0 candidate regions
[WARNING] No candidates detected with default parameters. Trying relaxed parameters...
[OPENCV] Contour filtering:
  Total contours detected: 12
  ...
  ✓ Passed filters: 3
[INFO] Relaxed parameters detected 3 candidates
```

이 fallback은 자동으로 실행되므로 별도 설정 불필요합니다.

## 완화된 파라미터 세트

시스템이 자동으로 사용하는 완화 파라미터:

```python
OpenCVPreprocessor(
    min_problem_area=3000,      # 기본: 10000
    min_aspect_ratio=0.1,       # 기본: 0.2
    max_aspect_ratio=10.0,      # 기본: 5.0
    morph_kernel_h=(70, 5),     # 기본: (50, 3)
    morph_kernel_v=(5, 50),     # 기본: (3, 30)
    dilate_iterations=3         # 기본: 2
)
```

이 파라미터로도 검출이 안 되면 기존 AI 방식으로 자동 전환됩니다.

## 체크리스트

문제 0개 검출 시 다음 순서로 확인:

- [ ] **1. 긴급 진단 스크립트 실행**
  ```bash
  python debug_zero_detection.py "문제.pdf" 1
  ```

- [ ] **2. 디버그 이미지 확인**
  - `debug_zero_detection/` 폴더의 `7_candidates_final.png` 확인
  - 초록 박스 있음? → AI 문제
  - 박스 없음? → OpenCV 파라미터 문제

- [ ] **3. 로그에서 필터 통계 확인**
  ```
  [OPENCV] Contour filtering:
    Total contours detected: ?
    Filtered by area: ?
    Filtered by aspect ratio: ?
  ```
  - 어떤 필터에 걸리는지 확인

- [ ] **4. 해당 원인에 맞는 해결책 적용**
  - 영역 크기: `min_problem_area` 감소
  - 종횡비: `min/max_aspect_ratio` 범위 확대
  - 연결 부족: 모폴로지 커널 증가

- [ ] **5. 재테스트**
  - 다시 실행하여 검출 개수 확인

- [ ] **6. 여전히 0개면**
  - OpenCV 전처리 비활성화 (기존 AI 방식 사용)
  - 또는 PDF 자체 문제 확인

## 빠른 해결 모음

### 해결책 1: 모든 제약 최대 완화

```python
# auto_problem_splitter.py의 __init__() 부분 수정
self.preprocessor = OpenCVPreprocessor(
    min_problem_area=1000,   # 거의 모든 영역 허용
    min_aspect_ratio=0.05,   # 극도로 좁은 것도 허용
    max_aspect_ratio=20.0,   # 극도로 넓은 것도 허용
    morph_kernel_h=(100, 5),
    morph_kernel_v=(5, 60),
    dilate_iterations=4
)
```

### 해결책 2: OpenCV 비활성화

```python
# UI 또는 코드에서
splitter = AutoProblemSplitter(
    api_key,
    model_name,
    use_opencv_preprocess=False,  # ← 비활성화
    debug_mode=True
)
```

### 해결책 3: 해상도 대폭 증가

```python
# auto_problem_splitter.py의 _page_to_image() 수정
def _page_to_image(self, page: fitz.Page, zoom: float = 4.0) -> Image.Image:
    # 1.5 → 4.0으로 증가
```

## 추가 도구

### visualization.html 생성

```bash
python visualize_opencv_steps.py "문제.pdf" 1
```

브라우저에서 7단계를 한눈에 확인 가능

### 기존 테스트 비교

```bash
python test_opencv_preprocessing.py "문제.pdf"
```

기존 AI 방식과 OpenCV 방식을 동시 비교

## 요약

1. **즉시 실행**: `python debug_zero_detection.py "문제.pdf" 1`
2. **이미지 확인**: `debug_zero_detection/.../7_candidates_final.png`
3. **로그 확인**: 어떤 필터에 걸리는지
4. **파라미터 조정**: 해당 원인 해결
5. **재테스트**: 검출 개수 확인
6. **최후의 수단**: OpenCV 비활성화

---

**작성일:** 2025-11-15
**버전:** 1.0
