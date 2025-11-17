# AI 문제 인식 검증 이미지 생성 가이드

## 개요

AI가 PDF에서 문제를 인식한 경계(bounding box)를 시각화하여, AI의 문제 인식 정확도를 검증할 수 있는 기능입니다.

**핵심 파일:**
- `utils/bbox_visualizer.py` - Bounding box 시각화 유틸리티
- `ui/tabs/bank_import_tab.py` - UI 통합 (자동/수동 검증 이미지 생성)

---

## 주요 기능

### 1. **자동 검증 이미지 생성** (권장)

문제 PDF를 가져올 때 자동으로 검증 이미지를 생성합니다.

**사용 방법:**
1. `problem_bank_launcher.py` 실행
2. "문제은행 가져오기" 탭 선택
3. **"AI 인식 검증 이미지 자동 생성 (권장)"** 체크박스 활성화 (기본값: 체크됨)
4. 문제 PDF, 해설 PDF 선택
5. "일괄 가져오기 시작" 버튼 클릭
6. 가져오기 완료 후 자동으로 검증 이미지 생성

**출력 위치:**
```
new_killer/data/verification_images/
├── {문제PDF이름}_page_0_verification.png
├── {문제PDF이름}_page_1_verification.png
├── {해설PDF이름}_page_0_verification.png
└── ...
```

### 2. **수동 검증 이미지 생성**

이미 가져온 PDF에 대해 나중에 검증 이미지를 다시 생성하고 싶을 때 사용합니다.

**사용 방법:**
1. 문제 PDF를 최소 1번 가져오기 완료
2. **"검증 이미지 생성"** 버튼 클릭 (가져오기 완료 후 활성화됨)
3. 백그라운드에서 이미지 생성
4. 완료 메시지 표시

---

## 검증 이미지 예시

### 색상 구분

검증 이미지에서는 다음과 같이 색상으로 구분됩니다:

- **빨간색 사각형**: 문제 영역 (problem_bbox)
- **파란색 사각형**: 그림 영역 (diagram_bbox)
- **녹색 사각형**: 해설 영역 (solution_bbox, 해설 PDF만 해당)

### 라벨

각 사각형 위에는 라벨이 표시됩니다:
- `문제 1`, `문제 2`, ...
- `그림 1`, `그림 2-1`, `그림 2-2`, ...
- `해설 1`, `해설 2`, ...

### 예시 이미지

```
┌─────────────────────────────────────┐
│ [문제 1]                            │ ← 빨간색 사각형
│ 다음 함수의 극한값을 구하시오.      │
│ ┌───────────┐                       │
│ │ [그림 1]  │ ← 파란색 사각형       │
│ │  y=x^2    │                       │
│ └───────────┘                       │
│ (1) lim f(x) = ?                    │
└─────────────────────────────────────┘
```

---

## 프로그래밍 인터페이스

### BBoxVisualizer 클래스 사용

```python
from new_killer.utils.bbox_visualizer import BBoxVisualizer

# 초기화
visualizer = BBoxVisualizer(output_dir="custom/path")  # output_dir 생략 시 기본 경로

# 1. 단일 페이지 검증 이미지 생성
problem_structures = [
    {
        "problem_number": "1",
        "page": 0,
        "problem_bbox": {"x": 50, "y": 100, "w": 500, "h": 300},
        "diagram_bboxes": [{"x": 50, "y": 150, "w": 200, "h": 200}],
        "has_diagram": True
    }
]

image_path = visualizer.visualize_problem_structure(
    pdf_path="test.pdf",
    page_num=0,
    problem_structures=problem_structures,
    zoom=2.0  # PDF 변환 시 확대 배율
)
print(f"생성된 이미지: {image_path}")

# 2. 전체 페이지 검증 이미지 생성
image_paths = visualizer.visualize_all_pages(
    pdf_path="test.pdf",
    problem_structures=problem_structures,
    zoom=2.0,
    max_pages=10  # 최대 페이지 수
)

# 3. 데이터베이스에 저장된 문제 시각화
with ProblemBankDB() as db:
    problems = db.get_all_problems()  # [{"problem_bbox": '{"x":50,...}', ...}, ...]

image_path = visualizer.visualize_db_problem(
    pdf_path="test.pdf",
    page_num=0,
    db_problems=problems,
    zoom=2.0
)
```

### 간편 함수 사용

```python
from new_killer.utils.bbox_visualizer import visualize_import_result, visualize_single_page

# 전체 페이지 시각화
image_paths = visualize_import_result(
    pdf_path="test.pdf",
    problem_structures=problem_structures,
    output_dir="custom/path",  # 생략 가능
    zoom=2.0
)

# 단일 페이지 시각화
image_path = visualize_single_page(
    pdf_path="test.pdf",
    page_num=0,
    problem_structures=problem_structures
)
```

---

## 문제 인식 검증 워크플로우

### 1. 문제 가져오기 + 검증 이미지 생성

