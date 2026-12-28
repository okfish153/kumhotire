"""H004 롱폼 「"거의 다 왔어요"는 거짓말이 아니었습니다」 렌더러 (1080p 30fps).

h003_stairs.py와 같은 틀(h001_fall.py 도우미 재사용): 대본 docs/h004_hiking_script.md 문장 →
문장별 음성(h004_tts.py, assets/voice/h004/) → 장면 함수(직접 그린 카드·도표·그림문자) → 63·65번은 수업판 영상(sc_video).
근육 장면은 직접 그리지 않고 한국어 라벨 해부도(kb1_a03 해설판, commons_ko/1105_back_ko 조각, OpenStax CC BY 4.0)를 그대로 씀.
숫자는 근거 카드 그대로(교훈 17: 수치 없는 곡선 금지). 사람 모양은 얼굴 없는 그림문자(실제 인물·사진 아님).

python3 h004_hiking.py --still 12 / --sheet / (렌더)
"""
import json
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_fall as HF  # noqa: E402
import h003_stairs as S3  # noqa: E402
import h004_tts as TTS  # noqa: E402

W, H, FPS = HF.W, HF.H, HF.FPS
CREAM, GREEN, YELLOW, INK, RED = HF.CREAM, HF.GREEN, HF.YELLOW, HF.INK, HF.RED
LGREEN, WHITE = HF.LGREEN, HF.WHITE
GRAY = (110, 110, 110)
BHS, PX, PB = HF.BHS, HF.PX, HF.PB
F, text_c, card, title_bar, source = HF.F, HF.text_c, HF.card, HF.title_bar, HF.source
paste_char, pop, canvas = HF.paste_char, HF.pop, HF.canvas
CONTENT_H = HF.CONTENT_H
VOICE_DIR = TTS.OUT
OUT = os.path.join(HERE, "output")
SCN = os.path.join(HERE, "assets", "scenes", "h004")
ANAT = os.path.join(HERE, "assets", "expert", "commons_ko")
SAFETY = "의자·벽을 잡고 하세요 · 아프거나 가슴이 답답하거나 어지러우면 바로 멈추세요"
GAP_LINE, GAP_BLOCK = 0.45, 1.0
SKY, HILL, HILL_D, PATH = (226, 238, 232), (150, 190, 150), (112, 158, 116), (214, 196, 160)
JACKET_A, JACKET_B = (214, 96, 52), (60, 104, 170)
fade_in, img, arrow, plate = S3.fade_in, S3.img, S3.arrow, S3.plate
_text_c = HF.text_c


def text_c(d, xy, s, font, **kw):
    """굵은 제목 글꼴(BHS)에 없는 글자(가운뎃점·말줄임표·도 기호)는 바꿔 씀(교훈 23)."""
    if "BlackHanSans" in getattr(font, "path", ""):
        s = s.replace(" · ", ", ").replace("·", ", ").replace("…", "...").replace("°C", "도")
    return _text_c(d, xy, s, font, **kw)


def chip(d, xy, s, font=None, fg=WHITE, bg=GREEN):
    font = font or F(BHS, 46)
    if "BlackHanSans" in getattr(font, "path", ""):
        s = s.replace(" · ", ", ").replace("·", ", ").replace("…", "...")
    w = font.getlength(s)
    x, y = xy
    h = font.size + 28
    d.rounded_rectangle([x - w / 2 - 28, y - h / 2, x + w / 2 + 28, y + h / 2], int(h / 2), fill=bg)
    _text_c(d, (x, y + 2), s, font, fill=fg)


def no_of(info):
    return int(info["line"])


def dur_frac(info, k):
    return info["lt"] > info["meta"]["dur"] * k


# ───────────────────────── 그림 도우미 ─────────────────────────

def mountain(d, slope=True):
    d.rectangle([0, 0, W, CONTENT_H], fill=SKY)
    d.polygon([(0, CONTENT_H), (0, 700), (700, 300), (1150, 120), (1920, 420), (1920, CONTENT_H)], fill=HILL)
    d.polygon([(0, CONTENT_H), (0, 760), (900, 380), (1920, 640), (1920, CONTENT_H)], fill=HILL_D)
    if slope:
        d.line([(80, 830), (560, 640), (980, 470), (1350, 330), (1700, 200)], fill=PATH, width=46, joint="curve")
    for x, y, s in ((300, 720, 1.0), (1500, 360, 0.8), (1720, 560, 1.1), (180, 600, 0.7)):
        d.polygon([(x, y - 90 * s), (x - 45 * s, y), (x + 45 * s, y)], fill=(70, 120, 80))
        d.rectangle([x - 8 * s, y, x + 8 * s, y + 25 * s], fill=(110, 80, 50))


def path_y(x):
    return 830 - (x - 80) * 0.389


def hiker(d, x, y, s=1.0, col=JACKET_A, facing=1, step=0.0, pole=False, halo=False, sweat=False, run=False):
    """얼굴 없는 등산객 그림문자. (x, y) = 발 위치."""
    f = facing
    lean = (10 if run else 4) * f * s
    hip = (x + lean * 0.3, y - 95 * s)
    sh = (x + lean, y - 175 * s)
    head = (sh[0] + 6 * f * s, sh[1] - 38 * s)
    a = 22 * s * (1.4 if run else 1.0)
    k = math.sin(step * 2 * math.pi)
    for sg in (1, -1):
        fx = x + sg * a * k
        d.line([hip, ((hip[0] + fx) / 2 + 6 * f * s, y - 48 * s), (fx, y)], fill=(50, 50, 60), width=int(16 * s), joint="curve")
        xa, xb = sorted((fx - 12 * s * f, fx + 16 * s * f))
        d.ellipse([xa, y - 6 * s, xb, y + 5 * s], fill=(70, 60, 50))
    d.rounded_rectangle([sh[0] - 30 * s - (14 * s if f > 0 else 0), sh[1] - 4 * s, sh[0] - 8 * s, hip[1] - 4 * s], int(10 * s),
                        fill=(120, 90, 60)) if f > 0 else d.rounded_rectangle([sh[0] + 8 * s, sh[1] - 4 * s, sh[0] + 44 * s, hip[1] - 4 * s], int(10 * s), fill=(120, 90, 60))
    d.line([sh, hip], fill=col, width=int(40 * s))
    d.ellipse([head[0] - 22 * s, head[1] - 22 * s, head[0] + 22 * s, head[1] + 22 * s], fill=(238, 200, 170))
    d.pieslice([head[0] - 24 * s, head[1] - 30 * s, head[0] + 24 * s, head[1] + 6 * s], 180, 360, fill=col)
    hand = (sh[0] + 34 * f * s, hip[1] + 4 * s)
    d.line([(sh[0], sh[1] + 8 * s), hand], fill=col, width=int(14 * s))
    if pole:
        d.line([hand, (hand[0] + 18 * f * s, y + 2)], fill=(90, 90, 100), width=int(6 * s))
    if halo:
        d.ellipse([head[0] - 30 * s, head[1] - 62 * s, head[0] + 30 * s, head[1] - 44 * s], outline=YELLOW, width=int(7 * s))
    if sweat:
        for dx, dy in ((-34, -10), (-44, 14)):
            d.ellipse([head[0] + dx * s * f - 6 * s, head[1] + dy * s - 9 * s, head[0] + dx * s * f + 6 * s, head[1] + dy * s + 9 * s],
                      fill=(120, 170, 230))
    if run:
        for i in range(3):
            yy = hip[1] - 30 * s + i * 30 * s
            d.line([(x - 70 * f * s - i * 10 * s, yy), (x - 130 * f * s - i * 10 * s, yy)], fill=(255, 255, 255), width=int(6 * s))
    return head


