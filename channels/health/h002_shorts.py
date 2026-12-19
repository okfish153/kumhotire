"""H002 쇼츠 전용판 3편 (세로 1080x1920, 1분 이내).

화면 틀은 H001 쇼츠(h001_shorts.py)를 그대로 씀: 첫 화면 = 썸네일 → 위 고정 제목 / 가운데 장면 / 아래 큰 자막,
끝 문장은 쉼표로 끝나고 마지막 화면이 다시 썸네일(끝 화면 = 첫 화면). 영상 안 구독·댓글 요청·번호·다음 편 예고 없음.
롱폼 구간을 잘라 쓰지 않고, 수업판의 같은 리그·움직임 코드로 쇼츠용 장면을 새로 그림.
  S1 「TV 광고 시간에 하는 운동법」 발뒤꿈치 들기 다섯 번   (h002_heel_lesson 움직임)  끝: 힘들면 앉아서
  S2 「TV 광고 시간에 하는 운동법」 한 발 서기               (h002_onefoot_lesson 움직임) 끝: 힘들면 일자로 서기로
  S3 걸음 수 연구 요약(운동이 아니라 시리즈 밖): 퀴즈 → "하나, 둘, 셋!" → 답(60세 이상 6천~8천 보)
근거: S1 E10 NHS Strength exercises / S2 E11 NHS·HSE Balance exercises, F8 CDC STEADI / S3 E1 Paluch 2022, E3 Lee 2019
한 프로세스에서 한 편만(발뒤꿈치 수업판이 리그의 발 부품을 바꾸므로).

python3 h002_shorts.py s1 tts | info | still 10 20 | thumb | render
"""
import json
import math
import os
import sys
import types

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_shorts as S  # noqa: E402
import h001_sts_lesson as L  # noqa: E402
import h001_tts as TTS  # noqa: E402

W, H, FPS = S.W, S.H, S.FPS
YEL, BLK, RED, WHT = S.YEL, S.BLK, S.RED, S.WHT
CREAM, GREEN, INK = S.CREAM, S.GREEN, S.INK
BHS, PX, PB, F = S.BHS, S.PX, S.PB, S.F
OUT = S.OUT
CARD_IN, CARD_FADE, CARD_OUT = S.CARD_IN, S.CARD_FADE, S.CARD_OUT

