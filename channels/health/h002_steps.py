"""H002 롱폼 「60세 넘으면 만 보 안 걸어도 됩니다」 렌더러 (1080p 30fps).

H001 롱폼(h001_fall.py)과 같은 방식: 대본 문장마다 음성(h002_tts.py → assets/voice/h002/line_N.wav),
장면은 직접 그린 그림 카드(숫자는 근거 카드 E1·E2·E3·E6·E8과 똑같이, 출처는 화면 아래), 큰 자막, 따라하기 구간 안전 띠.
78·79번 〔…수업판 영상〕은 그 영상(h002_heel_lesson.mp4·h002_onefoot_lesson.mp4)을 그대로 넣는다(자막·안전 띠도 영상 안).
그리기 도구·자막·영상 읽기는 h001_fall.py에서 가져다 씀(그 파일은 고치지 않음).

python3 h002_steps.py --still 38      → output/_still_38.png (문장 하나 정지 화면)
python3 h002_steps.py --sheet          → output/_h002_sheet.png (장면마다 한 장씩 모은 확인용)
python3 h002_steps.py                  → output/h002_steps_long.mp4 + h002_steps_long.json(길이·챕터·렌더 시간)
"""
import json
import math
import os
import re
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_fall as HF  # noqa: E402
import h002_tts as TTS  # noqa: E402

W, H, FPS = HF.W, HF.H, HF.FPS
CREAM, GREEN, YELLOW, INK, RED = HF.CREAM, HF.GREEN, HF.YELLOW, HF.INK, HF.RED
LGREEN, WHITE, NAVY = HF.LGREEN, HF.WHITE, HF.NAVY
GRAY = (110, 110, 110)
BHS, PX, PB, PK = HF.BHS, HF.PX, HF.PB, HF.PK
F, text_c, card, title_bar, source = HF.F, HF.text_c, HF.card, HF.title_bar, HF.source
paste_char, pop, ease, canvas = HF.paste_char, HF.pop, HF.ease, HF.canvas
CONTENT_H = HF.CONTENT_H
VOICE_DIR = TTS.OUT
OUT = os.path.join(HERE, "output")
SAFETY = "바퀴 없는 튼튼한 의자·벽을 꼭 잡고 하세요 · 아프거나 어지러우면 바로 멈추세요"
GAP_LINE, GAP_BLOCK = 0.45, 1.0
SKY = (220, 234, 244)


# ───────────────────────── 그리기 재료 ─────────────────────────

def phone(d, cx, cy, steps, scale=1.0, label="오늘 걸음", face_down=False, glow=0.0):
    """휴대폰 걸음 수 화면."""
    w, h = 300 * scale, 560 * scale
    x0, y0 = cx - w / 2, cy - h / 2
    if face_down:
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], int(46 * scale), fill=(60, 60, 66))
        d.ellipse([cx - 30 * scale, y0 + 40 * scale, cx + 30 * scale, y0 + 100 * scale], fill=(40, 40, 44))
        return
    if glow > 0:
        r = 30 * glow
        d.rounded_rectangle([x0 - r, y0 - r, x0 + w + r, y0 + h + r], int(60 * scale), fill=(255, 236, 150))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], int(46 * scale), fill=INK)
    d.rounded_rectangle([x0 + 16 * scale, y0 + 50 * scale, x0 + w - 16 * scale, y0 + h - 40 * scale], int(20 * scale), fill=WHITE)
    text_c(d, (cx, y0 + 140 * scale), label, F(PX, int(34 * scale)), fill=GRAY)
    # 발자국 아이콘
    for i, (dx, dy) in enumerate(((-26, 0), (22, -30))):
        fx, fy = cx + dx * scale, y0 + 230 * scale + dy * scale
        d.ellipse([fx - 16 * scale, fy - 26 * scale, fx + 16 * scale, fy + 26 * scale], fill=GREEN)
    text_c(d, (cx, y0 + 360 * scale), steps, F(BHS, int(92 * scale)), fill=INK)
    text_c(d, (cx, y0 + 440 * scale), "걸음", F(PX, int(36 * scale)), fill=GRAY)


def pot(d, cx, base, level, t, overflow=False, scale=1.0):
    """화분: level 0(마름) ~ 1(촉촉). 잎은 level 따라 살아남."""
    s = scale
    soil = tuple(int(a + (b - a) * level) for a, b in zip((196, 160, 110), (110, 80, 50)))
    d.polygon([(cx - 150 * s, base - 230 * s), (cx + 150 * s, base - 230 * s), (cx + 110 * s, base), (cx - 110 * s, base)],
              fill=(200, 110, 70))
    d.rectangle([cx - 160 * s, base - 260 * s, cx + 160 * s, base - 220 * s], fill=(180, 95, 60))
    d.ellipse([cx - 140 * s, base - 252 * s, cx + 140 * s, base - 222 * s], fill=soil)
    # 줄기와 잎
    droop = (1 - level) * 55
    d.line([(cx, base - 240 * s), (cx, base - 420 * s)], fill=(70, 140, 70), width=int(12 * s))
    for i, sx in enumerate((-1, 1, -1, 1)):
        y = base - (290 + i * 38) * s
        tip = (cx + sx * 120 * s, y - (40 - droop) * s)
        col = tuple(int(a + (b - a) * level) for a, b in zip((170, 160, 90), (60, 160, 70)))
        d.polygon([(cx, y), (cx + sx * 60 * s, y - 40 * s + droop * 0.4 * s), tip, (cx + sx * 60 * s, y + 10 * s)], fill=col)
    if overflow:
        for i in range(5):
            yy = base - 10 * s + ((t * 140 + i * 30) % 120) * s
            d.ellipse([cx + 112 * s, yy, cx + 132 * s, yy + 28 * s], fill=(90, 160, 230))
        d.ellipse([cx - 60 * s, base + 10 * s, cx + 260 * s, base + 50 * s], fill=(150, 200, 240))


def watering(d, x, y, t, pouring=True, scale=1.0):
    s = scale
    d.rounded_rectangle([x - 90 * s, y - 60 * s, x + 90 * s, y + 70 * s], int(24 * s), fill=(70, 150, 200))
    d.line([(x + 80 * s, y - 10 * s), (x + 190 * s, y - 80 * s)], fill=(70, 150, 200), width=int(22 * s))
    d.arc([x - 70 * s, y - 130 * s, x + 50 * s, y - 20 * s], 180, 360, fill=(70, 150, 200), width=int(14 * s))
    if pouring:
        for i in range(7):
            k = ((t * 1.6 + i / 7) % 1.0)
            d.ellipse([x + 190 * s + k * 20 * s - 6 * s, y - 70 * s + k * 150 * s, x + 190 * s + k * 20 * s + 6 * s,
                       y - 58 * s + k * 150 * s], fill=(90, 160, 230))