def bubble(d, xy, s, font=None, w=None, tail=(-1, 1), fill=WHITE):
    font = font or F(BHS, 52)
    tw = w or font.getlength(s) + 70
    x, y = xy
    h = font.size + 50
    d.rounded_rectangle([x - tw / 2, y - h / 2, x + tw / 2, y + h / 2], 34, fill=fill, outline=INK, width=5)
    tx = x + tail[0] * tw * 0.25
    d.polygon([(tx - 18, y + h / 2 - 3), (tx + 18, y + h / 2 - 3), (tx + tail[0] * 30, y + h / 2 + 40 * tail[1])],
              fill=fill, outline=INK)
    d.line([(tx - 16, y + h / 2 - 2), (tx + 16, y + h / 2 - 2)], fill=fill, width=6)
    text_c(d, (x, y + 2), s, font, fill=INK)


def big_card(d, lines, k=1.0, fill=YELLOW, box=(170, 220, 1750, 640)):
    d.rounded_rectangle(list(box), 44, fill=fill, outline=INK, width=8)
    cy = (box[1] + box[3]) / 2
    n = len(lines)
    for i, (s, size, col) in enumerate(lines):
        y = cy + (i - (n - 1) / 2) * size * 1.35
        text_c(d, ((box[0] + box[2]) / 2, y), s, F(BHS, int(size * k + 1)), fill=col)


def window(im, d, name, box, label=None):
    x0, y0, x1, y1 = box
    p = img(os.path.join(SCN, f"{name}.png"), (x1 - x0, y1 - y0))
    mask = Image.new("L", p.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 30, fill=255)
    ox = x0 + (x1 - x0 - p.width) // 2
    im.paste(p.convert("RGB"), (ox, y0), mask)
    d.rounded_rectangle([ox, y0, ox + p.width, y0 + p.height], 30, outline=GREEN, width=6)
    if label:
        chip(d, (ox + p.width / 2, y0 + p.height - 50), label)


def hbar(d, items, box, vmax, show=None, hl=None):
    """가로 막대(숫자는 근거 카드 그대로). items = [(이름, 값, 글자, 색)]."""
    x0, y0, x1, y1 = box
    n = len(items)
    rh = (y1 - y0) / n
    for i, (name, v, lab, col) in enumerate(items):
        if show is not None and i >= show:
            continue
        y = y0 + i * rh
        text_c(d, (x0 + 260, y + rh / 2), name, F(PX, 44), anchor="rm")
        w = max(8, (x1 - x0 - 520) * v / vmax)
        d.rounded_rectangle([x0 + 290, y + rh * 0.2, x0 + 290 + w, y + rh * 0.8], 14, fill=col)
        text_c(d, (x0 + 310 + w, y + rh / 2), lab, F(BHS, 52), fill=RED if hl == i else INK, anchor="lm")


def calendar(d, x0, y0, marks, cell=150):
    days = ["월", "화", "수", "목", "금", "토", "일"]
    for i, dy in enumerate(days):
        x = x0 + i * cell
        d.rounded_rectangle([x, y0, x + cell - 14, y0 + cell + 40], 18, fill=WHITE, outline=GREEN, width=4)
        text_c(d, (x + (cell - 14) / 2, y0 + 30), dy, F(BHS, 38), fill=GREEN)
        m = marks.get(i)
        cx, cy = x + (cell - 14) / 2, y0 + 110
        if m == "o":
            d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], outline=RED, width=9)
        elif m == "x":
            d.line([(cx - 34, cy - 34), (cx + 34, cy + 34)], fill=GRAY, width=9)
            d.line([(cx + 34, cy - 34), (cx - 34, cy + 34)], fill=GRAY, width=9)
        elif m:
            text_c(d, (cx, cy), m, F(BHS, 40), fill=INK)


def gmed_tile(im, d, box, lt):
    """OpenStax 1105 뒷모습 조각 + 중간볼기근 노랑 고리(h004 수업판과 같은 자리)."""
    x0, y0, x1, y1 = box
    p = img(os.path.join(ANAT, "1105_back_ko.png"))
    crop = p.crop((380, 600, 800, 880))
    sc = min((x1 - x0) / crop.width, (y1 - y0) / crop.height)
    c = crop.resize((int(crop.width * sc), int(crop.height * sc)), Image.LANCZOS)
    ox, oy = x0 + ((x1 - x0) - c.width) // 2, y0
    d.rounded_rectangle([ox - 10, oy - 10, ox + c.width + 10, oy + c.height + 10], 20, fill=WHITE, outline=GREEN, width=5)
    im.paste(c.convert("RGB"), (ox, oy))
    g = 1 + 0.05 * math.sin(lt * 5)
    cx, cy = ox + 168 * sc, oy + 85 * sc
    d.ellipse([cx - 56 * sc * g, cy - 40 * sc * g, cx + 56 * sc * g, cy + 40 * sc * g], outline=YELLOW, width=10)
    chip(d, (ox + c.width / 2, oy + c.height + 50), "중간볼기근", F(BHS, 46), fg=INK, bg=YELLOW)
    text_c(d, (ox + c.width / 2, oy + c.height + 108), "그림: OpenStax · CC BY 4.0 · 한국어 라벨 추가", F(PB, 24), fill=GRAY)


