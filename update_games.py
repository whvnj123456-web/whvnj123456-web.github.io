"""`게임목록갱신.bat` 이 부른다. 한국에서 본 넷마블 게임 목록을 새로 적는다."""
import runpy
import os

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "도구", "게임목록갱신.py"), run_name="__main__")
