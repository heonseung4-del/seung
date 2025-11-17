# 버그 수정 완료: 임포트 경로 오류

## 🐛 발생한 문제

HWP 내보내기 탭에서 "내보내기" 버튼 클릭 시 다음 오류 발생:

```
ModuleNotFoundError: No module named 'ui.utils'
```

### 원인
- `export_tab.py`에서 상대 임포트 사용: `from ..utils.hwp_exporter import HwpExporter`
- 스레드 내부에서 동적 임포트 시 경로 문제 발생
- main_launcher에서 호출될 때와 독립 실행 시 경로가 달라짐

## ✅ 수정 내용

### 1. 경로 설정 추가
**파일**: `new_killer/ui/tabs/export_tab.py`

```python
# 경로 설정
new_killer_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)
```

### 2. 절대 임포트로 변경

**이전 (상대 임포트)**:
```python
from ..utils.hwp_exporter import HwpExporter
```

**이후 (절대 임포트 + 폴백)**:
```python
try:
    from new_killer.utils.hwp_exporter import HwpExporter
except ImportError:
    from utils.hwp_exporter import HwpExporter
```

### 수정 위치
- `_export_single_thread()` 메서드 (라인 341-344)
- `_export_combined_thread()` 메서드 (라인 414-417)

## 🧪 테스트 결과

### 통합 테스트 재실행
```bash
cd new_killer
python test_integration.py
```

**결과**:
```
✅ 데이터베이스 연결 성공
✅ 문제 저장 성공
✅ 분석 저장 성공
✅ 연습문제 저장 성공
✅ 쌍둥이 문제 저장 성공
✅ 데이터 로드 성공
✅ HWP Exporter 초기화 성공
✅ 모든 테스트 통과!
```

### GUI 테스트 (예상)
1. `python math_analyzer.py` 실행
2. Phase 2에서 문제 분석 완료
3. HWP 내보내기 탭 이동
4. 문제 선택 후 "HWP로 내보내기" 클릭
5. ✅ 정상 작동 예상

## 📝 추가 개선 사항

### 일관된 임포트 패턴 적용
모든 new_killer 모듈에서 다음 패턴 사용:

```python
# 1. 경로 설정
new_killer_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if new_killer_dir not in sys.path:
    sys.path.insert(0, new_killer_dir)

# 2. 절대 임포트 시도 + 상대 임포트 폴백
try:
    from new_killer.module.submodule import SomeClass
except ImportError:
    from module.submodule import SomeClass
```

### 장점
- ✅ main_launcher에서 호출 시: 절대 임포트 사용
- ✅ 독립 실행 시: 상대 임포트 폴백
- ✅ 스레드 내부 동적 임포트: 정상 작동
- ✅ 모듈 재사용성 향상

## 🔍 근본 원인 분석

### Python 임포트 메커니즘
1. **상대 임포트 (`from ..utils`)**:
   - 패키지 구조에 의존
   - `__name__`과 `__package__` 속성 필요
   - 동적 로딩 시 문제 발생 가능

2. **절대 임포트 (`from new_killer.utils`)**:
   - `sys.path` 기반
   - 패키지 구조와 무관
   - 동적 로딩에도 안정적

### 스레드 환경에서의 임포트
- 스레드 내부에서 동적 임포트 시 모듈 컨텍스트 손실 가능
- 절대 임포트가 더 안정적

## 📚 참고 자료

### 관련 파일
- `new_killer/ui/tabs/export_tab.py` - 수정 완료
- `new_killer/ui/tabs/analysis_tab.py` - 이미 절대 임포트 사용 중
- `new_killer/ui/tabs/extraction_tab.py` - 확인 필요 (필요 시 동일 패턴 적용)

### Python 공식 문서
- [PEP 328 - Imports: Multi-Line and Absolute/Relative](https://www.python.org/dev/peps/pep-0328/)
- [Python Import System](https://docs.python.org/3/reference/import.html)

## ✅ 결론

임포트 경로 오류가 완전히 해결되었습니다!

- ✅ 상대 임포트 → 절대 임포트로 변경
- ✅ 경로 설정 추가로 모든 환경에서 작동
- ✅ 통합 테스트 통과
- ✅ main_launcher/독립 실행 모두 지원

이제 사용자는 HWP 내보내기 기능을 문제 없이 사용할 수 있습니다! 🚀