# ───────────────────────── 장면 ─────────────────────────

def sc_hook(im, d, t, info):
    no = no_of(info)
    mountain(d)
    hiker(d, 520, 655, 1.15, JACKET_B, facing=1, step=t * 0.6, sweat=True)
    hiker(d, 1240, 345, 1.0, JACKET_A, facing=-1, step=t * 1.1, pole=True)
    if no in (1, 2):
        bubble(d, (1180, 120), "거의 다 왔어요~", F(BHS, 60), tail=(-1, 1))
    if no == 3:
        bubble(d, (1180, 120), "거의 다 왔어요~", F(BHS, 52), tail=(-1, 1))
        a = fade_in(info["lt"], 1.0)
        if a:
            chip(d, (560, 330), "…한참 더 오르막", F(BHS, 54), fg=WHITE, bg=INK)
    if no == 4:
        cx, cy = 560, 300
        d.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=WHITE, outline=INK, width=8)
        ang = t * 6
        d.line([(cx, cy), (cx + 80 * math.sin(ang), cy - 80 * math.cos(ang))], fill=RED, width=10)
        d.line([(cx, cy), (cx + 50 * math.sin(ang / 12), cy - 50 * math.cos(ang / 12))], fill=INK, width=12)
        text_c(d, (cx, cy + 160), "…아직도 오르막", F(BHS, 48), fill=INK)


def sc_promise(im, d, t, info):
    no = no_of(info)
    if no == 5:
        mountain(d)
        k = pop(info["lt"] / 0.45)
        big_card(d, [("그 말,", 90, INK), ("거짓말이 아닐 수도 있습니다", 92, RED)], k)
        return
    paste_char(im, 1580, 845, 800)
    title_bar(d, "오늘 끝까지 보시면")
    items = [("1", "\"거의 다 왔어요\"의 진짜 이유"), ("2", "그 느낌이 위험한 까닭"), ("3", "집에서 같이 하는 동작 두 가지")]
    for i, (n, s) in enumerate(items):
        if no == 6 and not dur_frac(info, 0.2 + 0.22 * i):
            continue
        y = 230 + i * 165
        card(d, [90, y, 1300, y + 135])
        d.ellipse([120, y + 20, 215, y + 115], fill=YELLOW)
        text_c(d, (167, y + 67), n, F(BHS, 60))
        text_c(d, (250, y + 67), s, F(PX, 52), anchor="lm")
    if no == 7:
        at = info.get("lesson_at")
        lab = f"같이 운동 {int(at // 60)}분 {int(at % 60):02d}초부터" if at else "같이 운동은 영상 뒤쪽에서"
        d.rounded_rectangle([90, 730, 1300, 830], 30, fill=GREEN)
        text_c(d, (695, 780), lab, F(BHS, 58), fill=YELLOW)


def sc_story(im, d, t, info):
    no = no_of(info)
    mountain(d)
    title_bar(d, "'거의 다 왔어요' 모음")
    if no == 8:
        for i, (x, y) in enumerate(((520, 655), (1240, 345))):
            hiker(d, x, y, 1.0, (JACKET_B, JACKET_A)[i], facing=(1, -1)[i], step=t * 0.7)
        chip(d, (960, 760), "산에 다니면 누구나 한 번쯤", F(BHS, 52), fg=INK, bg=YELLOW)
    else:
        hiker(d, 620, 600, 1.1, JACKET_B, facing=1, step=t * 0.5, sweat=True)
        hiker(d, 760, 560, 1.0, (200, 80, 140), facing=1, step=t * 0.5 + 0.3)
        if no == 9:
            bubble(d, (760, 250), "(1년 전) 거의 다 왔다고요?", F(BHS, 46), tail=(1, 1))
        else:
            hiker(d, 1300, 320, 1.0, (200, 80, 140), facing=-1, step=t * 1.1)
            bubble(d, (1300, 90), "거의 다 왔어요~", F(BHS, 54), tail=(-1, 1))
            chip(d, (960, 780), "이렇게 대대로 물려받는 말", F(BHS, 50), fg=WHITE, bg=GREEN)


def sc_energy(im, d, t, info):
    no = no_of(info)
    if no == 11:
        mountain(d)
        card(d, [260, 250, 1660, 600])
        text_c(d, (960, 360), "같은 길인데", F(PX, 60))
        text_c(d, (960, 480), "숨은 얼마나 차이 날까?", F(BHS, 84), fill=GREEN)
        return
    title_bar(d, "걷는 데 드는 에너지 (평지 = 1)")
    card(d, [120, 190, 1800, 760])
    items = [("완만한 내리막", 0.49, "약 0.5", (230, 170, 0)), ("평지", 1.0, "1", (150, 190, 170)),
             ("가파른 오르막", 10.6, "10 넘게", RED)]
    show = 3 if no >= 13 else 2
    hbar(d, items, (150, 240, 1780, 700), 10.6, show=show, hl=2 if no >= 13 else 0)
    if no == 14:
        chip(d, (960, 720), "열 배 힘들게 오른 길을, 절반 힘으로 내려옴", F(BHS, 44), fg=INK, bg=YELLOW)
    if no == 15:
        chip(d, (960, 720), "그분 몸에는 정말 '거의 다 왔어요'", F(BHS, 48), fg=WHITE, bg=GREEN)
    source(d, "Minetti 외, J Appl Physiol 2002 (러닝머신 실험 10명, 내리막 10%·오르막 45%)")


def sc_angel(im, d, t, info):
    no = no_of(info)
    mountain(d)
    hiker(d, 1240, 345, 1.2, JACKET_A, facing=-1, step=t * 1.1, pole=True, halo=True)
    if no == 16:
        bubble(d, (700, 260), "아, 저분 몸은 지금 편하시구나", F(BHS, 52), tail=(1, 1))
    else:
        k = pop(info["lt"] / 0.45) if dur_frac(info, 0.3) else 0
        if k:
            big_card(d, [("몸이 편하다 =", 80, INK), ("바로 함정", 110, RED)], k, box=(160, 300, 1100, 700))


