@echo off
REM Math Problem Analyzer 실행 스크립트
echo ================================================
echo Math Problem Analyzer v1.0
echo ================================================
echo.

REM 가상환경 확인 (필요시)
REM if exist venv\Scripts\activate.bat (
REM     call venv\Scripts\activate.bat
REM )

REM Python 버전 확인
python --version

echo.
echo Starting Math Problem Analyzer...
echo.

REM 메인 프로그램 실행
python math_analyzer.py

echo.
echo Program terminated.
pause
