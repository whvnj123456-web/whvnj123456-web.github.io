"""한국에서 본 넷마블 게임 목록을 `수집/넷마블_게임목록.json` 에 새로 적는다.

자동 실행(미국 서버)은 이 파일을 그대로 쓴다. 넷마블에 새 게임이 생기면
한국 컴퓨터에서 `게임목록갱신.bat` 을 한 번 더블클릭하고 올리면 된다.
"""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from 수집 import 넷마블  # noqa: E402

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    새목록 = 넷마블.게임목록_받기()
    if not 새목록:
        print("게임을 하나도 못 받았습니다. 파일은 그대로 둡니다.")
        sys.exit(1)
    try:
        with open(넷마블.고정목록경로, encoding="utf-8") as 파일:
            옛코드 = {g["게임코드"] for g in json.load(파일).get("게임", [])}
    except (OSError, ValueError):
        옛코드 = set()
    새코드 = {g["게임코드"] for g in 새목록}
    with open(넷마블.고정목록경로, "w", encoding="utf-8") as 파일:
        json.dump({"설명": "한국에서 본 넷마블 공식 포럼 게임 목록. 미국 서버(GitHub)에서는 넷마블이 다른 목록을 주기 때문에 고정한다.",
                   "받은날": date.today().isoformat(), "게임": 새목록}, 파일, ensure_ascii=False, indent=1)
    print(f"게임 {len(새목록)}개를 적었습니다.")
    for g in 새목록:
        if g["게임코드"] not in 옛코드:
            print(f"  새로 들어옴: {g['이름']}")
    for 코드 in 옛코드 - 새코드:
        print(f"  빠짐: {코드}")