def sc_myth(im, d, t, info):
    no = no_of(info)
    mountain(d)
    if no in (18, 19):
        title_bar(d, "전설의 축지법 아저씨")
        for i in range(3):
            xx = 1500 - i * 110
            hiker(d, xx, path_y(xx) + 4, 0.85, (90, 120, 160), facing=-1, step=t * 0.3 + i * 0.2)
        p = (t * 0.22) % 1.0
        x = 1250 - 950 * p
        y = path_y(x) + 4
        hiker(d, x, y, 1.1, (40, 130, 90), facing=-1, step=t * 2.5, run=True)
        if no == 19 and dur_frac(info, 0.5):
            bubble(d, (x + 40, y - 290), "막걸리… 막걸리…", F(BHS, 46), tail=(1, 1))
    else:
        d.rectangle([1100, 360, 1780, 780], fill=(240, 228, 205), outline=INK, width=6)
        d.rectangle([1080, 300, 1800, 380], fill=GREEN)
        text_c(d, (1440, 340), "막걸리·파전", F(BHS, 52), fill=YELLOW)
        sh = min(1.0, info["lt"] / 2.0)
        d.rectangle([1130, 400, 1750, 400 + 360 * sh], fill=(170, 170, 175))
        for yy in range(410, int(400 + 360 * sh), 30):
            d.line([(1130, yy), (1750, yy)], fill=(140, 140, 145), width=4)
        bubble(d, (1440, 220), "문 닫습니다~", F(BHS, 52), tail=(1, 1))
        hiker(d, 900, 780, 1.1, (40, 130, 90), facing=1, step=t * 2.5, run=True)


