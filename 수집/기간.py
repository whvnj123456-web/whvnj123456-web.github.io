"""쿠폰 기간 문구에서 끝나는 시각을 읽는다. 시각은 한국 시간(UTC+9)이다.

예) "9월 24일(목) 18:00 ~ 9월 26일(토) 17:59"  -> 9월 26일 17:59
    "8월 6일(목) 점검 후 ~ 9월 2일(수) 23:59"    -> 9월 2일 23:59
    "11월 12일(목) 점검 전까지"                  -> 11월 12일 00:00  [임의] 점검 시각을 몰라 일찍 내린다
    "별도 공지 시까지"                           -> None (못 읽음)
"""
import re
from datetime import datetime, timedelta, timezone

한국시간 = timezone(timedelta(hours=9))

_한국식 = re.compile(r"(?:(\d{4})\s*년\s*)?(\d{1,2})\s*월\s*(\d{1,2})\s*일")
_점식 = re.compile(r"(\d{4})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})")
# 「~ 11/25(목) 23:59」. 분수(1/2)와 섞이지 않게 뒤에 요일·시각·까지가 올 때만 날짜로 본다
_빗금식 = re.compile(r"(?<![\d/.])(\d{1,2})\s*/\s*(\d{1,2})(?![\d/])(?=\s*\(|\s+\d{1,2}\s*[:시]|\s*까지|\s*$)")
# 「23:59」 · 「23시 59분」 · 「23시」
_시각 = re.compile(r"^\s*(?:\([^)]*\))?\.?\s*(오전|오후)?\s*(\d{1,2})\s*(?::\s*(\d{2})|시(?:\s*(\d{1,2})\s*분)?)")
# 표에 기간 칸이 없을 때, 글 안에서 쿠폰 기간을 적은 줄
_기간머리 = re.compile(r"(유효|사용|입력|등록)\s*(기간|기한)")


def 끝시각(기간문구, 기준시각):
    """기간문구 의 마지막 날짜를 끝으로 본다. 연도가 없으면 기준시각(글 쓴 때)으로 정한다."""
    if not 기간문구:
        return None
    뒤쪽 = 기간문구.split("~")[-1]
    날짜들 = _날짜들(뒤쪽) or _날짜들(기간문구)
    if not 날짜들:
        return None
    연, 월, 일, 끝위치, 원글 = 날짜들[-1]
    if not (1 <= 월 <= 12 and 1 <= 일 <= 31):
        return None
    나머지 = 원글[끝위치:]
    시각 = _시각.match(나머지)
    if 시각:
        시, 분 = int(시각.group(2)), int(시각.group(3) or 시각.group(4) or 0)
        if 시각.group(1) == "오후" and 시 < 12:
            시 += 12
    elif "점검" in 나머지[:12]:
        시, 분 = 0, 0
    else:
        시, 분 = 23, 59
    if 연 is None:
        연 = 기준시각.year
        try:
            후보 = datetime(연, 월, 일, 시, 분, tzinfo=한국시간)
        except ValueError:
            return None
        if 후보 < 기준시각 - timedelta(days=60):  # 12월 글에 적힌 「1월 5일」은 다음 해다
            연 += 1
    try:
        return datetime(연, 월, 일, min(시, 23), min(분, 59), tzinfo=한국시간)
    except ValueError:
        return None


def _날짜들(글):
    나온 = []
    for 맞음 in _한국식.finditer(글):
        연 = int(맞음.group(1)) if 맞음.group(1) else None
        나온.append((맞음.start(), 연, int(맞음.group(2)), int(맞음.group(3)), 맞음.end()))
    for 맞음 in _점식.finditer(글):
        나온.append((맞음.start(), int(맞음.group(1)), int(맞음.group(2)), int(맞음.group(3)), 맞음.end()))
    for 맞음 in _빗금식.finditer(글):
        if not any(시작 <= 맞음.start() < 끝 for 시작, _, _, _, 끝 in 나온):
            나온.append((맞음.start(), None, int(맞음.group(1)), int(맞음.group(2)), 맞음.end()))
    나온.sort()
    return [(연, 월, 일, 끝, 글) for _, 연, 월, 일, 끝 in 나온]


def 글에서_기간찾기(원문글, 기준시각):
    """표에 기간이 없을 때 글 안의 「쿠폰 유효기간」 줄(과 그다음 줄)을 기간으로 쓴다. 못 찾으면 ""."""
    줄들 = [줄.strip() for 줄 in 원문글.split("\n") if 줄.strip()]
    for i, 줄 in enumerate(줄들):
        if not _기간머리.search(줄) or "이벤트" in 줄:
            continue
        for 후보 in (줄, 줄 + " " + (줄들[i + 1] if i + 1 < len(줄들) else "")):
            if 끝시각(후보, 기준시각) is not None:
                return re.sub(r"\s+", " ", 후보)[:80]
    return ""
