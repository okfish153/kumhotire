"""H001 쇼츠 전용판 3편 — 「TV 광고 시간에 하는 운동법」 (세로 1080x1920, 1분 이내).

롱폼 구간을 잘라 쓰지 않고, 수업판의 같은 트레이너 리그·움직임 코드로 쇼츠용 장면을 새로 만든다.
  S1 일자로 서기 10초        (h001_tandem_lesson 움직임: 발 옮기기·손 띄우기·흔들림)
  S2 10초 어렵다면 이 순서로  (같은 움직임: 세 칸 사다리)
  S3 의자 앉았다 일어나기     (h001_sts_lesson 움직임: CMU 실측 일어서기·앉기, 앉을 땐 셋)

화면: 첫 화면 = 썸네일(롱폼 썸네일처럼 글자가 꽉 차고 캐릭터는 오른쪽 아래) → 위 고정 제목
      「TV 광고 시간에 하는 운동법」 + 소제목(운동 이름) / 가운데 장면(오른쪽에 TV, 화면에 '광고') / 아래 큰 자막.
      끝 문장은 쉼표로 끝나고 마지막 화면이 다시 썸네일 → 첫 문장으로 이어짐.
      영상 안 구독·댓글 요청·시리즈 번호·다음 편 예고 없음(공통 쇼츠 규칙). 화면에 번호 없음(2026-12-17 사용자).

python3 h001_shorts.py s1 tts        → assets/voice/h001s1/*.wav (새 줄만 합성, 수업판 줄은 복사)
python3 h001_shorts.py s1 still 10   → output/_h001s1_still.png
python3 h001_shorts.py s1 thumb      → output/h001s1_thumb.png (= 첫 화면)
python3 h001_shorts.py s1 render     → output/h001s1_tv_ad_chair.mp4
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_sts_lesson as L  # noqa: E402
import h001_tandem_lesson as T  # noqa: E402
import h001_tts as TTS  # noqa: E402

W, H, FPS = 1080, 1920, 30
YEL, BLK, RED, WHT = (255, 212, 0), (17, 17, 17), (230, 0, 18), (255, 255, 255)
CREAM, GREEN, INK = L.CREAM, L.GREEN, L.INK
BHS, PX, PB, F = L.BHS, L.PX, L.PB, L.F
OUT = os.path.join(HERE, "output")
HEADER = "TV 광고 시간에 하는 운동법"

# 화면 나눔(세로)
HEAD_H = 360                       # 위 고정 제목
SCN_Y, SCN_H = HEAD_H, 1000        # 가운데 장면
SAFE_Y = SCN_Y + SCN_H             # 안전 문구 띠(60px)
SUB_Y0, SUB_Y1 = SAFE_Y + 90, SAFE_Y + 330   # 큰 자막 상자. 그 아래는 쇼츠 화면 단추 자리라 비워 둠
CARD_IN, CARD_FADE = 1.3, 0.3      # 첫 화면(썸네일) 머무는 시간 · 바뀌는 시간
CARD_OUT = 1.1                     # 끝에서 썸네일로 돌아오는 시간(끝 화면 = 첫 화면)

SHORTS = {
    "s1": dict(
        tl="chair",
        kind="sts", out="h001s1_tv_ad_chair", sub="의자 앉았다 일어나기",
        card=[("의자에서", BLK), ("일어날 때", BLK), ("손 짚으시죠?", "box")],
        source="영국 국민보건서비스(NHS) 근력 운동 안내 참고",
        safety="벽에 붙인 바퀴 없는 의자 · 아프거나 어지러우면 멈추고 앉아 쉬기",
        lines={
            "h1": "의자에서 일어날 때, 손 짚으시죠?",
            "l1": "처음엔 두 손으로 허벅지 짚고,",
            "l2": "익숙해지면 한 손,",
            "l3": "그다음엔 팔짱 끼고, 손 없이.",
            "a2": "바닥을 밀어내듯 일어나고, 앉을 땐 셋을 세며 천천히. 편한 단계로 다섯 번요.",
            "e1": "의자가 힘드신 날은, 일자로 서기로 바꿔서 하셔도 돼요. 다음 광고에도,",
        },
        reuse=("h001_sts", ["c0", "c1", "c2", "c3", "c4", "c5", "c_slow"]),
        sub_text={"a2": "【바닥을 밀어내듯】 일어나고, 【앉을 땐 셋을】 세며 천천히. 편한 단계로 다섯 번요."},
    ),
    "s2": dict(
        tl="tandem10",
        kind="tandem", out="h001s2_tv_ad_tandem", sub="일자로 서기 10초",
        card=[("일자로 서기", BLK), ("10초", "box"), ("버티세요?", BLK)],
        source="미국 질병통제예방센터 균형 검사 기준",
        safety="의자 등받이를 바로 앞에 · 어지러우면 바로 두 손으로 잡기",
        lines={
            "h1": "의자 잡고, 일자로. 10초 버티실 수 있나요?",
            "a1": "광고 나오면 일어나세요. 앉아 계시다 일어날 땐 천천히, 한 박자 쉬고요.",
            "a2": "의자 등받이를 바로 앞에 두고, 앞발 뒤꿈치를 뒷발 발끝에 붙입니다. 손은 등받이 바로 위에 띄워 두세요.",
            "e1": "잘하셨어요. 10초가 힘드시면, 세 칸 순서로 낮춰서 하셔도 돼요. 다음 광고 때도,",
        },
        reuse=("h001_tandem", ["c0", "f13"] + [f"c{i}" for i in range(1, 11)]),
        sub_text={"c0": "【앞의 한 점】 보고, 시작."},
    ),
    "s3": dict(
        tl="ladder",
        kind="tandem", out="h001s3_tv_ad_ladder", sub="10초 어렵다면 이 순서로",
        card=[("10초가", BLK), ("어렵다면", BLK), ("이 순서로", "box")],
        source="미국 질병통제예방센터 균형 검사 순서",
        safety="의자 등받이를 바로 앞에 · 어지러우면 바로 두 손으로 잡기",
        lines={
            "h1": "10초가 어려우시면, 이 순서로 올라가세요.",
            "a1": "광고 나오면 천천히 일어나서, 의자 등받이를 바로 앞에 두고 섭니다.",
            "a2": "칸마다 10초씩. 한 칸에서 10초가 사흘 연속 편하시면, 한 칸만 올라가세요.",
            "e1": "흔들리는 날은 한 칸 내려와도 괜찮아요. 다음 광고에도 일어나서,",
        },
        reuse=("h001_tandem", ["f08", "f09", "f10"]),
        sub_text={},
    ),
}

SID = None
CFG = None
VOICE = None
MOD = None          # T(일자) 또는 L(의자)
CROP = None         # 수업판 1920x1080 장면에서 잘라 올 곳 (x0, y0, x1, y1)
ALL_LINES = {}


# ───────────────────────── 음성 ─────────────────────────

def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    src_dir, keys = CFG["reuse"]
    for k in keys:                                    # 수업판에서 이미 다듬은 줄(숫자는 소리 시작을 맞춘 판)
        shutil.copy(os.path.join(HERE, "assets", "voice", src_dir, f"{k}.wav"), os.path.join(VOICE, f"{k}.wav"))
    for k, s in CFG["lines"].items():
        p = os.path.join(VOICE, f"{k}.wav")
        if (want is None or k not in want) and os.path.exists(p):
            continue
        raw = os.path.join(VOICE, f"_raw_{k}.wav")
        TTS.tts(s, raw)
        TTS.trim(raw, p)
        os.remove(raw)
        print(k, round(TTS.dur(p), 2), flush=True)
    meta = {f[:-4]: round(TTS.dur(os.path.join(VOICE, f)), 3) for f in sorted(os.listdir(VOICE)) if f.endswith(".wav")}
    json.dump(meta, open(os.path.join(VOICE, "durations.json"), "w"), ensure_ascii=False, indent=1)
    return meta


def dur_of(k):
    p = os.path.join(VOICE, "durations.json")
    return json.load(open(p)).get(k, 1.0) if os.path.exists(p) else 1.0


# ───────────────────────── 시간표 ─────────────────────────

def tl_tandem10():
    d = dur_of
    TL, ev = [], dict(steps=[], hands=[], wobble=[])
    seg = T.seg

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        TL.append(s)
        return s

    ev["hands"].append((-1, "two", 0.01))
    add(seg("hook", 0.3 + d("h1") + 0.35, [("h1", 0.3)], tv="ad"))
    add(seg("a1", 0.2 + d("a1") + 0.3, [("a1", 0.2)], tv="ad"))
    s = add(seg("a2", 0.2 + d("a2") + 0.7, [("a2", 0.2)], tv="ad", feet=True))
    ev["steps"].append((s["t0"] + 0.2 + d("a2") * 0.3, T.STEP_D, "near", 1.0))
    ev["hands"].append((s["t0"] + 0.2 + d("a2") * 0.72, "hover", 0.7))

    def count_seg(name, voice, c_start):
        go = c_start + d("c0") + 0.15
        voice = list(voice) + [("c0", c_start)] + [(f"c{i}", go + i - 0.08) for i in range(1, 11)]
        sg = seg(name, go + 10.7, voice, tv="count", feet=True)
        sg["go"] = go
        return sg

    add(count_seg("count1", [], 0.2))
    s = add(count_seg("count2", [("f13", 0.2)], max(0.2 + d("f13") + 0.2, 0.3 + 2 * T.STEP_D + 0.4)))
    ev["steps"].append((s["t0"] + 0.3, T.STEP_D, "near", 0.0))
    ev["steps"].append((s["t0"] + 0.3 + T.STEP_D + 0.15, T.STEP_D, "far", 1.0))
    s = add(seg("end", 0.2 + d("e1") + CARD_OUT + 0.2, [("e1", 0.2)], tv="ad", feet=True))
    ev["hands"].append((s["t0"] + 0.2 + d("e1") * 0.3, "two", 0.6))           # '세 칸 순서로 낮춰서' → 손 짚고 나란히
    ev["steps"].append((s["t0"] + 0.2 + d("e1") * 0.42, T.STEP_D, "far", 0.0))   # 끝은 처음 자세(나란히·두 손)로
    return TL, ev


def tl_ladder():
    d = dur_of
    TL, ev = [], dict(steps=[], hands=[], wobble=[])
    seg = T.seg

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        TL.append(s)
        return s

    ev["hands"].append((-1, "two", 0.01))
    add(seg("hook", 0.3 + d("h1") + 0.35, [("h1", 0.3)], tv="ad", step=None))
    add(seg("a1", 0.2 + d("a1") + 0.3, [("a1", 0.2)], tv="ad", step=None))
    for k, (line, stance, hm) in enumerate((("f08", 0.0, "two"), ("f09", 0.5, "one"), ("f10", 1.0, "hover"))):
        s = add(seg(f"lvl{k + 1}", 0.2 + d(line) + 1.4, [(line, 0.2)], tv="ad", step=k, feet=True))
        if k:
            ev["steps"].append((s["t0"] + 0.25 + d(line) * 0.25, T.STEP_D, "near", stance))
            ev["hands"].append((s["t0"] + 0.2 + d(line) * (0.05 if k == 1 else 0.62), hm, 0.7))
        ev["wobble"].append((s["t0"] + 0.2 + d(line) + 0.1, 1.3, 0.5 + 0.4 * k))
    add(seg("dose", 0.2 + d("a2") + 0.5, [("a2", 0.2)], tv="ad", step=2, feet=True))
    s = add(seg("end", 0.2 + d("e1") + CARD_OUT + 0.2, [("e1", 0.2)], tv="ad", step=None, feet=True))
    ev["hands"].append((s["t0"] + 0.2 + d("e1") * 0.2, "two", 0.7))           # '한 칸 내려와도' → 손 짚고 나란히
    ev["steps"].append((s["t0"] + 0.2 + d("e1") * 0.3, T.STEP_D, "near", 0.0))
    return TL, ev


def tl_chair():
    d = dur_of
    seg = L.seg
    TL = []

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        s.setdefault("tv", "ad")
        TL.append(s)
        return s

    add(seg("hook", 0.25 + d("h1") + 0.25, [("h1", 0.25)], arms="two"))
    for k, (line, arms) in enumerate((("l1", "two"), ("l2", "one"), ("l3", "crossed"))):
        s = add(seg(f"lvl{k + 1}", 0.15 + d(line) + 0.35, [(line, 0.15)], arms=arms, step=k))
    add(seg("points", 0.15 + d("a2") + 0.2, [("a2", 0.15)], arms="crossed", step=2))
    voice, reps = [("c0", 0.2)], []
    t = 0.2 + d("c0") - 0.2
    for i in range(5):
        r = L.Rep(t, hold=0.5)
        reps.append(r)
        voice.append((f"c{i + 1}", r.t1 - 0.1))
        if i == 2:
            voice.append(("c_slow", r.t2 + 0.3))
        t = r.t3 + 0.2
    s = add(seg("reps", t + 0.2, voice, reps=reps, arms="crossed", step=2))
    s["tv"] = "count"
    add(seg("end", 0.15 + d("e1") + CARD_OUT + 0.1, [("e1", 0.15)], arms="crossed"))
    return TL


ARM_BLEND = 0.55


def sts_base_pose_blend(orig):
    """의자 쇼츠: 단계(두 손 → 한 손 → 팔짱)가 바뀔 때 팔을 0.55초에 걸쳐 옮긴다(수업판은 일어서는 사이에 바뀌어 안 보였음)."""
    def f(t, nods=True):
        pose, info = orig(t, nods)
        s = info["seg"]
        i = L.TL.index(s)
        lt = info["lt"]
        if i == 0 or lt > ARM_BLEND or info["phase"] != "seat":
            return pose, info
        prev = L.TL[i - 1]["arms"]
        if prev == s["arms"]:
            return pose, info
        k = L.smooth01(lt / ARM_BLEND)
        old = L.BODY.arms(pose, prev, "seat", 0.0)
        new = {key: pose[key] for key in ("near", "far", "arms", "far_vis") if key in pose}
        if "crossed" in (prev, s["arms"]):
            # 팔짱은 그림이 따로라 섞지 않고: 앞 0.5는 옛 자세에서 가슴 쪽으로, 뒤 0.5는 새 자세로
            src = old if k < 0.5 else new
            for key in ("arms", "far_vis"):
                pose.pop(key, None)
            pose.update(src)
            return pose, info
        o_near, n_near = old.get("near"), new.get("near")
        if o_near and n_near:
            pose["near"] = {a: o_near[a] * (1 - k) + n_near[a] * k for a in n_near}
        o_far, n_far = old.get("far"), new.get("far")
        if o_far is not None and n_far is not None:
            pose["far"] = {a: o_far[a] * (1 - k) + n_far[a] * k for a in n_far}
        elif o_far is not None and k < 0.5:          # 한 손으로 바뀔 때: 건너편 손은 반쯤 지나 사라짐
            pose["far"] = o_far
            pose["far_vis"] = True
        return pose, info
    return f


def setup(sid):
    global SID, CFG, VOICE, MOD, CROP, ALL_LINES
    SID, CFG = sid, SHORTS[sid]
    VOICE = os.path.join(HERE, "assets", "voice", f"h001{sid}")
    ALL_LINES = dict(T.LINES if CFG["kind"] == "tandem" else L.LINES)
    ALL_LINES.update(CFG["lines"])
    if CFG["kind"] == "tandem":
        MOD = T
        T.VOICE, T._DUR, T._TAIL, T._ENV, T._BG = VOICE, None, None, None, {}
        TL, ev = tl_tandem10() if CFG["tl"] == "tandem10" else tl_ladder()
        ev["steps"].sort()
        ev["hands"].sort()
        T.TL, T.EV = TL, ev
        T.TOTAL = sum(s["dur"] for s in TL)
        CROP = (180, 10, 1120, 880)
    else:
        MOD = L
        L.VOICE, L._TAIL, L._ENV, L._BG = VOICE, None, None, {}
        TL = tl_chair()
        L.TL = TL
        L.TOTAL = sum(s["dur"] for s in TL)
        if not getattr(L, "_blend_on", False):
            L.base_pose = sts_base_pose_blend(L.base_pose)
            L._blend_on = True
        CROP = (130, 10, 1070, 880)


def total():
    return MOD.TOTAL


def tl():
    return MOD.TL


def seg_at(t):
    return MOD.seg_at(t)


# ───────────────────────── 그리기 도구 ─────────────────────────

def rgba(c, a=1.0):
    return tuple(c[:3]) + (int(255 * max(0.0, min(1.0, a))),)


def fit_font(path, text, maxw, start):
    s = start
    while s > 30 and F(path, s).getlength(text) > maxw:
        s -= 4
    return F(path, s)


def shadow_text(img, xy, s, f, fill, blur=10, off=(0, 8), anchor="la"):
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).text((xy[0] + off[0], xy[1] + off[1]), s, font=f, fill=150, anchor=anchor)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, anchor=anchor)


_TRAINER = {}


def trainer_front(h):
    if h not in _TRAINER:
        tr = Image.open(os.path.join(HERE, "assets", "character", "trainer_front_cut.png")).convert("RGBA")
        _TRAINER[h] = tr.resize((int(tr.width * h / tr.height), h), Image.LANCZOS)
    return _TRAINER[h]


def header_tag(img, cy, size):
    """꼬리표: 「TV 광고 시간에」는 빨간 상자·흰 글자로 크게, 「하는 운동법」은 검정(2026-12-17 사용자: 'TV 광고 시간에'를 색으로 강조·조금 크게)."""
    d = ImageDraw.Draw(img)
    f1, f2 = F(BHS, int(size * 1.18)), F(PX, size)
    a, b = "TV 광고 시간에", "하는 운동법"
    w1, w2, gap, padx = f1.getlength(a), f2.getlength(b), size * 0.35, size * 0.42
    tot = w1 + 2 * padx + gap + w2
    x0 = (W - tot) / 2
    bh = size * 1.75
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 5, cy - bh / 2 + 8, x0 + w1 + 2 * padx + 5, cy + bh / 2 + 8], radius=bh / 2.6, fill=120)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, cy - bh / 2, x0 + w1 + 2 * padx, cy + bh / 2], radius=bh / 2.6, fill=RED)
    d.text((x0 + padx + w1 / 2, cy + 2), a, font=f1, fill=WHT, anchor="mm")
    d.text((x0 + w1 + 2 * padx + gap, cy + 2), b, font=f2, fill=BLK, anchor="lm")


_CARD = {}


def card():
    """첫 화면 = 썸네일: 롱폼 썸네일과 같은 틀(노랑 바탕, 글자가 꽉 차게, 캐릭터는 오른쪽 아래)."""
    if SID in _CARD:
        return _CARD[SID].copy()
    img = Image.new("RGB", (W, H), YEL)
    d = ImageDraw.Draw(img)
    # 꼬리표: TV 광고 시간에 하는 운동법
    header_tag(img, 170, 66)
    d = ImageDraw.Draw(img)
    # 큰 글자 2~3줄: 아래 캐릭터 머리 위까지 꽉 차게(글자 크기를 키워 가며 맞춤)
    top, bottom = 300, 1230

    def layout(k):
        rows, y = [], top
        for text, style in CFG["card"]:
            if style == "box":
                f = fit_font(BHS, text, W - 200, int(340 * k))
                bb = d.textbbox((0, 0), text, font=f)
                h = bb[3] - bb[1] + 90
                rows.append((text, style, f, bb, y, h))
                y += h + 50
            else:
                f = fit_font(BHS, text, W - 70, int(240 * k))
                bb = d.textbbox((0, 0), text, font=f)
                h = bb[3] - bb[1]
                rows.append((text, style, f, bb, y, h))
                y += h + 60
        return rows, y - 55

    k = 1.0
    rows, end = layout(k)
    while end < bottom and k < 2.5:
        nrows, nend = layout(k + 0.05)
        if nend > bottom or nend == end:
            break
        k, rows, end = k + 0.05, nrows, nend
    shift = (bottom - end) / 2
    for text, style, f, bb, y, h in rows:
        y += shift
        if style == "box":
            bw = bb[2] - bb[0]
            box = [(W - bw) / 2 - 50, y, (W + bw) / 2 + 50, y + h]
            sh = Image.new("L", img.size, 0)
            ImageDraw.Draw(sh).rounded_rectangle([box[0] + 8, box[1] + 14, box[2] + 8, box[3] + 14], radius=44, fill=140)
            img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle(box, radius=44, fill=RED)
            d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, font=f, fill=WHT, anchor="mm")
        else:
            shadow_text(img, (W / 2, y - bb[1]), text, f, style, anchor="ma")
            d = ImageDraw.Draw(img)
    # 오른쪽 아래 트레이너(보조)
    tr = trainer_front(600)
    img.paste(tr, (W - tr.width - 30, H - 150 - tr.height + 50), tr)
    # 출처 띠(영상 안에서 그대로 확인되는 기준)
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 150, W, H], fill=BLK)
    f_src = fit_font(PX, CFG["source"], W - 80, 44)
    d.text((W / 2, H - 75), CFG["source"], font=f_src, fill=WHT, anchor="mm")
    _CARD[SID] = img
    return img.copy()


def draw_tv(im, mode, seg, lt):
    """오른쪽 TV(직접 그린 단순한 그림, 실제 광고 화면은 쓰지 않음): 화면에 '광고', 세는 동안엔 숫자."""
    d = ImageDraw.Draw(im)
    floor = SCN_Y + int((835 - CROP[1]) * (W / (CROP[2] - CROP[0])))
    cx0, cx1 = 815, 1060
    d.rounded_rectangle([cx0, floor - 120, cx1, floor + 4], 10, fill=(150, 108, 70, 255))       # 낮은 장식장
    d.rectangle([cx0 + 14, floor - 104, (cx0 + cx1) / 2 - 6, floor - 12], fill=(170, 125, 84, 255))
    d.rectangle([(cx0 + cx1) / 2 + 6, floor - 104, cx1 - 14, floor - 12], fill=(170, 125, 84, 255))
    tx0, ty1 = 800, floor - 150
    tw_, th_ = 270, 168
    ty0 = ty1 - th_
    d.rectangle([(cx0 + cx1) / 2 - 30, ty1, (cx0 + cx1) / 2 + 30, floor - 120], fill=(40, 40, 40, 255))  # 받침
    d.rounded_rectangle([tx0, ty0, tx0 + tw_, ty1], 14, fill=(28, 28, 28, 255))
    sx0, sy0, sx1, sy1 = tx0 + 12, ty0 + 12, tx0 + tw_ - 12, ty1 - 12
    blink = 0.75 + 0.25 * math.sin(2 * math.pi * lt * 1.2)
    d.rectangle([sx0, sy0, sx1, sy1], fill=(30, 60, 110, 255))
    n = count_value(seg, lt) if mode == "count" else None
    if n is not None:
        d.text((sx0 + 10, sy0 + 8), "광고", font=F(PX, 30), fill=YEL, anchor="la")
        d.text(((sx0 + sx1) / 2, (sy0 + sy1) / 2 + 12), n, font=F(BHS, 96), fill=WHT, anchor="mm")
    else:
        f = F(BHS, 76)
        d.rounded_rectangle([sx0 + 30, sy0 + 26, sx1 - 30, sy1 - 26], 18, fill=rgba(YEL, blink))
        d.text(((sx0 + sx1) / 2, (sy0 + sy1) / 2 + 2), "광고", font=f, fill=BLK, anchor="mm")


def count_value(seg, lt):
    if CFG["kind"] == "tandem":
        go = seg.get("go")
        if go is None or lt < go:
            return None
        return str(min(10, max(0, int(lt - go + 0.08))))
    n = L.rep_count(seg, lt)
    return f"{n}/5" if n else None


def tandem_count_label(seg, lt):
    go = seg.get("go")
    if go is None or lt < go - 0.1:
        return None
    k = int(lt - go + 0.08)
    return min(10, k) if k >= 1 else None


def draw_header(im):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, HEAD_H], fill=YEL)
    header_tag(im, 100, 60)
    f = fit_font(BHS, CFG["sub"], W - 80, 140)
    shadow_text(im, (W / 2, 272), CFG["sub"], f, BLK, blur=8, off=(0, 6), anchor="mm")


LADDER = {"ladder": ["두 발 나란히", "반 일자", "일자"], "chair": ["두 손", "한 손", "팔짱"]}


def draw_ladder(im, seg, lt):
    names = LADDER.get(CFG["tl"])
    step = seg.get("step")
    if not names or step is None:
        return
    d = ImageDraw.Draw(im)
    f = F(PX, 46)
    gap, y0, hgt = 18, SCN_Y + 26, 84
    wbox = (W - 60 - gap * 2) / 3
    for i, nm in enumerate(names):
        x0 = 30 + i * (wbox + gap)
        on, done = i == step, i < step
        fill = GREEN if on else ((255, 255, 255, 235) if not done else (226, 238, 230, 255))
        d.rounded_rectangle([x0, y0, x0 + wbox, y0 + hgt], 24, fill=fill if len(fill) == 4 else fill + (255,),
                            outline=GREEN + (255,), width=4)
        d.text((x0 + wbox / 2, y0 + hgt / 2), nm, font=f, fill=YEL if on else GREEN, anchor="mm")


def draw_feet(im, seg, lt):
    if CFG["kind"] != "tandem" or not seg.get("feet"):
        return
    t = seg["t0"] + lt
    pos, _, _, _ = T.feet_at(t)
    x0, y0, x1, y1 = 8, SCN_Y + 520, 316, SCN_Y + 900
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x1, y1], 28, fill=(255, 255, 255, 230), outline=GREEN + (255,), width=4)
    d.text(((x0 + x1) / 2, y0 + 36), "위에서 본 발", font=F(PX, 34), fill=GREEN, anchor="mm")
    im.alpha_composite(lay)
    T.feet_top(im, (x0 + x1) / 2, (y0 + y1) / 2 + 30, pos, k=0.28)


def draw_sub(im, seg, lt):
    d = ImageDraw.Draw(im)
    box = [40, SUB_Y0, W - 40, SUB_Y1]
    # 세는 동안: 숫자만 크게
    if seg.get("tv") == "count":
        if CFG["kind"] == "tandem":
            n = tandem_count_label(seg, lt)
            if n is not None:
                d.rounded_rectangle(box, 30, fill=(20, 40, 32, 236))
                d.text((W / 2, (box[1] + box[3]) / 2), f"{n}초", font=F(BHS, 170), fill=YEL, anchor="mm")
                return
        else:
            n = L.rep_count(seg, lt)
            if n:
                d.rounded_rectangle(box, 30, fill=(20, 40, 32, 236))
                d.text((W / 2, (box[1] + box[3]) / 2), f"{n}번", font=F(BHS, 170), fill=YEL, anchor="mm")
                return
    f = F(PX, 76)
    for k, off in seg["voice"]:
        if k.startswith("c") and k not in ("c0", "c_slow"):
            continue
        dd = dur_of(k)
        if not (off - 0.05 <= lt <= off + dd + 0.3):
            continue
        rows = L.wrap_tokens(CFG["sub_text"].get(k, ALL_LINES[k]), f, W - 150)
        pages = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        wts = [sum(len(w) for r in pg for w, _ in r) for pg in pages]
        tot = sum(wts) or 1
        acc, pi = 0.0, len(pages) - 1
        for i, wgt in enumerate(wts):
            if lt - off < (acc + wgt) / tot * dd:
                pi = i
                break
            acc += wgt
        d.rounded_rectangle(box, 30, fill=(20, 40, 32, 236))
        rws = pages[pi]
        y = (box[1] + box[3]) / 2 - (len(rws) - 1) * 48
        sp = f.getlength(" ")
        for r in rws:
            rw = sum(f.getlength(w) for w, _ in r) + sp * (len(r) - 1)
            xx = W / 2 - rw / 2
            for w, h_ in r:
                d.text((xx, y), w, font=f, fill=YEL if h_ else WHT, anchor="lm")
                xx += f.getlength(w) + sp
            y += 96


def scene(t):
    seg = seg_at(t)
    lt = t - seg["t0"]
    if CFG["kind"] == "tandem":
        cam = T.WIDE
        im, front_leg = T.background(cam)
        c, xy = T.char_layer(t, cam)
        im.alpha_composite(c, xy)
        im.alpha_composite(front_leg)
    else:
        cam = L.WIDE
        im = L.background(cam)
        c, xy = L.char_layer(t, cam)
        im.alpha_composite(c, xy)
    return im.crop(CROP).resize((W, SCN_H), Image.LANCZOS), seg, lt


def lesson_frame(t):
    sc, seg, lt = scene(t)
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    im.alpha_composite(sc, (0, SCN_Y))
    draw_tv(im, seg.get("tv", "ad"), seg, lt)
    draw_ladder(im, seg, lt)
    draw_feet(im, seg, lt)
    draw_header(im)
    d = ImageDraw.Draw(im)
    d.rectangle([0, SAFE_Y, W, SAFE_Y + 64], fill=INK + (255,))
    d.text((W / 2, SAFE_Y + 32), CFG["safety"], font=fit_font(PB, CFG["safety"], W - 60, 36), fill=WHT, anchor="mm")
    draw_sub(im, seg, lt)
    return im.convert("RGB")


def frame(t):
    """처음: 썸네일이 위로 밀려 올라가며 수업 화면이 드러남 / 끝: 썸네일이 아래에서 올라와 덮음(끝 화면 = 첫 화면).
    겹쳐 섞으면 글자가 두 겹으로 보여서 밀어내기로 바꿈."""
    tot = total()
    if t < CARD_IN or t >= tot - CARD_OUT + CARD_FADE:
        return card()
    if t < CARD_IN + CARD_FADE:
        y = -int(H * L.smooth01((t - CARD_IN) / CARD_FADE))
    elif t > tot - CARD_OUT:
        y = int(H * (1 - L.smooth01((t - (tot - CARD_OUT)) / CARD_FADE)))
    else:
        return lesson_frame(t)
    im = lesson_frame(t)
    im.paste(card(), (0, y))
    return im


# ───────────────────────── 소리 · 렌더 ─────────────────────────

def build_audio():
    return MOD.build_audio()


def render_part(args):
    f0, f1, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", path], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close()
    p.wait()
    return path


def render():
    t_start = time.time()
    out = os.path.join(OUT, CFG["out"] + ".mp4")
    build = os.path.join(OUT, f"_build_{SID}")
    os.makedirs(build, exist_ok=True)
    MOD.tail_at(0)
    MOD.env_at(0)
    nf = int(total() * FPS)
    workers = int(os.environ.get("WORKERS", "4"))
    step = math.ceil(nf / workers)
    parts = [(k * step, min(nf, (k + 1) * step), os.path.join(build, f"p{k}.mp4")) for k in range(workers)]
    with Pool(workers) as pool:
        pool.map(render_part, parts)
    open(os.path.join(build, "list.txt"), "w").write("".join(f"file '{p[2]}'\n" for p in parts))
    buf = build_audio()
    wav = os.path.join(build, "voice.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(TTS.SR)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(build, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    shutil.rmtree(build)
    print(f"{out}  {total():.1f}초  렌더 {time.time() - t_start:.0f}초")


if __name__ == "__main__":
    sid, cmd = sys.argv[1], sys.argv[2]
    if cmd == "tts":
        VOICE = os.path.join(HERE, "assets", "voice", f"h001{sid}")
        CFG = SHORTS[sid]
        print(make_tts(set(sys.argv[3:]) or None))
        sys.exit()
    setup(sid)
    if cmd == "still":
        for x in sys.argv[3:]:
            p = os.path.join(OUT, f"_h001{sid}_still_{x}.png")
            frame(float(x)).save(p)
            print(p)
    elif cmd == "thumb":
        p = os.path.join(OUT, f"h001{sid}_thumb.png")
        card().save(p)
        print(p)
    elif cmd == "info":
        for s in tl():
            print(f"{s['t0']:6.1f} {s['dur']:5.1f} {s['name']}")
        print(f"길이 {total():.1f}초")
    elif cmd == "render":
        render()