CFGS = {
    "s1": dict(
        kind="heel", out="h002s1_tv_ad_heel", sub="발뒤꿈치 들기 다섯 번", tl="heel",
        card=[("광고 나오면", BLK), ("발뒤꿈치", BLK), ("다섯 번", "box")],
        source="영국 국민보건서비스(NHS) 근력 운동 안내 참고",
        safety="바퀴 없는 의자 등받이를 잡고 · 아프거나 어지러우면 바로 멈추기",
        lines={
            "h1": "광고 나오면, 발뒤꿈치 다섯 번만 들어 보세요.",
            "a1": "의자를 돌려서 등받이를 잡고, 발은 주먹 하나만큼 벌려요.",
            "a2": "올라갈 땐 하나, 둘. 내려올 땐 하나, 둘, 셋. 쿵 하지 말고 사뿐히요.",
            "e1": "잘하셨어요. 서서 하기 힘든 날은, 의자에 앉아서 뒤꿈치만 들어도 돼요. 오늘부터,",
        },
        reuse=("h002_heel", ["c0", "c1", "c2", "c3"]),
        sub_text={"a2": "【올라갈 땐 하나, 둘. 내려올 땐 하나, 둘, 셋.】 쿵 하지 말고 사뿐히요."},
    ),
    "s2": dict(
        kind="onefoot", out="h002s2_tv_ad_onefoot", sub="의자 잡고 한 발 서기", tl="onefoot",
        card=[("의자 잡고", BLK), ("한 발로", "box"), ("몇 초?", BLK)],
        source="영국 국민보건서비스(NHS) 균형 운동 안내 참고",
        safety="의자 등받이를 바로 앞에 · 휘청하면 발 내리고 두 손으로 잡기",
        lines={
            "h1": "의자 잡고 한 발로, 몇 초 서 계세요?",
            "a1": "광고 나오면 의자 등받이를 바로 앞에 두고, 한 손으로 잡으세요.",
            "a2": "눈은 앞의 한 점. 발은 발목 높이만 살짝, 황새처럼 안 드셔도 돼요.",
            "e1": "다섯까지만 돼도 잘하신 거예요. 한 발이 힘드신 날은, 일자로 서기로 바꿔서 하셔도 돼요. 다음 광고에도,",
        },
        reuse=("h002_onefoot", ["c0", "o09"] + [f"c{i}" for i in range(1, 11)]),
        sub_text={"a2": "눈은 【앞의 한 점.】 발은 【발목 높이만 살짝,】 황새처럼 안 드셔도 돼요."},
    ),
    "s3": dict(
        kind="cards", out="h002s3_steps_60", sub="하루 몇 보면 될까", tl="cards",
        card=[("60세 넘으면", BLK), ("만 보?", "box"), ("안 채워도 돼요", BLK)],
        source="걸음 수 연구 15개 집단 · 4만 7천여 명 분석 (2022)",
        safety="걸음을 늘리기 전, 아프거나 숨이 많이 차면 먼저 의사와 상의",
        lines={
            "h1": "60세 넘으면, 하루 몇 보쯤에서 효과가 평평해졌을까요?",
            "q1": "만 보? 아니면 그보다 적게? 셋 세고 알려 드릴게요.",
            "l1": "여러 나라 4만 7천여 명을 살펴본 연구에서, 60세 이상은 하루 6천에서 8천 보 근처였습니다.",
            "l2": "그 근처에서, 사망 위험이 줄어드는 정도가 거의 평평해졌어요.",
            "l3": "아주 적게 걷던 분은, 2천 7백 보에서 4천 4백 보로만 늘려도 차이가 있었고요.",
            "l4": "만 보라는 목표는, 과학적 근거가 많지 않다고 연구자들도 썼습니다.",
            "e1": "오늘은 내 걸음부터 확인해 보세요. 그럼 다시 여쭤볼게요,",
        },
        reuse=("h002_heel", ["c1", "c2", "c3"]),
        sub_text={"l1": "여러 나라 4만 7천여 명을 살펴본 연구에서, 【60세 이상은 하루 6천에서 8천 보】 근처였습니다.",
                  "c3": "셋!"},
    ),
}
SID, CFG, VOICE, MOD = None, None, None, None


def dur_of(k):
    p = os.path.join(VOICE, "durations.json")
    return json.load(open(p)).get(k, 1.0) if os.path.exists(p) else 1.0


# ───────────────────────── 시간표 ─────────────────────────

def tl_heel(Hm):
    d = dur_of
    TL, ev = [], dict(reps=[], hands=[])
    seg = Hm.seg

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        TL.append(s)
        return s

    ev["hands"].append((-1, "two", 0.01))
    add(seg("hook", CARD_IN + CARD_FADE + 0.1 + d("h1") + 0.3, [("h1", CARD_IN + CARD_FADE + 0.1)], tv="ad"))
    add(seg("a1", 0.2 + d("a1") + 0.3, [("a1", 0.2)], tv="ad"))
    s = add(seg("a2", 0.2 + d("a2") + 0.4, [("a2", 0.2)], tv="ad"))
    up = s["t0"] + 0.2 + Hm.key_frac_text(CFG["lines"]["a2"], "올라갈") * d("a2")
    dn = s["t0"] + 0.2 + Hm.key_frac_text(CFG["lines"]["a2"], "내려올") * d("a2")
    ev["reps"].append((up, 1.0, 0, 0, dict(up=max(1.2, dn - up - 0.25), down=3.0)))
    go = 0.2 + d("c0") + 0.3
    voice = [("c0", 0.2)]
    for i in range(5):
        r0 = go + i * Hm.REP_D
        voice += [("c1", r0 - 0.05), ("c2", r0 + 0.95)]
        voice += [("c1", r0 + Hm.UP_D + Hm.TOP_D - 0.05), ("c2", r0 + Hm.UP_D + Hm.TOP_D + 0.95),
                  ("c3", r0 + Hm.UP_D + Hm.TOP_D + 1.95)]
    s = add(seg("count", go + 5 * Hm.REP_D - Hm.BOTTOM_D + 0.4, voice, tv="count", go=go))
    for i in range(5):
        ev["reps"].append((s["t0"] + go + i * Hm.REP_D, 1.0, i + 1, 5))
    add(seg("end", 0.2 + d("e1") + CARD_OUT + 0.2, [("e1", 0.2)], tv="ad"))
    ev["reps"].sort(key=lambda r: r[0])
    return TL, ev