def chip(d, xy, s, font=None, fg=WHITE, bg=GREEN, anchor="mm", pad=(28, 14)):
    font = font or F(BHS, 48)
    w = font.getlength(s)
    x, y = xy
    if anchor == "lm":
        x += w / 2 + pad[0]
    hgt = font.size + 2 * pad[1]
    d.rounded_rectangle([x - w / 2 - pad[0], y - hgt / 2, x + w / 2 + pad[0], y + hgt / 2], int(hgt / 2), fill=bg)
    text_c(d, (x, y + 2), s, font, fill=fg)


def story_frame(d):
    HF.story_frame(d, "영숙 씨 이야기 · 가상 인물")


def fade_in(lt, at=0.0, dur=0.35):
    return max(0.0, min(1.0, (lt - at) / dur))


def no_of(info):
    return int(info["line"])


# ───────────────────────── 장면 ─────────────────────────
# f(im, d, t, info): t = 장면 시작부터 초, info = {"line", "lt"(문장 안 초), "meta", "tl"}

def sc_hook(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=SKY)
    phone(d, 560, 430, "3,240", scale=1.15, glow=0.0)
    k = pop(info["lt"] / 0.4) if no == 1 else 1.0
    text_c(d, (1330, 360), "10,000", F(BHS, int(200 * k + 1)), fill=(150, 150, 150))
    text_c(d, (1330, 520), "만 보 목표", F(PX, 52), fill=GRAY)
    if no == 1:
        a = fade_in(info["lt"], 1.2)
        text_c(d, (560, 820), "하아…", F(BHS, 60), fill=tuple(int(220 - 150 * a) for _ in range(3)))
    if no >= 2:
        d.line([(1080, 250), (1580, 470)], fill=RED, width=18)
        text_c(d, (560, 820), "만 보는커녕 삼천 보…", F(PX, 46), fill=INK)
    if no == 3:
        k = pop(info["lt"] / 0.45)
        d.rounded_rectangle([170, 250, 1750, 620], 44, fill=YELLOW, outline=INK, width=8)
        text_c(d, (960, 360), "60세가 넘으면", F(BHS, int(96 * k + 1)), fill=INK)
        text_c(d, (960, 505), "만 보까지 안 걸어도 됩니다", F(BHS, int(104 * k + 1)), fill=RED)


def sc_study(im, d, t, info):
    title_bar(d, "제 말이 아니라, 연구에서")
    card(d, [300, 220, 1620, 720])
    k = pop(info["lt"] / 0.4)
    text_c(d, (960, 360), "15개 연구 집단", F(BHS, int(110 * k + 1)), fill=GREEN)
    text_c(d, (960, 510), "4만 7천여 명", F(BHS, int(130 * k + 1)), fill=RED)
    text_c(d, (960, 640), "걸음 수를 기계로 재고, 그 뒤를 살펴본 연구", F(PX, 44), fill=GRAY)
    source(d, "Paluch 외, Lancet Public Health 2022 (15개 코호트, 47,471명)")


def sc_promise(im, d, t, info):
    no = no_of(info)
    paste_char(im, 1580, 845, 800)
    title_bar(d, "오늘 끝까지 보시면")
    items = [("1", "내 나이에 맞는 걸음 수"), ("2", "의자 하나로 같이 하는 운동 2가지")]
    for i, (n, s) in enumerate(items):
        if no < 6 or (i == 1 and no == 6 and info["lt"] < info["meta"]["dur"] * 0.45):
            continue
        y = 260 + i * 190
        card(d, [90, y, 1260, y + 150])
        d.ellipse([120, y + 25, 220, y + 125], fill=YELLOW)
        text_c(d, (170, y + 75), n, F(BHS, 64))
        text_c(d, (260, y + 75), s, F(PX, 54), anchor="lm")
    if no == 7:
        at = info.get("lesson_at")
        lab = f"같이 운동 {int(at // 60)}분 {int(at % 60):02d}초부터" if at else "같이 운동은 영상 뒤쪽에서"
        d.rounded_rectangle([90, 660, 1260, 790], 30, fill=GREEN)
        text_c(d, (675, 725), lab, F(BHS, 64), fill=YELLOW)


