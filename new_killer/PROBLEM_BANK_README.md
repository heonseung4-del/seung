# 문제은행 시스템 (Problem Bank System)

AI 기반 자동 문제 파싱 및 문제은행 구축 시스템

---

## 📋 개요

이 시스템은 **문제 PDF와 해설 PDF**를 입력받아 **AI(Claude Opus 4.1)**가 자동으로 분석하여 개별 문제로 분할하고, 메타데이터를 추출하여 **문제은행 데이터베이스**에 저장합니다.

### 주요 기능

1. **자동 문제 분할**
   - PDF 페이지에서 개별 문제 영역 자동 감지
   - 문제 번호 자동 인식 (1., 2., ①, ② 등 다양한 형식)
   - 그림 영역 자동 감지

2. **하이브리드 그림 처리**
   - 함수 그래프 → `graph_spec` JSON 생성 (편집 가능)
   - 간단한 도형 → `graph_spec` 생성
   - 복잡한 그림/사진 → 이미지로 저장
   - 재생성 실패 시 자동으로 이미지 저장

3. **문제-해설 자동 매칭**
   - 문제 PDF와 해설 PDF의 번호로 자동 매칭
   - 다양한 번호 형식 지원 (1., 1번, ①, (1) 등)

4. **AI 난이도 자동 추정**
   - 1~10 척도로 난이도 자동 산정
   - 개념 난이도(1~4) + 계산 복잡도(1~3) + 단계 수(1~3)
   - 난이도 판단 이유 제공

5. **문제은행 관리**
   - 단원, 난이도, 출처, 키워드로 검색/필터링
   - 문제 미리보기
   - 선택한 문제로 시험지 HWP 자동 생성
   - 문제은행 통계 (단원별, 난이도별 분포)

---

## 🚀 실행 방법

### 1. API 키 설정

`new_killer/settings.json` 파일에서 API 키 설정:

```json
{
  "api_key": "sk-ant-api03-...",
  "model_name": "claude-opus-4-1-20250805"
}
```

### 2. 실행

```bash
# Windows
run_problem_bank.bat

# 또는 직접 실행
python problem_bank_launcher.py
```

### 3. 사용 순서

#### (1) 문제 가져오기 탭

1. **PDF 파일 선택**
   - 문제 PDF 선택
   - 해설 PDF 선택 (선택사항)

2. **메타데이터 입력**
   - 출처: 예) 2024학년도 수능
   - 단원: 미분, 적분, 함수 등

3. **그림 처리 옵션**
   - ☑ 함수 그래프 자동 재생성 (편집 가능)
   - ☑ 기하 도형 자동 재생성
   - ☐ 모든 그림 재생성 시도 (느림, 비용 높음)

4. **일괄 가져오기 시작** 클릭
   - AI가 자동으로 문제 분석
   - 진행상황 실시간 표시
   - 완료 후 DB에 저장

#### (2) 문제은행 관리 탭

1. **검색 필터**
   - 단원, 난이도, 출처, 키워드 입력
   - 🔍 검색 클릭

2. **문제 선택**
   - 트리뷰에서 문제 클릭 (체크박스)
   - 우측에서 미리보기 확인

3. **시험지 생성**
   - 포함 항목 선택 (문제, 그림, 해설)
   - 📄 HWP 시험지 생성 클릭

---

## 📁 프로젝트 구조

```
new_killer/
├── problem_bank_launcher.py        # 메인 런처
├── run_problem_bank.bat            # Windows 실행 파일
├── PROBLEM_BANK_README.md          # 이 문서
│
├── core/                           # 핵심 인프라
│   ├── problem_bank_db.py          # SQLite 데이터베이스
│   ├── settings_manager.py         # 설정 관리
│   └── database_handler.py         # (기존 시스템)
│
├── modules/                        # 비즈니스 로직
│   ├── auto_problem_splitter.py    # PDF 문제 자동 분할
│   ├── hybrid_diagram_processor.py # 하이브리드 그림 처리
│   ├── problem_solution_matcher.py # 문제-해설 매칭
│   ├── difficulty_estimator.py     # 난이도 추정
│   └── latex_extractor.py          # (기존) LaTeX 추출
│
├── ui/                             # 사용자 인터페이스
│   └── tabs/
│       ├── bank_import_tab.py      # 문제 가져오기 UI
│       └── bank_manager_tab.py     # 문제은행 관리 UI
│
├── utils/                          # 유틸리티
│   ├── image_storage.py            # 이미지 파일 저장/관리
│   ├── hwp_exporter.py             # (기존) HWP 내보내기
│   ├── latex_to_hwp_equation.py    # (기존) LaTeX→HWP 변환
│   └── graph_renderer.py           # (기존) 그래프 렌더링
│
└── data/                           # 데이터 저장
    ├── problem_bank.db             # 문제은행 DB
    └── problem_images/             # 문제 이미지
        └── {problem_id}/
            └── diagram_000.png
```

---

## 🗄️ 데이터베이스 스키마

