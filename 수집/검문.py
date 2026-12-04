"""사람이 확인하지 않는 대신, 올리기 전에 기계가 막는 검문.

하나라도 걸리면 그 쿠폰은 앱에 올라가지 않고 coupons.json 의 「버린것」 에 이유와 함께 남는다.
"""
import re

from .표읽기 import 코드형식

# 게임사 공식 주소만 받는다. 남의 쿠폰 사이트나 이용자 글은 출처가 될 수 없다.
허용출처 = ("https://forum.netmarble.com/",)

# 일반 이용자도 글을 쓸 수 있는 게시판은 쓰기 권한이 10 이다. 운영자 전용은 98·99 다.
운영자전용_쓰기권한 = 98


def 검문(쿠폰, 원문글, 출처, 게시판쓰기권한, 지금):
    """통과하면 None, 걸리면 이유(글)를 돌려준다."""
    코드 = 쿠폰["코드"]
    if not 코드형식.fullmatch(코드) or not re.search(r"[A-Za-z]", 코드):
        return "코드 모양이 아님"
    if not re.search(rf"(?<![A-Za-z0-9]){re.escape(코드)}(?![A-Za-z0-9])", 원문글):
        return "원문에 그대로 없음"
    if not 출처.startswith(허용출처):
        return "허용 안 된 출처"
    if 게시판쓰기권한 < 운영자전용_쓰기권한:
        return "이용자도 쓰는 게시판"
    만료 = 쿠폰.get("만료")
    if 만료 is not None and 만료 <= 지금:
        return "만료됨"
    return None
