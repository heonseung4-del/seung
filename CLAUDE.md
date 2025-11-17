# CLAUDE.md

이 파일은 Claude Code (claude.ai/code)가 이 저장소에서 작업할 때 참고하는 가이드입니다.

## 프로젝트 개요

이 프로젝트는 학원 및 학교를 위한 종합 학급 관리 시스템입니다. OMR(광학 마크 인식) 시험 채점, 오답노트 자동 생성, 학생 관리, 수업일지, 시험 분석, AI 기반 기능 등을 통합적으로 제공합니다.

**주요 언어**: 한국어 (UI 텍스트, 파일 경로, 변수명이 한글인 경우 많음)
**플랫폼**: Windows (HWP 파일 자동화를 위해 Windows COM 필수)
**GUI 프레임워크**: ttkbootstrap (Bootstrap 테마가 적용된 tkinter)

## 아키텍처

### 메인 진입점

1. **`main_launcher.py`** - 모든 기능을 탭으로 통합한 메인 런처
   - 각 모듈을 탭 형태로 로드 (OMR 채점, 오답노트, 학생관리 등)
   - 각 런처는 독립 실행 또는 탭 임베드 모드 지원
   - 모바일 웹 서버 통합 (스마트폰으로 빠른 데이터 입력)

2. **`omr_launcher.py`** - OMR 시험 채점 시스템
   - 시험 설정 관리 (`exam_config.json`에 저장)
   - 실제 이미지 처리는 `modules/omr_grader.py` 호출
   - 결과를 Excel과 SQLite 데이터베이스에 저장

3. **`answer_note_launcher.py`** - 5단계 오답노트 자동 생성
   - 템플릿 생성 → 오답 문제 삽입 → 빠른정답 생성 → 레이아웃 조정 → PDF 변환
   - 한글(HWP) 워드프로세서 자동화 사용 (COM)

4. **수학 킬러문제 3단계 분해 시스템** (`killer/` 디렉토리)
   - AI를 활용해 어려운 수학 문제를 3단계 난이도로 분해
   - Claude API 사용
   - 독립 실행 애플리케이션 (자체 README 보유)

### 핵심 모듈 구조

```
module/
├── main_launcher.py              # 통합 메인 런처
├── omr_launcher.py               # OMR 채점 런처
├── answer_note_launcher.py       # 오답노트 런처
├── exam_config.json              # 시험 정답 저장소
├── omr_settings.json             # OMR 경로 & API 키
├── answer_note_settings.json     # 오답노트 경로
├── common/                       # 공통 유틸리티
│   ├── hwp_controller.py         # HWP 자동화 래퍼
│   └── excel_reader.py           # Excel 유틸리티
├── modules/                      # 기능 모듈들
│   ├── omr_grader.py             # OMR 이미지 처리 (CV2)
│   ├── exam_analyzer.py          # AI 시험 분석 (Claude API)
│   ├── database_manager.py       # SQLite 작업
│   ├── template_creator.py       # 학생별 템플릿 생성
│   ├── answer_inserter.py        # 오답노트에 문제 삽입
│   ├── pdf_converter.py          # HWP → PDF 변환
│   ├── student_manager_launcher.py
│   ├── class_manager_launcher.py
│   ├── journal_manager_launcher.py
│   ├── exam_report_launcher.py
│   └── mobile_journal_web.py     # Flask 모바일 웹 서버
└── killer/                       # 수학 문제 분해기
    ├── math_killer_decomposer_v2.3_custom.py
    └── README.md
```

### 데이터베이스 스키마

`modules/database/class_management.db` SQLite 데이터베이스 테이블:

- **students** - 학생 정보 (이름, 학년, 전화번호 등)
- **attendance** - 일별 출결 기록
- **homework** / **homework_submissions** - 과제 추적
- **journal_entries** - 수업일지 로그
- **exams** - 시험 메타데이터 (AI 분석된 문제 유형)
- **exam_questions** - 문제별 메타데이터 (난이도, 주제 등)
- **omr_grading_sessions** - OMR 채점 세션
- **omr_results** - 학생별 채점 결과

시험을 생성/수정하는 모든 모듈은 `DatabaseManager.save_exam()` 및 관련 메서드를 호출해야 합니다.

## 주요 기술

### 1. HWP(한글) 자동화
- 한국의 워드프로세서 (MS Word와 유사)
- Windows COM을 통해 제어 (`win32com.client`)
- **중요**: 각 스레드마다 COM 초기화 필수 (`pythoncom.CoInitialize()`)
- 안정적인 래퍼는 `common/hwp_controller.py` 참조

### 2. OMR 채점 (CV2)
- 이미지 처리: `cv2.threshold()`, 윤곽선 검출, 원근 변환
- 버블 감지는 `USER_DEFINED_POINTS`의 고정 좌표 매핑 사용
- 문제당 복수 정답 지원
- 한글 이름 인식 (자모 분해: 초성/중성/종성)

### 3. AI 통합 (Claude API)
- 시험 문제 분석 및 수학 문제 분해에 사용
- API 키는 `omr_settings.json`의 `"anthropic_api_key"`에 저장
- 모델 설정 가능 (기본값: `claude-sonnet-4-20250514`)
- 구현은 `modules/exam_analyzer.py` 참조