def sc_quad(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    if no == 21:
        mountain(d)
        hiker(d, 900, 560, 1.4, (40, 130, 90), facing=-1, step=t * 2.0, run=True)
        bubble(d, (900, 140), "이 허벅지는 지금 무슨 일을?", F(BHS, 52), tail=(1, 1))
    elif no in (22, 23):
        plate(im, d, "a03", rows=(4, 5), note="허벅지 앞 근육 = 내려올 땐 브레이크" if no == 23 else None, lt=lt)
    elif no == 24:
        title_bar(d, "내리막 = 브레이크 계속 밟기")
        card(d, [160, 200, 1760, 740])
        text_c(d, (560, 360), "오를 때", F(PX, 54), fill=GRAY)
        text_c(d, (560, 470), "짧아지며 밀기", F(BHS, 70), fill=GREEN)
        text_c(d, (1360, 360), "내려올 때", F(PX, 54), fill=GRAY)
        text_c(d, (1360, 470), "늘어나며 버티기", F(BHS, 70), fill=RED)
        if dur_frac(info, 0.45):
            chip(d, (960, 640), "근육한테 낯설고 고된 일", F(BHS, 50), fg=INK, bg=YELLOW)
        source(d, "운동처방 지식 베이스 1부 · 신장성 수축(늘어나며 버티기)")
    else:
        d.rectangle([0, 0, W, CONTENT_H], fill=S3.WALL)
        S3.stairs(d, 200, 760, 6, 150, 85)
        paste_char(im, 1560, 845, 760)
        d = ImageDraw.Draw(im)
        card(d, [120, 120, 1250, 330])
        text_c(d, (685, 225), "산 다녀온 다음 날 아침, 계단", F(BHS, 58), fill=GREEN)
        if dur_frac(info, 0.4):
            chip(d, (685, 420), "넘어진 것도 아닌데 다리가 말을 안 들어요", F(BHS, 42), fg=INK, bg=YELLOW)


def sc_busy(im, d, t, info):
    no = no_of(info)
    if no == 26:
        mountain(d)
        k = pop(info["lt"] / 0.45)
        big_card(d, [("숨은 편한데", 84, INK), ("다리는 제일 바쁜 때", 100, RED)], k)
    elif no == 27:
        mountain(d)
        hiker(d, 1000, 520, 1.4, JACKET_A, facing=-1, step=t * 1.2)
        bubble(d, (1000, 120), "마음이 놓이면 발밑을 덜 봐요", F(BHS, 50), tail=(1, 1))
    else:
        title_bar(d, "산 다니는 분들 말씀")
        card(d, [160, 200, 1760, 720])
        text_c(d, (960, 330), "등산화의 진가는", F(PX, 64))
        text_c(d, (960, 470), "내려갈 때 나온다", F(BHS, 110), fill=RED)
        if dur_frac(info, 0.5):
            text_c(d, (960, 620), "운동화 신고 갔다가 발가락 터지는 줄…", F(PX, 44), fill=GRAY)


def sc_alps(im, d, t, info):
    no = no_of(info)
    title_bar(d, "넘어져 다친 등산객 9년 기록")
    card(d, [120, 190, 1800, 760])
    if no == 29:
        for i in range(4):
            x = 470 + i * 330
            red = i < 3
            hiker(d, x, 560, 1.2, RED if red else (170, 170, 170), facing=-1 if red else 1, step=0.1 * i)
            text_c(d, (x, 620), "내려올 때" if red else "오를 때", F(PX, 40), fill=RED if red else GRAY)
        text_c(d, (960, 700), "4건 중 3건 (75.3%)", F(BHS, 64), fill=RED)
    elif no == 30:
        text_c(d, (960, 330), "험한 바위가 아니라", F(PX, 58), fill=GRAY)
        text_c(d, (960, 480), "표시된 등산로 · 작은 길", F(BHS, 92), fill=GREEN)
        text_c(d, (960, 620), "80.9%", F(BHS, 90), fill=RED)
    else:
        text_c(d, (960, 340), "다친 분들 평균 나이", F(PX, 58))
        k = pop(info["lt"] / 0.4)
        text_c(d, (960, 520), "52.5세", F(BHS, int(190 * k + 1)), fill=RED)
        text_c(d, (960, 680), "우리 또래 이야기", F(BHS, 52), fill=GREEN)
    source(d, "Faulhaber 외, BMJ Open Sport Exerc Med 2017 (오스트리아 알프스 9년, 5,665명)")


def sc_korea(im, d, t, info):
    no = no_of(info)
    if no == 32:
        title_bar(d, "우리나라 산악사고 구조 (3년)")
        card(d, [120, 190, 1800, 760])
        text_c(d, (960, 300), "3만 583건", F(BHS, 110), fill=GREEN)
        hbar(d, [("실족·추락", 32.1, "32.1%", RED), ("조난·수색", 29.3, "29.3%", (150, 190, 170)),
                 ("개인 질환", 10.3, "10.3%", (150, 190, 170))], (150, 380, 1780, 720), 40, hl=0)
        source(d, "소방청 2026-10-12 정책브리핑 (2023~2025년 산악사고 구조)")
    else:
        title_bar(d, "국립공원에서 돌아가신 분 (9년)")
        card(d, [120, 190, 1800, 760])
        show = 2 if dur_frac(info, 0.55) else 1
        hbar(d, [("심장 돌연사", 53, "53명 (약 46%)", RED), ("추락", 41, "41명 (약 36%)", (150, 190, 170)),
                 ("익사", 13, "13명", (200, 200, 200)), ("기타", 8, "8명", (200, 200, 200))],
             (150, 230, 1780, 720), 70, show=4 if show == 2 else 1, hl=0)
        source(d, "국립공원공단 공공데이터 「탐방객 안전사고」 2017~2025년, 115명 (원자료로 직접 합산)")


def sc_often(im, d, t, info):
    no = no_of(info)
    if no == 34:
        title_bar(d, "산을 자주 다니는 분일수록")
        card(d, [160, 200, 1760, 720])
        text_c(d, (960, 340), "심장 돌연사 위험", F(PX, 60))
        text_c(d, (960, 490), "약 4분의 1", F(BHS, 130), fill=GREEN)
        text_c(d, (960, 630), "(낮게 나타났다 · 함께 나타난 관계)", F(PX, 40), fill=GRAY)
        source(d, "Burtscher 외, Int J Environ Res Public Health 2021 (알프스 등산객 사례-대조)")
    elif no == 35:
        title_bar(d, "몸은 한 번 겪으면 배운다")
        card(d, [160, 200, 1760, 720])
        text_c(d, (560, 360), "처음", F(PX, 56), fill=GRAY)
        text_c(d, (560, 480), "근육통 ↑", F(PB, 90), fill=RED)
        arrow(d, (800, 450), (1100, 450), GREEN, 18, 44)
        text_c(d, (1360, 360), "두 번째", F(PX, 56), fill=GRAY)
        text_c(d, (1360, 480), "근육통 ↓", F(PB, 90), fill=GREEN)
        source(d, "Eston 외, Scand J Med Sci Sports 2000 (같은 내리막 운동을 5주 뒤 다시)")
    else:
        title_bar(d, "조금씩 자주")
        card(d, [120, 190, 1800, 760])
        text_c(d, (300, 320), "한 달에 한 번 큰 산", F(PX, 44), fill=GRAY, anchor="lm")
        calendar(d, 300, 360, {5: "x"}, cell=140)
        text_c(d, (300, 590), "일주일에 한 번 동네 산", F(PX, 44), fill=GREEN, anchor="lm")
        calendar(d, 300, 620 - 0, {}, cell=140) if False else None
        for i in (2, 5):
            x = 300 + i * 140 + 63
            d.ellipse([x - 38, 640, x + 38, 716], outline=RED, width=9)
        text_c(d, (1500, 690), "몸이 좋아하는 방식", F(BHS, 46), fill=RED)


def sc_cable(im, d, t, info):
    no = no_of(info)
    mountain(d, slope=False)
    d.line([(300, 760), (1600, 160)], fill=(80, 80, 90), width=6)
    p = (0.15 + 0.6 * ((t * 0.08) % 1.0))
    cx, cy = 1600 - 1300 * p, 160 + 600 * p
    d.line([(cx, cy), (cx, cy + 40)], fill=(80, 80, 90), width=5)
    d.rounded_rectangle([cx - 70, cy + 40, cx + 70, cy + 150], 18, fill=(220, 80, 60), outline=INK, width=4)
    d.rectangle([cx - 50, cy + 60, cx + 50, cy + 105], fill=(200, 230, 245))
    if no == 37:
        chip(d, (1350, 120), "하산 전용", F(BHS, 56), fg=INK, bg=YELLOW)
        bubble(d, (620, 260), "올라갈 땐 걷고, 내려올 땐 이거 타면…", F(BHS, 44), tail=(1, 1))
    elif no == 38:
        big_card(d, [("그 소원, 일리가 있어요", 70, INK), ("내려올 땐 무릎·허벅지가 제일 바쁨", 64, RED)],
                 1.0, box=(140, 420, 1780, 760))
    elif no == 39:
        big_card(d, [("무릎이 불편한 날", 70, INK), ("타셔도 됩니다, 반칙 아니에요", 74, GREEN)],
                 1.0, box=(140, 420, 1780, 760), fill=WHITE)
    elif no == 40:
        big_card(d, [("탈 것이 없는 산이면", 66, INK), ("내 체력에 맞는 코스부터", 80, GREEN)],
                 1.0, box=(140, 420, 1780, 760), fill=WHITE)
        source(d, "소방청 가을철 7대 산행 안전수칙 · 산림청 NEED 수칙")
    else:
        d.rectangle([0, 0, W, CONTENT_H], fill=WHITE)
        title_bar(d, "정상은 반환점")
        cx, cy, r = 700, 600, 330
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=(235, 235, 235), outline=INK, width=6)
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 270, fill=(150, 200, 160))
        text_c(d, (cx - r + 40, cy + 40), "비었음", F(PX, 36), fill=GRAY, anchor="lm")
        text_c(d, (cx + r - 40, cy + 40), "가득", F(PX, 36), fill=GRAY, anchor="rm")
        ang = math.radians(270)
        d.line([(cx, cy), (cx + (r - 40) * math.cos(ang), cy + (r - 40) * math.sin(ang))], fill=RED, width=14)
        d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=INK)
        text_c(d, (1350, 380), "올라갈 때 힘을 다 쓰면", F(PX, 52))
        text_c(d, (1350, 480), "브레이크 닳은 차", F(BHS, 80), fill=RED)
        chip(d, (1350, 640), "내려올 힘을 넉넉히 남겨 두기", F(BHS, 46), fg=INK, bg=YELLOW)


CHECKS = ["심근경색을 앓았거나 당뇨·콜레스테롤이 높은 분 → 미리 의사와 상의",
          "오르막에서 가슴이 조이거나 말을 못 이을 만큼 숨찬 분 → 쉬고, 진료",
          "다음 날 무릎이 붓거나 찌르듯 아픈 분 → 병원에서 확인",
          "최근 넘어졌거나 자주 어지러운 분 → 오늘 동작은 쉬운 판부터"]


