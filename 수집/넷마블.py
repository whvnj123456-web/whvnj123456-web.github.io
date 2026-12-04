"""넷마블 공식 포럼(forum.netmarble.com) 읽기.

포럼 화면이 쓰는 공개 API 를 그대로 읽는다. 로그인·키가 필요 없다.
한 번 돌 때 요청 사이에 쉬어서 서버에 부담을 주지 않는다.
"""
import json
import time
import urllib.request

API = "https://forum.netmarble.com/api/game"
포럼주소 = "https://forum.netmarble.com"
_머리 = {
    "User-Agent": "Mozilla/5.0 (compatible; game-coupon-practice/0.1)",
    "Referer": "https://forum.netmarble.com/",
    "Accept": "application/json",
}
쉼 = 0.4  # 초. 요청 사이 간격
기다림 = 10  # 초. 응답이 없으면 포기
연속실패_한도 = 5  # 연달아 이만큼 실패하면 서버가 막힌 것으로 보고 멈춘다


class 서버막힘(Exception):
    pass


_연속실패 = 0


def _받기(주소):
    global _연속실패
    if _연속실패 >= 연속실패_한도:
        raise 서버막힘(f"연달아 {_연속실패}번 실패 — 포럼이 응답하지 않습니다")
    time.sleep(쉼)
    요청 = urllib.request.Request(주소, headers=_머리)
    try:
        with urllib.request.urlopen(요청, timeout=기다림) as 응답:
            자료 = json.loads(응답.read().decode("utf-8"))
    except Exception:
        _연속실패 += 1
        raise
    _연속실패 = 0
    return 자료


def 게임목록():
    """[{게임코드, 포럼, 이름}] — 공식 포럼을 쓰는 게임만."""
    자료 = _받기(f"{API}/list?languageCd=ko_KR")
    나온 = []
    for 게임 in 자료.get("gameList", []):
        if 게임.get("isOfficialUse") != "Y" or not 게임.get("forumId"):
            continue
        이름들 = {정보.get("languageCd"): 정보.get("gameName", "").strip() for 정보 in 게임.get("gameInfoList", [])}
        이름 = 이름들.get("KO_KR") or 게임.get("gameName") or 게임["gameCode"]
        나온.append({"게임코드": 게임["gameCode"], "포럼": 게임["forumId"], "이름": 이름.strip()})
    return 나온


def 게시판들(게임코드, 포럼):
    """(읽을 게시판 [{번호, 이름, 쓰기권한}], 쿠폰 입력 페이지 주소)

    읽을 게시판 = 「종료」가 들어가지 않은 모든 게시판. 쓰기 권한은 검문이 본다.
    """
    자료 = _받기(f"{API}/{게임코드}/official/forum/{포럼}/menu/list?languageCd=ko_KR")
    판들 = []
    입력페이지 = None

    def 훑기(목록, 부모이름=""):
        nonlocal 입력페이지
        for 판 in 목록:
            이름 = (판.get("menuName") or "").strip()
            주소 = 판.get("linkUrl") or ""
            if "coupon.netmarble.com" in 주소 and 입력페이지 is None:
                입력페이지 = 주소
            자식 = 판.get("childMenuList") or []
            if 자식:
                훑기(자식, 이름)
            elif 판.get("menuTypeCd") in (0, 6) and "종료" not in 이름 + 부모이름:
                판들.append({"번호": 판["menuSeq"], "이름": 이름, "쓰기권한": int(판.get("writeMemberLevelCd") or 0)})

    훑기(자료.get("menuList", []))
    return 판들, 입력페이지


def 글목록(게임코드, 포럼, 게시판번호, 개수=30):
    자료 = _받기(
        f"{API}/{게임코드}/official/forum/{포럼}/article/list"
        f"?rows={개수}&start=0&viewType=lv&menuSeq={게시판번호}&sort=NEW"
    )
    return 자료.get("articleList") or []


def 글(게임코드, 포럼, 글번호, 게시판번호):
    자료 = _받기(f"{API}/{게임코드}/official/forum/{포럼}/article/{글번호}?menuSeq={게시판번호}&viewFlag=true")
    return 자료.get("article") or {}


def 글주소(포럼, 게시판번호, 글번호):
    return f"{포럼주소}/{포럼}/view/{게시판번호}/{글번호}"
