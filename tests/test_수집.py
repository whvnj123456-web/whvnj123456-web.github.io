"""수집기 시험. 실행: `시험.bat` 더블클릭 (또는 python -m unittest discover -s tests)

시험용 HTML 은 넷마블 공식 글의 표 구조를 흉내 낸 것이고, 쿠폰 코드는 지어낸 값이다.
"""
import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from 수집.검문 import 검문  # noqa: E402
from 수집.기간 import 글에서_기간찾기, 끝시각, 한국시간  # noqa: E402
from 수집.표읽기 import 본문글, 쿠폰읽기  # noqa: E402

출처 = "https://forum.netmarble.com/sena_rebirth/view/15/1"

# 기간 칸 하나를 세 줄이 같이 쓰는 표 (rowspan)
합친표 = """
<p>📍 쿠폰 보상</p>
<table class="Table"><tbody>
 <tr><td><p>쿠폰 번호</p></td><td><p>보상</p></td><td><p>쿠폰 유효기간 (UTC+9)</p></td></tr>
 <tr><td><p>TESTALPHA01</p></td><td><p>골드 x1,000</p></td>
     <td rowspan="3"><p>8월 6일(목) 점검 후 </p><p>~ 9월 2일(수) 23:59</p></td></tr>
 <tr><td><p>TESTBETA02</p></td><td>열쇠 상자 x5</td></tr>
 <tr><td>TESTGAMMA03</td><td><p>소환권 x10</p><p>골드 x5</p></td></tr>
</tbody></table>
"""

# 지금은 쿠폰이 없는 「쿠폰 모아보기」 글 (칸에 - 만 있다)
빈표 = """
<table><tr><td>쿠폰 코드</td><td>보상</td><td>유효기간 (UTC+9)</td><td>게시글</td></tr>
<tr><td>-</td><td>-</td><td>-</td><td>-</td></tr></table>
"""

# 날마다 하나씩 공개되는 표 (기간이 줄마다 다르다)
날마다표 = """
<table><tr><td>쿠폰 번호</td><td>보상</td><td>쿠폰 사용 가능 기간 (UTC+9)</td></tr>
<tr><td>TESTMOON01</td><td>열쇠 상자 x5</td><td>9월 24일(목) 18:00 ~ 9월 26일(토) 17:59</td></tr>
<tr><td>TESTMOON02</td><td>열쇠 상자&nbsp;x5</td><td>9월 25일(금) 18:00 ~ 9월 27일(일) 17:59</td></tr>
</table>
"""

본문쿠폰 = "<p>이벤트 기간 동안 아래 쿠폰을 입력해 주세요.</p><p>쿠폰 번호 : TESTINLINE9</p>"


def 시각(연, 월, 일, 시=0, 분=0):
    return datetime(연, 월, 일, 시, 분, tzinfo=한국시간)


class 표읽기시험(unittest.TestCase):
    def test_합친칸을_펼쳐서_세_줄_모두_기간을_받는다(self):
        나온 = 쿠폰읽기(합친표)
        self.assertEqual([c["코드"] for c in 나온], ["TESTALPHA01", "TESTBETA02", "TESTGAMMA03"])
        for 쿠폰 in 나온:
            self.assertIn("9월 2일(수) 23:59", 쿠폰["기간"])
        self.assertEqual(나온[2]["보상"], "소환권 x10, 골드 x5")

    def test_빈_표는_쿠폰이_없다(self):
        self.assertEqual(쿠폰읽기(빈표), [])

    def test_줄마다_기간이_다른_표(self):
        나온 = 쿠폰읽기(날마다표)
        self.assertEqual(len(나온), 2)
        self.assertEqual(나온[1]["보상"], "열쇠 상자 x5")

    def test_표가_아닌_본문에_적은_쿠폰(self):
        self.assertEqual([c["코드"] for c in 쿠폰읽기(본문쿠폰)], ["TESTINLINE9"])


