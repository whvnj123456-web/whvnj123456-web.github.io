"""앱 아이콘(PNG)을 만든다. 게임 로고는 쓰지 않는다 — 보라색 바탕에 흰 쿠폰 한 장.

추가 라이브러리 없이 파이썬만으로 그린다. 실행: python 도구/아이콘만들기.py
"""
import os
import struct
import zlib

바탕 = (67, 56, 202)
쿠폰 = (255, 255, 255)
점선 = (67, 56, 202)


def 그리기(크기):
    s = 크기 / 512
    가로, 세로 = 300 * s, 180 * s  # 쿠폰 크기
    왼, 위 = (크기 - 가로) / 2, (크기 - 세로) / 2
    홈반지름 = 30 * s
    점선x = 왼 + 가로 * 0.68
    줄들 = []
    for y in range(크기):
        줄 = bytearray([0])
        for x in range(크기):
            색 = 바탕
            cx, cy = x + 0.5, y + 0.5
            if 왼 <= cx <= 왼 + 가로 and 위 <= cy <= 위 + 세로:
                색 = 쿠폰
                # 양옆 반원 홈
                for 홈x in (왼, 왼 + 가로):
                    if (cx - 홈x) ** 2 + (cy - (위 + 세로 / 2)) ** 2 <= 홈반지름 ** 2:
                        색 = 바탕
                # 위·아래 반원 홈(절취선 자리)
                for 홈y in (위, 위 + 세로):
                    if (cx - 점선x) ** 2 + (cy - 홈y) ** 2 <= (홈반지름 * 0.6) ** 2:
                        색 = 바탕
                # 절취선
                if 색 == 쿠폰 and abs(cx - 점선x) <= 5 * s and int((cy - 위) / (18 * s)) % 2 == 0 and 위 + 26 * s < cy < 위 + 세로 - 26 * s:
                    색 = 점선
                # 왼쪽 「%」 대신 굵은 줄 세 개
                for i, 길이 in enumerate((0.42, 0.30, 0.36)):
                    줄위 = 위 + 세로 * (0.30 + i * 0.17)
                    if 왼 + 가로 * 0.12 <= cx <= 왼 + 가로 * (0.12 + 길이) and 줄위 <= cy <= 줄위 + 16 * s:
                        색 = 점선
            줄.extend(색)
        줄들.append(bytes(줄))
    return b"".join(줄들)


def png(크기, 경로):
    날것 = 그리기(크기)

    def 덩이(종류, 자료):
        return struct.pack(">I", len(자료)) + 종류 + 자료 + struct.pack(">I", zlib.crc32(종류 + 자료) & 0xFFFFFFFF)

    with open(경로, "wb") as 파일:
        파일.write(b"\x89PNG\r\n\x1a\n")
        파일.write(덩이(b"IHDR", struct.pack(">IIBBBBB", 크기, 크기, 8, 2, 0, 0, 0)))
        파일.write(덩이(b"IDAT", zlib.compress(날것, 9)))
        파일.write(덩이(b"IEND", b""))


if __name__ == "__main__":
    폴더 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "icons")
    os.makedirs(폴더, exist_ok=True)
    for 크기 in (192, 512):
        경로 = os.path.join(폴더, f"icon-{크기}.png")
        png(크기, 경로)
        print("만듦:", 경로)
