"""공식 글 HTML 에서 쿠폰을 읽는다.

넷마블 공식 글은 쿠폰을 「쿠폰 번호 | 보상 | 유효기간」 표로 쓴다.
기간 칸은 여러 줄을 합쳐(rowspan) 한 번만 쓰는 일이 많아서, 합친 칸을 펼쳐서 읽는다.
표가 아니라 본문에 「쿠폰 번호 : ABCD1234」 처럼 쓴 것도 읽는다.
"""
import html
import re
from html.parser import HTMLParser

코드형식 = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{3,29}")
_머리_코드 = re.compile(r"(쿠폰|리딤|교환|기프트)\s*(번호|코드)|^코드$|coupon\s*code|redeem\s*code", re.I)
_머리_보상 = re.compile(r"보상|구성|아이템|지급")
_머리_기간 = re.compile(r"기간|기한|유효|사용\s*가능|만료")
_글속_코드 = re.compile(
    r"(?:쿠폰|리딤|교환|기프트)\s*(?:번호|코드)\s*[:：]\s*[\[【「『\"']?([A-Za-z0-9][A-Za-z0-9_-]{3,29})"
)


def _정수(값):
    try:
        return max(1, int(값))
    except (TypeError, ValueError):
        return 1


class _표수집기(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.표들 = []
        self._표스택 = []  # 표마다 줄 목록. 줄은 (글, 줄합침, 칸합침) 목록
        self._칸스택 = []

    def handle_starttag(self, tag, attrs):
        속성 = dict(attrs)
        if tag == "table":
            self._표스택.append([])
        elif tag == "tr" and self._표스택:
            self._표스택[-1].append([])
        elif tag in ("td", "th") and self._표스택:
            if not self._표스택[-1]:
                self._표스택[-1].append([])
            self._칸스택.append({"글": [], "줄": _정수(속성.get("rowspan")), "칸": _정수(속성.get("colspan"))})
        elif tag in ("br", "p", "div", "li") and self._칸스택:
            self._칸스택[-1]["글"].append("\n")

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._칸스택 and self._표스택:
            칸 = self._칸스택.pop()
            글 = re.sub(r"[ \t ]+", " ", "".join(칸["글"]))
            글 = "\n".join(줄.strip() for 줄 in 글.split("\n") if 줄.strip())
            self._표스택[-1][-1].append((글, 칸["줄"], 칸["칸"]))
        elif tag == "table" and self._표스택:
            self.표들.append(_펼치기(self._표스택.pop()))

    def handle_data(self, data):
        if self._칸스택:
            self._칸스택[-1]["글"].append(data)


def _펼치기(줄들):
    """합친 칸을 펼쳐 모든 줄이 같은 칸 수를 갖게 한다."""
    격자 = []
    남은 = {}  # 열 번호 -> [글, 남은 줄 수]
    for 줄 in 줄들:
        나온 = []
        열 = 0
        칸들 = iter(줄)
        칸 = next(칸들, None)
        while 칸 is not None or any(c >= 열 for c in 남은):
            if 열 in 남은:
                글, 남은줄 = 남은[열]
                나온.append(글)
                if 남은줄 <= 1:
                    del 남은[열]
                else:
                    남은[열] = [글, 남은줄 - 1]
                열 += 1
                continue
            if 칸 is None:
                나온.append("")
                열 += 1
                continue
            글, 줄합침, 칸합침 = 칸
            for _ in range(칸합침):
                나온.append(글)
                if 줄합침 > 1:
                    남은[열] = [글, 줄합침 - 1]
                열 += 1
            칸 = next(칸들, None)
        격자.append(나온)
    return 격자


def 본문글(본문html):
    """태그를 걷어 낸 본문. 「원문에 그대로 있나」 검문이 이 글을 본다."""
    글 = re.sub(r"<(br|/p|/tr|/td|/th|/div|/li)[^>]*>", "\n", 본문html, flags=re.I)
    글 = re.sub(r"<[^>]+>", " ", 글)
    return html.unescape(글)


def _머리찾기(줄):
    코드열 = 보상열 = 기간열 = None
    for i, 칸 in enumerate(줄):
        if 코드열 is None and _머리_코드.search(칸):
            코드열 = i
        elif 보상열 is None and _머리_보상.search(칸):
            보상열 = i
        elif 기간열 is None and _머리_기간.search(칸):
            기간열 = i
    return 코드열, 보상열, 기간열


def 쿠폰읽기(본문html):
    """[{코드, 보상, 기간}] — 기간은 원문 문구 그대로다(해석은 기간.py)."""
    수집기 = _표수집기()
    수집기.feed(본문html)
    수집기.close()
    나온 = []
    본 = set()
    for 격자 in 수집기.표들:
        머리 = None
        for i, 줄 in enumerate(격자):
            코드열, 보상열, 기간열 = _머리찾기(줄)
            if 코드열 is not None:
                머리 = (i, 코드열, 보상열, 기간열)
                break
        if 머리 is None:
            continue
        시작, 코드열, 보상열, 기간열 = 머리
        for 줄 in 격자[시작 + 1:]:
            if 코드열 >= len(줄):
                continue
            if _머리찾기(줄)[0] is not None:  # 표 중간에 머리줄이 또 나오는 경우
                continue
            for 후보 in 줄[코드열].split("\n"):
                후보 = 후보.strip()
                if not 코드형식.fullmatch(후보) or not re.search(r"[A-Za-z]", 후보) or 후보 in 본:
                    continue
                본.add(후보)
                보상 = 줄[보상열] if 보상열 is not None and 보상열 < len(줄) else ""
                기간 = 줄[기간열] if 기간열 is not None and 기간열 < len(줄) else ""
                나온.append({"코드": 후보, "보상": 보상.replace("\n", ", "), "기간": 기간.replace("\n", " ")})
    for 맞음 in _글속_코드.finditer(본문글(본문html)):
        후보 = 맞음.group(1)
        if 후보 not in 본 and re.search(r"[A-Za-z]", 후보):
            본.add(후보)
            나온.append({"코드": 후보, "보상": "", "기간": ""})
    return 나온
