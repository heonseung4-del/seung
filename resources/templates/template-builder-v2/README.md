# 📱 Template Builder v2

**모바일 리포트 템플릿 디자이너** - 학원/학교용 스마트폰 리포트를 시각적으로 디자인하는 웹 기반 도구

## ✨ 주요 기능

### 🎨 비주얼 에디터
- **드래그 앤 드롭**: 블록을 자유롭게 이동하고 크기 조정
- **실시간 편집**: 속성 변경 시 즉시 화면에 반영
- **8가지 블록 타입**: 텍스트, 데이터, 박스, 이미지, 표, 차트, 진행바, 아이콘

### 📊 새로운 블록 타입
1. **이미지 블록** 📸: 로고, 학원 사진 등 업로드
2. **표 블록** 📋: 동적 행/열 설정 가능한 테이블
3. **차트 블록** 📊: Chart.js 기반 막대/선/파이 차트
4. **진행바 블록** 📈: 진도율, 출석률 등 시각화
5. **아이콘 블록** ⭐: Font Awesome 아이콘

### 👁️ 실시간 프리뷰
- 샘플 데이터 입력하여 실제 렌더링 결과 확인
- 여러 데이터 세트로 빠른 테스트
- 데이터 필드 자동 치환

### 🎭 6가지 프리셋 템플릿
1. 📝 **표준 리포트**: 실용적이고 균형잡힌 디자인
2. 📊 **상세 리포트**: 과제 중심의 상세 버전
3. 🎨 **그라데이션 모던**: 세련된 보라색 그라데이션
4. 🌙 **다크 모드**: 어두운 배경의 고급스러운 디자인
5. 🍑 **파스텔 스위트**: 따뜻하고 친근한 파스텔 톤
6. ⚪ **미니멀 화이트**: 깔끔한 전문적 레이아웃

### 💾 저장/불러오기
- JSON 형식으로 템플릿 저장
- HTML 파일로 내보내기
- Python 코드 연동 가능

### ↩️ Undo/Redo
- 작업 히스토리 관리
- Ctrl+Z/Ctrl+Y 단축키 지원

## 🚀 시작하기

### 브라우저에서 실행
```bash
# 1. 브라우저에서 index.html 열기
index.html을 더블클릭하거나 브라우저로 드래그

# 2. 또는 로컬 서버 사용 (권장)
python -m http.server 8000
# 브라우저에서 http://localhost:8000 접속
```

### Python Flask와 통합
```python
from flask import Flask, send_from_directory

app = Flask(__name__)

@app.route('/template-builder')
def template_builder():
    return send_from_directory('resources/templates/template-builder-v2', 'index.html')

@app.route('/template-builder/<path:filename>')
def template_builder_static(filename):
    return send_from_directory('resources/templates/template-builder-v2', filename)
```

## ⌨️ 키보드 단축키

- **Ctrl+Z**: 실행 취소 (Undo)
- **Ctrl+Y** / **Ctrl+Shift+Z**: 다시 실행 (Redo)
- **Ctrl+S**: 템플릿 저장
- **Ctrl+D**: 선택된 블록 복제
- **Delete**: 선택된 블록 삭제

## 📁 프로젝트 구조

```
template-builder-v2/
├── index.html              # 메인 HTML
├── css/
│   ├── main.css           # 메인 스타일
│   ├── canvas.css         # 캔버스 스타일
│   ├── panels.css         # 패널 스타일
│   └── blocks.css         # 블록 스타일
├── js/
│   ├── core/              # 핵심 클래스
│   │   ├── StateManager.js      # 상태 관리
│   │   ├── EventBus.js          # 이벤트 시스템
│   │   └── DragDropManager.js   # 드래그앤드롭
│   ├── blocks/            # 블록 타입
│   │   ├── BaseBlock.js
│   │   ├── TextBlock.js
│   │   ├── DataBlock.js
│   │   ├── BoxBlock.js
│   │   ├── ImageBlock.js
│   │   ├── TableBlock.js
│   │   ├── ChartBlock.js
│   │   ├── ProgressBlock.js
│   │   └── IconBlock.js
│   ├── components/        # UI 컴포넌트
│   │   ├── Canvas.js
│   │   ├── PropertyPanel.js
│   │   ├── PresetPanel.js
│   │   ├── PreviewPanel.js
│   │   └── Toolbar.js
│   ├── utils/             # 유틸리티
│   │   ├── fileHandler.js
│   │   ├── imageProcessor.js
│   │   └── templateExporter.js
│   ├── data/
│   │   └── presets.js     # 6가지 프리셋
│   └── main.js            # 앱 초기화
└── README.md
```