def tl_onefoot(Om):
    d = dur_of
    TL, ev = [], dict(lifts=[], hands=[], wobble=[])
    seg = Om.seg

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        TL.append(s)
        return s

    ev["hands"].append((-1, "two", 0.01))
    add(seg("hook", CARD_IN + CARD_FADE + 0.1 + d("h1") + 0.3, [("h1", CARD_IN + CARD_FADE + 0.1)], tv="ad"))
    s = add(seg("a1", 0.2 + d("a1") + 0.3, [("a1", 0.2)], tv="ad"))
    ev["hands"].append((s["t0"] + 0.2 + d("a1") * 0.6, "one", 0.7))
    s = add(seg("a2", 0.2 + d("a2") + 0.4, [("a2", 0.2)], tv="ad"))
    at = s["t0"] + 0.2 + Om.key_frac_text(CFG["lines"]["a2"], "발은") * d("a2")
    ev["lifts"].append((at, "far", s["t0"] + s["dur"] - at - Om.LIFT_D - 0.2))

    def count_seg(name, voice, c_start, label):
        go = c_start + d("c0") + 0.15
        voice = list(voice) + [("c0", c_start)] + [(f"c{i}", go + i - 0.08) for i in range(1, 11)]
        sg = seg(name, go + 10.6 + Om.LIFT_D, voice, tv="count", foot=label)
        sg["go"] = go
        return sg

    s = add(count_seg("count1", [], 0.2, "왼발 들고"))
    ev["lifts"].append((s["t0"] + 0.25, "far", s["go"] - 0.25 - Om.LIFT_D + 10.15))
    s = add(count_seg("count2", [("o09", 0.2)], 0.2 + d("o09") + 0.35, "오른발 들고"))
    ev["lifts"].append((s["t0"] + s["go"] - Om.LIFT_D - 0.45, "near", 0.45 + 10.15))
    add(seg("end", 0.2 + d("e1") + CARD_OUT + 0.2, [("e1", 0.2)], tv="ad"))
    ev["lifts"].sort()
    ev["hands"].sort()
    return TL, ev


def tl_cards():
    d = dur_of
    TL = []

    def add(name, voice, dur, **kw):
        s = dict(name=name, voice=voice, dur=dur, t0=sum(x["dur"] for x in TL), tv="none")
        s.update(kw)
        TL.append(s)
        return s

    add("hook", [("h1", CARD_IN + CARD_FADE + 0.1)], CARD_IN + CARD_FADE + 0.1 + d("h1") + 0.4)
    add("quiz", [("q1", 0.1)], 0.1 + d("q1") + 0.3)
    add("count", [("c1", 0.1), ("c2", 1.1), ("c3", 2.1)], 3.4, quiz=True)   # 하나... 둘... 셋!
    for k in ("l1", "l2", "l3", "l4"):
        add(k, [(k, 0.15)], 0.15 + d(k) + 0.35)
    add("end", [("e1", 0.15)], 0.15 + d("e1") + CARD_OUT + 0.2)
    return TL


# ───────────────────────── 장면 ─────────────────────────

def lesson_scene(t):
    seg = MOD.seg_at(t)
    lt = t - seg["t0"]
    cam = MOD.WIDE
    im, front_leg = MOD.background(cam)
    c, xy = MOD.char_layer(t, cam)
    im.alpha_composite(c, xy)
    im.alpha_composite(front_leg)
    foot_mag(im, cam, t)
    return im.crop(S.CROP).resize((W, S.SCN_H), Image.LANCZOS), seg, lt


# 발 돋보기(2026-12-19 사용자: "트레이너 뒤 여유 공간에 발을 확대해서 보여 주면 좋겠다")
# 수업판 1920x1080 장면 좌표에서 그림(그 뒤에 쇼츠 장면으로 잘라 1.15배 커짐). 트레이너 뒤(왼쪽) 빈 곳.
MAG_C, MAG_R = (318, 400), 128


