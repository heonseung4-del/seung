# 📐 수학 문제 분석기 (Math Problem Analyzer)

AI 기반 수학 문제 LaTeX 추출 및 단계별 분석 시스템

## 🎯 주요 기능

### Phase 1: LaTeX 추출
1. **PDF 업로드** - 수학 문제지를 PDF로 업로드
2. **3개 영역 선택** - 마우스로 박스를 그려 영역 지정
   - 🔴 **문제 영역** (빨간색)
   - 🟢 **그림 영역** (초록색)
   - 🔵 **해설 영역** (파란색)
3. **AI Vision 추출** - Claude Vision API가 각 영역을 분석
   - 문제 → LaTeX 텍스트
   - 그림 → TikZ 코드
   - 해설 → LaTeX 텍스트
4. **DB 저장** - SQLite에 자동 저장

### Phase 2: 문항 분석
1. **강사 풀이 가이드 입력**
   ```
   예시: 1단계: 식 정리, 2단계: 대입, 3단계: 계산
   ```
2. **AI 단계별 분석** - 가이드 기반으로 각 단계 상세 설명 생성
3. **단계별 연습문제 생성** - 각 단계를 집중 연습하는 문제 자동 생성
4. **쌍둥이 문제 생성** - 동일 유형/난이도의 새 문제 생성
5. **DB 저장** - 모든 결과를 데이터베이스에 저장

## 🏗️ 프로젝트 구조

```
new_killer/
├── math_analyzer.py           # 메인 진입점 (독립 실행)
├── requirements.txt           # 의존성
├── math_analyzer.db           # SQLite 데이터베이스
├── ui/                        # GUI
│   ├── main_window.py         # 메인 윈도우 (독립/임베딩)
│   ├── pdf_viewer.py          # PDF 뷰어 컴포넌트
│   └── tabs/
│       ├── extraction_tab.py  # Phase 1 UI
│       └── analysis_tab.py    # Phase 2 UI
├── modules/                   # 핵심 로직
│   ├── triple_area_selector.py   # 3영역 선택기
│   ├── latex_extractor.py        # LaTeX 추출 (AI Vision)
│   ├── problem_analyzer.py       # 단계별 분석
│   ├── exercise_generator.py     # 연습문제 생성
│   └── twin_problem_generator.py # 쌍둥이 문제 생성
├── core/
│   └── database_handler.py    # DB 작업
└── utils/
    └── math_renderer.py       # LaTeX 렌더링
```

## 📊 데이터베이스 스키마

### `problems` - 문제 저장
- id, pdf_name, page_number
- problem_latex, diagram_tikz, explanation_latex
- model_used, created_at

### `problem_analyses` - 단계별 분석
- id, problem_id, instructor_guide
- step_count, steps (JSON)

### `practice_problems` - 연습문제
- id, problem_id, step_number
- exercise_latex, difficulty_level

### `twin_problems` - 쌍둥이 문제
- id, problem_id
- twin_latex, twin_solution_latex

## 🚀 사용 방법

### 독립 실행
```bash
cd new_killer
python math_analyzer.py
```

### 메인 런처에 임베딩 (자동)
```python
# main_launcher.py가 자동으로 임베딩
python main_launcher.py
# → "📐 수학 문제 분석" 탭으로 접근
```

### API 키 설정
```bash
# 환경변수로 설정 (권장)
set ANTHROPIC_API_KEY=your-api-key-here

# 또는 UI에서 직접 입력
```

## 🔧 기술 스택

- **GUI**: ttkbootstrap (Bootstrap 테마 Tkinter)
- **PDF**: PyMuPDF (fitz) - 렌더링, 텍스트/이미지 추출
- **AI**: Anthropic Claude API
  - Vision 모델: 이미지 → LaTeX 변환
  - Text 모델: 분석, 문제 생성
- **Database**: SQLite (JSON 컬럼 지원)
- **Math Rendering**: matplotlib (LaTeX 미리보기)

## 💡 워크플로우 예시

### 1. Phase 1: 추출
1. "📂 PDF 열기" 클릭 → 문제지 선택
2. "🔴 문제 선택" → 드래그로 문제 영역 표시
3. "🟢 그림 선택" → 그림 영역 표시
4. "🔵 해설 선택" → 해설 영역 표시
5. "🚀 LaTeX 추출 시작" 클릭
6. "💾 DB 저장" 클릭 → Problem ID 확인

### 2. Phase 2: 분석
1. 왼쪽 리스트에서 문제 선택
2. "강사 풀이 가이드" 입력
   ```
   1단계: 이차방정식 정리
   2단계: 근의 공식 적용
   3단계: 해 계산 및 검증
   ```
3. "🔍 단계별 분석" 클릭 → AI가 각 단계 상세 설명
4. "📝 연습문제 생성" 클릭 → 각 단계별 연습문제 3개
5. "👯 쌍둥이 문제" 클릭 → 유사 문제 생성

## 📝 개발 참고사항

### 기존 killer 폴더와의 차이점

| 항목 | 기존 killer | new_killer |
|------|------------|------------|
| **목적** | 문제 분해 (난이도별) | 문제 구조 분석 |
| **영역** | 2개 (문제, 해설) | 3개 (문제, 그림, 해설) |
| **출력** | 단계별 분해 문제 | LaTeX + 분석 + 연습문제 + 쌍둥이 |
| **DB** | `math_killer_v3.db` | `math_analyzer.db` |
| **Phase 2** | 문제 생성 | 강사 가이드 기반 분석 |

### AI 프롬프트 전략

#### LaTeX 추출
- **문제**: 수식을 `$...$` 또는 `$$...$$`로 변환
- **그림**: TikZ 문법으로 정확히 재현
- **해설**: 풀이 과정과 수식 혼합

#### 분석
- 강사 가이드를 단계별로 파싱
- 각 단계마다: 목표 + 계산 + 이론 + 팁

#### 연습문제
- 원문제의 특정 단계만 집중 연습
- 난이도: easy, medium, hard

#### 쌍둥이 문제
- 동일 개념, 동일 난이도
- 숫자/상황만 변경

## 🐛 트러블슈팅

### Import 오류
```python
# 경로 문제 해결
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
```

### API 키 오류
```bash
# 환경변수 확인
echo %ANTHROPIC_API_KEY%

# 또는 UI에서 직접 입력
```

### DB 초기화
```python
from new_killer.core.database_handler import DatabaseHandler

with DatabaseHandler() as db:
    db.initialize_database()
```

## 📄 라이선스

이 프로젝트는 학원 관리 시스템의 일부입니다.

## 👥 기여

- PDF 영역 선택: `killer/modules/dual_area_selector.py` 기반
- PDF 뷰어: `killer/ui/components/pdf_viewer.py` 기반
- AI 통합: 새로 설계

## 📞 문의

버그 리포트나 기능 제안은 이슈로 등록해주세요.

---

**Version**: 1.0.0
**Last Updated**: 2025-01-14
