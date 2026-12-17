"""H001 「겨울에 집에만 계시면 더 넘어집니다」 롱폼 1차판 렌더.

재료: 문장별 음성 assets/voice/h001/ (h001_tts.py), 캐릭터 기준 그림, 일자로 서기 발 그림(h001_feet_ladder.py),
채널 색 카드(이 파일에서 그림). Flow 장면이 생기면 SCENES 표에서 그 문장 구간만 바꿔 넣는다.
화면: 1920x1080 30fps, 큰 자막(글자 62px, 화면 높이 7% 이상 줄 높이), 운동 구간 안전 문구 고정.
실행: python3 h001_fall.py            → output/h001_fall_long.mp4
      python3 h001_fall.py --still 33 → output/_still_33.png (문장 33 가운데 화면)
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import h001_feet_ladder as FEET  # noqa: E402
import h001_tts as TTS  # noqa: E402

W, H, FPS = 1920, 1080, 30
CREAM, GREEN, YELLOW, INK, RED = (255, 248, 231), (31, 107, 79), (255, 212, 0), (34, 34, 34), (230, 0, 18)
LGREEN, WHITE, NAVY = (221, 235, 227), (255, 255, 255), (28, 42, 74)
VOICE_DIR = os.path.join(HERE, "assets", "voice", "h001")
OUT = os.path.join(HERE, "output")
BHS = os.path.join(HERE, "assets", "fonts", "BlackHanSans-Regular.ttf")
PX = os.path.join(ROOT, "assets", "fonts", "Pretendard-ExtraBold.ttf")
PB = os.path.join(ROOT, "assets", "fonts", "Pretendard-Bold.ttf")
PK = os.path.join(ROOT, "assets", "fonts", "Pretendard-Black.ttf")

SAFETY = "의자 등받이·싱크대를 바로 앞에 두고 하세요 · 어지럽거나 최근 넘어지셨다면 혼자 하지 마세요"
CONTENT_H = 850          # 위쪽 그림 자리 (아래는 자막·안전 띠)
SUB_Y0 = 862             # 자막 상자 위
GAP_LINE, GAP_BLOCK, GAP_COUNT = 0.45, 1.0, 0.7

_F = {}


def F(path, size):
    k = (path, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(path, size)
    return _F[k]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def pop(x):
    """0→1 살짝 튀어나오는 등장 (0.35초 기준 진행도)."""
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3 * (1 - 2.2 * x * (1 - x))


# ───────────────────────── 재료 그림 ─────────────────────────

def cutout(src, dst):
    """크림색 바탕 캐릭터 그림에서 바탕을 지운다.
    2026-12-16: 가장자리 채우기는 다리 사이(닫힌 틈)와 발밑 그림자를 남겨서,
    바탕 색 자체(밝고 따뜻한 크림·그 그림자)를 골라 지우는 방식으로 바꿈.
    몸 안 작은 구멍은 메우고 다리 사이 같은 큰 틈은 비움."""
    if os.path.exists(dst):
        return Image.open(dst).convert("RGBA")
    import cv2
    a = np.array(Image.open(src).convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bright = (r + g + b) / 3
    warm = (r + g) / 2 - b
    bgl = (bright > 150) & (warm > 9) & (warm < 48) & ((r - b) < 50) & (np.abs(r - g) < 22)
    fg = cv2.morphologyEx((~bgl).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    m = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    h, w = m.shape
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1 - m)
    for i in range(1, n2):
        x, y, ww, hh, ar = st2[i]
        if not (x == 0 or y == 0 or x + ww == w or y + hh == h) and ar < 1500:
            m[lab2 == i] = 1
    alpha = np.clip((cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8) - 0.15) / 0.7, 0, 1)
    out = Image.fromarray(np.dstack([a.astype(np.uint8), (alpha * 255).astype(np.uint8)]))
    out = out.crop(out.getbbox())
    out.save(dst)
    return out


CHAR = None
ROOM = None
FEET_CACHE = {}


def assets():
    global CHAR, ROOM
    if CHAR is None:
        CHAR = cutout(os.path.join(HERE, "assets", "character", "trainer_ref_front.png"),
                      os.path.join(HERE, "assets", "character", "trainer_front_cut.png"))
        r = Image.open(os.path.join(HERE, "assets", "character", "h001_f3_start.png")).convert("RGB")
        ROOM = r.crop((0, 0, 1240, 698)).resize((W, int(W * 698 / 1240)), Image.LANCZOS)  # 오른쪽 아래 생성 표시 잘라 냄


def char_img(height):
    assets()
    k = ("char", height)
    if k not in FEET_CACHE:
        FEET_CACHE[k] = CHAR.resize((int(CHAR.width * height / CHAR.height), height), Image.LANCZOS)
    return FEET_CACHE[k]


def feet_layer(stage):
    """발 그림 단계(0·1·2) 화면: 아래 띠와 초시계 자리를 지우고 그림 자리에 맞게 줄인다."""
    if stage in FEET_CACHE:
        return FEET_CACHE[stage]
    t = {0: 2.0, 1: 7.0, 2: 9.6}[stage]
    im = FEET.draw_frame(t)
    d = ImageDraw.Draw(im)
    d.rectangle([1060, 690, 1920, 1080], fill=CREAM)
    d.rectangle([0, H - 100, W, H], fill=CREAM)
    s = CONTENT_H / H
    im = im.resize((int(W * s), CONTENT_H), Image.LANCZOS)
    FEET_CACHE[stage] = im
    return im


# ───────────────────────── 그리기 도구 ─────────────────────────

def canvas(color=CREAM):
    return Image.new("RGB", (W, H), color)


def text_c(d, xy, s, font, fill=INK, anchor="mm", stroke=0, sfill=WHITE):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)


def card(d, box, fill=WHITE, outline=GREEN, r=36, width=6):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def title_bar(d, s, sub=None):
    d.rounded_rectangle([60, 40, 60 + 30 + int(F(BHS, 70).getlength(s)) + 30, 140], 26, fill=GREEN)
    text_c(d, (90, 90), s, F(BHS, 70), fill=WHITE, anchor="lm")
    if sub:
        text_c(d, (60, 172), sub, F(PB, 34), fill=(90, 90, 90), anchor="lm")


def source(d, s, y=812):
    text_c(d, (W // 2, y), s, F(PB, 30), fill=(110, 110, 110))


def paste_char(im, x, y_bottom, height, alpha=1.0):
    c = char_img(height)
    if alpha < 1:
        c = c.copy()
        c.putalpha(c.getchannel("A").point(lambda v: int(v * alpha)))
    im.paste(c, (int(x - c.width / 2), int(y_bottom - c.height)), c)


def snow(d, t, box, n=60, seed=3, color=WHITE):
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    for _ in range(n):
        sx, sp, r, ph = rnd.uniform(x0, x1), rnd.uniform(40, 90), rnd.uniform(4, 10), rnd.uniform(0, 1000)
        y = y0 + ((ph + t * sp) % (y1 - y0))
        x = sx + 18 * math.sin((ph + t) * 0.9)
        if x0 < x < x1:
            d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def big_number(d, s, y, color=RED, size=260):
    text_c(d, (W // 2, y), s, F(BHS, size), fill=color)


def calendar(d, box, filled=0, mark=None, today=None, t=0.0):
    """벽 달력: 4주 칸, filled개까지 숫자 동그라미, today 칸은 노랑."""
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 24, fill=WHITE, outline=INK, width=5)
    d.rectangle([x0, y0, x1, y0 + 90], fill=RED)
    text_c(d, ((x0 + x1) // 2, y0 + 45), "달력 · 오늘의 초", F(BHS, 52), fill=WHITE)
    cw, ch = (x1 - x0 - 40) / 7, (y1 - y0 - 130) / 4
    for i in range(28):
        cx = x0 + 20 + (i % 7) * cw
        cy = y0 + 110 + (i // 7) * ch
        fill = YELLOW if today == i else None
        d.rectangle([cx + 4, cy + 4, cx + cw - 4, cy + ch - 4], fill=fill, outline=(200, 200, 200), width=2)
        if i < filled and mark:
            v = mark(i) if callable(mark) else mark
            text_c(d, (cx + cw / 2, cy + ch / 2), str(v), F(BHS, int(ch * 0.55)), fill=GREEN)


# ───────────────────────── 장면 ─────────────────────────
# 각 장면: f(im, d, t, info) — t = 장면 시작부터 초, info = {"line": 문장 번호, "lt": 문장 안 초, "meta": 음성 정보}

def sc_hook(im, d, t, info):
    no = info["line"]
    # 창문과 눈
    d.rectangle([0, 0, W, CONTENT_H], fill=(214, 228, 240))
    d.rounded_rectangle([110, 80, 900, 760], 20, fill=(150, 175, 205), outline=(120, 90, 60), width=26)
    snow(d, t, (130, 100, 880, 740), n=70)
    d.line([505, 80, 505, 760], fill=(120, 90, 60), width=20)
    d.line([110, 420, 900, 420], fill=(120, 90, 60), width=20)
    d.rectangle([110, 700, 900, 760], fill=WHITE)
    # 텔레비전
    d.rounded_rectangle([1030, 180, 1810, 640], 26, fill=(30, 30, 34))
    d.rectangle([1060, 210, 1780, 610], fill=(40, 60, 95))
    d.rectangle([1060, 470, 1780, 610], fill=RED)
    text_c(d, (1420, 540), "빙판길 낙상 주의", F(BHS, 76), fill=WHITE)
    text_c(d, (1420, 330), "뉴스", F(BHS, 64), fill=(200, 215, 235))
    d.rectangle([1380, 640, 1460, 700], fill=(60, 60, 60))
    d.rectangle([1280, 700, 1560, 720], fill=(60, 60, 60))
    if no in ("2",):
        card(d, [1000, 730, 1840, 830], fill=WHITE, outline=INK, width=4)
        text_c(d, (1420, 780), "\"봄까지 집에 있어야겠다\"", F(PX, 50))
    if no in ("3", "4"):
        k = pop((info["lt"]) / 0.4)
        d.rounded_rectangle([200, 300, 1720, 560], 40, fill=YELLOW, outline=INK, width=8)
        text_c(d, (960, 395), "겨울에 집에만 계시면", F(BHS, int(84 * k + 1)), fill=INK)
        text_c(d, (960, 490), "더 넘어질 수 있습니다", F(BHS, int(96 * k + 1)), fill=RED)


def sc_cdc(im, d, t, info):
    title_bar(d, "누가 한 말일까요?")
    card(d, [260, 240, 1660, 700])
    text_c(d, (960, 380), "미국 질병통제예방센터", F(BHS, 96), fill=GREEN)
    text_c(d, (960, 490), "(CDC)", F(BHS, 72), fill=INK)
    text_c(d, (960, 600), "어르신 넘어짐 예방 자료 (STEADI)", F(PX, 46), fill=(90, 90, 90))


def sc_promise(im, d, t, info):
    no = info["line"]
    paste_char(im, 1560, 840, 800)
    title_bar(d, "오늘 끝까지 보시면")
    items = [("1", "의자 하나로 10초, 내 균형 재기"), ("2", "숫자를 늘리는 쉬운 운동 두 가지")]
    for i, (n, s) in enumerate(items):
        y = 260 + i * 190
        show = no in ("6", "7", "8") and (i == 0 or no in ("7", "8"))
        if not show:
            continue
        card(d, [90, y, 1220, y + 150])
        d.ellipse([120, y + 25, 220, y + 125], fill=YELLOW)
        text_c(d, (170, y + 75), n, F(BHS, 64))
        text_c(d, (260, y + 75), s, F(PX, 56), anchor="lm")
    if no == "8":
        d.rounded_rectangle([90, 660, 1220, 790], 30, fill=GREEN)
        text_c(d, (655, 725), "의자 하나, 가까이 두고 보세요", F(BHS, 64), fill=YELLOW)


def story_frame(d, label="순옥 씨 이야기 · 가상 인물"):
    d.rounded_rectangle([40, 30, 40 + int(F(PX, 40).getlength(label)) + 60, 100], 30, fill=GREEN)
    text_c(d, (70, 65), label, F(PX, 40), fill=WHITE, anchor="lm")


def sc_story(im, d, t, info):
    no = int(info["line"].split("-")[0])
    lt = info["lt"]
    if no <= 11:
        d.rectangle([0, 0, W, CONTENT_H], fill=(214, 228, 240))
        # 아파트와 눈
        for i, x in enumerate(range(180, 1800, 330)):
            hgt = 380 + (i % 3) * 90
            d.rectangle([x, CONTENT_H - hgt, x + 250, CONTENT_H], fill=(236, 230, 220), outline=(180, 170, 160), width=4)
            for yy in range(CONTENT_H - hgt + 40, CONTENT_H - 60, 80):
                for xx in (x + 30, x + 140):
                    d.rectangle([xx, yy, xx + 80, yy + 45], fill=(255, 236, 170))
        d.rectangle([0, CONTENT_H - 70, W, CONTENT_H], fill=WHITE)
        snow(d, t, (0, 0, W, CONTENT_H - 70), n=110, seed=7)
        if no == 9:
            card(d, [560, 300, 1360, 560], outline=INK)
            text_c(d, (960, 390), "순옥 씨, 일흔세 살", F(BHS, 76), fill=GREEN)
            text_c(d, (960, 490), "(이 영상을 위해 만든 이야기)", F(PX, 44), fill=(90, 90, 90))
        if no == 10:
            card(d, [640, 330, 1280, 500], outline=INK)
            text_c(d, (960, 415), "작년 12월, 첫눈", F(BHS, 76), fill=INK)
        if no == 11:
            card(d, [560, 330, 1360, 500], outline=INK)
            text_c(d, (960, 415), "사각사각…", F(BHS, 80), fill=GREEN)
    elif no <= 13:
        d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
        d.rounded_rectangle([260, 150, 620, 800], 50, fill=INK)
        d.rounded_rectangle([285, 220, 595, 720], 16, fill=(120, 180, 160))
        text_c(d, (440, 330), "딸", F(BHS, 90), fill=WHITE)
        text_c(d, (440, 450), "통화 중", F(PX, 44), fill=WHITE)
        r = 18 + 6 * math.sin(t * 6)
        d.ellipse([440 - r, 600 - r, 440 + r, 600 + r], fill=RED)
        card(d, [760, 200, 1780, 560], outline=INK)
        text_c(d, (1270, 300), "\"엄마, 미끄러우니까", F(BHS, 70))
        text_c(d, (1270, 400), "봄까지는 나가지 마\"", F(BHS, 70), fill=RED)
        if no == 13:
            d.rounded_rectangle([760, 620, 1780, 760], 30, fill=YELLOW)
            text_c(d, (1270, 690), "고마운 말… 그래서 정말 안 나갔어요", F(PX, 50))
    elif no <= 15:
        d.rectangle([0, 0, W, CONTENT_H], fill=(246, 232, 208))
        d.rectangle([0, 640, W, CONTENT_H], fill=(205, 170, 130))
        # 소파
        d.rounded_rectangle([160, 420, 1000, 700], 60, fill=(170, 120, 90))
        d.rounded_rectangle([200, 350, 960, 520], 50, fill=(190, 140, 105))
        # 귤 바구니
        d.ellipse([1080, 560, 1360, 660], fill=(160, 120, 70))
        for i, (x, y) in enumerate([(1130, 560), (1200, 540), (1270, 560), (1165, 515), (1235, 515)]):
            d.ellipse([x - 38, y - 38, x + 38, y + 38], fill=(255, 150, 30), outline=(220, 110, 10), width=3)
        # 텔레비전
        d.rounded_rectangle([1420, 200, 1840, 470], 20, fill=(30, 30, 34))
        d.rectangle([1440, 220, 1820, 450], fill=(60 + int(20 * math.sin(t * 3)), 90, 140))
        if no == 14:
            d.rounded_rectangle([200, 120, 1000, 280], 30, fill=WHITE, outline=INK, width=4)
            text_c(d, (600, 200), "장은 택배로, 경로당은 쉬고", F(PX, 54))
        if no == 15:
            d.rounded_rectangle([200, 120, 1100, 280], 30, fill=WHITE, outline=INK, width=4)
            text_c(d, (650, 200), "따뜻하고, 편하고, 안전한 것 같았지요", F(PX, 50))
    elif no == 16:
        calendar(d, [460, 120, 1460, 820], filled=21, mark="×", today=None)
        text_c(d, (1700, 470), "3주", F(BHS, 140), fill=RED)
    elif no <= 20:
        d.rectangle([0, 0, W, CONTENT_H], fill=NAVY)
        d.rectangle([700, 120, 1220, 760], fill=(60, 75, 110), outline=(140, 150, 180), width=10)
        d.ellipse([1150, 440, 1180, 470], fill=(200, 190, 120))
        d.rectangle([600, 760, 1320, 790], fill=(150, 130, 100))  # 문턱
        text_c(d, (960, 820), "문턱", F(PX, 36), fill=(220, 220, 220))
        d.rectangle([1380, 380, 1700, 400], fill=(200, 200, 210))  # 수건걸이
        d.rectangle([1420, 400, 1660, 560], fill=(240, 240, 250))
        text_c(d, (1540, 610), "수건걸이", F(PX, 36), fill=(220, 220, 220))
        if no == 17:
            sh = 14 * math.sin(lt * 18) * max(0, 1 - lt / 1.5)
            text_c(d, (400 + sh, 400), "휘청!", F(BHS, 150), fill=YELLOW)
        if no == 18:
            text_c(d, (400, 400), "붙잡았다!", F(BHS, 110), fill=YELLOW)
        if no == 19:
            s = 1 + 0.08 * abs(math.sin(lt * 5))
            text_c(d, (400, 400), "쿵쿵", F(BHS, int(140 * s)), fill=RED)
        if no == 20:
            card(d, [160, 250, 660, 550], fill=WHITE, outline=WHITE)
            text_c(d, (410, 350), "밖에도 안 나갔는데", F(PX, 40))
            text_c(d, (410, 440), "왜 이러지?", F(BHS, 70), fill=RED)
    else:
        d.rectangle([0, 0, W, CONTENT_H], fill=NAVY)
        text_c(d, (960, 360), "남 이야기 같지 않으신가요?", F(BHS, 96), fill=YELLOW)
        if no == 22:
            text_c(d, (960, 520), "순옥 씨 이야기, 조금 뒤에 마저 할게요", F(PX, 52), fill=WHITE)
    story_frame(d)


def faucet(d, x, y, t, flowing=True):
    d.rectangle([x - 300, y - 30, x + 40, y + 30], fill=(170, 175, 185))
    d.rounded_rectangle([x, y - 50, x + 120, y + 120], 20, fill=(150, 155, 165))
    d.rectangle([x - 60, y - 110, x + 20, y - 50], fill=(190, 40, 40))
    if flowing:
        for i in range(6):
            yy = y + 140 + ((t * 260 + i * 80) % 480)
            d.ellipse([x + 45, yy, x + 75, yy + 44], fill=(90, 160, 230))
        d.ellipse([x - 40, y + 600, x + 160, y + 650], fill=(120, 180, 235))


def sc_metaphor(im, d, t, info):
    no = int(info["line"])
    d.rectangle([0, 0, W, CONTENT_H], fill=(225, 236, 245))
    if no <= 24:
        faucet(d, 820, 140, t)
        text_c(d, (1350, 300), "졸졸", F(BHS, 150), fill=(40, 110, 190))
        text_c(d, (1350, 470), "흐르면 안 언다", F(BHS, 80), fill=INK)
    elif no == 25:
        d.rounded_rectangle([560, 200, 1360, 720], 40, fill=(200, 215, 230), outline=(150, 170, 190), width=10)
        d.ellipse([780, 330, 1140, 600], fill=(240, 248, 255), outline=(120, 150, 180), width=8)
        text_c(d, (960, 465), "꽁꽁", F(BHS, 110), fill=(60, 120, 190))
        text_c(d, (960, 780), "싸매기만 하면 모자랄 때가 있다", F(PX, 48))
    else:
        # 왼쪽: 꽁꽁 / 오른쪽: 졸졸
        card(d, [100, 160, 900, 760], fill=(235, 242, 250), outline=(150, 170, 190))
        text_c(d, (500, 260), "가만히만 있으면", F(BHS, 66), fill=(60, 120, 190))
        text_c(d, (500, 470), "굳어 감", F(BHS, 120), fill=(60, 90, 140))
        card(d, [1020, 160, 1820, 760], fill=WHITE, outline=GREEN)
        text_c(d, (1420, 260), "조금씩 쓰면", F(BHS, 66), fill=GREEN)
        text_c(d, (1420, 470), "버틴다", F(BHS, 120), fill=GREEN)
        if no in (30, 31):
            d.rounded_rectangle([240, 600, 1680, 740], 34, fill=YELLOW, outline=INK, width=6)
            text_c(d, (960, 670), "집 안에서, 조금씩, 졸졸", F(BHS, 80), fill=INK)


def sc_stats(im, d, t, info):
    no = int(info["line"])
    lt = info["lt"]
    title_bar(d, "우리나라 숫자")
    if no in (32, 33):
        k = ease(lt / 1.6) if no == 33 else 0
        cx, cy, r = 520, 470, 260
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 225, 215))
        d.pieslice([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * 0.664 * k, fill=RED)
        d.ellipse([cx - 130, cy - 130, cx + 130, cy + 130], fill=CREAM)
        text_c(d, (cx, cy), "셋 중 둘", F(BHS, 60))
        if no == 33:
            text_c(d, (1300, 380), "66.4%", F(BHS, 230), fill=RED)
            text_c(d, (1300, 560), "65세 이상 손상 입원 중 '넘어짐'", F(PX, 48))
        source(d, "질병관리청 2024년 퇴원손상통계 (2026년 6월 발표)")
    elif no == 34:
        card(d, [300, 250, 1620, 650])
        text_c(d, (960, 380), "가장 많은 사람", F(PX, 56), fill=(90, 90, 90))
        text_c(d, (960, 510), "75세 이상 여성", F(BHS, 130), fill=RED)
        source(d, "질병관리청 2024년 퇴원손상통계")
    else:
        # 집 그림 + 4명 중 1명 넘게
        d.polygon([(330, 420), (620, 180), (910, 420)], fill=RED)
        d.rectangle([390, 420, 850, 760], fill=WHITE, outline=INK, width=6)
        d.rectangle([570, 560, 670, 760], fill=(170, 120, 90))
        for i in range(4):
            x = 1100 + i * 170
            col = RED if i == 0 else (190, 190, 190)
            d.ellipse([x, 300, x + 90, 390], fill=col)
            d.rounded_rectangle([x - 15, 400, x + 105, 600], 40, fill=col)
        text_c(d, (1400, 690), "다친 여성 네 명 중 한 명 넘게, 집에서", F(PX, 46))
        if no == 36:
            d.rounded_rectangle([300, 120, 1620, 230], 30, fill=YELLOW)
            text_c(d, (960, 175), "집이 무조건 안전한 곳은 아닙니다", F(BHS, 64))
        source(d, "질병관리청 2024년 퇴원손상통계 (손상 전체, 여성 26.4%)")


CYCLE = ["넘어질까 겁남", "덜 움직임", "몸이 약해짐", "더 넘어지기 쉬움"]


def sc_cycle(im, d, t, info):
    no = int(info["line"])
    title_bar(d, "겁이 나서 가만히 있으면")
    on = {37: -1, 38: 0, 39: 1, 40: 3, 41: 4}.get(no, 4)
    pos = [(960, 220), (1500, 450), (960, 680), (420, 450)]
    rot = t * 30 if no == 41 else 0
    for i in range(4):
        x0, y0 = pos[i]
        x1, y1 = pos[(i + 1) % 4]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        d.line([x0 + (x1 - x0) * 0.3, y0 + (y1 - y0) * 0.3, x0 + (x1 - x0) * 0.7, y0 + (y1 - y0) * 0.7],
               fill=GREEN, width=12)
        ang = math.atan2(y1 - y0, x1 - x0)
        tx, ty = x0 + (x1 - x0) * 0.72, y0 + (y1 - y0) * 0.72
        d.polygon([(tx, ty), (tx - 40 * math.cos(ang - 0.5), ty - 40 * math.sin(ang - 0.5)),
                   (tx - 40 * math.cos(ang + 0.5), ty - 40 * math.sin(ang + 0.5))], fill=GREEN)
    for i, (x, y) in enumerate(pos):
        lit = on >= 4 or i <= on or (on == 3 and i == 2)
        fill = YELLOW if lit else WHITE
        if on >= 4 and int(rot / 90) % 4 == i:
            fill = (255, 230, 120)
        d.rounded_rectangle([x - 260, y - 70, x + 260, y + 70], 30, fill=fill, outline=INK, width=5)
        text_c(d, (x, y), CYCLE[i], F(BHS, 58), fill=RED if i == 3 and lit else INK)
    source(d, "미국 질병통제예방센터(CDC) 어르신 넘어짐 자료", y=820)


def sc_evidence(im, d, t, info):
    no = int(info["line"])
    if no == 42:
        title_bar(d, "넘어짐 위험 요인")
        card(d, [200, 220, 1720, 640])
        text_c(d, (960, 340), "하체 힘이 약한 것", F(BHS, 110), fill=INK)
        d.rounded_rectangle([520, 450, 1400, 580], 30, fill=GREEN)
        text_c(d, (960, 515), "바꿀 수 있는 요인", F(BHS, 76), fill=YELLOW)
        source(d, "미국 질병통제예방센터(CDC) STEADI")
    elif no == 43:
        title_bar(d, "미국 자료")
        for i in range(4):
            x = 480 + i * 260
            col = RED if i == 0 else (190, 190, 190)
            d.ellipse([x, 230, x + 130, 360], fill=col)
            d.rounded_rectangle([x - 20, 375, x + 150, 640], 50, fill=col)
        text_c(d, (960, 720), "65세 이상 네 명 중 한 명, 해마다 넘어짐", F(PX, 54))
        source(d, "미국 질병통제예방센터(CDC)", y=815)
    elif no in (44, 45):
        title_bar(d, "반가운 숫자")
        lt = info["lt"]
        if no == 45:
            k = ease(lt / 1.2)
            text_c(d, (960, 360), f"{int(23 * k)}% ↓", F(BHS, 260), fill=GREEN)
            text_c(d, (960, 560), "운동한 어르신, 넘어지는 횟수", F(PX, 60))
            text_c(d, (960, 650), "어르신 2만 3천여 명 연구 정리", F(PX, 46), fill=(90, 90, 90))
        else:
            text_c(d, (960, 420), "?", F(BHS, 300), fill=GREEN)
        source(d, "코크란 연구 정리 (Sherrington 등, 2019)")
    elif no == 46:
        title_bar(d, "세계보건기구 권고 (65세 이상)")
        text_c(d, (960, 290), "균형 · 근력 운동", F(BHS, 100), fill=GREEN)
        days = "월화수목금토일"
        for i, c in enumerate(days):
            x = 450 + i * 170
            on = i in (0, 2, 4)
            d.ellipse([x, 440, x + 130, 570], fill=YELLOW if on else WHITE, outline=INK, width=5)
            text_c(d, (x + 65, 505), c, F(BHS, 60))
        text_c(d, (960, 680), "일주일에 3일 이상", F(BHS, 80), fill=RED)
        source(d, "세계보건기구(WHO) 신체활동 지침 2020")
    else:
        title_bar(d, "정리하면")
        card(d, [120, 220, 900, 720], fill=(235, 242, 250), outline=(120, 150, 180))
        text_c(d, (510, 330), "바깥 빙판길", F(BHS, 80), fill=(60, 90, 140))
        text_c(d, (510, 500), "조심", F(BHS, 150), fill=(60, 90, 140))
        card(d, [1020, 220, 1800, 720], outline=GREEN)
        text_c(d, (1410, 330), "집 안에서는", F(BHS, 80), fill=GREEN)
        text_c(d, (1410, 500), "움직이기", F(BHS, 150), fill=GREEN)


CHECKS = ["서 있거나 걸을 때 휘청한 적이 있다", "넘어질까 걱정이 된다", "지난 1년 사이에 넘어진 적이 있다"]


def sc_check(im, d, t, info):
    no = int(info["line"])
    title_bar(d, "먼저 세 가지만 여쭤볼게요")
    n = {48: 0, 49: 1, 50: 2, 51: 3, 52: 3}[no]
    for i in range(n):
        y = 230 + i * 160
        card(d, [180, y, 1740, y + 130])
        d.rounded_rectangle([210, y + 25, 290, y + 105], 14, outline=GREEN, width=8)
        text_c(d, (330, y + 65), CHECKS[i], F(PX, 58), anchor="lm")
    if no == 52:
        d.rounded_rectangle([180, 700, 1740, 800], 30, fill=YELLOW)
        text_c(d, (960, 750), "하나라도 '예'라면, 다음 진료 때 \"넘어질까 걱정된다\"고 말씀하세요", F(PX, 42))
    source(d, "미국 질병통제예방센터(CDC) STEADI 세 가지 질문", y=832 if no != 52 else 830)


def timer(d, cx, cy, r, elapsed, total, done_text=None):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=GREEN, width=12)
    frac = max(0.0, min(1.0, elapsed / total))
    d.pieslice([cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16], -90, -90 + 360 * frac, fill=LGREEN)
    if done_text and elapsed >= total:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN)
        text_c(d, (cx, cy), done_text, F(BHS, int(r * 0.6)), fill=YELLOW)
    else:
        text_c(d, (cx, cy + 8), str(int(min(total, elapsed))), F(BHS, int(r * 1.15)), fill=INK)


def count_elapsed(info):
    m = info["meta"]
    if "count_start" not in m:
        return None
    gap = m.get("gap", 1.0)
    return (info["lt"] - m["count_start"]) / gap + 1  # 첫 숫자를 말할 때 1


def room_bg(im, t, zoom=0.04):
    assets()
    s = 1 + zoom * min(1.0, t / 20)
    w, h = int(W * s), int(ROOM.height * s)
    r = ROOM.resize((w, h), Image.BILINEAR)
    im.paste(r, (-(w - W) // 2, -(h - H) // 2 - 60))


def sc_challenge(im, d, t, info):
    no = int(info["line"])
    if no in (53, 54, 55):
        room_bg(im, t)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([60, 40, 1000, 200], 34, fill=YELLOW, outline=INK, width=6)
        text_c(d, (530, 120), "오늘의 도전", F(BHS, 96))
        if no >= 54:
            d.rounded_rectangle([1080, 60, 1860, 300], 34, fill=WHITE, outline=GREEN, width=6)
            text_c(d, (1470, 130), "일자로 서기", F(BHS, 76), fill=GREEN)
            text_c(d, (1470, 230), "10초 버티기", F(BHS, 76), fill=RED)
        return
    if no in (56, 57, 58):
        im.paste(feet_layer(2), ((W - feet_layer(2).width) // 2, 0))
        d = ImageDraw.Draw(im)
        tips = {56: "앞발 뒤꿈치를 뒷발 발끝에 딱", 57: "잴 때는 손을 등받이 위에 살짝 띄우기",
                58: "팔은 벌려도 OK · 발은 떼지 않기 · 눈은 뜨고"}
        d.rounded_rectangle([1000, 700, 1840, 830], 30, fill=GREEN)
        text_c(d, (1420, 765), tips[no], F(PX, 40), fill=WHITE)
        return
    if no in (59, 60):
        im.paste(feet_layer(2), ((W - feet_layer(2).width) // 2, 0))
        d = ImageDraw.Draw(im)
        el = count_elapsed(info) if no == 60 else 0
        timer(d, 1690, 690, 140, max(0, el or 0), 10, "10초!")
        return
    # 61~63: 오늘의 초
    paste_char(im, 1620, 845, 760)
    calendar(d, [140, 130, 1180, 820], filled=1 if no == 63 else 0, mark="?", today=0)
    if no >= 62:
        d.rounded_rectangle([1240, 60, 1880, 200], 30, fill=YELLOW)
        text_c(d, (1560, 130), "오늘의 초", F(BHS, 80))


def sc_ladder(im, d, t, info):
    no = info["line"]
    n = int(no.split("-")[0])
    stage = 0 if n in (64, 65, 66, 67, 68) else (1 if n in (69, 70) else 2)
    if n == 64:
        title_bar(d, "오늘 운동은 딱 두 가지")
        for i, s in enumerate(["① 일자로 서기 사다리", "② 의자 앉았다 일어나기"]):
            card(d, [260, 260 + i * 220, 1660, 420 + i * 220])
            text_c(d, (960, 340 + i * 220), s, F(BHS, 84), fill=GREEN)
        text_c(d, (960, 760), "외울 것도, 살 것도 없습니다", F(PX, 50), fill=(90, 90, 90))
        return
    layer = feet_layer(stage)
    im.paste(layer, ((W - layer.width) // 2, 0))
    d = ImageDraw.Draw(im)
    el = count_elapsed(info)
    if el is not None:
        timer(d, 1690, 690, 140, max(0, el), 10, "10초!")
    elif n == 72:
        d.rounded_rectangle([1000, 690, 1840, 820], 30, fill=GREEN)
        text_c(d, (1420, 755), "10초가 편해지면 다음 칸으로", F(PX, 46), fill=WHITE)
    elif n == 73:
        d.rounded_rectangle([1000, 690, 1840, 820], 30, fill=GREEN)
        text_c(d, (1420, 755), "다음 단계: 손을 조금 더 멀리", F(PX, 46), fill=WHITE)
    elif n == 71:
        d.rounded_rectangle([1000, 690, 1840, 820], 30, fill=GREEN)
        text_c(d, (1420, 755), "발 바꿔서도 한 번씩", F(PX, 46), fill=WHITE)


def sc_ads(im, d, t, info):
    no = info["line"]
    n = no
    if n in ("74", "75", "75-1"):
        d.rounded_rectangle([140, 140, 1100, 700], 30, fill=(30, 30, 34))
        d.rectangle([180, 180, 1060, 660], fill=YELLOW if int(t * 2) % 2 == 0 else (255, 230, 90))
        text_c(d, (620, 420), "광고", F(BHS, 200), fill=INK)
        d.rectangle([570, 700, 670, 760], fill=(60, 60, 60))
        paste_char(im, 1500, 840, 780)
        d = ImageDraw.Draw(im)
        if n == "75-1":
            d.rounded_rectangle([140, 720, 1180, 830], 30, fill=WHITE, outline=RED, width=6)
            text_c(d, (660, 775), "일어서서 숨 한 번 고르고 시작", F(PX, 48), fill=RED)
        else:
            d.rounded_rectangle([1180, 60, 1860, 180], 30, fill=GREEN)
            text_c(d, (1520, 120), "광고 = 연습 시간", F(BHS, 64), fill=YELLOW)
    else:
        title_bar(d, "손주와 대결!")
        text_c(d, (960, 330), "누가 일자로", F(BHS, 120), fill=GREEN)
        text_c(d, (960, 480), "오래 서나", F(BHS, 140), fill=RED)
        text_c(d, (960, 680), "할머니 할아버지가 이기실 수도 있어요", F(PX, 52))


CHAIR_STEPS = ["두 손 짚고", "한 손만", "손 없이 (팔 엇갈려)"]


def sc_chair(im, d, t, info):
    no = info["line"]
    n = int(no.split("-")[0])
    room_bg(im, t, 0.03)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 40, 1000, 160], 30, fill=GREEN)
    text_c(d, (530, 100), "운동 2 · 의자 앉았다 일어나기", F(BHS, 60), fill=YELLOW)
    panel = [60, 190, 800, 840]

    def tips(lines_, color=INK):
        d.rounded_rectangle(panel, 30, fill=(255, 255, 255), outline=GREEN, width=6)
        for i, s in enumerate(lines_):
            text_c(d, (100, 270 + i * 110), s, F(PX, 46), fill=color, anchor="lm")

    if no in ("77",):
        tips(["하체 힘을 기르는 운동", "", "※ 그림은 1차판 자리표시", "   (Flow 장면 들어갈 자리)"])
    elif no == "78":
        tips(["· 바퀴 없는 의자", "· 벽에 붙여 두기", "· 의자 앞쪽에 걸터앉기"])
    elif no == "79":
        tips(["· 발은 어깨너비", "· 발바닥 바닥에 꾹", "· 몸 살짝 앞으로", "· 무릎 안으로 모이지 않게"])
    elif no == "79-1":
        tips(["일어날 때", "숨을 '후' 내쉬기", "", "숨 참고 힘주지 않기"], color=GREEN)
    elif no == "80":
        tips(["앉을 때가 더 중요", "", "털썩 ✕", "엉덩이부터 천천히 ○"], color=INK)
    elif no == "81":
        d.rounded_rectangle(panel, 30, fill=WHITE, outline=GREEN, width=6)
        el = count_elapsed(info)
        k = 0 if el is None else max(0, int(el))
        text_c(d, (430, 300), "같이 해요", F(BHS, 70), fill=GREEN)
        text_c(d, (430, 520), f"{min(k, 5)}", F(BHS, 260), fill=RED if k else (200, 200, 200))
        text_c(d, (430, 720), "/ 5번", F(BHS, 70))
    elif n in (82, 83):
        d.rounded_rectangle(panel, 30, fill=WHITE, outline=GREEN, width=6)
        on = 0 if n == 82 else min(2, int(info["lt"] / 2.2))
        for i, s in enumerate(CHAIR_STEPS):
            y = 260 + i * 180
            d.rounded_rectangle([100, y, 760, y + 140], 26, fill=GREEN if i == on else LGREEN)
            text_c(d, (430, y + 70), f"{i + 1}. {s}", F(BHS, 56), fill=YELLOW if i == on else INK)
        text_c(d, (430, 800), "손이 줄면 실력이 늘어요", F(PX, 36), fill=GREEN)
    elif n == 84:
        tips(["횟수", "할 수 있는 만큼부터", "→ 익숙해지면 10번까지"], color=INK)
    elif n == 85:
        tips(["광고 한 번 → 일자로 서기", "다음 광고 → 의자", "번갈아 가면서"], color=GREEN)
    elif no == "86":
        tips(["두 가지를", "일주일에 사흘 이상", "", "세계보건기구 권고의", "좋은 첫걸음"], color=INK)
    else:  # 86-1 멈춤 신호
        d.rounded_rectangle(panel, 30, fill=WHITE, outline=RED, width=10)
        text_c(d, (430, 260), "바로 멈추세요", F(BHS, 72), fill=RED)
        for i, s in enumerate(["가슴이 아프거나 답답할 때", "어지러울 때", "관절이 콕콕 찌르듯 아플 때"]):
            text_c(d, (100, 400 + i * 110), "· " + s, F(PX, 40), anchor="lm")
        text_c(d, (430, 760), "계속되면 꼭 병원에", F(PX, 40), fill=RED)


def sc_today(im, d, t, info):
    no = int(info["line"])
    paste_char(im, 1600, 845, 760)
    d = ImageDraw.Draw(im)
    title_bar(d, "딱 하나만 한다면")
    calendar(d, [140, 220, 1160, 830], filled=1 if no >= 88 else 0, mark=lambda i: "7", today=0)
    if no == 89:
        d.rounded_rectangle([1200, 60, 1880, 190], 30, fill=YELLOW)
        text_c(d, (1540, 125), "1초라도 더!", F(BHS, 72))


def sc_ending(im, d, t, info):
    no = int(info["line"])
    lt = info["lt"]
    if no in (90, 91):
        d.rectangle([0, 0, W, CONTENT_H], fill=NAVY if no == 91 else (250, 238, 214))
        if no == 91:
            d.rounded_rectangle([260, 150, 620, 800], 50, fill=INK)
            d.rounded_rectangle([285, 220, 595, 720], 16, fill=(120, 180, 160))
            text_c(d, (440, 420), "딸에게", F(BHS, 80), fill=WHITE)
            card(d, [760, 260, 1780, 520], outline=INK)
            text_c(d, (1270, 340), "\"얘, 나 이러다", F(BHS, 70))
            text_c(d, (1270, 440), "집에서 넘어지겠다\"", F(BHS, 70), fill=RED)
        else:
            text_c(d, (960, 420), "순옥 씨 이야기, 그 뒤", F(BHS, 110), fill=GREEN)
        story_frame(d)
    elif no in (92, 93):
        d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
        text_c(d, (960, 170), "거실 일자로 서기 대결", F(BHS, 90), fill=GREEN)
        card(d, [200, 280, 860, 720], outline=INK)
        card(d, [1060, 280, 1720, 720], outline=INK)
        text_c(d, (530, 370), "순옥 씨", F(BHS, 76))
        text_c(d, (1390, 370), "손주", F(BHS, 76))
        text_c(d, (960, 500), "VS", F(BHS, 120), fill=RED)
        if no == 93:
            text_c(d, (530, 560), "3초", F(BHS, 160), fill=RED)
            text_c(d, (1390, 560), "10초+", F(BHS, 160), fill=GREEN)
        story_frame(d)
    elif no == 94:
        vals = [3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 6, 7, 7, 7, 8, 8, 8, 8, 9, 9, 9, 9, 10, 10, 10, 10, 10]
        k = min(28, int(lt * 3.2) + 1)
        calendar(d, [360, 80, 1560, 830], filled=k, mark=lambda i: vals[i], today=None)
        story_frame(d, "순옥 씨 달력 · 가상 인물")
    elif no == 95:
        d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
        rnd = random.Random(5)
        for _ in range(80):
            x, y = rnd.uniform(0, W), (rnd.uniform(0, CONTENT_H) + lt * rnd.uniform(60, 160)) % CONTENT_H
            d.rectangle([x, y, x + 18, y + 30], fill=rnd.choice([RED, YELLOW, GREEN, (60, 120, 220)]))
        text_c(d, (960, 260), "4주 뒤", F(BHS, 100), fill=GREEN)
        text_c(d, (960, 470), "일자로 서기 10초!", F(BHS, 150), fill=RED)
        story_frame(d)
    else:
        d.rectangle([0, 0, W, CONTENT_H], fill=(214, 228, 240))
        snow(d, t, (0, 0, W, CONTENT_H), n=90, seed=11)
        card(d, [300, 260, 1620, 600], outline=GREEN)
        text_c(d, (960, 360), "빙판길은 조심", F(BHS, 80), fill=(60, 90, 140))
        text_c(d, (960, 490), "집 안에서는 가만히 있지 않기", F(BHS, 80), fill=GREEN)
        story_frame(d)


SUMMARY = ["겁이 나서 가만히 → 약해지고 → 더 넘어지기 쉬움", "일자로 서기 10초, 의자 앞에서 내 균형 재기",
           "운동 두 가지 · 광고 시간마다"]


def sc_summary(im, d, t, info):
    no = int(info["line"])
    title_bar(d, "오늘 이야기, 세 줄 정리")
    n = {97: 0, 98: 1, 99: 2, 100: 3}[no]
    for i in range(n):
        y = 240 + i * 180
        card(d, [120, y, 1800, y + 145])
        d.ellipse([150, y + 22, 250, y + 122], fill=YELLOW)
        text_c(d, (200, y + 72), str(i + 1), F(BHS, 64))
        text_c(d, (290, y + 72), SUMMARY[i], F(PX, 54), anchor="lm")


def sc_notice(im, d, t, info):
    d.rectangle([0, 0, W, CONTENT_H], fill=WHITE)
    card(d, [160, 180, 1760, 680], outline=GREEN, width=8)
    text_c(d, (960, 300), "안내", F(BHS, 80), fill=GREEN)
    text_c(d, (960, 440), "이 영상은 일반적인 건강 정보이며 진료를 대신하지 않습니다.", F(PX, 48))
    text_c(d, (960, 540), "지병이 있거나 약을 드시는 분은 꼭 담당 의사와 상의하세요.", F(PX, 48))


def sc_comment(im, d, t, info):
    """숫자 댓글 요청(102~103). '모아서 다음 영상 첫머리에' 약속(옛 104)은 2026-12-16 사용자 요청으로 뺌."""
    no = int(info["line"])
    title_bar(d, "댓글에 숫자 하나")
    d.rounded_rectangle([260, 220, 1660, 560], 40, fill=WHITE, outline=INK, width=6)
    d.ellipse([310, 290, 450, 430], fill=(200, 200, 200))
    text_c(d, (520, 330), "일자로 서기", F(PX, 56), anchor="lm")
    sample = {102: "10", 103: "7 (2칸)"}.get(no, "10")
    text_c(d, (520, 440), f"{sample} 초", F(BHS, 110), fill=RED, anchor="lm")


def sc_close(im, d, t, info):
    no = int(info["line"])
    if no == 105:
        calendar(d, [460, 80, 1460, 830], filled=28, mark=lambda i: "✓" if i < 27 else "?", today=27)
        d.rounded_rectangle([1500, 60, 1880, 190], 30, fill=YELLOW)
        text_c(d, (1690, 125), "4주 뒤", F(BHS, 76))
    elif no == 106:
        title_bar(d, "부모님께 보내 드리는 분들")
        paste_char(im, 1550, 845, 760)
        d = ImageDraw.Draw(im)
        card(d, [120, 280, 1160, 640])
        text_c(d, (640, 400), "찾아뵐 때 같이 재 보기", F(BHS, 72), fill=GREEN)
        text_c(d, (640, 530), "손주랑 대결이면 더 좋아요", F(PX, 52))
    else:
        d.rectangle([0, 0, W, H], fill=GREEN)
        paste_char(im, 1500, 845, 780)   # 발까지 자막 띠 위에 보이게 (2026-12-16)
        d = ImageDraw.Draw(im)
        text_c(d, (700, 420), "건강을 읽는 시간", F(BHS, 120), fill=YELLOW)
        text_c(d, (700, 560), "끝까지 함께해 주셔서 고맙습니다", F(PX, 54), fill=WHITE)


_VLEN = {}


class _VideoReader:
    """미리 만든 영상(따라하기 수업판)을 프레임 순서대로 읽는다. 조각 렌더마다 따로 열리고, 건너뛰면 그 자리부터 다시 연다."""

    def __init__(self):
        self.path, self.proc, self.next, self.last = None, None, -1, None

    def get(self, path, idx):
        if path not in _VLEN:
            _VLEN[path] = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                                                       "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0",
                                                       path]).decode().strip())
        idx = min(idx, _VLEN[path] - 1)          # 영상 끝을 넘으면 마지막 장면
        if idx == self.next - 1 and self.last is not None and path == self.path:
            return self.last
        if path != self.path or self.proc is None or idx != self.next:
            if self.proc:
                self.proc.kill()
            self.path = path
            self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{idx / FPS:.4f}", "-i", path,
                                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-"],
                                         stdout=subprocess.PIPE)
            self.next = idx
        raw = self.proc.stdout.read(W * H * 3)
        if len(raw) == W * H * 3:
            self.last = Image.frombytes("RGB", (W, H), raw)
            self.next += 1
        return self.last if self.last is not None else canvas()


_VR = _VideoReader()


def sc_video(im, d, t, info):
    """대본의 〔…영상〕 자리: 그 영상의 화면을 그대로(자막·안전 띠도 영상 안에 있음)."""
    path = os.path.join(HERE, info["meta"]["video"])
    im.paste(_VR.get(path, max(0, int(round(info["lt"] * FPS)))))


# (첫 문장, 마지막 문장, 장면 함수, 장면 이름) — 문장 번호는 대본 순서
SCENES = [
    ("1", "4", sc_hook), ("5", "5", sc_cdc), ("6", "8", sc_promise),
    ("9", "22", sc_story), ("23", "31", sc_metaphor), ("32", "36", sc_stats),
    ("37", "41", sc_cycle), ("42", "47", sc_evidence), ("48", "52", sc_check),
    ("53", "63", sc_challenge), ("64", "64", sc_ladder), ("65", "65", sc_video), ("74", "76", sc_ads),
    ("77", "77", sc_video), ("85", "86", sc_chair), ("87", "89", sc_today), ("90", "96", sc_ending),
    ("97", "100", sc_summary), ("101", "101", sc_notice), ("102", "103", sc_comment),
    ("105", "107", sc_close),
]
SAFETY_FROM, SAFETY_TO = "53", "86"
BLOCK_ENDS = {"8", "22", "31", "47", "52", "63", "86", "96"}


# ───────────────────────── 시간표 ─────────────────────────

def build_timeline():
    meta = json.load(open(os.path.join(VOICE_DIR, "timing.json"), encoding="utf-8"))
    order = [no for no, _ in TTS.lines()]
    tl, t = [], 0.6
    for no in order:
        m = meta[no]
        gap = GAP_BLOCK if no in BLOCK_ENDS else (GAP_COUNT if "count_start" in m else GAP_LINE)
        tl.append({"no": no, "start": t, "dur": m["dur"], "end": t + m["dur"] + gap, "meta": m, "text": m["text"]})
        t += m["dur"] + gap
    total = t + 1.5
    tl[-1]["end"] = total
    idx = {x["no"]: i for i, x in enumerate(tl)}
    for x in tl:
        i = idx[x["no"]]
        for a, b, fn in SCENES:
            if idx[a] <= i <= idx[b]:
                x["scene"], x["scene_start"] = fn, tl[idx[a]]["start"] if idx[a] else 0.0
        x["safety"] = idx[SAFETY_FROM] <= i <= idx[SAFETY_TO]
    return tl, total


# ───────────────────────── 자막 ─────────────────────────

def sub_tokens(text):
    s = re.sub(r"\s*\[F\d+\](\[F\d+\])*", "", text)
    out, hl = [], False
    for part in re.split(r"(【|】)", s):
        if part == "【":
            hl = True
        elif part == "】":
            hl = False
        else:
            for w in part.split(" "):
                if w:
                    out.append((w, hl))
    return out


def wrap(tokens, font, maxw):
    rows, cur, curw = [], [], 0
    sp = font.getlength(" ")
    for w, hl in tokens:
        lw = font.getlength(w)
        if cur and curw + sp + lw > maxw:
            rows.append(cur)
            cur, curw = [], 0
        cur.append((w, hl))
        curw += (sp if len(cur) > 1 else 0) + lw
    if cur:
        rows.append(cur)
    return rows


SUB_FONT = (PX, 62)


def sub_pages(text):
    f = F(*SUB_FONT)
    rows = wrap(sub_tokens(text), f, 1700)
    pages = [rows[i:i + 2] for i in range(0, len(rows), 2)]
    weights = [sum(len(w) for r in p for w, _ in r) for p in pages]
    return pages, weights


_SUB_CACHE = {}


def draw_sub(im, x, lt, safety):
    pages, weights = sub_pages(x["text"])
    tot = sum(weights) or 1
    dur = x["dur"]
    acc, pi = 0.0, 0
    for i, wgt in enumerate(weights):
        if lt < (acc + wgt) / tot * dur or i == len(weights) - 1:
            pi = i
            break
        acc += wgt
    f = F(*SUB_FONT)
    y1 = H - (64 if safety else 18)
    box_h = 2 * 82 + 34
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([60, y1 - box_h, W - 60, y1], 26, fill=(20, 40, 32, 236))
    rows = pages[pi]
    y = y1 - box_h / 2 - (len(rows) - 1) * 41
    sp = f.getlength(" ")
    for r in rows:
        rw = sum(f.getlength(w) for w, _ in r) + sp * (len(r) - 1)
        xx = W / 2 - rw / 2
        for w, hl in r:
            d.text((xx, y), w, font=f, fill=YELLOW if hl else WHITE, anchor="lm")
            xx += f.getlength(w) + sp
        y += 82


def draw_safety(d):
    d.rectangle([0, H - 52, W, H], fill=INK)
    text_c(d, (W / 2, H - 26), SAFETY, F(PB, 30), fill=WHITE)


# ───────────────────────── 한 장면 그리기 ─────────────────────────

TL, TOTAL = None, None


def frame_at(t):
    global TL, TOTAL
    if TL is None:
        TL, TOTAL = build_timeline()
    i = 0
    for k, x in enumerate(TL):
        if x["start"] <= t:
            i = k
    x = TL[i]
    if t < x["start"]:
        x = TL[0]
    lt = t - x["start"]
    im = canvas()
    d = ImageDraw.Draw(im)
    info = {"line": x["no"], "lt": lt, "meta": x["meta"]}
    x["scene"](im, d, t - x["scene_start"], info)
    # 문장이 바뀔 때 살짝 밝게 이어지기
    if lt < 0.18 and i > 0 and TL[i - 1]["scene"] is not x["scene"]:
        prev = canvas()
        p = TL[i - 1]
        p["scene"](prev, ImageDraw.Draw(prev), t - p["scene_start"],
                   {"line": p["no"], "lt": t - p["start"], "meta": p["meta"]})
        im = Image.blend(prev, im, lt / 0.18)
    d = ImageDraw.Draw(im)
    if "video" in x["meta"]:          # 영상 자리는 영상 안에 자막·안전 띠가 이미 있음
        return im
    if x["safety"]:
        draw_safety(d)
    if lt <= x["dur"] + 0.25:
        draw_sub(im, x, lt, x["safety"])
    return im


# ───────────────────────── 렌더 ─────────────────────────

def render_part(args):
    k, f0, f1, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", path], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame_at(fi / FPS).tobytes())
    p.stdin.close()
    p.wait()
    return path


def build_audio(tl, total, path):
    sr = TTS.SR
    buf = np.zeros(int((total + 1) * sr), np.float32)
    for x in tl:
        with wave.open(os.path.join(VOICE_DIR, f"line_{x['no']}.wav")) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        s = int(x["start"] * sr)
        buf[s:s + len(a)] += a
    buf = buf[:int(total * sr)]
    peak = np.abs(buf).max() or 1
    buf = buf / peak * 0.89
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())


def main():
    tl, total = build_timeline()
    if "--still" in sys.argv:
        no = sys.argv[sys.argv.index("--still") + 1]
        x = next(v for v in tl if v["no"] == no)
        frame_at(x["start"] + min(x["dur"] * 0.6, x["dur"] - 0.1)).save(os.path.join(OUT, f"_still_{no}.png"))
        return
    t0 = time.time()
    build = os.path.join(OUT, "_build_h001")
    os.makedirs(build, exist_ok=True)
    n = int(total * FPS)
    workers = int(os.environ.get("WORKERS", "4"))
    step = math.ceil(n / workers)
    parts = [(k, k * step, min(n, (k + 1) * step), os.path.join(build, f"part{k}.mp4")) for k in range(workers)]
    with Pool(workers) as pool:
        pool.map(render_part, parts)
    with open(os.path.join(build, "list.txt"), "w") as f:
        for _, _, _, p in parts:
            f.write(f"file '{p}'\n")
    wav = os.path.join(build, "voice.wav")
    build_audio(tl, total, wav)
    out = os.path.join(OUT, "h001_fall_long.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(build, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    chapters = []
    for blk, first in [("B1", "1"), ("B2", "9"), ("B3", "23"), ("B4", "32"), ("B5", "48"), ("B6", "64"), ("B7", "87"), ("B8", "97")]:
        s = next(v for v in tl if v["no"] == first)["start"]
        chapters.append(f"{blk} {int(s // 60)}:{int(s % 60):02d}")
    print(out, f"길이 {total:.1f}초", f"렌더 {time.time() - t0:.0f}초", " / ".join(chapters))
    json.dump({"total": total, "render_sec": round(time.time() - t0), "chapters": chapters},
              open(os.path.join(OUT, "h001_fall_long.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