class 기간시험(unittest.TestCase):
    def test_물결표_뒤의_날짜가_끝이다(self):
        self.assertEqual(끝시각("9월 24일(목) 18:00 ~ 9월 26일(토) 17:59", 시각(2026, 9, 24)), 시각(2026, 9, 26, 17, 59))

    def test_점검후_시작하는_기간(self):
        self.assertEqual(끝시각("8월 6일(목) 점검 후 ~ 9월 2일(수) 23:59", 시각(2026, 8, 5)), 시각(2026, 9, 2, 23, 59))

    def test_점검_전까지는_그날_0시로_일찍_내린다(self):
        self.assertEqual(끝시각("11월 12일(목) 점검 전까지", 시각(2026, 10, 1)), 시각(2026, 11, 12, 0, 0))

    def test_시각이_없으면_그날_끝까지(self):
        self.assertEqual(끝시각("~ 2026년 12월 31일", 시각(2026, 12, 1)), 시각(2026, 12, 31, 23, 59))

    def test_12월_글의_1월은_다음_해(self):
        self.assertEqual(끝시각("~ 1월 5일(월) 23:59", 시각(2026, 12, 20)), 시각(2027, 1, 5, 23, 59))

    def test_시분을_한글로_쓴_기간(self):
        self.assertEqual(끝시각("~2027년 1월 28일(목) 23시 59분까지", 시각(2026, 6, 1)), 시각(2027, 1, 28, 23, 59))

    def test_빗금_날짜(self):
        self.assertEqual(끝시각("~ 11/25(목) 23:59", 시각(2026, 11, 1)), 시각(2026, 11, 25, 23, 59))
        self.assertIsNone(끝시각("확률 1/2 이벤트", 시각(2026, 11, 1)))

    def test_표에_기간이_없으면_글의_유효기간_줄을_쓴다(self):
        원문 = "놓친 선물 없이 챙기세요\n✅ 쿠폰 유효기간\n- 12월 23일(수) 업데이트 점검 전까지\n감사합니다"
        문구 = 글에서_기간찾기(원문, 시각(2026, 11, 30))
        self.assertEqual(끝시각(문구, 시각(2026, 11, 30)), 시각(2026, 12, 23, 0, 0))

    def test_이벤트_기간은_쿠폰_기간으로_쓰지_않는다(self):
        self.assertEqual(글에서_기간찾기("이벤트 기간: 12월 1일 ~ 12월 31일", 시각(2026, 11, 30)), "")

    def test_날짜가_없으면_못_읽는다(self):
        self.assertIsNone(끝시각("별도 공지 시까지", 시각(2026, 12, 1)))
        self.assertIsNone(끝시각("1.5주년 기념", 시각(2026, 12, 1)))


class 검문시험(unittest.TestCase):
    지금 = 시각(2026, 9, 1)

    def 통과(self, 코드, 원문=None, 출처=출처, 권한=99, 만료=None):
        원문 = 본문글(합친표) if 원문 is None else 원문
        return 검문({"코드": 코드, "만료": 만료}, 원문, 출처, 권한, self.지금)

    def test_정상_쿠폰은_통과(self):
        self.assertIsNone(self.통과("TESTALPHA01", 만료=시각(2026, 9, 2, 23, 59)))

    def test_원문에_없는_코드는_막는다(self):
        self.assertEqual(self.통과("MADEUP1234"), "원문에 그대로 없음")

    def test_원문의_일부만_맞는_코드도_막는다(self):
        self.assertEqual(self.통과("TESTALPHA"), "원문에 그대로 없음")

    def test_공식이_아닌_출처는_막는다(self):
        self.assertEqual(self.통과("TESTALPHA01", 출처="https://example.com/a"), "허용 안 된 출처")

    def test_이용자_게시판은_막는다(self):
        self.assertEqual(self.통과("TESTALPHA01", 권한=10), "이용자도 쓰는 게시판")

    def test_끝난_쿠폰은_막는다(self):
        self.assertEqual(self.통과("TESTALPHA01", 만료=시각(2026, 8, 31)), "만료됨")


if __name__ == "__main__":
    unittest.main()