### problems 테이블

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| **id** | INTEGER | 문제 ID (PK) |
| **problem_number** | TEXT | 원본 문제 번호 (1, 2, 3) |
| **source** | TEXT | 출처 (2024학년도 수능 등) |
| **topic** | TEXT | 단원 (미분, 적분 등) |
| **difficulty** | INTEGER | **난이도 1~10** |
| **tags** | TEXT | 태그 JSON 배열 |
| **problem_latex** | TEXT | 문제 본문 (LaTeX) |
| **solution_latex** | TEXT | 해설 본문 (LaTeX) |
| **diagram_type** | TEXT | "graph_spec" / "image" / "none" |
| **diagram_graph_spec** | TEXT | Graph specification JSON |
| **diagram_image_path** | TEXT | 이미지 파일 경로 |
| **difficulty_reasoning** | TEXT | 난이도 판단 이유 |
| **concept_difficulty** | INTEGER | 개념 난이도 (1~4) |
| **computation_complexity** | INTEGER | 계산 복잡도 (1~3) |
| **steps_required** | INTEGER | 단계 수 (1~3) |
| **model_used** | TEXT | AI 모델명 |
| **created_at** | DATETIME | 등록일시 |
| **usage_count** | INTEGER | 사용 횟수 |

---

## 🎨 그림 처리 방식

### 타입별 처리 전략

| 그림 타입 | 처리 방식 | 이유 |
|----------|---------|-----|
| **함수 그래프** | graph_spec 생성 | 재현 쉬움, 편집 가능 |
| **간단한 도형** | graph_spec 생성 | 재현 가능, 깔끔 |
| **복잡한 기하** | 이미지 저장 | 재현 어려움 |
| **수직선/좌표축** | graph_spec 생성 | 간단, 편집 필요 |
| **표/차트** | 이미지 저장 | 재현 불필요 |
| **사진** | 이미지 저장 | 재현 불가능 |

### graph_spec 예시

```json
{
  "type": "korean_textbook",
  "functions": [
    {"expression": "x**2 - 2*x", "label": "y=f(x)"}
  ],
  "x_range": [-1.5, 4.5],
  "y_range": [-1.5, 3.5],
  "points": [{"x": 2.5, "y": 0, "label": "a"}],
  "show_origin": true
}
```

---

## 🔧 난이도 산정 기준

### 최종 난이도 = 개념 + 계산 + 단계 (3~10점)

#### 1. 개념 난이도 (1~4)
- **1점**: 기본 개념 (정의, 공식 직접 적용)
- **2점**: 표준 개념 (교과서 예제 수준)
- **3점**: 심화 개념 (교과서 응용 문제)
- **4점**: 고급 개념 (수능 킬러, 창의적 사고)

#### 2. 계산 복잡도 (1~3)
- **1점**: 간단한 계산 (사칙연산, 간단한 대입)
- **2점**: 중간 계산 (인수분해, 방정식 풀이)
- **3점**: 복잡한 계산 (여러 단계의 변형)

#### 3. 단계 수 (1~3)
- **1점**: 1~2단계 (바로 답 도출)
- **2점**: 3~4단계 (중간 과정 필요)
- **3점**: 5단계 이상 (다단계 사고)

---

## 💡 사용 팁

### 1. API 비용 절감
- "모든 그림 재생성 시도" 옵션은 비활성화 권장
- 함수 그래프만 자동 재생성하면 비용 절약

### 2. 정확도 향상
- 문제 PDF는 고해상도 권장 (300 DPI 이상)
- 문제 번호가 명확한 PDF 사용
- 한 페이지에 너무 많은 문제 지양 (3~5개 권장)

### 3. 검색 효율
- 문제 가져오기 시 출처와 단원을 정확히 입력
- 태그 기능 활용 (추후 AI 자동 태그 추가 예정)

---

## 🐛 문제 해결

### Q1. API 키 오류
**A**: `new_killer/settings.json`에서 `api_key` 확인

### Q2. 문제 분할 실패
**A**: PDF 품질 확인, 문제 번호가 명확한지 확인

### Q3. 그림 재생성 실패
**A**: 자동으로 이미지로 저장됨 (정상 동작)

### Q4. HWP 시험지 생성 안됨
**A**: 현재 버전은 텍스트 파일로 생성 (.txt)
   - 실제 HWP 생성은 `HwpExporter` 통합 필요

---

## 📈 향후 개발 계획

- [ ] AI 자동 태그 추출
- [ ] 실제 HWP 시험지 생성 (Windows COM 통합)
- [ ] 문제 편집 기능
- [ ] 문제집 관리 기능
- [ ] 다중 그림 처리 (현재는 첫 번째 그림만)
- [ ] PDF 배치 처리 (여러 파일 동시 처리)
- [ ] 문제 중복 감지
- [ ] 난이도 수동 조정 UI

---

## 📝 라이선스

이 프로젝트는 학원 및 학교 교육용으로 제작되었습니다.

---

## 👨‍💻 개발 정보

- **개발**: Claude Code (Anthropic)
- **AI 모델**: Claude Opus 4.1 (claude-opus-4-1-20250805)
- **GUI 프레임워크**: ttkbootstrap
- **데이터베이스**: SQLite 3
- **문서 처리**: PyMuPDF (fitz), Pillow

---

**문의사항이 있으시면 프로젝트 관리자에게 연락해주세요.**
