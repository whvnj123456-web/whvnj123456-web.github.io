"""앱을 내 컴퓨터에서 띄워 본다. `앱보기.bat` 이 이것을 부른다. 끝낼 때는 창을 닫는다."""
import functools
import http.server
import os
import sys
import webbrowser

포트 = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8790
폴더 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")


class 처리기(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json", ".js": "text/javascript"}

    def log_message(self, *인자):
        pass


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    주소 = f"http://localhost:{포트}/"
    서버 = http.server.ThreadingHTTPServer(("127.0.0.1", 포트), functools.partial(처리기, directory=폴더))
    print(f"앱이 열렸습니다: {주소}")
    print("끝내려면 이 창을 닫으세요.")
    if "--no-open" not in sys.argv:
        webbrowser.open(주소)
    서버.serve_forever()
