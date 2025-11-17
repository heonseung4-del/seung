# OpenCV 처리 단계 시각화 가이드

## 개요

OpenCV가 PDF에서 문제를 어떻게 검출하는지 각 처리 단계를 이미지로 확인할 수 있습니다.

## 시각화 방법

### 방법 1: 전용 시각화 스크립트 사용 (권장)

가장 간편한 방법입니다. 모든 처리 단계를 HTML로 정리하여 브라우저에서 확인할 수 있습니다.

```bash
cd new_killer
python visualize_opencv_steps.py <PDF_FILE_PATH> [PAGE_NUM]
```

**예시:**
```bash
# 1페이지 시각화
python visualize_opencv_steps.py test.pdf 1

# 3페이지 시각화
python visualize_opencv_steps.py test.pdf 3
```

**결과:**
- 자동으로 브라우저가 열리고 HTML 리포트 표시
- 7단계의 처리 과정을 순서대로 확인 가능
- 각 이미지를 클릭하면 원본 크기로 확대

**저장 위치:**
```
PDF와 같은 폴더/
  └─ debug_opencv/
      └─ page_1_steps/
          ├─ 1_original.png
          ├─ 2_grayscale.png
          ├─ 3_binary.png
          ├─ 4_dilated_horizontal.png
          ├─ 5_dilated_vertical.png
          ├─ 6_contours.png
          ├─ 7_candidates_final.png
          └─ visualization.html  ← 이것을 브라우저로 열기
```

### 방법 2: UI에서 디버그 모드 활성화

GUI 프로그램에서도 처리 단계를 확인할 수 있습니다.

1. `new_killer/problem_bank_launcher.py` 실행
2. "문제은행 가져오기" 탭 선택
3. **"디버그 모드 (OpenCV 검출 결과 이미지 저장)"** 체크
4. PDF 선택 후 실행

**결과:**
- PDF와 같은 폴더에 `debug_opencv/` 폴더 생성
- 각 페이지마다 `page_N_steps/` 폴더에 7단계 이미지 저장
- 수동으로 폴더를 열어 이미지 확인

### 방법 3: 코드에서 직접 사용

```python
from new_killer.modules.opencv_preprocessor import OpenCVPreprocessor
from PIL import Image

preprocessor = OpenCVPreprocessor()

# 이미지 로드
page_image = Image.open("page.png")

# 단계별 이미지 저장하면서 후보 검출
candidates = preprocessor.detect_problem_candidates(
    page_image,
    save_steps=True,
    output_dir="./debug_steps"
)

print(f"검출된 후보: {len(candidates)}개")
# 결과: ./debug_steps/ 폴더에 7개 이미지 저장됨
```

## 처리 단계 설명

### Step 1: 원본 이미지 (1_original.png)

PDF에서 추출한 원본 페이지 이미지입니다.

**확인 사항:**
- 페이지가 제대로 로드되었는가?
- 이미지 품질이 충분한가?

### Step 2: 그레이스케일 변환 (2_grayscale.png)

색상 정보를 제거하고 흑백으로 변환합니다.

**목적:**
- 텍스트 인식에 색상은 불필요
- 처리 속도 향상

**확인 사항:**
- 텍스트가 명확하게 보이는가?
- 너무 어둡거나 밝지 않은가?

### Step 3: 이진화 (3_binary.png)

Otsu's method로 자동 임계값을 찾아 텍스트는 검은색, 배경은 흰색으로 분리합니다.

**목적:**
- 텍스트 영역과 배경 명확히 구분
- 노이즈 제거

**확인 사항:**
- 텍스트가 모두 검은색으로 표시되는가?
- 배경이 깨끗한 흰색인가?
- 텍스트가 끊어지지 않았는가?

**문제가 있다면:**
- 스캔 품질이 낮을 수 있음
- 원본 PDF 해상도 확인 필요

### Step 4: 수평 팽창 (4_dilated_horizontal.png)

수평 방향으로 가까운 글자들을 하나로 연결합니다 (단어 → 문장).

**목적:**
- 개별 글자를 단어/문장 단위로 그룹화
- 문제 본문을 하나의 덩어리로 만들기