def sc_check(im, d, t, info):
    no = no_of(info)
    title_bar(d, "산에 가기 전, 이런 분은 확인")
    n = {42: 0, 43: 1, 44: 2, 45: 3, 46: 4, 47: 4}[no]
    for i in range(n):
        y = 190 + i * 140
        card(d, [100, y, 1820, y + 118])
        d.ellipse([125, y + 16, 211, y + 102], fill=YELLOW)
        text_c(d, (168, y + 59), str(i + 1), F(BHS, 56))
        text_c(d, (240, y + 59), CHECKS[i], F(PX, 42), anchor="lm")
    if no == 47:
        chip(d, (960, 790), "산을 끊는 게 아니라, 내 몸에 맞는 산과 속도", F(BHS, 46), fg=WHITE, bg=GREEN)


def sc_pole(im, d, t, info):
    no = no_of(info)
    if no == 48:
        mountain(d)
        title_bar(d, "실천 1, 내려올 땐 더 천천히")
        hiker(d, 1000, 520, 1.4, JACKET_A, facing=-1, step=t * 0.5, pole=True)
        chip(d, (960, 760), "오를 땐 천천히, 내려올 땐 그보다 더 천천히", F(BHS, 46), fg=INK, bg=YELLOW)
    elif no == 49:
        title_bar(d, "스틱, 편이 갈립니다")
        d.line([(960, 260), (960, 700)], fill=INK, width=12)
        d.line([(560, 360), (1360, 360)], fill=INK, width=10)
        for x, s, col in ((560, "귀찮아도 꼭!", GREEN), (1360, "나는 없이 다녀!", (180, 130, 0))):
            d.line([(x, 360), (x - 110, 500)], fill=INK, width=5)
            d.line([(x, 360), (x + 110, 500)], fill=INK, width=5)
            d.rounded_rectangle([x - 200, 500, x + 200, 600], 30, fill=WHITE, outline=col, width=6)
            text_c(d, (x, 550), s, F(BHS, 48), fill=col)
    elif no in (50, 51):
        title_bar(d, "연구로 본 스틱")
        card(d, [160, 200, 1760, 720])
        if no == 50:
            text_c(d, (960, 330), "내리막에서 무릎에 걸리는 힘", F(PX, 56))
            text_c(d, (960, 480), "12~25% ↓", F(PB, 130), fill=GREEN)
            source(d, "Schwameder 외, J Sports Sci 1999 (남성 8명, 25도 내리막)")
        else:
            text_c(d, (960, 330), "산행 다음 날 근육통", F(PX, 56))
            text_c(d, (960, 480), "스틱 쓴 쪽이 덜", F(BHS, 110), fill=GREEN)
            source(d, "Howatson 외, Med Sci Sports Exerc 2011 (활동적인 성인 37명)")
    elif no in (52, 53):
        title_bar(d, "공짜는 아니에요")
        card(d, [160, 200, 1760, 720])
        text_c(d, (960, 320), "스틱을 쓰면 숨은 오히려 조금 더", F(PX, 52), fill=GRAY)
        d.rounded_rectangle([300, 400, 1620, 560], 40, fill=YELLOW, outline=INK, width=6)
        text_c(d, (960, 480), "스틱은 숨이 아니라 무릎을 위한 도구", F(BHS, 62), fill=INK)
        if no == 53:
            chip(d, (960, 650), "산림청 필수 장비: 등산화 · 여벌 옷 · 스틱", F(BHS, 44), fg=WHITE, bg=GREEN)
        source(d, "Hawke 외 2020 리뷰 · Perrey 외 2008 · 산림청 NEED 수칙")
    else:
        mountain(d)
        title_bar(d, "스틱 매너")
        hiker(d, 1100, path_y(1100) + 4, 1.3, JACKET_A, facing=1, step=t * 0.8)
        d.line([(1100 + 10, path_y(1100) - 120), (860, path_y(1100) - 175)], fill=(90, 90, 100), width=9)
        hiker(d, 780, path_y(780) + 4, 1.2, JACKET_B, facing=1, step=0.2)
        bubble(d, (740, path_y(780) - 330), "앗!", F(BHS, 70), tail=(1, 1))
        chip(d, (1350, 760), "뒤로 휘두르지 않기 · 몸을 다 맡기지 않기", F(BHS, 44), fg=INK, bg=YELLOW)


