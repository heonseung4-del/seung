#!/usr/bin/env python3
"""
템플릿 빌더 웹 서버 런처
더블클릭하여 실행하면 로컬 웹 서버를 시작하고 브라우저를 자동으로 엽니다.
"""
import http.server
import socketserver
import webbrowser
import os
import sys
from pathlib import Path

PORT = 8000

def start_server():
    """웹 서버 시작"""
    # 현재 스크립트가 있는 디렉토리로 이동
    script_dir = Path(__file__).parent
    os.chdir(script_dir)

    print("=" * 50)
    print("  템플릿 빌더 서버 시작 중...")
    print("=" * 50)
    print()
    print(f"서버 주소: http://localhost:{PORT}")
    print("종료하려면 Ctrl+C를 누르세요")
    print()
    print("브라우저가 자동으로 열립니다...")
    print("=" * 50)
    print()

    # 브라우저 자동으로 열기
    webbrowser.open(f'http://localhost:{PORT}')

    # 웹 서버 시작
    handler = http.server.SimpleHTTPRequestHandler

    try:
        with socketserver.TCPServer(("", PORT), handler) as httpd:
            print(f"✓ 서버가 포트 {PORT}에서 실행 중입니다.")
            print()
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n서버를 종료합니다...")
        sys.exit(0)
    except OSError as e:
        if e.errno == 10048:  # 포트가 이미 사용 중
            print(f"\n⚠ 오류: 포트 {PORT}이(가) 이미 사용 중입니다.")
            print("다른 서버가 실행 중인지 확인하세요.")
            input("\n종료하려면 Enter를 누르세요...")
        else:
            print(f"\n⚠ 오류 발생: {e}")
            input("\n종료하려면 Enter를 누르세요...")
        sys.exit(1)

if __name__ == "__main__":
    start_server()