**확인 사항:**
- 같은 줄의 글자들이 연결되었는가?
- 너무 많이 연결되어 다른 줄과 붙지는 않았는가?

**파라미터 조정:**
```python
morph_kernel_h=(50, 3)  # (너비, 높이)
# 너비를 늘리면 더 많이 연결됨 (예: 70)
# 너비를 줄이면 덜 연결됨 (예: 30)
```

### Step 5: 수직 팽창 (5_dilated_vertical.png)

수직 방향으로 줄들을 연결하여 문제 단위로 그룹화합니다.

**목적:**
- 여러 줄의 문제 본문을 하나로 묶기
- 문제와 문제를 구분

**확인 사항:**
- 한 문제의 여러 줄이 하나로 연결되었는가?
- 다른 문제와 분리되어 있는가?

**파라미터 조정:**
```python
morph_kernel_v=(3, 30)  # (너비, 높이)
# 높이를 늘리면 더 많은 줄이 연결됨 (예: 50)
# 높이를 줄이면 덜 연결됨 (예: 20)
```

### Step 6: 윤곽선 검출 (6_contours.png)

연결된 영역의 경계선을 찾습니다.

**목적:**
- 각 덩어리의 정확한 경계 찾기
- Bounding box 계산

**확인 사항:**
- 모든 문제가 초록색 윤곽선으로 표시되는가?
- 불필요한 영역도 검출되었는가?

**이 단계에서는:**
- 아직 필터링하지 않음
- 모든 영역이 검출됨 (노이즈 포함 가능)

### Step 7: 최종 후보 영역 (7_candidates_final.png)

크기, 종횡비, 위치 조건을 적용하여 필터링한 최종 문제 후보입니다.

**목적:**
- 너무 작은 영역 제거 (노이즈)
- 너무 가늘거나 넓은 영역 제거
- 헤더/푸터 영역 제거

**확인 사항:**
- 모든 실제 문제가 검출되었는가?
- 검출된 번호가 올바른가?
- 노이즈가 제거되었는가?

**표시 정보:**
- 초록색 박스: 검출된 영역
- `#1`, `#2`: 문제 번호 (위에서 아래 순서)
- `Area:150K`: 영역 크기 (킬로픽셀²)

## 문제 해결 가이드

### 문제가 검출되지 않음

**증상:** Step 7에서 아무것도 표시 안 됨

**원인 진단:**
1. Step 3 (이진화) 확인
   - 텍스트가 보이지 않음? → 스캔 품질 문제
2. Step 5 (수직 팽창) 확인
   - 줄들이 연결 안 됨? → `morph_kernel_v` 높이 증가
3. Step 6 (윤곽선) 확인
   - 윤곽선이 없음? → 이전 단계 문제
   - 윤곽선은 있는데 Step 7에서 사라짐? → 필터 조건 완화

**해결:**
```python
# opencv_preprocessor.py에서 조정
self.min_problem_area = 5000  # 10000 → 5000 (더 작은 영역도 검출)
self.morph_kernel_v = (3, 50)  # (3, 30) → (3, 50) (더 많이 연결)
```

### 문제가 여러 조각으로 쪼개짐

**증상:** 하나의 문제가 #1, #2, #3으로 쪼개짐

**원인:** 모폴로지 팽창이 부족

**해결:**
```python
# 수평/수직 팽창 증가
self.morph_kernel_h = (70, 3)   # (50, 3) → (70, 3)
self.morph_kernel_v = (3, 50)   # (3, 30) → (3, 50)
self.dilate_iterations = 3      # 2 → 3
```

### 여러 문제가 하나로 합쳐짐

**증상:** #1에 2개 문제가 모두 포함됨

**원인:** 모폴로지 팽창이 과함

**해결:**
```python
# 수직 팽창 감소
self.morph_kernel_v = (3, 20)   # (3, 30) → (3, 20)

# 또는 병합 임계값 조정
# auto_problem_splitter.py의 _analyze_with_opencv()
candidates = self.preprocessor.merge_overlapping_candidates(
    candidates,
    overlap_threshold=0.1,              # 0.3 → 0.1 (덜 병합)
    vertical_distance_threshold=30      # 50 → 30 (더 엄격)
)
```

