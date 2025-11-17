@echo off
chcp 65001 >nul
echo ========================================
echo   템플릿 빌더 서버 시작 중...
echo ========================================
echo.
echo 서버 주소: http://localhost:8000
echo 종료하려면 Ctrl+C를 누르세요
echo.
echo 브라우저가 자동으로 열립니다...
echo ========================================
echo.

cd /d "%~dp0"
start http://localhost:8000
python -m http.server 8000
