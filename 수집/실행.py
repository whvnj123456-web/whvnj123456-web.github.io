"""한 번 돌면: 게임 목록 → 게시판 → 쿠폰 글 → 쿠폰 읽기 → 검문 → web/data/coupons.json"""
import json
import os
import re
import sys
from datetime import datetime, timedelta

from . import 넷마블
from .기간 import 글에서_기간찾기, 끝시각, 한국시간
from .검문 import 검문, 운영자전용_쓰기권한
from .표읽기 import 본문글, 쿠폰읽기

뿌리 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
데이터경로 = os.path.join(뿌리, "web", "data", "coupons.json")

_쿠폰글 = re.compile(r"쿠폰|리딤|교환\s*코드|기프트\s*코드|coupon|redeem", re.I)
기간모를때_유지일수 = 14  # [임의] 기간이 어디에도 없는 쿠폰은 글 날짜로부터 14일만 보여 준다


class _바로찍는기록(list):
    """적는 즉시 화면에도 찍는다. 자동 실행 기록에서 어디까지 왔는지 보이게."""

    def append(self, 줄):
        print(줄, flush=True)
        super().append(줄)


def _시각(밀리초):
    try:
        return datetime.fromtimestamp(int(밀리초) / 1000, 한국시간)
    except (TypeError, ValueError, OSError):
        return None


def _쿠폰글같다(글요약):
    return bool(_쿠폰글.search(글요약.get("title") or "")) or bool(
        re.search(r"(쿠폰|리딤)\s*(번호|코드)", (글요약.get("content") or "")[:400])
    )


def _이전자료():
    try:
        with open(데이터경로, encoding="utf-8") as 파일:
            return json.load(파일)
    except (OSError, ValueError):
        return {}


def 게임하나(게임, 지금, 기록):
    """(게임 정보, 통과 쿠폰, 버린 것, 읽은 글 수)"""
    판들, 입력페이지 = 넷마블.게시판들(게임["게임코드"], 게임["포럼"])
    정보 = {
        "코드": 게임["게임코드"],
        "이름": 게임["이름"],
        "포럼": f"{넷마블.포럼주소}/{게임['포럼']}",
        "입력페이지": 입력페이지 or f"https://coupon.netmarble.com/{게임['게임코드']}",
    }
    통과, 버림, 읽은글 = [], [], 0
    본글 = set()
    for 판 in 판들:
        if 판["쓰기권한"] < 운영자전용_쓰기권한:
            continue  # 이용자 게시판은 글을 받아 오지도 않는다 (검문에서도 한 번 더 막는다)
        for 요약 in 넷마블.글목록(게임["게임코드"], 게임["포럼"], 판["번호"]):
            if 요약.get("id") in 본글 or not _쿠폰글같다(요약):
                continue
            본글.add(요약.get("id"))
            본문 = 넷마블.글(게임["게임코드"], 게임["포럼"], 요약["id"], 판["번호"])
            읽은글 += 1
            html = 본문.get("content") or ""
            원문 = 본문글(html)
            등록 = _시각(본문.get("regDate")) or 지금
            수정 = _시각(본문.get("modDate")) or 등록
            출처 = 넷마블.글주소(게임["포럼"], 판["번호"], 요약["id"])
            글전체기간 = None
            for 쿠폰 in 쿠폰읽기(html):
                쿠폰["만료"] = 끝시각(쿠폰["기간"], 등록)
                if 쿠폰["만료"] is None:  # 표에 기간이 없으면 글 안의 「쿠폰 유효기간」 줄을 쓴다
                    if 글전체기간 is None:
                        글전체기간 = 글에서_기간찾기(원문, 등록)
                    if 글전체기간:
                        쿠폰["기간"] = 글전체기간
                        쿠폰["만료"] = 끝시각(글전체기간, 등록)
                이유 = 검문(쿠폰, 원문, 출처, 판["쓰기권한"], 지금)
                if 이유 is None and 쿠폰["만료"] is None and 수정 < 지금 - timedelta(days=기간모를때_유지일수):
                    이유 = f"기간을 못 읽었고 글이 {기간모를때_유지일수}일 넘음"
                항목 = {
                    "게임": 게임["게임코드"],
                    "코드": 쿠폰["코드"],
                    "보상": 쿠폰["보상"],
                    "기간": 쿠폰["기간"],
                    "만료": 쿠폰["만료"].isoformat() if 쿠폰["만료"] else None,
                    "출처": 출처,
                    "글제목": (본문.get("title") or 요약.get("title") or "").strip(),
                }
                if 이유:
                    버림.append({**항목, "이유": 이유})
                else:
                    통과.append(항목)
    기록.append(f"  {게임['이름']}: 글 {읽은글}개 읽음 · 통과 {len(통과)} · 버림 {len(버림)}")
    return 정보, 통과, 버림, 읽은글