def sc_gmed(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    if no == 55:
        title_bar(d, "실천 2, 집에서 하는 두 동작")
        mountain(d, slope=False)
        title_bar(d, "실천 2, 집에서 하는 두 동작")
        for x in (500, 760, 1020, 1280):
            d.ellipse([x - 70, 640, x + 70, 700], fill=(150, 140, 130))
        hiker(d, 900, 650, 1.4, JACKET_A, facing=1, step=0.25)
        chip(d, (960, 780), "돌 하나 디딜 때마다 잠깐씩 한 발로", F(BHS, 46), fg=INK, bg=YELLOW)
        return
    gmed_tile(im, d, (90, 90, 980, 640), lt)
    card(d, [1060, 160, 1840, 700])
    if no in (56, 57):
        text_c(d, (1450, 300), "바지 옆주머니", F(PX, 52))
        text_c(d, (1450, 380), "조금 위", F(PX, 52))
        text_c(d, (1450, 520), "중간볼기근", F(BHS, 80), fill=GREEN)
    elif no == 58:
        text_c(d, (1450, 280), "다리를 옆으로 벌리고", F(PX, 46))
        text_c(d, (1450, 380), "한 발로 설 때", F(PX, 46))
        text_c(d, (1450, 470), "골반을 수평으로", F(BHS, 64), fill=GREEN)
        chip(d, (1450, 610), "시소 옆 균형 지킴이", F(BHS, 44), fg=INK, bg=YELLOW)
    elif no == 59:
        text_c(d, (1450, 300), "약하면", F(PX, 52))
        text_c(d, (1450, 420), "반대쪽 골반이 툭", F(BHS, 62), fill=RED)
        text_c(d, (1450, 540), "산길에선 휘청", F(PX, 52))
    elif no == 60:
        text_c(d, (1450, 290), "이 근육 힘", F(PX, 52))
        text_c(d, (1450, 400), "50대에도 이미", F(BHS, 66), fill=RED)
        text_c(d, (1450, 500), "젊은 사람보다 낮게", F(PX, 46))
        text_c(d, (1450, 620), "작은 연구, 42명", F(PX, 36), fill=GRAY)
        source(d, "Gray 외, Physiother Theory Pract 2026 (27·51·74세 각 14명)")
    else:
        text_c(d, (1450, 300), "지치면", F(PX, 52))
        text_c(d, (1450, 420), "걸음이 좌우로", F(BHS, 66), fill=RED)
        text_c(d, (1450, 520), "고르지 않게", F(BHS, 66), fill=RED)
        source(d, "Arvin 외, Gait Posture 2015 (건강한 노인 17명 실험)")


def sc_moves(im, d, t, info):
    no = no_of(info)
    title_bar(d, "따라하기 두 가지")
    on1 = no in (62, 66, 67)
    on2 = no in (64, 66, 67)
    window(im, d, "sideleg_lift", (90, 170, 930, 800), "의자 잡고 다리 옆으로 들기" if on1 else None)
    window(im, d, "sidestep_open", (990, 170, 1830, 800), "거실 게걸음" if on2 else None)
    d = ImageDraw.Draw(im)
    if no == 62:
        d.rounded_rectangle([990, 170, 1830, 800], 30, fill=None, outline=(200, 200, 200), width=6)
    if no == 66:
        chip(d, (960, 120), "두 동작 모두 일주일에 이틀 이상", F(BHS, 46), fg=INK, bg=YELLOW)
    if no == 67:
        chip(d, (960, 120), "강도는 세 가지 중 내 몸에 맞게 · 3일 연속 편하면 한 칸 위로", F(BHS, 40), fg=INK, bg=YELLOW)


def sc_winter(im, d, t, info):
    no = no_of(info)
    if no in (71, 72):
        d.rectangle([0, 0, W, CONTENT_H], fill=(232, 240, 248))
        title_bar(d, "실천 3, 겨울 세 줄")
        rows = ["땀나기 전에 벗고", "춥기 전에 입고", "배고프기 전에 먹는다"]
        for i, s in enumerate(rows):
            if no == 71 or not dur_frac(info, 0.05 + 0.25 * i):
                if no == 71:
                    continue
                continue
            y = 220 + i * 175
            d.rounded_rectangle([260, y, 1660, y + 140], 40, fill=YELLOW if i == 2 else WHITE, outline=INK, width=6)
            text_c(d, (960, y + 72), s, F(BHS, 80), fill=GREEN if i < 2 else RED)
    elif no == 73:
        d.rectangle([0, 0, W, CONTENT_H], fill=(232, 240, 248))
        title_bar(d, "왜 하산길에 추울까")
        text_c(d, (560, 380), "오를 때", F(PX, 52), fill=GRAY)
        text_c(d, (560, 500), "땀 흘림", F(BHS, 90), fill=RED)
        arrow(d, (820, 470), (1100, 470), GREEN, 18, 44)
        text_c(d, (1360, 380), "내려올 때", F(PX, 52), fill=GRAY)
        text_c(d, (1360, 500), "젖은 옷이 식음", F(BHS, 80), fill=(60, 104, 170))
    elif no == 74:
        title_bar(d, "저체온증, 영하에서만?")
        card(d, [160, 200, 1760, 720])
        text_c(d, (960, 330), "땀이나 비에 젖으면", F(PX, 58))
        text_c(d, (960, 480), "영상 4°C가 넘어도", F(BHS, 110), fill=RED)
        text_c(d, (960, 620), "저체온증이 올 수 있어요", F(PX, 52))
        source(d, "미국 질병통제예방센터(CDC) Winter Weather · Hypothermia")
    elif no == 75:
        title_bar(d, "위험 신호")
        for i, s in enumerate(["덜덜 떨림", "손이 서툴러짐", "말이 어눌해짐", "자꾸 졸림"]):
            x = 160 + (i % 2) * 820
            y = 220 + (i // 2) * 250
            card(d, [x, y, x + 760, y + 200])
            text_c(d, (x + 380, y + 100), s, F(BHS, 72), fill=RED)
        source(d, "CDC Hypothermia 증상")
    elif no == 76:
        title_bar(d, "그럴 땐")
        for i, s in enumerate(["바람 피할 곳으로", "젖은 옷부터 갈아입기", "따뜻한 음료 (술은 안 돼요)"]):
            y = 220 + i * 175
            card(d, [200, y, 1720, y + 145])
            d.ellipse([230, y + 25, 325, y + 120], fill=GREEN)
            text_c(d, (277, y + 72), str(i + 1), F(BHS, 56), fill=YELLOW)
            text_c(d, (360, y + 72), s, F(BHS, 66), anchor="lm")
        source(d, "NHS Hypothermia · 무엇을 할까")
    else:
        mountain(d, slope=False)
        d.rectangle([0, 0, W, 420], fill=(250, 210, 160))
        d.pieslice([1300, 300, 1560, 560], 180, 360, fill=(240, 120, 60))
        mountain_front = [(0, CONTENT_H), (0, 520), (900, 430), (1920, 520), (1920, CONTENT_H)]
        d.polygon(mountain_front, fill=HILL_D)
        title_bar(d, "겨울 해는 짧아요")
        chip(d, (700, 600), "오후엔 일찍 하산 시작", F(BHS, 56), fg=INK, bg=YELLOW)
        chip(d, (700, 720), "배낭에 마른 장갑 · 마른 양말 한 켤레", F(BHS, 46), fg=WHITE, bg=GREEN)


def sc_today(im, d, t, info):
    no = no_of(info)
    paste_char(im, 1580, 845, 800)
    title_bar(d, "오늘 딱 하나만")
    k = pop(info["lt"] / 0.45) if no == 78 else 1.0
    d.rounded_rectangle([90, 230, 1300, 540], 40, fill=YELLOW, outline=INK, width=6)
    text_c(d, (695, 330), "오늘 저녁 TV 광고 시간", F(BHS, int(62 * k + 1)), fill=INK)
    text_c(d, (695, 450), "거실 게걸음 한 번 왕복", F(BHS, int(78 * k + 1)), fill=RED)
    if no >= 79:
        text_c(d, (695, 630), "손주가 보면 꽃게 흉내 낸다고 따라 해요", F(PX, 44), fill=GREEN)
    if no == 80:
        text_c(d, (695, 730), "달력에 한 번 할 때마다 동그라미 하나", F(PX, 44), fill=INK)


SUMMARY = ["내려올 땐 숨은 편해도 다리는 제일 바쁘다 · 더 천천히, 발밑 보며",
           "집에서 골반 옆 근육 두 동작 · 다리 옆으로 들기, 거실 게걸음",
           "겨울 세 줄 · 땀나기 전에 벗고, 춥기 전에 입고, 배고프기 전에 먹고"]


def sc_summary(im, d, t, info):
    no = no_of(info)
    title_bar(d, "오늘 이야기, 세 줄 정리")
    n = {81: 0, 82: 1, 83: 2, 84: 3}[no]
    for i in range(n):
        y = 240 + i * 180
        card(d, [100, y, 1820, y + 145])
        d.ellipse([130, y + 22, 230, y + 122], fill=YELLOW)
        text_c(d, (180, y + 72), str(i + 1), F(BHS, 64))
        text_c(d, (260, y + 72), SUMMARY[i], F(PX, 44), anchor="lm")


def sc_comment(im, d, t, info):
    title_bar(d, "댓글에 숫자 하나")
    d.rounded_rectangle([220, 200, 1700, 640], 40, fill=WHITE, outline=INK, width=6)
    text_c(d, (960, 300), "해 보신 분은 1 · 내일부터 하실 분은 2", F(BHS, 60), fill=GREEN)
    d.line([(300, 380), (1620, 380)], fill=(220, 220, 220), width=4)
    text_c(d, (960, 470), "산에서 들은 '거의 다 왔어요'", F(PX, 52))
    text_c(d, (960, 570), "실제로는 몇 분?", F(BHS, 76), fill=RED)


def sc_close(im, d, t, info):
    mountain(d)
    hiker(d, 1240, 345, 1.1, JACKET_B, facing=-1, step=t * 1.1, pole=True)
    hiker(d, 520, 655, 1.15, JACKET_A, facing=1, step=t * 0.6, sweat=True)
    bubble(d, (1180, 120), "거의 다 왔어요~", F(BHS, 60), tail=(-1, 1))
    chip(d, (520, 780), "건강을 읽는 시간", F(BHS, 52), fg=YELLOW, bg=GREEN)


SCENES = [
    ("1", "4", sc_hook), ("5", "7", sc_promise),
    ("8", "10", sc_story), ("11", "15", sc_energy), ("16", "17", sc_angel),
    ("18", "20", sc_myth), ("21", "25", sc_quad), ("26", "28", sc_busy),
    ("29", "31", sc_alps), ("32", "33", sc_korea), ("34", "36", sc_often), ("37", "41", sc_cable),
    ("42", "47", sc_check), ("48", "54", sc_pole), ("55", "61", sc_gmed),
    ("62", "62", sc_moves), ("63", "63", HF.sc_video), ("64", "64", sc_moves), ("65", "65", HF.sc_video),
    ("66", "67", sc_moves), ("71", "77", sc_winter), ("78", "80", sc_today), ("81", "84", sc_summary),
    ("85", "85", HF.sc_notice), ("86", "86", sc_comment), ("87", "87", sc_close),
]
SAFETY_FROM, SAFETY_TO = "55", "67"
BLOCK_ENDS = {"7", "17", "28", "41", "47", "54", "67", "77", "80"}
CHAPTERS = [("B1 \"거의 다 왔어요\"", "1"), ("B2 그 말의 과학", "8"), ("B3 축지법 아저씨의 브레이크", "18"),
            ("B4 숫자로 본 하산길", "29"), ("B5 산에 가기 전 확인", "42"), ("B6 실천 1 · 내려올 땐 더 천천히, 스틱", "48"),
            ("실천 2 · 골반 옆 근육", "55"), ("다리 옆으로 들기 같이 하기", "63"), ("거실 게걸음 같이 하기", "65"),
            ("실천 3 · 겨울 세 줄", "71"), ("B7 오늘 할 일", "78"), ("B8 정리", "81")]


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


TL, TOTAL, LESSON_AT = None, None, None


def draw_scene(x, t, lt):
    im = canvas()
    d = ImageDraw.Draw(im)
    info = {"line": x["no"], "lt": lt, "meta": x["meta"], "lesson_at": LESSON_AT}
    x["scene"](im, d, t - x["scene_start"], info)
    return im


def frame_at(t):
    global TL, TOTAL, LESSON_AT
    if TL is None:
        TL, TOTAL = build_timeline()
        LESSON_AT = next(x["start"] for x in TL if x["no"] == "63")
    i = 0
    for k, x in enumerate(TL):
        if x["start"] <= t:
            i = k
    x = TL[i]
    lt = t - x["start"]
    im = draw_scene(x, t, lt)
    if lt < 0.18 and i > 0 and TL[i - 1]["scene"] is not x["scene"]:
        p = TL[i - 1]
        im = Image.blend(draw_scene(p, t, t - p["start"]), im, lt / 0.18)
    if "video" in x["meta"]:
        return im
    d = ImageDraw.Draw(im)
    if x["safety"]:
        d.rectangle([0, H - 52, W, H], fill=INK)
        text_c(d, (W / 2, H - 26), SAFETY, F(PB, 30), fill=WHITE)
    if lt <= x["dur"] + 0.25:
        HF.draw_sub(im, x, lt, x["safety"])
    return im


def render_part(args):
    k, f0, f1, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", path], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame_at(fi / FPS).convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    return path


build_audio, chapters_of = S3.build_audio, None


def audio(tl, total, path):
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
        for no in sys.argv[sys.argv.index("--still") + 1:]:
            x = next(v for v in tl if v["no"] == no)
            frame_at(x["start"] + min(x["dur"] * 0.7, x["dur"] - 0.1)).convert("RGB").save(os.path.join(OUT, f"_h004_still_{no}.png"))
        return
    if "--sheet" in sys.argv:
        nos = [x["no"] for x in tl if "video" not in x["meta"]]
        ims = []
        for no in nos:
            x = next(v for v in tl if v["no"] == no)
            ims.append(frame_at(x["start"] + min(x["dur"] * 0.75, x["dur"] - 0.1)).convert("RGB").resize((384, 216)))
        cols = 8
        sheet = Image.new("RGB", (384 * cols, 216 * math.ceil(len(ims) / cols)), WHITE)
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * 384, (i // cols) * 216))
            ImageDraw.Draw(sheet).text(((i % cols) * 384 + 6, (i // cols) * 216 + 4), nos[i], fill=RED, font=F(BHS, 28))
        sheet.save(os.path.join(OUT, "_h004_sheet.png"))
        print(len(ims), "장", f"길이 {total:.1f}초")
        return
    t0 = time.time()
    build = os.path.join(OUT, "_build_h004")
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
    audio(tl, total, wav)
    out = os.path.join(OUT, "h004_hiking_long.mp4")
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
               "lesson_at": next(v["start"] for v in tl if v["no"] == "63")},
              open(os.path.join(OUT, "h004_hiking_long.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