## 🎯 사용 방법

### 1️⃣ 템플릿 선택
왼쪽 패널에서 6가지 프리셋 중 하나를 선택하거나 빈 캔버스에서 시작

### 2️⃣ 블록 추가
"블록 추가" 섹션에서 원하는 블록 타입 클릭
- 텍스트: 고정 텍스트
- 데이터: 동적 데이터 필드 (예: `{학생이름}`)
- 박스: 배경/컨테이너
- 이미지: 로고, 사진
- 표: 테이블
- 차트: 그래프
- 진행바: 진도율
- 아이콘: 아이콘

### 3️⃣ 블록 편집
- **이동**: 블록을 드래그
- **크기 조정**: 우측 하단 핸들 드래그
- **속성 편집**: 블록 선택 후 오른쪽 패널에서 수정

### 4️⃣ 프리뷰
- 👁️ 프리뷰 버튼 클릭
- 샘플 데이터 입력
- 실제 렌더링 결과 확인

### 5️⃣ 저장
- 💾 템플릿 저장: JSON 파일로 저장
- 🔧 HTML 생성: 독립 실행 가능한 HTML 파일 생성

## 🔗 Python 연동 예시

```python
# 템플릿을 Python에서 사용
import json

# 템플릿 불러오기
with open('template.json', 'r', encoding='utf-8') as f:
    template = json.load(f)

# 학생 데이터
student_data = {
    '학생이름': '홍길동',
    '날짜': '2024-03-15',
    '시험점수': '95점',
    '과제평가': 'A+',
    '출석률': '100%',
    '선생님코멘트': '매우 우수합니다!'
}

# HTML 생성 (간단한 예시)
def render_template(template, data):
    html = f"<div style='width: {template['canvas']['width']}px; height: {template['canvas']['height']}px; position: relative;'>"

    for block in template['blocks']:
        content = block.get('content', '')

        # 데이터 필드 치환
        if block['type'] == 'data':
            field = block.get('dataField', '')
            content = data.get(field, f'{{{field}}}')

        # 스타일 적용
        styles = f"position: absolute; left: {block['x']}px; top: {block['y']}px; width: {block['width']}px; height: {block['height']}px;"
        html += f"<div style='{styles}'>{content}</div>"

    html += "</div>"
    return html

# 사용
html = render_template(template, student_data)
```

## 🛠️ 기술 스택

- **순수 JavaScript (ES6+)**: 프레임워크 없이 모듈화
- **CSS Grid/Flexbox**: 반응형 레이아웃
- **Chart.js**: 차트 렌더링
- **Font Awesome**: 아이콘
- **ES6 Modules**: 코드 모듈화

## 📊 데이터 구조

### 템플릿 JSON 형식
```json
{
  "canvas": {
    "width": 375,
    "height": 800
  },
  "blocks": [
    {
      "id": 1,
      "type": "text",
      "x": 20,
      "y": 20,
      "width": 200,
      "height": 40,
      "content": "텍스트 내용",
      "styles": {
        "fontSize": "16px",
        "color": "#000000",
        "backgroundColor": "transparent",
        ...
      }
    },
    {
      "id": 2,
      "type": "data",
      "dataField": "학생이름",
      ...
    }
  ]
}
```

## 🎨 커스터마이징

### 새 프리셋 추가
`js/data/presets.js`에 새 프리셋 추가:

```javascript
{
    name: '내 템플릿',
    icon: '🎯',
    template: {
        canvas: { width: 375, height: 800 },
        blocks: [ /* 블록들 */ ]
    }
}
```

### 새 블록 타입 추가
1. `js/blocks/` 에 새 블록 클래스 생성
2. `BaseBlock` 상속
3. `Canvas.js`와 `PreviewPanel.js`에 등록

## 🐛 문제 해결

### 차트가 표시되지 않음
- Chart.js CDN이 로드되었는지 확인
- 브라우저 콘솔에서 에러 확인

### 이미지 업로드 안됨
- 파일 크기 확인 (권장: 1MB 이하)
- 지원 형식: JPG, PNG

### 템플릿 로드 오류
- JSON 파일 형식이 올바른지 확인
- UTF-8 인코딩 확인

## 📝 라이선스

이 프로젝트는 학원 관리 시스템의 일부로 개발되었습니다.

## 🙏 크레딧

- **Chart.js**: https://www.chartjs.org/
- **Font Awesome**: https://fontawesome.com/

---

**제작**: Template Builder v2
**버전**: 2.0.0
**날짜**: 2024

즐거운 디자인 되세요! 🎨✨