def sc_story(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    if no in (8, 9, 10):
        d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
        if no == 8:
            card(d, [460, 260, 1460, 560], outline=INK)
            text_c(d, (960, 370), "영숙 씨, 일흔두 살", F(BHS, 84), fill=GREEN)
            text_c(d, (960, 470), "(이 영상을 위해 만든 이야기)", F(PX, 44), fill=GRAY)
        else:
            # 선물 상자 리본 + 휴대폰
            phone(d, 960, 440, "2,800" if no == 10 else "…", scale=1.05, label="처음 본 걸음 수", glow=0.6 if no == 10 else 0)
            text_c(d, (1460, 300), "딸이 사 준", F(PX, 50), fill=GRAY)
            text_c(d, (1460, 380), "휴대폰", F(BHS, 80), fill=INK)
    elif no == 11:
        d.rectangle([0, 0, W, CONTENT_H], fill=SKY)
        d.rectangle([0, 640, W, CONTENT_H], fill=(200, 190, 170))
        for i, (lab, x) in enumerate((("아침 먹고", 360), ("점심 먹고", 960), ("저녁에도", 1560))):
            a = fade_in(lt, 0.9 + i * 0.9)
            if a <= 0:
                continue
            d.ellipse([x - 170, 240, x + 170, 580], outline=GREEN, width=14)
            d.polygon([(x + 150, 330), (x + 200, 380), (x + 125, 400)], fill=GREEN)
            text_c(d, (x, 410), "한 바퀴", F(BHS, 66), fill=GREEN)
            text_c(d, (x, 700), lab, F(PX, 50), fill=INK)
        chip(d, (960, 140), "목표: 만 보", F(BHS, 60), fg=WHITE, bg=RED)
    elif no == 12:
        d.rectangle([0, 0, W, CONTENT_H], fill=(238, 232, 224))
        for i in range(6):                                   # 계단
            d.rectangle([900 + i * 140, 220 + i * 90, 1900, 310 + i * 90], fill=(200, 190, 175), outline=(160, 150, 140), width=3)
        d.line([(880, 160), (1700, 680)], fill=(120, 90, 60), width=18)  # 손잡이
        sh = 6 * math.sin(lt * 20) * max(0, 1 - lt / 2)
        text_c(d, (460 + sh, 360), "무릎이", F(BHS, 96), fill=INK)
        text_c(d, (460 + sh, 500), "시큰…", F(BHS, 130), fill=RED)
        text_c(d, (1240, 760), "손잡이를 꽉", F(PX, 46), fill=GRAY)
    elif no == 13:
        d.rectangle([0, 0, W, CONTENT_H], fill=CREAM)
        for i in range(7):
            x = 240 + i * 210
            ok = i < 3
            d.rounded_rectangle([x - 90, 260, x + 90, 520], 20, fill=WHITE, outline=INK, width=4)
            text_c(d, (x, 300), f"{i + 1}일", F(PX, 38), fill=GRAY)
            if fade_in(lt, 0.3 + 0.25 * i) > 0:
                text_c(d, (x, 420), "○" if ok else "×", F(BHS, 110), fill=GREEN if ok else RED)
        text_c(d, (960, 680), "사흘 채우고, 나흘째부터는 안 나감", F(BHS, 60), fill=INK)
    elif no == 14:
        d.rectangle([0, 0, W, CONTENT_H], fill=(246, 232, 208))
        d.rectangle([0, 640, W, CONTENT_H], fill=(205, 170, 130))
        d.rounded_rectangle([160, 420, 1000, 700], 60, fill=(170, 120, 90))
        d.rounded_rectangle([200, 350, 960, 520], 50, fill=(190, 140, 105))
        d.rounded_rectangle([1180, 560, 1700, 640], 14, fill=(150, 110, 70))   # 탁자
        phone(d, 1440, 520, "", scale=0.32, face_down=True)
        card(d, [200, 110, 1100, 280], outline=INK)
        text_c(d, (650, 195), "\"나는 틀렸어. 만 보도 못 걷는데.\"", F(PX, 48))
    elif no <= 18:
        d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
        if no == 15:
            card(d, [560, 300, 1360, 520], outline=INK)
            text_c(d, (960, 410), "몇 주 뒤, 손주가 왔어요", F(BHS, 70), fill=GREEN)
        else:
            phone(d, 640, 440, "2,900", scale=1.05, label="오늘 걸음", glow=0.8 if no >= 17 else 0)
            card(d, [1000, 180, 1800, 520], outline=INK)
            if no == 16:
                text_c(d, (1400, 300), "\"할머니,", F(BHS, 66))
                text_c(d, (1400, 400), "오늘 몇 걸음 걸었어?\"", F(BHS, 66))
            else:
                text_c(d, (1400, 280), "어제보다 +100", F(BHS, 72), fill=GREEN)
                k = pop(max(0.0, lt - 0.8) / 0.4) if no == 17 else 1.0
                text_c(d, (1400, 420), "할머니 이겼다!", F(BHS, int(84 * k + 1)), fill=RED)
            if no == 18:
                d.rounded_rectangle([1000, 600, 1800, 740], 30, fill=YELLOW)
                text_c(d, (1400, 670), "그것도 이긴 거구나", F(BHS, 60))
    elif no <= 20:
        d.rectangle([0, 0, W, CONTENT_H], fill=NAVY)
        if no == 19:
            # 높은 목표 = 까마득한 계단
            for i in range(9):
                d.rectangle([600 + i * 90, 700 - i * 70, 690 + i * 90, 760], fill=(80, 95, 130))
            text_c(d, (1440, 120), "10,000", F(BHS, 90), fill=YELLOW)
            text_c(d, (480, 320), "목표가 너무 높으면", F(BHS, 70), fill=WHITE)
            text_c(d, (480, 430), "시작도 전에 지쳐요", F(BHS, 70), fill=YELLOW)
        else:
            text_c(d, (960, 400), "영숙 씨가 몰랐던 것 하나", F(BHS, 100), fill=YELLOW)
    else:
        d.rectangle([0, 0, W, CONTENT_H], fill=CREAM)
        # 2,800 → 4,400
        a1 = 1.0
        a2 = fade_in(lt, 0.8) if no == 21 else 1.0
        card(d, [180, 260, 760, 600], outline=INK)
        text_c(d, (470, 340), "지금", F(PX, 48), fill=GRAY)
        text_c(d, (470, 460), "2,800", F(BHS, 130), fill=INK)
        if a2 > 0:
            HF_arrow(d, (800, 430), (1100, 430))
            card(d, [1140, 240, 1740, 620], fill=YELLOW, outline=INK)
            text_c(d, (1440, 330), "연구에서 차이가 보인 곳", F(PX, 40), fill=INK)
            text_c(d, (1440, 460), "약 4,400", F(BHS, 120), fill=RED)
        if no >= 22:
            chip(d, (960, 720), "+ 천육백 보쯤", F(BHS, 62), fg=YELLOW, bg=GREEN)
        if no == 23:
            chip(d, (960, 140), "이 숫자를 기억해 두세요", F(BHS, 56), fg=INK, bg=YELLOW)
        source(d, "Lee 외, JAMA Internal Medicine 2019 (미국 여성 16,741명, 평균 72세) — 2,700보 → 4,400보", y=820)
    story_frame(d)


def HF_arrow(d, p0, p1, color=GREEN, w=22, head=44):
    d.line([p0, p1], fill=color, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    pts = [p1, (p1[0] - head * math.cos(ang - 0.5), p1[1] - head * math.sin(ang - 0.5)),
           (p1[0] - head * math.cos(ang + 0.5), p1[1] - head * math.sin(ang + 0.5))]
    d.polygon(pts, fill=color)


def sc_pot(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "걸음은 화분에 물 주기")
    base = 700
    if no <= 25:
        level = 0.0 if no == 24 else min(0.55, 0.55 * lt / 3)
        pot(d, 960, base, level, t)
        if no == 25:
            watering(d, 720, 300, t)
            chip(d, (1400, 300), "첫 컵 → 쭉쭉", F(BHS, 54))
    elif no == 26:
        pot(d, 960, base, 0.55 + min(0.35, 0.35 * lt / 2.5), t)
        watering(d, 720, 300, t)
        chip(d, (1400, 300), "두 컵, 세 컵도 좋아요", F(BHS, 54))
    elif no == 27:
        pot(d, 960, base, 1.0, t, overflow=True)
        watering(d, 720, 300, t)
        chip(d, (1440, 300), "더 부으면 흘러 나와요", F(BHS, 54), bg=RED)
    else:
        # 세 컷 정리: 마름 → 촉촉 → 넘침 / 걸음: 아주 적을 때 → 조금 늘림 → 평평
        for i, (lv, ov, lab) in enumerate(((0.0, False, "아주 적게"), (0.9, False, "조금 늘리면 크게 반김"), (1.0, True, "더 늘려도 조금씩"))):
            cx = 360 + i * 600
            pot(d, cx, 640, lv, t, overflow=ov, scale=0.75)
            text_c(d, (cx, 740), lab, F(PX, 42), fill=GREEN if i == 1 else INK)
        if no >= 29:
            chip(d, (960, 230), "연구자들 말로 '평평해진다'", F(BHS, 56), fg=INK, bg=YELLOW)


def sc_manpo(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "만 보는 어디서 왔을까?")
    if no == 30:
        text_c(d, (960, 450), "10,000", F(BHS, 260), fill=(170, 170, 170))
        text_c(d, (1500, 300), "?", F(BHS, 220), fill=RED)
    elif no == 31:
        # 옛날 만보계 그림
        d.rounded_rectangle([700, 230, 1220, 700], 60, fill=(230, 230, 236), outline=INK, width=8)
        d.rounded_rectangle([770, 320, 1150, 470], 18, fill=(200, 215, 190))
        text_c(d, (960, 395), "10000", F(BHS, 96), fill=INK)
        text_c(d, (960, 590), "万歩計", F(BHS, 96), fill=RED)
        text_c(d, (960, 780), "'만보계'라는 이름에서 퍼졌다는 이야기 (언론에 널리 알려진 설명)", F(PX, 38), fill=GRAY)
    elif no == 32:
        for i, (q, src) in enumerate((("\"이 숫자는 과학적 근거가 많지 않다\"", "Lee 외, JAMA Intern Med 2019 논문 첫머리"),
                                      ("\"이 권고를 뒷받침할 근거가 적다\"", "Paluch 외, Lancet Public Health 2022 논문 첫머리"))):
            if fade_in(lt, 0.4 + i * 1.6) <= 0:
                continue
            y = 260 + i * 260
            card(d, [180, y, 1740, y + 210], outline=INK)
            text_c(d, (960, y + 80), q, F(BHS, 64), fill=INK)
            text_c(d, (960, y + 160), src, F(PX, 36), fill=GRAY)
        text_c(d, (960, 800), "만 보 목표에 대해 연구자들이 쓴 말(우리말로 옮김)", F(PX, 32), fill=GRAY)
    else:
        card(d, [260, 260, 900, 640], outline=INK)
        text_c(d, (580, 380), "만 보", F(BHS, 120), fill=GREEN)
        text_c(d, (580, 520), "잘 지은 이름", F(BHS, 64), fill=INK)
        text_c(d, (960, 450), "≠", F(BHS, 200), fill=RED)
        card(d, [1020, 260, 1660, 640], outline=INK)
        text_c(d, (1340, 450), "정답", F(BHS, 140), fill=INK)


def graph(d, box, curves, xmax=12000, a=1.0, marks=(), band=None):
    """설명용 곡선 그림(눈금 숫자 없음, 모양만): curves = [(점들 [(걸음, 0~1 높이)], 색, 이름)]."""
    x0, y0, x1, y1 = box
    d.line([(x0, y1), (x1, y1)], fill=INK, width=5)
    d.line([(x0, y0), (x0, y1)], fill=INK, width=5)
    text_c(d, (x1 - 10, y1 + 40), "하루 걸음 →", F(PX, 34), fill=INK, anchor="rm")
    text_c(d, (x0 - 10, y0 - 30), "위험 ↓", F(PX, 34), fill=INK, anchor="lm")
    for st in (2000, 4000, 6000, 8000, 10000):
        x = x0 + (x1 - x0) * st / xmax
        d.line([(x, y1), (x, y1 + 12)], fill=INK, width=3)
        text_c(d, (x, y1 + 40), f"{st // 1000}천" if st < 10000 else "1만", F(PX, 30), fill=GRAY)
    if band:
        bx0 = x0 + (x1 - x0) * band[0] / xmax
        bx1 = x0 + (x1 - x0) * band[1] / xmax
        d.rectangle([bx0, y0 + 10, bx1, y1 - 3], fill=(255, 240, 170))
        text_c(d, ((bx0 + bx1) / 2, y0 + 40), band[2], F(BHS, 40), fill=RED)
    for pts, col, name in curves:
        xy = [(x0 + (x1 - x0) * s / xmax, y0 + (y1 - y0) * (1 - v)) for s, v in pts]
        d.line(xy, fill=col, width=10, joint="curve")
        if name:
            text_c(d, (xy[-1][0] + 14, xy[-1][1]), name, F(PX, 34), fill=col, anchor="lm")
    for st, lab, col in marks:
        x = x0 + (x1 - x0) * st / xmax
        d.line([(x, y0 + 40), (x, y1)], fill=col, width=5)
        chip(d, (x, y0 + 80), lab, F(PX, 30), fg=WHITE, bg=col, pad=(14, 8))


def bend_curve(knee, xmax=12000, start=1500):
    """모양 설명용: 왼쪽에서 가파르게 내려와 knee 근처부터 평평(숫자 값 아님)."""
    out = []
    for s in np.linspace(start, xmax - 1500, 40):
        v = 0.12 + 0.78 * math.exp(-max(0.0, s - start) / (knee / 2.6))
        out.append((float(s), v))
    return out


def sc_paluch(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "연구 1 · 2022년", "Lancet Public Health · 여러 나라 15개 연구 집단, 4만 7천여 명")
    if no in (34, 35, 36, 37):
        card(d, [300, 250, 1620, 700])
        if no == 34:
            text_c(d, (960, 470), "평평해지는 지점은 몇 보?", F(BHS, 92), fill=GREEN)
        else:
            text_c(d, (960, 360), "걸음 수 재는 기계를 채우고", F(BHS, 68), fill=INK)
            if no >= 37:
                text_c(d, (960, 500), "약 7년 뒤 건강을 살펴봄", F(BHS, 68), fill=GREEN)
            text_c(d, (960, 630), "15개 연구 집단 · 47,471명", F(PX, 44), fill=GRAY)
    else:
        box = (240, 260, 1500, 720)
        curves = [(bend_curve(6500), RED, "60세 이상")]
        band = (6000, 8000, "6천~8천")
        if no >= 39:
            curves.append((bend_curve(8800), (90, 120, 200), "60세 아래"))
        graph(d, box, curves, band=band, marks=((5649, "60세 이상 가운데 값 약 5,600", GREEN),) if no == 40 else ())
        card(d, [1560, 260, 1870, 720], outline=INK)
        text_c(d, (1715, 330), "평평해진 곳", F(PX, 36), fill=GRAY)
        text_c(d, (1715, 420), "60세 이상", F(BHS, 46), fill=RED)
        text_c(d, (1715, 490), "6천~8천 보", F(BHS, 52), fill=RED)
        if no >= 39:
            text_c(d, (1715, 590), "60세 아래", F(BHS, 46), fill=(90, 120, 200))
            text_c(d, (1715, 660), "8천~1만 보", F(BHS, 52), fill=(90, 120, 200))
        text_c(d, (870, 790), "곡선은 모양을 보여 주는 설명 그림입니다(숫자는 오른쪽 칸)", F(PX, 30), fill=GRAY)
    source(d, "Paluch 외, Lancet Public Health 2022;7(3):e219–e228", y=830)


def sc_lee(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "연구 2 · 2019년", "JAMA Internal Medicine · 미국 여성 16,741명, 평균 72세")
    # 막대 네 개(사분위 가운데 걸음 수) — 높이는 걸음 수(위험 숫자는 쓰지 않음)
    vals = [("약 2,700", 2718), ("약 4,400", 4363), ("약 5,900", 5905), ("약 8,400", 8442)]
    x0 = 300
    for i, (lab, v) in enumerate(vals):
        if no == 41 and fade_in(lt, 0.4 + 0.3 * i) <= 0:
            continue
        x = x0 + i * 300
        hgt = v / 9000 * 420
        col = GREEN if i == 1 and no >= 42 else (200, 210, 205)
        if i == 0:
            col = (230, 180, 170) if no >= 42 else col
        d.rectangle([x, 720 - hgt, x + 200, 720], fill=col)
        text_c(d, (x + 100, 720 - hgt - 40), lab, F(BHS, 46), fill=INK)
    d.line([(260, 720), (1520, 720)], fill=INK, width=5)
    text_c(d, (890, 760), "하루 걸음(네 무리의 가운데 값)", F(PX, 32), fill=GRAY)
    if no >= 42:
        card(d, [1560, 240, 1880, 520], fill=YELLOW, outline=INK)
        text_c(d, (1720, 320), "4,400보 쪽이", F(PX, 38))
        text_c(d, (1720, 400), "사망률이", F(PX, 38))
        text_c(d, (1720, 470), "뚜렷하게 낮음", F(BHS, 40), fill=RED)
    if no >= 43:
        chip(d, (1720, 600), "약 7,500보에서 평평", F(BHS, 36), fg=WHITE, bg=GREEN, pad=(16, 12))
    if no == 44:
        chip(d, (400, 300), "영숙 씨 2,800보 ≈ 여기", F(BHS, 44), fg=INK, bg=YELLOW)
        d.line([(400, 330), (400, 440)], fill=INK, width=5)
    source(d, "Lee 외, JAMA Intern Med 2019;179(8):1105–1112 (평균 4.3년 추적)", y=830)


def sc_recap(im, d, t, info):
    title_bar(d, "잠깐 정리")
    for i, (a, b) in enumerate((("아주 적게 걷던 분", "조금만 늘려도 차이"), ("60세 넘으면", "6천~8천 보 근처면 거의 평평"))):
        y = 250 + i * 240
        card(d, [200, y, 1720, y + 190])
        text_c(d, (520, y + 95), a, F(BHS, 60), fill=GREEN)
        text_c(d, (1250, y + 95), b, F(BHS, 60), fill=RED if i else INK)


def sc_ding(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "연구 3 · 2025년 (가장 최근)", "Lancet Public Health · 57개 연구를 모아 다시 정리")
    if no == 46:
        card(d, [500, 260, 1420, 680])
        text_c(d, (960, 430), "57개 연구", F(BHS, 150), fill=GREEN)
        text_c(d, (960, 590), "모아서 다시 정리", F(PX, 52), fill=GRAY)
    else:
        card(d, [180, 240, 900, 720], outline=INK)
        text_c(d, (540, 320), "하루 2천 보와 비교해", F(PX, 42), fill=GRAY)
        text_c(d, (540, 420), "7천 보", F(BHS, 100), fill=GREEN)
        text_c(d, (540, 540), "사망 위험 47% 낮음", F(BHS, 58), fill=RED)
        text_c(d, (540, 640), "(관련이 있었다 · 원인은 아님)", F(PX, 34), fill=GRAY)
        if no >= 48:
            graph(d, (1020, 300, 1800, 690), [(bend_curve(5500), RED, "")], band=(5000, 7000, "5천~7천에서 꺾임"))
    source(d, "Ding 외, Lancet Public Health 2025 (2,000보 대비 7,000보 위험비 0.53, 14개 연구)", y=830)


def sc_answer(im, d, t, info):
    no = no_of(info)
    if no == 49:
        title_bar(d, "세 연구가 가리키는 곳")
        k = pop(info["lt"] / 0.45)
        d.rounded_rectangle([200, 260, 1720, 640], 44, fill=YELLOW, outline=INK, width=8)
        text_c(d, (960, 360), "60세가 넘으셨다면", F(BHS, int(70 * k + 1)), fill=INK)
        text_c(d, (960, 510), "만 보가 아니라 6천~8천 보 근처", F(BHS, int(86 * k + 1)), fill=RED)
        source(d, "Paluch 2022 · Lee 2019 · Ding 2025", y=760)
    elif no == 50:
        title_bar(d, "세계보건기구(WHO)도")
        card(d, [260, 260, 1660, 640])
        text_c(d, (960, 390), "조금이라도 움직이는 게", F(BHS, 80), fill=INK)
        text_c(d, (960, 520), "안 움직이는 것보다 낫다", F(BHS, 80), fill=GREEN)
        source(d, "WHO 신체활동·좌식행동 지침 2020 (\"Doing some physical activity is better than doing none\")", y=760)
    else:
        title_bar(d, "하나만 짚고 가요")
        card(d, [260, 240, 900, 620])
        text_c(d, (580, 380), "함께 움직임", F(BHS, 70), fill=GREEN)
        text_c(d, (580, 500), "= 관련", F(BHS, 70), fill=GREEN)
        text_c(d, (960, 430), "≠", F(BHS, 160), fill=RED)
        card(d, [1020, 240, 1660, 620])
        text_c(d, (1340, 380), "걸음만으로", F(BHS, 64), fill=INK)
        text_c(d, (1340, 500), "다 정해짐", F(BHS, 64), fill=INK)


CHECKS = ["하루 3천 보 아래인 날이 일주일에 절반 넘는다", "하루 대부분을 앉거나 누워서 보낸다",
          "걷고 나면 무릎·발목이 다음 날까지 아프다", "조금만 걸어도 가슴이 답답·숨참·어지럼",
          "지난 1년 사이에 넘어진 적이 있다"]


def sc_check(im, d, t, info):
    no = no_of(info)
    title_bar(d, "내 걸음은 어디쯤? 다섯 가지")
    shown = min(5, max(0, no - 52))
    for i in range(5):
        y = 200 + i * 118
        on = i < shown
        hi = no >= 58 and ((no == 58 and i < 2) or (no == 59 and i >= 2))
        fill = YELLOW if hi else (WHITE if on else (240, 236, 226))
        d.rounded_rectangle([140, y, 1760, y + 100], 26, fill=fill, outline=GREEN if on else (220, 215, 205), width=4)
        text_c(d, (225, y + 50), ["첫째", "둘째", "셋째", "넷째", "다섯째"][i], F(BHS, 38), fill=GREEN if on else GRAY)
        if on:
            text_c(d, (320, y + 50), CHECKS[i], F(PX, 46), anchor="lm")
    if no == 58:
        chip(d, (1500, 790), "→ 오늘 영상이 딱", F(BHS, 46))
    if no == 59:
        chip(d, (1440, 790), "→ 먼저 담당 의사와 상의", F(BHS, 46), bg=RED)


def sc_three(im, d, t, info):
    no = no_of(info)
    title_bar(d, "돈 안 들고, 집에서도, 내일부터")
    items = ["내 걸음부터 알기", "지금보다 조금 더", "다리 힘과 균형 더하기"]
    for i, s in enumerate(items):
        x = 360 + i * 600
        a = fade_in(info["lt"], 0.4 + 0.5 * i)
        if a <= 0:
            continue
        d.ellipse([x - 130, 250, x + 130, 510], fill=GREEN)
        text_c(d, (x, 380), str(i + 1), F(BHS, 170), fill=YELLOW)
        text_c(d, (x, 610), s, F(BHS, 52), fill=INK)


def sc_know(im, d, t, info):
    no = no_of(info)
    title_bar(d, "실천 1 · 내 걸음부터 알기")
    phone(d, 470, 470, "3,120", scale=1.0, label="오늘 걸음")
    if no == 62:
        card(d, [820, 280, 1780, 520], outline=INK)
        text_c(d, (1300, 360), "\"걸음 수 어디서 봐?\"", F(BHS, 64))
        text_c(d, (1300, 450), "자녀분·손주에게 한마디", F(PX, 44), fill=GRAY)
    if no == 63:
        vals = ["3,120", "2,650", "3,480"]
        for i, v in enumerate(vals):
            if fade_in(info["lt"], 0.4 + 0.6 * i) <= 0:
                continue
            x = 940 + i * 280
            d.rounded_rectangle([x, 240, x + 240, 470], 20, fill=WHITE, outline=INK, width=4)
            d.rectangle([x, 240, x + 240, 300], fill=RED)
            text_c(d, (x + 120, 270), f"{i + 1}일째", F(PX, 34), fill=WHITE)
            text_c(d, (x + 120, 390), v, F(BHS, 56), fill=GREEN)
        if fade_in(info["lt"], 2.6) > 0:
            chip(d, (1360, 600), "사흘 평균 = 내 출발점", F(BHS, 56), fg=INK, bg=YELLOW)
        text_c(d, (1360, 720), "(예시 숫자)", F(PX, 32), fill=GRAY)


def sc_more(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "실천 2 · 지금보다 조금 더")
    if no <= 67:
        steps = [("2천대", (200, 200, 200)), ("4천", GREEN), ("6천", GREEN), ("7천 근처", GREEN)]
        for i, (lab, col) in enumerate(steps):
            show = no >= 66 and (i <= 1 or no >= 67)
            if no == 65:
                show = i == 0
            if no == 64:
                show = False
            if not show:
                continue
            x = 260 + i * 380
            y = 700 - i * 120
            d.rectangle([x, y, x + 360, 760], fill=col if i else (215, 210, 200))
            text_c(d, (x + 180, y + 60), lab, F(BHS, 60), fill=WHITE if i else INK)
        if no == 64:
            text_c(d, (960, 450), "목표 = 내 출발점보다 조금 더", F(BHS, 80), fill=GREEN)
        if no == 65:
            text_c(d, (1180, 360), "만 보", F(BHS, 80), fill=(160, 160, 160))
            d.line([(1060, 400), (1300, 320)], fill=RED, width=12)
            text_c(d, (1180, 480), "조금씩 시작해 차차 늘리기 (WHO)", F(PX, 46), fill=INK)
        if no == 66:
            chip(d, (1200, 300), "4천 보에서도 연구에서 차이", F(BHS, 46), fg=INK, bg=YELLOW)
        if no == 67:
            chip(d, (1300, 230), "한 번에 한 계단씩", F(BHS, 56))
    elif no <= 69:
        parts = [("아침", "쓰레기 버리러 나간 김에\n단지 한 바퀴"), ("점심", "장 보러 갈 때\n한 정거장 먼저 내리기"),
                 ("저녁", "통화는 서서\n거실을 오가며")]
        for i, (a, b) in enumerate(parts):
            if no == 69 and fade_in(lt, i * 1.6) <= 0:
                continue
            if no == 68 and i:
                continue
            x = 340 + i * 620
            card(d, [x - 270, 240, x + 270, 700], outline=INK)
            d.rounded_rectangle([x - 270, 240, x + 270, 330], 36, fill=GREEN)
            text_c(d, (x, 285), a, F(BHS, 60), fill=YELLOW)
            for j, row in enumerate(b.split("\n")):
                text_c(d, (x, 450 + j * 80), row, F(PX, 44))
        if no == 68:
            text_c(d, (1250, 470), "하루를 셋으로 나눠서", F(BHS, 80), fill=GREEN)
    elif no == 70:
        d.rectangle([0, 0, W, CONTENT_H], fill=SKY)
        HF.snow(d, t, (0, 0, W, CONTENT_H), n=90, seed=5)
        card(d, [360, 280, 1560, 600], outline=INK)
        text_c(d, (960, 380), "길이 얼었으면", F(BHS, 76), fill=RED)
        text_c(d, (960, 500), "실내에서 걸음 채우기", F(BHS, 76), fill=GREEN)
    else:
        # 텔레비전 광고 + 거실 한 바퀴
        d.rounded_rectangle([200, 220, 900, 640], 26, fill=(30, 30, 34))
        d.rectangle([230, 250, 870, 610], fill=(40, 60, 95))
        text_c(d, (550, 430), "광고", F(BHS, 120), fill=YELLOW)
        d.ellipse([1100, 240, 1700, 640], outline=GREEN, width=16)
        d.polygon([(1660, 330), (1720, 390), (1630, 410)], fill=GREEN)
        text_c(d, (1400, 440), "거실 한 바퀴", F(BHS, 66), fill=GREEN)
        chip(d, (960, 760), "이것도 다 걸음", F(BHS, 54), fg=INK, bg=YELLOW)


def sc_balance(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    title_bar(d, "실천 3 · 걷기에 다리 힘과 균형 더하기")
    if no == 72:
        paste_char(im, 1500, 845, 760)
        text_c(d, (700, 420), "걷기 + 다리 힘 + 균형", F(BHS, 80), fill=GREEN)
    elif no in (73, 74):
        card(d, [180, 230, 1740, 720], outline=INK)
        text_c(d, (960, 300), "넘어짐을 줄이는 운동 연구 정리 (지역사회 어르신, 무작위 시험 108개)", F(PX, 38), fill=GRAY)
        if no == 74:
            k = pop(lt / 0.4)
            text_c(d, (560, 440), "운동하면", F(BHS, 64), fill=INK)
            text_c(d, (560, 570), "넘어짐 23% ↓", F(BHS, int(84 * k + 1)), fill=RED)
            if fade_in(lt, info["meta"]["dur"] * 0.35) > 0:
                d.line([(960, 360), (960, 690)], fill=(210, 210, 210), width=4)
                text_c(d, (1350, 440), "줄인 운동 = 주로 균형 운동", F(BHS, 50), fill=GREEN)
                text_c(d, (1350, 560), "걷기만 하는 운동은", F(PX, 44), fill=INK)
                text_c(d, (1350, 630), "효과가 아직 분명하지 않음", F(BHS, 44), fill=GRAY)
        else:
            text_c(d, (960, 480), "왜 걷기만으로는 부족할까요?", F(BHS, 80), fill=GREEN)
        source(d, "Sherrington 외, Cochrane 2019 (넘어지는 횟수 비율비 0.77, 근거 확실성 높음)", y=800)
    elif no == 75:
        card(d, [260, 240, 1660, 680])
        text_c(d, (960, 340), "세계보건기구 · 65세 이상", F(PX, 46), fill=GRAY)
        text_c(d, (960, 460), "균형과 근력을 함께 쓰는 활동", F(BHS, 76), fill=GREEN)
        text_c(d, (960, 590), "일주일에 3일 이상", F(BHS, 90), fill=RED)
        source(d, "WHO 신체활동·좌식행동 지침 2020", y=760)
    else:
        HF_chair(d, 1350, 800)
        paste_char(im, 640, 845, 650)
        if no == 76:
            chip(d, (1350, 220), "바퀴 없는 튼튼한 의자 하나 (식탁 의자)", F(BHS, 48))
        else:
            d.rounded_rectangle([960, 180, 1860, 330], 30, fill=RED)
            text_c(d, (1410, 255), "아프거나 어지러우면 바로 멈추기", F(BHS, 50), fill=WHITE)


def HF_chair(d, cx, floor):
    wood = (176, 120, 70)
    d.rectangle([cx - 150, floor - 330, cx + 150, floor - 300], fill=wood)       # 앉는 판
    for x in (cx - 140, cx + 120):
        d.rectangle([x, floor - 300, x + 22, floor], fill=wood)
    d.rectangle([cx + 120, floor - 720, cx + 142, floor - 300], fill=wood)       # 등받이 기둥
    d.rectangle([cx + 100, floor - 720, cx + 162, floor - 680], fill=wood)


def sc_wrap(im, d, t, info):
    title_bar(d, "수고하셨습니다")
    paste_char(im, 1560, 845, 780)
    card(d, [120, 240, 1220, 700])
    text_c(d, (670, 340), "발뒤꿈치 들기 + 한 발 서기", F(BHS, 64), fill=GREEN)
    text_c(d, (670, 460), "일주일에 사흘 이상", F(BHS, 76), fill=RED)
    text_c(d, (670, 580), "텔레비전 광고 시간에", F(BHS, 64), fill=INK)
    source(d, "WHO 지침 2020 (균형·근력 주 3일 이상)의 좋은 첫걸음", y=780)


def calendar_steps(d, box, filled, vals, today=None):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 24, fill=WHITE, outline=INK, width=5)
    d.rectangle([x0, y0, x1, y0 + 90], fill=RED)
    text_c(d, ((x0 + x1) // 2, y0 + 45), "달력 · 오늘 걸음", F(BHS, 52), fill=WHITE)
    cw, ch = (x1 - x0 - 40) / 7, (y1 - y0 - 130) / 4
    for i in range(28):
        cx = x0 + 20 + (i % 7) * cw
        cy = y0 + 110 + (i // 7) * ch
        fill = YELLOW if today == i else None
        d.rectangle([cx + 4, cy + 4, cx + cw - 4, cy + ch - 4], fill=fill, outline=(200, 200, 200), width=2)
        if i < filled:
            text_c(d, (cx + cw / 2, cy + ch / 2), vals[i % len(vals)], F(BHS, int(ch * 0.36)), fill=GREEN)


def sc_today(im, d, t, info):
    no = no_of(info)
    title_bar(d, "딱 하나만 고른다면")
    phone(d, 400, 470, "3,560", scale=0.95)
    calendar_steps(d, [760, 170, 1780, 800], 9, ["3,120", "2,650", "3,480", "3,300", "3,560"], today=9 if no >= 82 else None)
    if no >= 82:
        chip(d, (400, 800), "자기 전에 확인 → 달력에", F(BHS, 40), fg=INK, bg=YELLOW)


def sc_ending(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=(250, 238, 214))
    if no == 84:
        text_c(d, (960, 420), "영숙 씨 이야기, 끝", F(BHS, 100), fill=GREEN)
    else:
        vals = ["2,800", "3,100", "3,000", "3,400", "3,600", "3,900", "4,100", "4,200", "4,050", "4,300"]
        calendar_steps(d, [140, 150, 1100, 800], 26, vals)
        if no == 85:
            card(d, [1180, 240, 1820, 520], outline=INK)
            text_c(d, (1500, 330), "손주가 오면", F(PX, 48), fill=GRAY)
            text_c(d, (1500, 430), "달력부터 보여 줌", F(BHS, 56), fill=GREEN)
        if no == 86:
            chip(d, (1500, 300), "3천 근처 → 4천대", F(BHS, 56), fg=INK, bg=YELLOW)
            chip(d, (1500, 430), "광고 시간엔 발뒤꿈치 들기", F(BHS, 44))
        if no == 87:
            card(d, [1180, 220, 1820, 620], outline=INK)
            text_c(d, (1500, 320), "만 보는 아직", F(PX, 48), fill=GRAY)
            text_c(d, (1500, 420), "그래도", F(BHS, 60), fill=INK)
            text_c(d, (1500, 520), "한숨은 이제 그만", F(BHS, 60), fill=RED)
        text_c(d, (620, 830), "(이야기 속 예시 숫자)", F(PX, 30), fill=GRAY)
    story_frame(d)


SUMMARY = ["만 보는 이름이었지 정답이 아니었다", "60세 이상, 6천~8천 보 근처에서 거의 평평 · 적게 걸으면 조금만 늘려도 차이",
           "내 걸음 알기 → 조금 더 → 의자로 다리 힘과 균형"]


def sc_summary(im, d, t, info):
    no = no_of(info)
    title_bar(d, "오늘 세 줄 정리")
    for i, s in enumerate(SUMMARY):
        if no < 89 + i:
            continue
        y = 220 + i * 190
        card(d, [100, y, 1820, y + 160])
        d.ellipse([130, y + 30, 230, y + 130], fill=YELLOW)
        text_c(d, (180, y + 80), str(i + 1), F(BHS, 64))
        text_c(d, (270, y + 80), s, F(PX, 48 if len(s) < 34 else 42), anchor="lm")


def sc_notice(im, d, t, info):
    d.rectangle([0, 0, W, CONTENT_H], fill=WHITE)
    card(d, [200, 200, 1720, 640], outline=GREEN)
    text_c(d, (960, 320), "이 영상은 일반적인 건강 정보이며", F(BHS, 60), fill=INK)
    text_c(d, (960, 410), "진료를 대신하지 않습니다.", F(BHS, 60), fill=INK)
    text_c(d, (960, 530), "지병이 있거나 약을 드시는 분은 꼭 담당 의사와 상의하세요.", F(PX, 42), fill=RED)


def sc_comment(im, d, t, info):
    no = no_of(info)
    title_bar(d, "어제 걸음 수, 댓글에 숫자 하나")
    for i, (n, s) in enumerate((("1", "3천 보 아래"), ("2", "3천~6천 보"), ("3", "6천 보 넘게"))):
        x = 360 + i * 600
        card(d, [x - 250, 240, x + 250, 640], outline=INK)
        text_c(d, (x, 380), n, F(BHS, 200), fill=RED)
        text_c(d, (x, 560), s, F(BHS, 54), fill=INK)
    if no >= 94:
        chip(d, (960, 760), "운동 따라 하셨으면 숫자 옆에 '했어요'", F(BHS, 50), fg=INK, bg=YELLOW)


def sc_close(im, d, t, info):
    d.rectangle([0, 0, W, CONTENT_H], fill=GREEN)
    paste_char(im, 1560, 845, 800)
    text_c(d, (700, 380), "건강을 읽는 시간", F(BHS, 120), fill=YELLOW)
    text_c(d, (700, 520), "끝까지 함께해 주셔서 고맙습니다", F(PX, 54), fill=WHITE)


SCENES = [
    ("1", "3", sc_hook), ("4", "4", sc_study), ("5", "7", sc_promise),
    ("8", "23", sc_story), ("24", "29", sc_pot), ("30", "33", sc_manpo),
    ("34", "40", sc_paluch), ("41", "44", sc_lee), ("45", "45", sc_recap), ("46", "48", sc_ding), ("49", "51", sc_answer),
    ("52", "59", sc_check), ("60", "60", sc_three), ("61", "63", sc_know), ("64", "71", sc_more),
    ("72", "77", sc_balance), ("78", "78", HF.sc_video), ("79", "79", HF.sc_video), ("80", "80", sc_wrap),
    ("81", "83", sc_today), ("84", "87", sc_ending),
    ("88", "91", sc_summary), ("92", "92", sc_notice), ("93", "95", sc_comment), ("96", "96", sc_close),
]
SAFETY_FROM, SAFETY_TO = "72", "80"
BLOCK_ENDS = {"7", "23", "33", "51", "59", "80", "87"}
CHAPTERS = [("B1 만 보, 꼭 채워야 할까", "1"), ("B2 영숙 씨 이야기", "8"), ("B3 화분과 만 보의 유래", "24"),
            ("B4 연구 세 개", "34"), ("B5 내 걸음 점검", "52"), ("B6 실천 3가지", "60"),
            ("발뒤꿈치 들기 같이 하기", "78"), ("한 발 서기 같이 하기", "79"), ("B7 오늘 할 일", "81"), ("B8 정리", "88")]


# ───────────────────────── 시간표 ─────────────────────────

def build_timeline():
    meta = json.load(open(os.path.join(VOICE_DIR, "timing.json"), encoding="utf-8"))
    order = [no for no, _ in TTS.lines()]
    tl, t = [], 0.6
    for no in order:
        m = meta[no]
        gap = GAP_BLOCK if no in BLOCK_ENDS else GAP_LINE
        if "video" in m:
            gap = 0.3
        tl.append({"no": no, "start": t, "dur": m["dur"], "end": t + m["dur"] + gap, "meta": m,
                   "text": TTS.clean(m["text"])})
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


TL, TOTAL = None, None
LESSON_AT = None


def frame_at(t):
    global TL, TOTAL, LESSON_AT
    if TL is None:
        TL, TOTAL = build_timeline()
        LESSON_AT = next(x["start"] for x in TL if x["no"] == "78")
    i = 0
    for k, x in enumerate(TL):
        if x["start"] <= t:
            i = k
    x = TL[i]
    lt = t - x["start"]
    im = canvas()
    d = ImageDraw.Draw(im)
    info = {"line": x["no"], "lt": lt, "meta": x["meta"], "lesson_at": LESSON_AT}
    x["scene"](im, d, t - x["scene_start"], info)
    if lt < 0.18 and i > 0 and TL[i - 1]["scene"] is not x["scene"]:
        prev = canvas()
        p = TL[i - 1]
        p["scene"](prev, ImageDraw.Draw(prev), t - p["scene_start"],
                   {"line": p["no"], "lt": t - p["start"], "meta": p["meta"], "lesson_at": LESSON_AT})
        im = Image.blend(prev, im, lt / 0.18)
    d = ImageDraw.Draw(im)
    if "video" in x["meta"]:
        return im
    if x["safety"]:
        d.rectangle([0, H - 52, W, H], fill=INK)
        text_c(d, (W / 2, H - 26), SAFETY, F(PB, 30), fill=WHITE)
    if lt <= x["dur"] + 0.25:
        HF.draw_sub(im, x, lt, x["safety"])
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
    import wave
    sr = TTS.SR
    buf = np.zeros(int((total + 1) * sr), np.float32)
    for x in tl:
        with wave.open(os.path.join(VOICE_DIR, f"line_{x['no']}.wav")) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        s = int(x["start"] * sr)
        buf[s:s + len(a)] += a
    buf = buf[:int(total * sr)]
    buf = buf / (np.abs(buf).max() or 1) * 0.89
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())


def chapters(tl):
    out = []
    for name, first in CHAPTERS:
        s = next(v for v in tl if v["no"] == first)["start"] if first != "1" else 0.0
        out.append(f"{int(s // 60)}:{int(s % 60):02d} {name}")
    return out


def main():
    tl, total = build_timeline()
    if "--still" in sys.argv:
        no = sys.argv[sys.argv.index("--still") + 1]
        x = next(v for v in tl if v["no"] == no)
        frame_at(x["start"] + min(x["dur"] * 0.7, x["dur"] - 0.1)).save(os.path.join(OUT, f"_still_{no}.png"))
        return
    if "--sheet" in sys.argv:
        nos = [x["no"] for x in tl if "video" not in x["meta"]]
        ims = []
        for no in nos:
            x = next(v for v in tl if v["no"] == no)
            ims.append(frame_at(x["start"] + min(x["dur"] * 0.75, x["dur"] - 0.1)).resize((384, 216)))
        cols = 8
        sheet = Image.new("RGB", (384 * cols, 216 * math.ceil(len(ims) / cols)), WHITE)
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 384, (i // cols) * 216))
            ImageDraw.Draw(sheet).text(((i % cols) * 384 + 6, (i // cols) * 216 + 4), nos[i], fill=RED, font=F(BHS, 28))
        sheet.save(os.path.join(OUT, "_h002_sheet.png"))
        print(len(ims), "장")
        return
    t0 = time.time()
    build = os.path.join(OUT, "_build_h002")
    os.makedirs(build, exist_ok=True)
    n = int(total * FPS)
    workers = int(os.environ.get("WORKERS", str(os.cpu_count() or 4)))
    step = math.ceil(n / workers)
    parts = [(k, k * step, min(n, (k + 1) * step), os.path.join(build, f"part{k}.mp4")) for k in range(workers)]
    with Pool(workers) as pool:
        pool.map(render_part, parts)
    with open(os.path.join(build, "list.txt"), "w") as f:
        for _, _, _, p in parts:
            f.write(f"file '{p}'\n")
    wav = os.path.join(build, "voice.wav")
    build_audio(tl, total, wav)
    out = os.path.join(OUT, "h002_steps_long.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(build, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    for f_ in os.listdir(build):
        os.remove(os.path.join(build, f_))
    os.rmdir(build)
    ch = chapters(tl)
    print(out, f"길이 {total:.1f}초", f"렌더 {time.time() - t0:.0f}초")
    print("\n".join(ch))
    json.dump({"total": total, "render_sec": round(time.time() - t0), "chapters": ch,
               "lesson_at": next(v["start"] for v in tl if v["no"] == "78")},
              open(os.path.join(OUT, "h002_steps_long.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