### 4. 설정 저장
- 각 런처는 경로/설정을 JSON 파일로 저장:
  - `exam_config.json` - 시험 정답
  - `omr_settings.json` - OMR 이미지 폴더, 출력 폴더, API 키
  - `answer_note_settings.json` - 오답노트 파일 경로
- 경로 선택 시 자동 저장되어 사용자 선택 유지

## 주요 개발 작업

### 애플리케이션 실행

```bash
# 메인 통합 런처
python main_launcher.py

# 개별 런처 (독립 실행)
python omr_launcher.py
python answer_note_launcher.py

# 수학 킬러 문제 분해기
cd killer
python math_killer_decomposer_v2.3_custom.py
```

### HWP 파일 작업

항상 `common/hwp_controller.py`의 `HwpController` 사용:

```python
from common.hwp_controller import HwpController

hwp = HwpController()
hwp.initialize()
hwp.open_file("경로/파일.hwp")
# ... 작업 ...
hwp.close_file()
hwp.quit()
```

**중요**: HWP 자동화는 불안정할 수 있음 - 항상 try/except로 감싸고 정리(cleanup) 보장

### 새 시험 설정 추가

1. `omr_launcher.py` GUI 사용: "➕ 새로 만들기" 버튼
2. 띄어쓰기로 구분된 형식으로 정답 입력 (예: `1 23 4 5` - `23`은 2번과 3번 모두 정답)
3. 시스템이 자동으로 `exam_config.json`과 `database/class_management.db`에 저장

### 데이터베이스 작업

```python
from modules.database_manager import DatabaseManager

with DatabaseManager() as db:
    db.initialize_database()

    # 시험 저장
    exam_id = db.save_exam(
        exam_name="중간고사",
        exam_date="2024-10-30",
        total_questions=20,
        objective_questions=15,
        subjective_questions=5
    )

    # 채점 세션 저장
    session_id = db.save_omr_grading_session(...)
    db.save_omr_results_batch(session_id, results, ...)
```

### 메인 런처에 새 탭 추가

`main_launcher.py`에서:

1. 파일 상단에 런처 클래스 import
2. 사용 가능 여부 확인 추가 (예: `MYTAB_AVAILABLE = True`)
3. 탭 생성 메서드 작성: `def create_mytab_tab(self):`
4. `create_main_ui()`에서 호출: `if MYTAB_AVAILABLE: self.create_mytab_tab()`

런처 클래스는 다음 중 하나를 지원해야 함:
- `__init__(root, standalone=True)` - 탭 임베딩용
- `__init__(parent)` - 간단한 부모 위젯

## 주요 구현 세부사항

### 경로 처리
- 설정 파일은 절대 경로를 문자열로 저장
- 항상 `os.path.join()`과 `os.path.abspath()` 사용
- 경로에 한글 문자 흔함 - UTF-8 인코딩 보장

### 멀티스레딩
- 긴 작업 (OMR 채점, HWP 자동화)은 데몬 스레드에서 실행
- `threading.Thread(target=..., daemon=True).start()` 사용
- UI 업데이트는 `root.after()` 또는 `root.update()`로 직접 업데이트

### 에러 처리
- 대부분의 작업은 딕셔너리 반환: `{"success": int, "skip": int, "fail": int, "error_students": list}`
- GUI 로그 위젯에 콜백으로 에러 기록 (예: `log_callback=self.an_log`)
- 파일 없음, COM 에러, 인코딩 문제 항상 처리

### 한글 텍스트 처리
- 학생 이름은 자모 분해 사용 (초성/중성/종성)
- Excel 파일은 혼합 인코딩 가능 - `openpyxl`로 UTF-8
- HWP 파일은 내부적으로 CP949 인코딩

## 테스트 워크플로우

1. **OMR 채점**: OMR 이미지 폴더 선택 → 시험 설정 불러오기 → "채점 시작" 클릭 → Excel 출력 확인
2. **오답노트**: Excel + Sample HWP + 시험지 HWP → 출력 폴더 선택 → 5단계 프로세스 실행
3. **AI 분석**: 설정에서 API 키 설정 → 시험 생성/편집 → PDF 업로드 → "분석 시작" 클릭

## 의존성 라이브러리

주요 라이브러리 (버전은 `killer/requirements.txt` 참조):
- `ttkbootstrap` - 모던 테마 Tkinter
- `opencv-python` (cv2) - OMR 이미지 처리
- `openpyxl` - Excel 파일 처리
- `pywin32` - Windows COM 자동화 (HWP)
- `anthropic` - Claude API 클라이언트
- `flask` - 모바일 웹 서버
- `reportlab` - PDF 생성

## 파일 경로 규칙

- 한글 폴더명이 일반적: `채점결과/`, `오답노트/`, `학생명단/`
- 생성되는 출력 폴더: `학생별파일/`, `PDF/`
- 백업 폴더: `modules/database/backups/`, `modules/backups/`

## AI 지원 개발 시 참고사항

- 이 코드베이스는 한글과 영어가 광범위하게 혼용됨 - 문맥이 중요
- COM 자동화 에러가 흔함 - HWP 작업에는 항상 재시도 로직 추가
- 런처 수정 시 독립 실행 모드와 탭 모드 모두 작동하는지 확인
- 데이터베이스 스키마 마이그레이션 미구현 - 누락된 컬럼은 우아하게 처리
- 이 시스템은 한국 학원에서 실제 사용 중 - 기존 데이터 파일과의 하위 호환성 유지 필수
