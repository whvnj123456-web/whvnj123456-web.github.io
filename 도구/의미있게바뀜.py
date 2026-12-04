"""coupons.json 이 「갱신시각」 말고 정말 바뀌었나. 바뀌었으면 0, 아니면 1 로 끝난다.

GitHub 자동 실행이 3시간마다 도는데, 매번 갱신시각만 바뀐 것을 저장하면 기록이 지저분해진다.
그래서 쿠폰·게임·버린것이 바뀌었을 때만 저장(commit)한다.
"""
import json
import subprocess
import sys

경로 = "web/data/coupons.json"


def 핵심(자료):
    return {키: 자료.get(키) for 키 in ("게임", "쿠폰", "버린것")}


try:
    이전 = json.loads(subprocess.run(["git", "show", f"HEAD:{경로}"], capture_output=True, check=True).stdout.decode("utf-8"))
except (subprocess.CalledProcessError, ValueError):
    sys.exit(0)  # 이전 것이 없으면 바뀐 것으로 본다
with open(경로, encoding="utf-8") as 파일:
    지금 = json.load(파일)
sys.exit(0 if 핵심(이전) != 핵심(지금) else 1)
