"""
Settings Manager
사용자 설정을 JSON 파일로 저장/로드
"""

import json
import os


class SettingsManager:
    """설정 관리 클래스"""

    def __init__(self, settings_file: str = None):
        """
        Args:
            settings_file: 설정 파일 경로 (기본: new_killer/settings.json)
        """
        if settings_file is None:
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            settings_file = os.path.join(current_dir, "settings.json")

        self.settings_file = settings_file
        self.settings = self.load_settings()

    def load_settings(self) -> dict:
        """설정 파일 로드"""
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"설정 파일 로드 실패: {e}")
                return self.get_default_settings()
        else:
            return self.get_default_settings()

    def save_settings(self, settings: dict = None):
        """설정 파일 저장"""
        if settings is not None:
            self.settings = settings

        try:
            # 디렉토리 생성
            os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)

            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
            print(f"✅ 설정 저장 완료: {self.settings_file}")
        except Exception as e:
            print(f"❌ 설정 저장 실패: {e}")

    def get_default_settings(self) -> dict:
        """기본 설정 반환"""
        return {
            "api_key": "",
            "model_name": "claude-sonnet-4-20250514",
            "last_pdf_path": "",
            "zoom_ratio": 1.0
        }

    def get(self, key: str, default=None):
        """설정 값 가져오기"""
        return self.settings.get(key, default)

    def set(self, key: str, value):
        """설정 값 저장"""
        self.settings[key] = value
        self.save_settings()

    def get_api_key(self) -> str:
        """API 키 가져오기"""
        return self.settings.get("api_key", "")

    def set_api_key(self, api_key: str):
        """API 키 저장"""
        self.set("api_key", api_key)

    def get_model_name(self) -> str:
        """모델명 가져오기"""
        return self.settings.get("model_name", "claude-sonnet-4-20250514")

    def set_model_name(self, model_name: str):
        """모델명 저장"""
        self.set("model_name", model_name)

    def get_last_pdf_path(self) -> str:
        """마지막 PDF 경로 가져오기"""
        return self.settings.get("last_pdf_path", "")

    def set_last_pdf_path(self, pdf_path: str):
        """마지막 PDF 경로 저장"""
        self.set("last_pdf_path", pdf_path)

    def get_zoom_ratio(self) -> float:
        """줌 비율 가져오기"""
        return self.settings.get("zoom_ratio", 1.0)

    def set_zoom_ratio(self, zoom_ratio: float):
        """줌 비율 저장"""
        self.set("zoom_ratio", zoom_ratio)


# 테스트 코드
if __name__ == "__main__":
    settings = SettingsManager()
    print("현재 설정:", settings.settings)

    # 테스트 저장
    settings.set_model_name("claude-opus-4-20250514")
    settings.set_api_key("test-key-123")

    print("저장 후:", settings.settings)

    # 새로 로드
    settings2 = SettingsManager()
    print("다시 로드:", settings2.settings)