def 수집(지금=None):
    지금 = 지금 or datetime.now(한국시간)
    이전 = _이전자료()
    처음본 = {(쿠폰["게임"], 쿠폰["코드"]): 쿠폰.get("처음본시각") for 쿠폰 in 이전.get("쿠폰", [])}
    기록 = _바로찍는기록()
    게임들, 쿠폰들, 버린것, 실패 = [], [], [], []
    읽은글합 = 0
    for 게임 in 넷마블.게임목록():
        try:
            정보, 통과, 버림, 읽은글 = 게임하나(게임, 지금, 기록)
        except 넷마블.서버막힘:
            raise  # 포럼 전체가 응답하지 않으면 지난 자료를 덮어쓰지 않고 멈춘다
        except Exception as 오류:  # 한 게임이 실패해도 나머지는 돈다
            실패.append(게임["게임코드"])
            기록.append(f"  {게임['이름']}: 못 읽음 ({type(오류).__name__}: {오류})")
            이전정보 = next((g for g in 이전.get("게임", []) if g["코드"] == 게임["게임코드"]), None)
            if 이전정보:
                게임들.append(이전정보)
            continue
        게임들.append(정보)
        쿠폰들 += 통과
        버린것 += 버림
        읽은글합 += 읽은글
    # 못 읽은 게임은 지난번 쿠폰 중 아직 안 끝난 것을 그대로 둔다
    for 쿠폰 in 이전.get("쿠폰", []):
        if 쿠폰["게임"] in 실패 and (쿠폰.get("만료") is None or datetime.fromisoformat(쿠폰["만료"]) > 지금):
            쿠폰들.append(쿠폰)
    # 같은 게임·같은 코드가 여러 글에 나오면 하나만
    고유 = {}
    for 쿠폰 in 쿠폰들:
        키 = (쿠폰["게임"], 쿠폰["코드"])
        if 키 not in 고유:
            쿠폰["처음본시각"] = 처음본.get(키) or 쿠폰.get("처음본시각") or 지금.isoformat(timespec="seconds")
            고유[키] = 쿠폰
    쿠폰들 = sorted(고유.values(), key=lambda c: (c["게임"], c["만료"] or "9999", c["코드"]))
    return {
        "갱신시각": 지금.isoformat(timespec="seconds"),
        "요약": {
            "게임수": len(게임들),
            "읽은글": 읽은글합,
            "쿠폰수": len(쿠폰들),
            "버린수": len(버린것),
            "못읽은게임": 실패,
        },
        "게임": 게임들,
        "쿠폰": 쿠폰들,
        "버린것": 버린것,
    }, 기록


def 저장(자료):
    os.makedirs(os.path.dirname(데이터경로), exist_ok=True)
    임시 = 데이터경로 + ".tmp"
    with open(임시, "w", encoding="utf-8") as 파일:
        json.dump(자료, 파일, ensure_ascii=False, indent=1)
    os.replace(임시, 데이터경로)


def 주():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    print("게임 쿠폰 수집을 시작합니다 (넷마블 공식 포럼)", flush=True)
    try:
        자료, 기록 = 수집()
    except Exception as 오류:
        print(f"수집 실패 — {type(오류).__name__}: {오류}")
        print("지난번 자료는 그대로 둡니다.")
        return 1
    if 자료["요약"]["게임수"] == 0:
        print("게임을 하나도 못 읽었습니다. 지난번 자료는 그대로 둡니다.")
        return 1
    저장(자료)
    요약 = 자료["요약"]
    print(f"\n끝: 게임 {요약['게임수']}개 · 글 {요약['읽은글']}개 · 쿠폰 {요약['쿠폰수']}개 올림 · {요약['버린수']}개 버림")
    print(f"저장: {데이터경로}")
    return 0