```
[사용자] PDF 선택 → "일괄 가져오기 시작"
          ↓
[AI] 문제 영역 자동 감지 (AutoProblemSplitter)
          ↓
[AI] 문제 텍스트 LaTeX 변환
          ↓
[DB] 문제 저장 (bbox 포함)
          ↓
[Visualizer] 검증 이미지 생성 ← 자동 (옵션 활성화 시)
          ↓
[사용자] 검증 이미지 확인 → 인식 정확도 평가
```

### 2. 검증 이미지로 문제 발견 시

**문제가 잘못 인식된 경우:**
1. 검증 이미지에서 bbox가 문제 영역을 벗어남
2. 그림이 문제 영역에 포함되지 않음
3. 여러 문제가 하나로 인식됨

**해결 방법:**
- 현재: 데이터베이스에서 해당 문제 삭제 후 재가져오기
- 향후: 수동 bbox 수정 기능 추가 예정

---

## 기술 세부사항

### PDF → 이미지 변환

```python
def pdf_page_to_image(pdf_path: str, page_num: int, zoom: float = 2.0) -> Image.Image:
    """
    PyMuPDF (fitz)를 사용하여 고해상도 이미지 변환

    zoom=2.0: 원본의 2배 해상도로 변환 (기본값)
    """
```

### BBox 그리기

```python
def draw_bbox(img: Image.Image, bbox: Dict, color: Tuple, label: str, zoom: float):
    """
    PIL ImageDraw를 사용하여 사각형 그리기

    - 선 굵기: 3px
    - 라벨 폰트: 맑은 고딕 24pt (Windows)
    - 좌표 스케일링: bbox 좌표 × zoom
    """
```

### 색상 정의

```python
COLOR_PROBLEM = (255, 0, 0)      # 빨간색
COLOR_DIAGRAM = (0, 0, 255)      # 파란색
COLOR_SOLUTION = (0, 255, 0)     # 녹색
```

---

## 트러블슈팅

### 문제: 검증 이미지가 생성되지 않음

**원인:**
- PDF 파일 경로 오류
- PyMuPDF (fitz) 설치 안 됨
- PIL/Pillow 설치 안 됨

**해결:**
```bash
pip install PyMuPDF Pillow
```

### 문제: 폰트가 깨짐

**원인:**
- Windows 한글 폰트를 찾지 못함

**해결:**
- `bbox_visualizer.py`의 `_get_font()` 메서드에서 폰트 경로 확인
- 폰트가 없으면 기본 폰트 사용 (영문만 지원)

### 문제: bbox가 실제 문제 위치와 다름

**원인:**
- AI가 문제 영역을 잘못 인식
- PDF 스캔 품질 문제

**해결:**
- 더 좋은 품질의 PDF 사용
- AI 모델 변경 (claude-opus-4-1-20250805 사용 중)
- 수동 bbox 수정 기능 사용 (향후 추가 예정)

---

## 향후 개선 계획

### 1. 수동 bbox 수정 기능
- 검증 이미지 뷰어에서 마우스로 bbox 조정
- 조정된 bbox를 데이터베이스에 업데이트
- 조정된 bbox로 LaTeX 재추출

### 2. 검증 이미지 뷰어 UI
- 탭에서 검증 이미지 미리보기
- 페이지 네비게이션 (이전/다음)
- 확대/축소 기능

### 3. 배치 검증
- 여러 문제의 인식 정확도를 한 번에 평가
- 통계 리포트 생성 (정확도, 오인식률)

### 4. 검증 이미지 비교
- 원본 PDF vs AI 인식 결과 좌우 비교
- 차이점 하이라이트

---

## FAQ

**Q1. 검증 이미지는 언제 생성하나요?**
- A: 기본적으로 문제 가져오기 완료 후 자동 생성됩니다. "AI 인식 검증 이미지 자동 생성" 체크박스로 제어할 수 있습니다.

**Q2. 검증 이미지를 삭제해도 되나요?**
- A: 네, 언제든지 "검증 이미지 생성" 버튼으로 재생성할 수 있습니다.

**Q3. 검증 이미지가 너무 큰데 줄일 수 있나요?**
- A: `zoom` 파라미터를 2.0에서 1.5 또는 1.0으로 낮추면 파일 크기가 줄어듭니다. (코드 수정 필요)

**Q4. 해설 PDF의 검증 이미지도 생성되나요?**
- A: 네, 해설 PDF도 자동으로 검증 이미지가 생성됩니다. (녹색 사각형으로 표시)

**Q5. bbox가 정확한지 어떻게 판단하나요?**
- A: 검증 이미지에서 빨간색 사각형이 문제 전체를 포함하고, 파란색 사각형이 그림만 포함하면 정확합니다.

---

## 참고

- **관련 모듈**: `modules/auto_problem_splitter.py` (AI 문제 영역 감지)
- **데이터베이스**: `core/problem_bank_db.py` (bbox 저장)
- **이미지 처리**: PIL (Pillow), PyMuPDF (fitz)

---

**작성일**: 2025-11-15
**버전**: 1.0
**작성자**: Claude Code