def foot_mag(im, cam, t):
    to = MOD.to_screen
    S0, X0, AY, FLOOR0 = MOD.S0, MOD.X0, MOD.AY, MOD.FLOOR0
    if CFG["kind"] == "heel":
        lo, hi = X0 - 70 * S0, X0 + 160 * S0
        cy_w = AY - 10 * S0
    else:
        lo, hi = X0 - 145 * S0, X0 + 150 * S0
        cy_w = AY - 46 * S0
    z = cam[0]
    k = (2 * MAG_R - 34) / ((hi - lo) * z)
    c = to(cam, ((lo + hi) / 2, cy_w))
    half = MAG_R / k
    box = (int(c[0] - half), int(c[1] - half), int(c[0] + half), int(c[1] + half))
    src = im.crop(box).resize((2 * MAG_R, 2 * MAG_R), Image.LANCZOS)
    mask = Image.new("L", src.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * MAG_R - 1, 2 * MAG_R - 1], fill=255)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = MAG_C
    d.ellipse([x - MAG_R + 6, y - MAG_R + 10, x + MAG_R + 6, y + MAG_R + 10], fill=(0, 0, 0, 30))
    lay.paste(src, (x - MAG_R, y - MAG_R), mask)
    d = ImageDraw.Draw(lay)
    d.ellipse([x - MAG_R, y - MAG_R, x + MAG_R, y + MAG_R], outline=GREEN + (255,), width=8)
    d.line([(x + MAG_R * 0.55, y + MAG_R * 0.85), (box[0] + 4, box[1] + 4)], fill=GREEN + (140,), width=3)
    d.rectangle(box, outline=GREEN + (140,), width=3)
    m = lambda wx, wy: (x + (to(cam, (wx, wy))[0] - c[0]) * k, y + (to(cam, (wx, wy))[1] - c[1]) * k)
    red = (230, 0, 18, 255)
    if CFG["kind"] == "heel":
        phi = MOD.heel_at(t)[0]
        bx, by = m(MOD.BALL_X, FLOOR0)
        d.ellipse([bx - 12, by - 12, bx + 12, by + 12], fill=GREEN + (255,), outline=(255, 255, 255, 255), width=3)
        if phi > 2:
            r = math.radians(phi)
            hxw = MOD.BALL_X - (MOD.BALL[0] + 50) * math.cos(r) * S0
            hyw = FLOOR0 - (MOD.BALL[0] + 50) * math.sin(r) * S0
            hx_, hy_ = m(hxw, hyw)
            fy = m(hxw, FLOOR0)[1]
            if fy - hy_ > 14:
                L.arrow(d, (hx_ - 24, fy - 4), (hx_ - 24, hy_ + 2), 1.0, w=8, head=18)
        pill(d, (x, y + MAG_R + 6), "발볼은 바닥에")
    else:
        leg, kk = MOD.lift_at(t)
        if kk > 0.5:
            ay = m(X0, AY)[1]
            for xx in range(int(x - MAG_R + 30), int(x + MAG_R - 30), 20):
                d.line([(xx, ay), (xx + 10, ay)], fill=red, width=4)
        pill(d, (x, y + MAG_R + 6), "발목 높이만")
    pill(d, (x, y - MAG_R - 6), "발 돋보기")
    im.alpha_composite(lay)


def pill(d, xy, s):
    f = F(PX, 29)
    w = f.getlength(s)
    d.rounded_rectangle([xy[0] - w / 2 - 18, xy[1] - 24, xy[0] + w / 2 + 18, xy[1] + 24], 24, fill=GREEN + (255,))
    d.text(xy, s, font=f, fill=(255, 255, 255, 255), anchor="mm")


def phone_v(d, cx, cy, steps, k=1.0, label="오늘 걸음"):
    w, h = 300 * k, 540 * k
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], int(44 * k), fill=INK)
    d.rounded_rectangle([cx - w / 2 + 16 * k, cy - h / 2 + 48 * k, cx + w / 2 - 16 * k, cy + h / 2 - 38 * k], int(20 * k), fill=WHT)
    d.text((cx, cy - h / 2 + 130 * k), label, font=F(PX, int(34 * k)), fill=(110, 110, 110), anchor="mm")
    d.text((cx, cy + 40 * k), steps, font=F(BHS, int(90 * k)), fill=INK, anchor="mm")
    d.text((cx, cy + 120 * k), "걸음", font=F(PX, int(36 * k)), fill=(110, 110, 110), anchor="mm")