### 노이즈가 많이 검출됨

**증상:** 헤더, 푸터, 작은 텍스트도 문제로 인식

**원인:** 크기 필터가 약함

**해결:**
```python
# 최소 영역 크기 증가
self.min_problem_area = 15000  # 10000 → 15000

# 종횡비 범위 조정
self.min_aspect_ratio = 0.3    # 0.2 → 0.3 (너무 좁은 것 제외)
self.max_aspect_ratio = 4.0    # 5.0 → 4.0 (너무 넓은 것 제외)
```

### 문제 경계가 부정확함

**증상:** 문제가 잘렸거나 다른 문제까지 포함됨

**원인:** 팽창 파라미터 미세 조정 필요

**해결:**
1. Step 4, 5 이미지를 자세히 확인
2. 연결이 부족하면 커널 크기 증가
3. 연결이 과하면 커널 크기 감소
4. 반복 실행하며 최적값 찾기

## 파라미터 튜닝 워크플로우

### 1. 시각화로 현재 상태 확인

```bash
python visualize_opencv_steps.py your_test.pdf 1
```

브라우저에서 7단계 이미지 확인

### 2. 문제 진단

어느 단계에서 문제가 발생하는가?
- Step 3? → 스캔 품질 또는 PDF 해상도 문제
- Step 4-5? → 모폴로지 커널 조정 필요
- Step 7? → 필터 조건 조정 필요

### 3. 파라미터 수정

`opencv_preprocessor.py`의 `__init__()` 또는 `auto_problem_splitter.py`의 초기화 부분 수정

### 4. 재테스트

```bash
python visualize_opencv_steps.py your_test.pdf 1
```

변경 결과 즉시 확인

### 5. 반복

만족할 때까지 2-4단계 반복

## 활용 팁

### 여러 페이지 비교

```bash
# 1페이지
python visualize_opencv_steps.py test.pdf 1

# 2페이지
python visualize_opencv_steps.py test.pdf 2

# 3페이지
python visualize_opencv_steps.py test.pdf 3
```

각 페이지마다 다른 폴더에 저장되므로 동시에 확인 가능

### 다른 PDF 테스트

```bash
python visualize_opencv_steps.py pdf1.pdf 1
python visualize_opencv_steps.py pdf2.pdf 1
```

서로 다른 PDF의 처리 과정을 비교하여 최적 파라미터 찾기

### 스크린샷 비교

- 파라미터 변경 전/후 Step 7 이미지를 스크린샷
- 나란히 놓고 비교
- 어떤 설정이 더 나은지 시각적으로 확인

### HTML 리포트 공유

- `visualization.html` 파일을 복사하여 공유 가능
- 이미지 파일들도 함께 복사
- 브라우저에서 바로 열 수 있음

## 요약

### 빠른 시작

```bash
# 1. 처리 과정 시각화
python visualize_opencv_steps.py your_pdf.pdf 1

# 2. 브라우저에서 7단계 확인

# 3. 문제 발견 시 파라미터 조정

# 4. 재실행하여 확인
```

### 주요 파라미터

| 파라미터 | 기본값 | 역할 |
|---------|--------|------|
| `min_problem_area` | 10000 | 최소 영역 크기 (작을수록 작은 문제도 검출) |
| `morph_kernel_h` | (50, 3) | 수평 연결 강도 (클수록 더 많이 연결) |
| `morph_kernel_v` | (3, 30) | 수직 연결 강도 (클수록 더 많이 연결) |
| `dilate_iterations` | 2 | 팽창 반복 횟수 (클수록 더 많이 연결) |

### 저장 위치

```
PDF 파일 폴더/
  └─ debug_opencv/
      ├─ page_1_steps/
      │   ├─ 1_original.png
      │   ├─ ...
      │   └─ visualization.html  ← 이것을 열기
      ├─ page_2_steps/
      └─ page_3_steps/
```

---

**작성일:** 2025-11-15
**버전:** 1.0
