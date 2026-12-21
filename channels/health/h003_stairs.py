"""H003 롱폼 「아파트 관리비에 포함된 운동기구, 계단 한 칸에 스쿼트 한 번」 렌더러 (1080p 30fps).

h002_steps.py와 같은 틀(h001_fall.py 도우미 재사용): 대본 docs/h003_stairs_script.md 90문장 →
문장별 음성(h003_tts.py, assets/voice/h003/) → 장면 함수(직접 그린 카드·도표) → 71·73번은 수업판 영상(sc_video).
근육 장면(B3)은 직접 그리지 않고 한국어 라벨 해부도 해설판(assets/expert/kb1/kb1_a0*, OpenStax CC BY 4.0)을 그대로 띄우고,
오른쪽 이름표의 해당 줄에 노랑 띠를 씌움. 숫자는 근거 카드 그대로(교훈 17: 수치 없는 곡선 금지).

python3 h003_stairs.py --still 26 / --sheet / (렌더)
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
import h003_tts as TTS  # noqa: E402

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
SCN = os.path.join(HERE, "assets", "scenes", "h003")
KB1 = os.path.join(HERE, "assets", "expert", "kb1")
SAFETY = "난간·튼튼한 의자를 잡고 하세요 · 무릎이 아프거나 가슴이 답답하거나 어지러우면 바로 멈추세요"
GAP_LINE, GAP_BLOCK = 0.45, 1.0
WALL = (236, 230, 218)
STEP = (208, 200, 188)


def fade_in(lt, at=0.0, dur=0.35):
    return max(0.0, min(1.0, (lt - at) / dur))


def no_of(info):
    return int(info["line"])


_IMG = {}


def img(path, size=None):
    key = (path, size)
    if key not in _IMG:
        im = Image.open(path).convert("RGBA")
        if size:
            sc = min(size[0] / im.width, size[1] / im.height)
            im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        _IMG[key] = im
    return _IMG[key]


def paste(im, path, box, size):
    p = img(path, size)
    im.paste(p, (int(box[0]), int(box[1])), p)
    return p


def window(im, d, name, box, label=None):
    """수업판에서 뽑은 트레이너 장면을 둥근 창에 넣음."""
    x0, y0, x1, y1 = box
    p = img(os.path.join(SCN, f"{name}.png"), (x1 - x0, y1 - y0))
    mask = Image.new("L", p.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 30, fill=255)
    ox = x0 + (x1 - x0 - p.width) // 2
    im.paste(p, (ox, y0), mask)
    d.rounded_rectangle([ox, y0, ox + p.width, y0 + p.height], 30, outline=GREEN, width=6)
    if label:
        HF_chip(d, (ox + p.width / 2, y0 + p.height - 50), label)


def HF_chip(d, xy, s, font=None, fg=WHITE, bg=GREEN):
    font = font or F(BHS, 46)
    w = font.getlength(s)
    x, y = xy
    h = font.size + 28
    d.rounded_rectangle([x - w / 2 - 28, y - h / 2, x + w / 2 + 28, y + h / 2], int(h / 2), fill=bg)
    text_c(d, (x, y + 2), s, font, fill=fg)


def stairs(d, x0, y0, n, w, h, fill=STEP, edge=(150, 142, 130), nums=0):
    """옆에서 본 계단(왼쪽 아래 → 오른쪽 위). nums개까지 칸 번호."""
    for i in range(n):
        x, y = x0 + i * w, y0 - (i + 1) * h
        d.rectangle([x, y, x0 + n * w + 40, y + h], fill=fill)
        d.line([(x, y), (x + w, y)], fill=edge, width=5)
        d.line([(x, y), (x, y + h)], fill=edge, width=3)
        if i < nums:
            text_c(d, (x + w / 2, y - 30), str(i + 1), F(BHS, 38), fill=GREEN)


def arrow(d, p0, p1, color=GREEN, w=20, head=44):
    d.line([p0, p1], fill=color, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1, a2 = ang + 2.6, ang - 2.6
    d.polygon([p1, (p1[0] + head * math.cos(a1), p1[1] + head * math.sin(a1)),
               (p1[0] + head * math.cos(a2), p1[1] + head * math.sin(a2))], fill=color)


def elevator(d, cx, cy, floor_txt, s=1.0):
    d.rounded_rectangle([cx - 180 * s, cy - 300 * s, cx + 180 * s, cy + 300 * s], 16, fill=(200, 204, 208), outline=(120, 124, 128), width=6)
    d.line([(cx, cy - 280 * s), (cx, cy + 300 * s)], fill=(140, 144, 148), width=5)
    d.rounded_rectangle([cx - 90 * s, cy - 400 * s, cx + 90 * s, cy - 320 * s], 12, fill=INK)
    text_c(d, (cx, cy - 360 * s), floor_txt, F(BHS, int(56 * s)), fill=(255, 120, 60))
    d.ellipse([cx + 210 * s, cy - 40 * s, cx + 260 * s, cy + 10 * s], fill=(230, 230, 230), outline=INK, width=4)


def bars(d, items, box, vmax, unit="", hl=None, show=None):
    """막대 도표(숫자는 근거 카드 그대로). items = [(이름, 값, 색)], show = 보일 개수."""
    x0, y0, x1, y1 = box
    n = len(items)
    bw = (x1 - x0) / n
    d.line([(x0, y1), (x1, y1)], fill=INK, width=4)
    for i, (name, v, col) in enumerate(items):
        if show is not None and i >= show:
            continue
        x = x0 + i * bw
        top = y1 - (y1 - y0) * v / vmax
        d.rectangle([x + bw * 0.18, top, x + bw * 0.82, y1], fill=col)
        text_c(d, (x + bw / 2, top - 40), f"{v:g}{unit}", F(BHS, 54), fill=RED if hl == i else INK)
        text_c(d, (x + bw / 2, y1 + 42), name, F(PX, 40), fill=INK)


def egg_tray(d, cx, cy, s=1.0):
    d.rounded_rectangle([cx - 170 * s, cy - 40 * s, cx + 170 * s, cy + 30 * s], 12, fill=(214, 196, 160))
    for i in range(5):
        x = cx - 136 * s + i * 68 * s
        d.ellipse([x - 26 * s, cy - 92 * s, x + 26 * s, cy - 22 * s], fill=(250, 240, 222), outline=(200, 186, 160), width=3)


def rice_sack(d, cx, cy, s=1.0):
    d.rounded_rectangle([cx - 70 * s, cy - 95 * s, cx + 70 * s, cy + 95 * s], 30, fill=(245, 240, 228), outline=(150, 130, 100), width=5)
    text_c(d, (cx, cy - 10 * s), "쌀", F(BHS, int(52 * s)), fill=GREEN)
    text_c(d, (cx, cy + 50 * s), "20kg", F(PB, int(34 * s)), fill=INK)


# ── 해부도 해설판 + 이름표 줄 강조 (그림은 OpenStax 그대로, 강조는 오른쪽 이름표 칸에만) ──
PLATES = {"a01": ("kb1_a01_body_front.png", 213, 64), "a02": ("kb1_a02_body_back.png", 213, 71),
          "a03": ("kb1_a03_hip_thigh.png", 213, 70.6), "a04": ("kb1_a04_lower_leg.png", 220, 80.5)}


def plate(im, d, key, rows=(), note=None, lt=0.0):
    f, y1, step = PLATES[key]
    sc = CONTENT_H / 900
    w = int(1600 * sc)
    x0 = (W - w) // 2
    p = img(os.path.join(KB1, f), (w, CONTENT_H))
    im.paste(p, (x0, 0), p)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    a = fade_in(lt, 0.25)
    for r in rows:
        yc = (y1 + step * (r - 1)) * sc
        dl.rounded_rectangle([x0 + 975 * sc, yc - step * 0.48 * sc, x0 + 1580 * sc, yc + step * 0.52 * sc], 14,
                             fill=(255, 212, 0, int(110 * a)), outline=(230, 0, 18, int(255 * a)), width=5)
    im.alpha_composite(lay) if im.mode == "RGBA" else im.paste(Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB"))
    if note:
        d = ImageDraw.Draw(im)
        HF_chip(d, (x0 + 500 * sc, 770 * sc), note, F(BHS, 44), fg=INK, bg=YELLOW)


# ───────────────────────── 장면 ─────────────────────────

def sc_hook(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    fl = max(1, 15 - int(t * 1.6))
    elevator(d, 620, 470, f"{fl}층")
    # 비상계단 문 + 표지
    d.rectangle([1150, 220, 1500, 770], fill=(170, 175, 170), outline=(110, 115, 110), width=6)
    d.rounded_rectangle([1200, 130, 1450, 200], 12, fill=GREEN)
    text_c(d, (1325, 165), "비상계단", F(BHS, 40), fill=WHITE)
    d.ellipse([1440, 480, 1470, 510], fill=(80, 80, 80))
    if no == 2:
        a = fade_in(info["lt"], 0.6)
        d.rounded_rectangle([960, 560, 1700, 700], 30, fill=(255, 255, 255), outline=INK, width=4)
        text_c(d, (1330, 630), "계단은 무릎에 안 좋다던데…", F(PX, 46), fill=tuple(int(255 - 221 * a) for _ in range(3)))
    if no == 3:
        k = pop(info["lt"] / 0.45)
        d.rounded_rectangle([170, 230, 1750, 640], 44, fill=YELLOW, outline=INK, width=8)
        text_c(d, (960, 350), "무릎이 더 힘든 건", F(BHS, int(84 * k + 1)), fill=INK)
        text_c(d, (960, 500), "오를 때가 아니라 내려갈 때", F(BHS, int(104 * k + 1)), fill=RED)
    if no == 4:
        arrow(d, (1225, 700), (1225, 330), GREEN, 26, 60)
        text_c(d, (1325, 420), "오를 땐", F(BHS, 54), fill=GREEN, anchor="lm")
        text_c(d, (1325, 490), "계단", F(BHS, 70), fill=GREEN, anchor="lm")
        arrow(d, (860, 300), (860, 690), (230, 170, 0), 26, 60)
        text_c(d, (330, 420), "내려올 땐", F(BHS, 54), fill=(180, 130, 0), anchor="lm")
        text_c(d, (330, 490), "엘리베이터", F(BHS, 70), fill=(180, 130, 0), anchor="lm")


def sc_promise(im, d, t, info):
    no = no_of(info)
    paste_char(im, 1580, 845, 800)
    title_bar(d, "오늘 끝까지 보시면")
    items = [("1", "계단 한 칸이 몸에 해 주는 일"), ("2", "그 일을 하는 근육의 자리"), ("3", "집에서 같이 하는 동작 두 가지")]
    for i, (n, s) in enumerate(items):
        if no < 6 or (no == 6 and info["lt"] < info["meta"]["dur"] * (0.25 + 0.25 * i)):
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


def sc_why(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    stairs(d, 200, 760, 6, 150, 85)
    paste_char(im, 1560, 845, 760)
    d = ImageDraw.Draw(im)
    card(d, [120, 120, 1250, 330])
    text_c(d, (685, 225), "매일 걷는데, 왜 계단이 힘들까?", F(BHS, 62), fill=GREEN)
    if no == 9:
        a = fade_in(info["lt"], 1.0)
        if a:
            HF_chip(d, (685, 420), "반은 맞고 반은 틀려요", F(BHS, 52), fg=INK, bg=YELLOW)


def sc_janssen(im, d, t, info):
    no = no_of(info)
    title_bar(d, "근육을 MRI로 잰 연구")
    card(d, [120, 200, 1800, 740])
    k = pop(info["lt"] / 0.4)
    if no == 10:
        text_c(d, (960, 360), "18세 ~ 88세", F(BHS, int(110 * k + 1)), fill=GREEN)
        text_c(d, (960, 530), "468명", F(BHS, int(150 * k + 1)), fill=RED)
    elif no == 11:
        text_c(d, (960, 330), "근육이 눈에 띄게 줄기 시작", F(PX, 56), fill=INK)
        text_c(d, (960, 500), "쉰 살 무렵", F(BHS, int(170 * k + 1)), fill=RED)
        text_c(d, (960, 650), "(40대가 끝날 무렵)", F(PX, 44), fill=GRAY)
    else:
        text_c(d, (960, 330), "어디서부터?", F(PX, 56), fill=INK)
        text_c(d, (560, 520), "팔", F(BHS, 120), fill=(190, 190, 190))
        text_c(d, (860, 520), "배", F(BHS, 120), fill=(190, 190, 190))
        text_c(d, (1300, 520), "다리", F(BHS, int(170 * k + 1)), fill=RED)
        for x in (560, 860):
            d.line([(x - 70, 470), (x + 70, 570)], fill=(160, 160, 160), width=10)
    source(d, "Janssen 외, J Appl Physiol 2000 (MRI, 18~88세 468명)")


def sc_flat(im, d, t, info):
    title_bar(d, "무릎에 걸리는 힘 (몸무게 대비)")
    card(d, [260, 190, 1660, 760])
    bars(d, [("평지 걷기", 261, (150, 190, 170)), ("계단 오르기", 316, GREEN)], (420, 300, 1500, 660), 360, "%", hl=1)
    source(d, "Kutzner 외, J Biomech 2010 (무릎에 측정기를 넣은 5명)")


def sc_overload(im, d, t, info):
    no = no_of(info)
    title_bar(d, "근육이 자라는 원리")
    card(d, [160, 200, 1760, 720])
    if no == 14:
        text_c(d, (960, 330), "늘 하던 만큼 → 그만큼만 남음", F(PX, 58), fill=GRAY)
        k = pop(info["lt"] / 0.4) if info["lt"] > info["meta"]["dur"] * 0.35 else 0
        if k:
            text_c(d, (960, 470), "조금 더 힘든 일 → 자람", F(BHS, int(80 * k + 1)), fill=GREEN)
            HF_chip(d, (960, 620), "점진성 · 조금씩 더 하기", F(BHS, 48), fg=INK, bg=YELLOW)
    else:
        text_c(d, (560, 420), "걷기", F(BHS, 110), fill=(150, 190, 170))
        text_c(d, (560, 540), "좋은 습관", F(PX, 48), fill=GRAY)
        arrow(d, (780, 460), (1080, 460), GREEN, 18, 44)
        text_c(d, (1380, 420), "+ 계단", F(BHS, 110), fill=GREEN)
        text_c(d, (1380, 540), "한 칸 더", F(PX, 48), fill=GRAY)
    source(d, "운동처방 지식 베이스 2부 · 훈련 원리(점진성)")


def sc_apt(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    d.rectangle([700, 120, 1220, 780], fill=(170, 175, 170), outline=(110, 115, 110), width=6)
    d.rounded_rectangle([780, 40, 1140, 105], 12, fill=GREEN)
    text_c(d, (960, 72), "계단실", F(BHS, 40), fill=WHITE)
    lamp = no == 16 and info["lt"] > 1.2 or no == 17
    d.ellipse([920, 150, 1000, 200], fill=YELLOW if lamp else (210, 210, 210))
    if lamp:
        text_c(d, (1080, 175), "딸깍", F(BHS, 44), fill=(180, 130, 0), anchor="lm")
    if no == 17:
        k = pop(info["lt"] / 0.4)
        d.rounded_rectangle([200, 300, 1720, 620], 40, fill=YELLOW, outline=INK, width=6)
        text_c(d, (960, 400), "관리비에 이미 포함된", F(BHS, int(80 * k + 1)), fill=INK)
        text_c(d, (960, 530), "운동 기구", F(BHS, int(120 * k + 1)), fill=RED)


def sc_anat(im, d, t, info):
    no = no_of(info)
    lt = info["lt"]
    if no in (18, 19):
        plate(im, d, "a02", rows=(6, 8, 9) if no == 19 else (), lt=lt)
    elif no == 20:
        plate(im, d, "a03", rows=(1,), note="엉덩이 큰 근육 = 몸을 밀어 올리는 엔진", lt=lt)
    elif no == 21:
        plate(im, d, "a03", rows=(4, 5), note="허벅지 앞 근육 = 무릎을 쭉 펴 줌", lt=lt)
    elif no == 22:
        plate(im, d, "a04", rows=(4, 5), note="종아리 = 발끝으로 한 번 더 밀기", lt=lt)
    else:
        plate(im, d, "a01", rows=(8,), note="엉덩허리근 = 다리를 들어 다음 칸에", lt=lt)


def sc_onefoot(im, d, t, info):
    no = no_of(info)
    window(im, d, "stepup_push", (80, 60, 900, 840))
    d = ImageDraw.Draw(im)
    if no in (24, 25):
        card(d, [980, 220, 1840, 560])
        text_c(d, (1410, 320), "한쪽 다리가", F(PX, 56))
        text_c(d, (1410, 440), "몸무게 전체를", F(BHS, 72), fill=GREEN)
        if no == 25:
            text_c(d, (1410, 640), "↑ 밀어 올림", F(PB, 64), fill=RED)
    elif no == 26:
        k = pop(info["lt"] / 0.45) if info["lt"] > info["meta"]["dur"] * 0.45 else 0.0
        card(d, [980, 180, 1840, 720], fill=YELLOW, outline=INK)
        text_c(d, (1410, 300), "계단 한 칸 =", F(BHS, 70), fill=INK)
        text_c(d, (1410, 440), "스쿼트 한 번", F(BHS, 84), fill=INK if not k else (150, 150, 150))
        if k:
            d.line([(1170, 440), (1650, 440)], fill=RED, width=8)
            text_c(d, (1410, 590), "한 발 스쿼트 한 번", F(BHS, int(76 * k + 1)), fill=RED)
    elif no == 27:
        card(d, [980, 160, 1840, 740])
        text_c(d, (1410, 250), "무게를 더할수록", F(PX, 48))
        text_c(d, (1410, 340), "엉덩이·허벅지 근육 힘", F(BHS, 54), fill=GREEN)
        text_c(d, (1250, 480), "스쿼트", F(BHS, 50), fill=GRAY)
        d.rectangle([1180, 560, 1320, 640], fill=(170, 200, 185))
        text_c(d, (1570, 480), "계단 동작", F(BHS, 50), fill=GREEN)
        d.rectangle([1500, 520, 1640, 640], fill=GREEN)
        text_c(d, (1410, 700), "더 크게 늘었다 (모양 설명 그림)", F(PX, 34), fill=GRAY)
        text_c(d, (1410, 790), "Kipp 외, J Strength Cond Res 2022 (대학생 남성 9명)", F(PB, 28), fill=GRAY)
    else:
        card(d, [980, 200, 1840, 700])
        text_c(d, (1410, 300), "계단 180칸 =", F(BHS, 70), fill=GREEN)
        text_c(d, (1410, 440), "한 발 스쿼트", F(BHS, 70), fill=INK)
        text_c(d, (1410, 570), "양쪽 90번씩", F(BHS, 90), fill=RED)


def sc_egg(im, d, t, info):
    no = no_of(info)
    title_bar(d, "내려올 때는 '브레이크'")
    card(d, [120, 190, 940, 740])
    card(d, [980, 190, 1800, 740])
    up = 0.5 + 0.5 * math.sin(t * 2.2)
    egg_tray(d, 530, 600 - 200 * up)
    arrow(d, (290, 650), (290, 330), GREEN, 16, 40)
    text_c(d, (530, 260), "들어 올릴 때 (오르기)", F(BHS, 46), fill=GREEN)
    text_c(d, (530, 700), "짧아지며 힘", F(PX, 42), fill=INK)
    if no >= 30:
        dn = (t * 0.35) % 1.0
        egg_tray(d, 1390, 400 + 200 * dn)
        arrow(d, (1150, 330), (1150, 650), RED, 16, 40)
        text_c(d, (1390, 260), "내려놓을 때 (내려오기)", F(BHS, 46), fill=RED)
        text_c(d, (1390, 700), "늘어나며 버팀", F(PX, 42), fill=INK)
    if no == 32:
        HF_chip(d, (960, 800), "허벅지 앞 근육 = 브레이크 → 무릎에 큰 힘", F(BHS, 44), fg=INK, bg=YELLOW)
    source(d, "운동처방 지식 베이스 3부 18-4 (단축성·신장성 수축)", y=830 if no != 32 else 760)


def sc_knee(im, d, t, info):
    no = no_of(info)
    title_bar(d, "무릎에 걸리는 힘 (몸무게 = 100)")
    card(d, [160, 180, 1760, 760])
    items = [("서 있기", 107, (190, 190, 190)), ("평지 걷기", 261, (150, 190, 170)),
             ("계단 오르기", 316, GREEN), ("계단 내려가기", 346, RED)]
    show = {33: 0, 34: 2, 35: 4, 36: 4}[no]
    if no == 35:
        show = 3 if info["lt"] < info["meta"]["dur"] * 0.55 else 4
    bars(d, items, (300, 280, 1620, 640), 380, "", hl=3, show=show)
    if no == 36:
        HF_chip(d, (960, 230), "무릎이 가장 힘든 건 내려갈 때", F(BHS, 50), fg=INK, bg=YELLOW)
    source(d, "Kutzner 외, J Biomech 2010 (인공 무릎에 측정기를 넣은 5명, 몸무게 대비 %)")


def sc_kcal(im, d, t, info):
    no = no_of(info)
    title_bar(d, "계단 한 칸의 칼로리")
    card(d, [200, 190, 1720, 740])
    text_c(d, (620, 330), "오르기", F(BHS, 60), fill=GREEN)
    text_c(d, (620, 470), "0.1", F(BHS, 150), fill=GREEN)
    text_c(d, (620, 590), "kcal 남짓", F(PX, 46))
    text_c(d, (1300, 330), "내려가기", F(BHS, 60), fill=RED)
    text_c(d, (1300, 470), "0.05", F(BHS, 150), fill=RED)
    text_c(d, (1300, 590), "kcal", F(PX, 46))
    if no == 38:
        HF_chip(d, (960, 690), "칼로리로는 손해 보는 장사", F(BHS, 50), fg=INK, bg=YELLOW)
    source(d, "Teh·Aziz, MSSE 2002 (0.11·0.05 kcal) · Bassett 외, MSSE 1997 (70kg 0.15·0.05 kcal)")


def sc_intensity(im, d, t, info):
    no = no_of(info)
    title_bar(d, "진짜 값은 '얼마나 센 운동이냐'")
    card(d, [120, 190, 1800, 760])
    x0, x1, y = 220, 1700, 470
    zones = [(1.5, 3, (215, 225, 220), "가벼움"), (3, 6, (170, 205, 185), "중간"), (6, 11, (240, 150, 140), "고강도")]
    sx = lambda v: x0 + (x1 - x0) * (v - 1.5) / (11 - 1.5)
    for a, b, col, name in zones:
        d.rectangle([sx(a), y - 50, sx(b), y + 50], fill=col)
        text_c(d, ((sx(a) + sx(b)) / 2, y + 95), name, F(BHS, 44))
    for v in (3, 6):
        text_c(d, (sx(v), y - 80), str(v), F(PB, 38))
    if no >= 40:
        a = fade_in(info["lt"], 0.8) if no == 40 else 1.0
        if a:
            d.rectangle([sx(8.6), y - 70, sx(9.6), y + 70], fill=RED)
            text_c(d, ((sx(8.6) + sx(9.6)) / 2, y - 120), "계단 오르기 8.6~9.6", F(BHS, 46), fill=RED)
            text_c(d, (sx(6), y + 150), "WHO: 6 METs 이상 = 고강도", F(PX, 38), fill=GRAY)
    if no == 41:
        HF_chip(d, (960, 690), "계단 1분 = 걷기 2분 몫", F(BHS, 60), fg=INK, bg=YELLOW)
    source(d, "WHO 2020 신체활동 지침(용어집·권장량) · Teh·Aziz 2002 · Bassett 1997")


def sc_strength(im, d, t, info):
    no = no_of(info)
    title_bar(d, "근력 운동, 얼마나?")
    card(d, [160, 200, 1760, 740])
    if no == 42:
        text_c(d, (960, 350), "세계보건기구 권고", F(PX, 56), fill=GRAY)
        text_c(d, (960, 500), "근력 운동 주 2일 이상", F(BHS, 96), fill=GREEN)
        source(d, "WHO 2020 신체활동 지침 (강한 권고)")
    else:
        text_c(d, (960, 320), "근력 운동을 하는 사람", F(PX, 56), fill=GRAY)
        text_c(d, (960, 450), "사망·심장병·암·당뇨 위험", F(BHS, 66), fill=INK)
        text_c(d, (960, 580), "10~17% 낮게", F(BHS, 110), fill=RED)
        text_c(d, (960, 690), "주 30~60분에서 가장 많이 낮음 · 함께 나타난 결과", F(PX, 38), fill=GRAY)
        source(d, "Momma 외, Br J Sports Med 2022 (코호트 16편 메타분석)")


def sc_song(im, d, t, info):
    no = no_of(info)
    title_bar(d, "계단을 본 연구: 영국 45만 8천여 명 · 12년 반")
    card(d, [120, 190, 1800, 760])
    if no <= 46:
        items = [("0번", 0, (200, 200, 200)), ("1~5번", 3, (190, 210, 200)), ("6~10번", 16, (150, 190, 170)),
                 ("11~15번", 22, GREEN), ("16~20번", 23, GREEN), ("21번 넘게", 19, (120, 170, 140))]
        bars(d, items, (260, 300, 1660, 640), 28, "%", hl=4 if no == 46 else None)
        text_c(d, (960, 250), "하루 계단 오르는 횟수별 · 심혈관병 위험이 얼마나 낮았나", F(PX, 38), fill=GRAY)
        if no == 45:
            HF_chip(d, (960, 720), "다섯 번 넘게(약 50계단)부터 16~23% 낮게", F(BHS, 44), fg=INK, bg=YELLOW)
        if no == 46:
            HF_chip(d, (960, 720), "꼭대기층까지 매일 갈 필요는 없어요", F(BHS, 44), fg=INK, bg=YELLOW)
    else:
        text_c(d, (960, 330), "계단을 오르다 그만둔 분", F(PX, 56))
        text_c(d, (960, 480), "32% 높게", F(BHS, 140), fill=RED)
        text_c(d, (960, 600), "(원래 안 오르던 분과 비교)", F(PX, 42), fill=GRAY)
        if no == 48:
            HF_chip(d, (960, 700), "지켜본 연구 · 원인이 아니라 '함께 나타났다'", F(BHS, 42), fg=INK, bg=YELLOW)
    source(d, "Song 외, Atherosclerosis 2023 (위험비 0.97·0.84·0.78·0.77·0.81 → 낮아진 % · 그만둔 분 1.32)")


def sc_vanroie(im, d, t, info):
    no = no_of(info)
    window(im, d, "stepup_top", (80, 60, 900, 840))
    d = ImageDraw.Draw(im)
    card(d, [980, 180, 1840, 740])
    text_c(d, (1410, 270), "평균 70.9세 · 46명 · 12주", F(PX, 44), fill=GRAY)
    text_c(d, (1410, 380), "계단 운동만으로", F(BHS, 62), fill=GREEN)
    text_c(d, (1410, 520), "다리 힘 +13.7%", F(BHS, 84), fill=RED)
    if no == 50:
        HF_chip(d, (1410, 650), "운동 기구 없이, 계단 하나로", F(BHS, 44), fg=INK, bg=YELLOW)
    text_c(d, (1410, 790), "Van Roie 외, J Strength Cond Res 2025 (무작위 시험)", F(PB, 28), fill=GRAY)


CHECKS = ["계단에서 무릎이 아프거나 붓는다", "무릎·엉덩관절 수술을 받았다",
          "계단 두세 층에 가슴이 답답하거나 숨이 너무 차다", "어지럼이 있거나 최근에 넘어졌다"]


def sc_check(im, d, t, info):
    no = no_of(info)
    title_bar(d, "이런 분은 먼저 병원과 상의")
    n = {51: 0, 52: 1, 53: 2, 54: 3, 55: 4, 56: 4}[no]
    for i in range(n):
        y = 210 + i * 140
        card(d, [120, y, 1800, y + 115])
        d.rounded_rectangle([150, y + 25, 215, y + 90], 12, outline=RED, width=6)
        d.line([(162, y + 58), (180, y + 78), (206, y + 36)], fill=RED, width=8)
        text_c(d, (250, y + 58), CHECKS[i], F(PX, 50), anchor="lm")
    if no == 55:
        HF_chip(d, (1400, 790), "→ 의자 앉았다 일어나기부터", F(BHS, 42), fg=INK, bg=YELLOW)
    if no == 56:
        HF_chip(d, (960, 790), "해당 없으면, 같이 해 볼까요", F(BHS, 46), fg=INK, bg=YELLOW)


def apartment(d, x0, y0, floors=6, fw=360, fh=110):
    for i in range(floors):
        y = y0 - (i + 1) * fh
        d.rectangle([x0, y, x0 + fw, y + fh], fill=(240, 236, 228), outline=(170, 160, 150), width=4)
        text_c(d, (x0 + 50, y + fh / 2), f"{i + 1}층", F(PB, 34), fill=GRAY)
    d.rectangle([x0 + fw + 20, y0 - floors * fh, x0 + fw + 160, y0], fill=(200, 204, 208), outline=(120, 124, 128), width=4)
    text_c(d, (x0 + fw + 90, y0 - floors * fh - 30), "엘리베이터", F(PB, 30), fill=GRAY)


def sc_updown(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    title_bar(d, "실천 1 · 오를 땐 계단, 내려올 땐 엘리베이터")
    x0, y0 = 300, 800
    apartment(d, x0, y0)
    for i in range(6):
        y = y0 - (i + 1) * 110
        d.line([(x0 + 120, y + 100), (x0 + 330, y + 15)], fill=(150, 142, 130), width=8)
    k = (t * 0.25) % 1.0
    arrow(d, (x0 + 230, y0 - 40), (x0 + 230, y0 - 40 - 560 * min(1, k * 1.4)), GREEN, 22, 50)
    arrow(d, (x0 + 450, y0 - 640), (x0 + 450, y0 - 640 + 560 * min(1, k * 1.4)), (230, 170, 0), 22, 50)
    card(d, [1000, 220, 1820, 740])
    rows = [("오를 땐", "계단으로", GREEN), ("내려올 땐", "엘리베이터", (190, 140, 0))]
    for i, (a, b, col) in enumerate(rows):
        text_c(d, (1080, 320 + i * 190), a, F(PX, 48), anchor="lm")
        text_c(d, (1360, 320 + i * 190), b, F(BHS, 64), fill=col, anchor="lm")
    if no == 59:
        text_c(d, (1410, 680), "내려갈 땐 칼로리 절반, 무릎 힘은 가장 큼", F(PX, 34), fill=RED)
    if no == 60:
        text_c(d, (1410, 680), "높은 층이면 몇 층만 걸어도 OK", F(PX, 38), fill=GREEN)
    if no in (61, 62):
        text_c(d, (1410, 650), "난간 쪽 · 한 칸씩", F(BHS, 46), fill=INK)
        text_c(d, (1410, 715), "숨은 조금 차게, 말은 할 수 있게", F(PX, 36), fill=GRAY)


def sc_count(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    if no in (63, 64):
        title_bar(d, "실천 2 · 우리 아파트 계단, 한 층에 몇 칸?")
        n = min(9, int(t * 2.2) + 1)
        stairs(d, 220, 800, 9, 140, 64, nums=n)
        card(d, [1420, 250, 1840, 560])
        text_c(d, (1630, 340), "하루", F(PX, 48))
        text_c(d, (1630, 450), "약 50계단", F(BHS, 64), fill=RED)
        text_c(d, (1630, 520), "= 우리 집 몇 층?", F(PX, 36), fill=GRAY)
        source(d, "Song 외, Atherosclerosis 2023 (하루 다섯 번 넘게 = 약 50계단)", y=830)
    elif no in (65, 66, 67):
        title_bar(d, "들어 올린 일의 양으로 치면")
        stairs(d, 140, 800, 5, 120, 64)
        text_c(d, (500, 330), "한 칸 = 내 몸무게를 15cm", F(BHS, 46), fill=GREEN)
        if no >= 66:
            card(d, [860, 200, 1820, 470])
            text_c(d, (1340, 270), "60kg · 15cm 계단 · 50칸", F(PX, 46))
            text_c(d, (1340, 390), "= 7.5m 올라감", F(BHS, 76), fill=GREEN)
        if no == 67:
            up = 0.5 + 0.5 * math.sin(t * 1.6)
            for i in range(3):
                rice_sack(d, 1100 + i * 230, 690 - 60 * up)
            arrow(d, (1800, 760), (1800, 560), RED, 14, 36)
            text_c(d, (1340, 815), "쌀 20kg 포대 3개를 7.5m (몸이 쓰는 에너지와는 달라요)", F(PX, 32), fill=GRAY)
    else:
        title_bar(d, "달력에 층수 적기")
        HF.calendar(d, [460, 160, 1460, 830], filled=6, mark=lambda i: [3, 4, 3, 5, 4, 5][i], today=6)
        d.rectangle([463, 163, 1457, 250], fill=RED)
        text_c(d, (960, 205), "달력 · 오늘 오른 층수", F(BHS, 52), fill=WHITE)
        d.rounded_rectangle([1500, 200, 1880, 330], 30, fill=YELLOW)
        text_c(d, (1690, 265), "4주 뒤 다시", F(BHS, 54))
        text_c(d, (1690, 380), "(채널 제안)", F(PX, 34), fill=GRAY)


def sc_moves(im, d, t, info):
    no = no_of(info)
    d.rectangle([0, 0, W, CONTENT_H], fill=WALL)
    if no in (69, 70, 72):
        title_bar(d, "실천 3 · 집에서 하는 두 동작")
        window(im, d, "squat_bottom", (100, 180, 900, 840), "1 의자 잡고 미니 스쿼트")
        d = ImageDraw.Draw(im)
        if no >= 72:
            window(im, d, "stepup_top", (1020, 180, 1820, 840), "2 계단 한 칸 오르내리기")
        else:
            d = ImageDraw.Draw(im)
            text_c(d, (1420, 510), "계단에 쓰는 그 근육을", F(PX, 50))
            text_c(d, (1420, 600), "집 안에서", F(BHS, 70), fill=GREEN)
    elif no == 74:
        title_bar(d, "얼마나?")
        card(d, [260, 220, 1660, 700])
        text_c(d, (960, 360), "두 동작 모두", F(PX, 56))
        text_c(d, (960, 500), "일주일에 이틀 이상", F(BHS, 90), fill=GREEN)
        text_c(d, (960, 620), "횟수는 천천히 늘리기", F(PX, 46), fill=GRAY)
        source(d, "WHO 2020 · NHS Strength exercises")
    else:
        title_bar(d, "단계 세 칸")
        steps = ["집에서 한 칸 오르내리기 · 다리마다 5번", "아파트 한 층 · 난간 잡고", "하루 약 50계단 넘게"]
        act = {75: 0, 76: 1, 77: 2, 78: 3}[no]
        for i, s in enumerate(steps):
            y = 640 - i * 170
            x = 200 + i * 300
            on = i == act
            d.rounded_rectangle([x, y, x + 900, y + 130], 26, fill=GREEN if on else (LGREEN if i < act or act == 3 else WHITE),
                                outline=GREEN, width=5)
            text_c(d, (x + 60, y + 65), str(i + 1), F(BHS, 64), fill=YELLOW if on else GREEN)
            text_c(d, (x + 120, y + 65), s, F(BHS, 46), fill=WHITE if on else INK, anchor="lm")
        if no == 78:
            HF_chip(d, (1500, 790), "지금 칸이 사흘 연속 편하면 → 다음 칸", F(BHS, 42), fg=INK, bg=YELLOW)


def sc_today(im, d, t, info):
    no = no_of(info)
    paste_char(im, 1580, 845, 800)
    title_bar(d, "오늘 딱 하나만")
    if no >= 80:
        k = pop(info["lt"] / 0.45) if no == 80 else 1.0
        d.rounded_rectangle([90, 240, 1300, 560], 40, fill=YELLOW, outline=INK, width=6)
        text_c(d, (695, 340), "오늘 집에 들어갈 때", F(BHS, int(64 * k + 1)), fill=INK)
        text_c(d, (695, 465), "한 층이라도 계단으로", F(BHS, int(80 * k + 1)), fill=RED)
    if no >= 81:
        text_c(d, (695, 640), "내려올 땐 엘리베이터 = 반칙 아니고 요령", F(PX, 44), fill=GREEN)
    if no == 82:
        text_c(d, (695, 730), "올라가며 한 층이 몇 칸인지 세어 보기", F(PX, 44), fill=INK)


SUMMARY = ["다리 근육은 쉰 살 무렵부터, 다리에서 먼저 줄어든다",
           "계단 한 칸 = 한 발 스쿼트 한 번 · 무릎이 더 힘든 건 내려갈 때",
           "올라갈 땐 계단, 내려올 땐 엘리베이터 · 하루 약 50계단 넘게"]


def sc_summary(im, d, t, info):
    no = no_of(info)
    title_bar(d, "오늘 이야기, 세 줄 정리")
    n = {83: 0, 84: 1, 85: 2, 86: 3}[no]
    for i in range(n):
        y = 240 + i * 180
        card(d, [120, y, 1800, y + 145])
        d.ellipse([150, y + 22, 250, y + 122], fill=YELLOW)
        text_c(d, (200, y + 72), str(i + 1), F(BHS, 64))
        text_c(d, (290, y + 72), SUMMARY[i], F(PX, 50), anchor="lm")


def sc_comment(im, d, t, info):
    no = no_of(info)
    title_bar(d, "댓글에 숫자 하나")
    d.rounded_rectangle([260, 220, 1660, 600], 40, fill=WHITE, outline=INK, width=6)
    d.ellipse([310, 290, 450, 430], fill=(200, 200, 200))
    if no == 88:
        text_c(d, (520, 330), "오늘 오른 층수", F(PX, 56), anchor="lm")
        text_c(d, (520, 450), "5층", F(BHS, 110), fill=RED, anchor="lm")
    else:
        text_c(d, (520, 330), "우리 아파트 한 층은", F(PX, 56), anchor="lm")
        text_c(d, (520, 450), "18칸", F(BHS, 110), fill=RED, anchor="lm")
    text_c(d, (960, 660), "(예시)", F(PX, 36), fill=GRAY)


def sc_close(im, d, t, info):
    d.rectangle([0, 0, W, H], fill=GREEN)
    paste_char(im, 1500, 845, 780)
    d = ImageDraw.Draw(im)
    text_c(d, (700, 380), "건강을 읽는 시간", F(BHS, 120), fill=YELLOW)
    text_c(d, (700, 520), "오늘 저녁, 계단실 센서등 앞에서", F(PX, 54), fill=WHITE)


SCENES = [
    ("1", "4", sc_hook), ("5", "7", sc_promise),
    ("8", "9", sc_why), ("10", "12", sc_janssen), ("13", "13", sc_flat), ("14", "15", sc_overload), ("16", "17", sc_apt),
    ("18", "23", sc_anat), ("24", "28", sc_onefoot), ("29", "32", sc_egg),
    ("33", "36", sc_knee), ("37", "38", sc_kcal), ("39", "41", sc_intensity), ("42", "43", sc_strength),
    ("44", "48", sc_song), ("49", "50", sc_vanroie),
    ("51", "56", sc_check), ("57", "62", sc_updown), ("63", "68", sc_count),
    ("69", "70", sc_moves), ("71", "71", HF.sc_video), ("72", "72", sc_moves), ("73", "73", HF.sc_video), ("74", "78", sc_moves),
    ("79", "82", sc_today), ("83", "86", sc_summary), ("87", "87", HF.sc_notice), ("88", "89", sc_comment), ("90", "90", sc_close),
]
SAFETY_FROM, SAFETY_TO = "57", "78"
BLOCK_ENDS = {"7", "17", "32", "50", "56", "78", "82"}
CHAPTERS = [("B1 계단, 무릎에 나쁠까", "1"), ("B2 매일 걷는데 왜 계단이 힘들까", "8"), ("B3 계단 한 칸에 일하는 근육", "18"),
            ("B4 연구로 본 계단", "33"), ("B5 먼저 확인할 분", "51"), ("B6 실천 3가지", "57"),
            ("미니 스쿼트 같이 하기", "71"), ("계단 한 칸 같이 하기", "73"), ("B7 오늘 할 일", "79"), ("B8 정리", "83")]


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
        LESSON_AT = next(x["start"] for x in TL if x["no"] == "71")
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
        frame_at(x["start"] + min(x["dur"] * 0.7, x["dur"] - 0.1)).convert("RGB").save(os.path.join(OUT, f"_still_{no}.png"))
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
        sheet.save(os.path.join(OUT, "_h003_sheet.png"))
        print(len(ims), "장")
        return
    t0 = time.time()
    build = os.path.join(OUT, "_build_h003")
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
    out = os.path.join(OUT, "h003_stairs_long.mp4")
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
               "lesson_at": next(v["start"] for v in tl if v["no"] == "71")},
              open(os.path.join(OUT, "h003_stairs_long.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