def cards_scene(t):
    seg = MOD.seg_at(t)
    lt = t - seg["t0"]
    im = Image.new("RGBA", (W, S.SCN_H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    n = seg["name"]
    cx = W / 2
    if n in ("hook", "quiz"):
        phone_v(d, 300, 400, "3,240", k=0.95)
        d.text((760, 360), "10,000", font=F(BHS, 120), fill=(160, 160, 160), anchor="mm")
        d.text((760, 470), "?", font=F(BHS, 200), fill=RED, anchor="mm")
        if n == "quiz":
            for i, (lab, y) in enumerate((("① 만 보", 810), ("② 그보다 적게", 930))):
                d.rounded_rectangle([140, y - 50, W - 140, y + 50], 30, fill=WHT, outline=GREEN, width=6)
                d.text((cx, y), lab, font=F(BHS, 64), fill=GREEN, anchor="mm")
    elif n == "count":
        k = int(lt - 0.1) if lt > 0.1 else 0
        word = ["하나", "둘", "셋!"][min(2, k)]
        bump = 1 + 0.12 * max(0.0, 1 - ((lt - 0.1) % 1.0) / 0.25)
        d.ellipse([cx - 300, 200, cx + 300, 800], fill=GREEN)
        d.text((cx, 500), word, font=F(BHS, int(220 * bump)), fill=YEL, anchor="mm")
    elif n in ("l1", "l2"):
        d.text((cx, 120), "60세 이상", font=F(BHS, 90), fill=GREEN, anchor="mm")
        d.rounded_rectangle([90, 210, W - 90, 520], 40, fill=YEL, outline=INK, width=8)
        d.text((cx, 365), "6천~8천 보", font=F(BHS, 170), fill=RED, anchor="mm")
        if n == "l1":
            d.text((cx, 640), "여러 나라 15개 연구 집단", font=F(PX, 54), fill=INK, anchor="mm")
            d.text((cx, 730), "4만 7천여 명", font=F(BHS, 80), fill=INK, anchor="mm")
        else:
            # 모양 설명 그림: 내려오다 평평
            x0, x1, y0, y1 = 140, W - 140, 600, 900
            d.line([(x0, y1), (x1, y1)], fill=INK, width=5)
            pts = [(x0 + (x1 - x0) * u, y0 + (y1 - y0 - 40) * (1 - math.exp(-u * 4.2)) * 0.95) for u in np.linspace(0, 1, 30)]
            pts = [(x, y0 + (y1 - y0) - (y - y0)) for x, y in pts]
            pts = [(x, y1 - 20 - (y1 - y0 - 60) * math.exp(-((x - x0) / (x1 - x0)) * 4.2)) for x, y in pts]
            d.line(pts, fill=RED, width=10, joint="curve")
            bx0, bx1 = x0 + (x1 - x0) * 0.5, x0 + (x1 - x0) * 0.67
            d.text(((bx0 + bx1) / 2, y1 + 40), "6천~8천", font=F(PX, 40), fill=RED, anchor="mm")
            d.text((x1, y0 + 10), "모양 설명 그림", font=F(PX, 32), fill=(130, 130, 130), anchor="rm")
    elif n == "l3":
        d.text((cx, 120), "아주 적게 걷던 분은", font=F(BHS, 80), fill=GREEN, anchor="mm")
        d.rounded_rectangle([90, 230, 500, 560], 30, fill=WHT, outline=INK, width=6)
        d.text((295, 395), "약 2,700", font=F(BHS, 80), fill=INK, anchor="mm")
        d.polygon([(540, 360), (620, 395), (540, 430)], fill=GREEN)
        d.rounded_rectangle([650, 230, 990, 560], 30, fill=YEL, outline=INK, width=6)
        d.text((820, 395), "약 4,400", font=F(BHS, 80), fill=RED, anchor="mm")
        d.text((cx, 680), "이 정도만 늘려도 차이", font=F(BHS, 72), fill=INK, anchor="mm")
        d.text((cx, 790), "미국 여성 1만 6천여 명 연구 (2019)", font=F(PX, 40), fill=(110, 110, 110), anchor="mm")
    elif n == "l4":
        d.text((cx, 330), "만 보", font=F(BHS, 200), fill=(160, 160, 160), anchor="mm")
        d.line([(260, 420), (820, 240)], fill=RED, width=20)
        d.text((cx, 600), "과학적 근거가", font=F(BHS, 86), fill=INK, anchor="mm")
        d.text((cx, 720), "많지 않다", font=F(BHS, 100), fill=RED, anchor="mm")
        d.text((cx, 860), "JAMA Intern Med 2019 · Lancet Public Health 2022", font=F(PX, 34), fill=(110, 110, 110), anchor="mm")
    else:
        phone_v(d, cx, 470, "?", k=1.1, label="어제 걸음")
    return im, seg, lt


def scene(t):
    return cards_scene(t) if CFG["kind"] == "cards" else lesson_scene(t)


def heel_rep_no(seg, lt):
    """같이 세기 중 몇 번째인지(한 번과 다음 번 사이 쉬는 0.7초에도 직전 번호 유지)."""
    t = seg["t0"] + lt
    n = 0
    for r in MOD.EV["reps"]:
        if r[2] and r[0] <= t:
            n = r[2]
    return n


def count_value(seg, lt):
    if CFG["kind"] == "heel":
        if seg.get("tv") != "count":
            return None
        n = heel_rep_no(seg, lt)
        return f"{n}/5" if n else None
    if CFG["kind"] == "onefoot":
        go = seg.get("go")
        if go is None or lt < go:
            return None
        return str(min(10, max(0, int(lt - go + 0.08))))
    return None


_ORIG_SUB = S.draw_sub


def draw_sub(im, seg, lt):
    d = ImageDraw.Draw(im)
    box = [40, S.SUB_Y0, W - 40, S.SUB_Y1]
    if seg.get("tv") == "count" and CFG["kind"] == "heel":
        phi, phase, _, of = MOD.heel_at(seg["t0"] + lt)
        n = heel_rep_no(seg, lt)
        if n:
            lp = MOD.phase_time(seg["t0"] + lt)
            word = {"up": ("↑ 하나", "↑ 둘")[min(1, int(lp))], "top": "위에서", "down": ("↓ 하나", "↓ 둘", "↓ 셋")[min(2, int(lp))],
                    "rest": "사뿐히"}[phase]
            d.rounded_rectangle(box, 30, fill=(20, 40, 32, 236))
            d.text((W * 0.30, (box[1] + box[3]) / 2), f"{n}번", font=F(BHS, 150), fill=YEL, anchor="mm")
            d.text((W * 0.70, (box[1] + box[3]) / 2), word, font=F(BHS, 110), fill=WHT if phase != "down" else (255, 170, 170), anchor="mm")
            return
    if seg.get("tv") == "count" and CFG["kind"] == "onefoot":
        go = seg.get("go")
        if go is not None and lt >= go - 0.1:
            k = int(lt - go + 0.08)
            if k >= 1:
                d.rounded_rectangle(box, 30, fill=(20, 40, 32, 236))
                d.text((W * 0.32, (box[1] + box[3]) / 2), f"{min(10, k)}초", font=F(BHS, 160), fill=YEL, anchor="mm")
                d.text((W * 0.72, (box[1] + box[3]) / 2), seg["foot"], font=F(BHS, 70), fill=WHT, anchor="mm")
                return
    if seg.get("quiz"):
        return
    _ORIG_SUB(im, dict(seg, tv="ad") if seg.get("tv") == "count" else seg, lt)   # 숫자 전 '시작'·'발 바꿔서' 자막


def s3_header_tag(img, cy, size):
    """S3는 운동 시리즈가 아니라서 꼬리표를 「걸음 수, 연구로 보면」으로."""
    d = ImageDraw.Draw(img)
    f = F(BHS, int(size * 1.1))
    s = "걸음 수, 연구로 보면"
    w = f.getlength(s)
    bh = size * 1.75
    d.rounded_rectangle([(W - w) / 2 - size * 0.5, cy - bh / 2, (W + w) / 2 + size * 0.5, cy + bh / 2], radius=bh / 2.6, fill=GREEN)
    d.text((W / 2, cy + 2), s, font=f, fill=YEL, anchor="mm")


def lesson_frame(t):
    sc, seg, lt = scene(t)
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    im.alpha_composite(sc, (0, S.SCN_Y))
    if CFG["kind"] != "cards":
        S.draw_tv(im, seg.get("tv", "ad"), seg, lt)
    S.draw_header(im)
    d = ImageDraw.Draw(im)
    d.rectangle([0, S.SAFE_Y, W, S.SAFE_Y + 64], fill=INK + (255,))
    d.text((W / 2, S.SAFE_Y + 32), CFG["safety"], font=S.fit_font(PB, CFG["safety"], W - 60, 36), fill=WHT, anchor="mm")
    draw_sub(im, seg, lt)
    return im.convert("RGB")


class CardsMod:
    """S3(그림 카드)용: 수업판 모듈과 같은 이름의 함수만."""

    def __init__(self):
        self.TL = tl_cards()
        self.TOTAL = sum(s["dur"] for s in self.TL)

    def seg_at(self, t):
        for s in self.TL:
            if t < s["t0"] + s["dur"]:
                return s
        return self.TL[-1]

    def tail_at(self, t):
        return 0.0

    def env_at(self, t):
        return 0.0

    def build_audio(self):
        sr = TTS.SR
        buf = np.zeros(int((self.TOTAL + 2) * sr), np.float32)
        for s in self.TL:
            for k, off in s["voice"]:
                a = L.read_wav(os.path.join(VOICE, f"{k}.wav"))
                i = int((s["t0"] + off) * sr)
                buf[i:i + len(a)] += a
        buf = buf[:int(self.TOTAL * sr)]
        return buf / (np.abs(buf).max() or 1) * 0.89


def key_frac_text(txt, word):
    return max(0, txt.find(word)) / max(1, len(txt))


def setup(sid, need_tl=True):
    global SID, CFG, VOICE, MOD
    SID, CFG = sid, CFGS[sid]
    VOICE = os.path.join(HERE, "assets", "voice", f"h002{sid}")
    S.SID, S.CFG, S.VOICE = "h002" + sid, CFG, VOICE
    S.ALL_LINES = dict(CFG["lines"])
    S.dur_of = dur_of
    S.count_value = count_value
    S.CROP = (180, 10, 1120, 880)
    if sid == "s3":
        S.header_tag = s3_header_tag
    if not need_tl:
        return
    if CFG["kind"] == "heel":
        import h002_heel_lesson as Hm
        Hm.key_frac_text = key_frac_text
        Hm.VOICE, Hm._DUR, Hm._TAIL, Hm._ENV = VOICE, None, None, None
        TL, ev = tl_heel(Hm)
        Hm.TL, Hm.EV, Hm.TOTAL = TL, ev, sum(s["dur"] for s in TL)
        MOD = Hm
    elif CFG["kind"] == "onefoot":
        import h002_onefoot_lesson as Om
        Om.key_frac_text = key_frac_text
        Om.VOICE, Om._DUR, Om._TAIL, Om._ENV = VOICE, None, None, None
        TL, ev = tl_onefoot(Om)
        Om.TL, Om.EV, Om.TOTAL = TL, ev, sum(s["dur"] for s in TL)
        MOD = Om
    else:
        MOD = CardsMod()
    S.MOD = MOD
    S.lesson_frame = lesson_frame
    S.ALL_LINES.update({k: v for k, v in getattr(MOD, "LINES", {}).items() if k not in S.ALL_LINES})
    S.ALL_LINES.update(CFG["lines"])


if __name__ == "__main__":
    sid, cmd = sys.argv[1], sys.argv[2]
    if cmd == "tts":
        setup(sid, need_tl=False)
        print(S.make_tts(set(sys.argv[3:]) or None))
        sys.exit()
    setup(sid)
    if cmd == "info":
        for s in MOD.TL:
            print(f"{s['t0']:6.1f} {s['dur']:5.1f} {s['name']}")
        print(f"길이 {MOD.TOTAL:.1f}초")
    elif cmd == "still":
        for x in sys.argv[3:]:
            p = os.path.join(OUT, f"_h002{sid}_still_{x}.png")
            S.frame(float(x)).save(p)
            print(p)
    elif cmd == "thumb":
        p = os.path.join(OUT, f"h002{sid}_thumb.png")
        S.card().save(p)
        print(p)
    elif cmd == "render":
        S.render()
