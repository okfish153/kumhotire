"""H003 쇼츠 전용판 4편 (세로 1080x1920, 1분 이내).

화면 틀은 H001·H002 쇼츠(h001_shorts.py)를 그대로 씀: 첫 화면 = 썸네일 → 위 고정 2줄 제목 / 가운데 장면 / 아래 큰 자막,
끝 문장은 쉼표로 끝나고 마지막 화면이 다시 썸네일(끝 화면 = 첫 화면). 영상 안 구독·댓글 요청·번호·다음 편 예고 없음.
롱폼 구간을 잘라 쓰지 않고 쇼츠용 장면을 새로 그림.
  S1 계단, 무릎이 더 힘든 건 오를 때? 내려갈 때?  퀴즈 → 하나 둘 셋 → 막대 107·261·316·346 → 오를 땐 계단, 내려올 땐 엘리베이터
  S2 「TV 광고 시간에 하는 운동법」 의자 잡고 미니 스쿼트 다섯 번 (h003_squat_lesson 움직임 + 해부도 + 몸 위 노란 빛)
  S3 계단 한 칸 = 한 발 스쿼트 한 번?  퀴즈 → 일하는 근육 네 곳(해부도 이름표 줄 강조) → 한쪽 다리가 몸무게 전체 → 180칸 = 양쪽 90번
  S4 계단, 하루 몇 칸이면?  퀴즈(50? 500?) → 약 50계단 · 16~23% → 우리 아파트 한 층 세기 → 쌀 20kg 포대 세 개
근거: docs/h003_stairs_evidence.md — S1 C6 Kutzner 2010 · A1 Teh 2002 / S2 C8 NHS Mini-squats / S3 D1(비유) · KB 근육표 /
      S4 C4 Song 2023 · A6 · D4(물리 계산)

python3 h003_shorts.py s1 tts | info | still 10 20 | thumb | render
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_shorts as S  # noqa: E402
import h001_sts_lesson as L  # noqa: E402
import h001_tts as TTS  # noqa: E402
import h003_stairs as HS  # noqa: E402
import h003_tts as T3  # noqa: E402

W, H, FPS = S.W, S.H, S.FPS
YEL, BLK, RED, WHT = S.YEL, S.BLK, S.RED, S.WHT
CREAM, GREEN, INK = S.CREAM, S.GREEN, S.INK
GRAY = (110, 110, 110)
BHS, PX, PB, F = S.BHS, S.PX, S.PB, S.F
OUT = S.OUT
CARD_IN, CARD_FADE, CARD_OUT = S.CARD_IN, S.CARD_FADE, S.CARD_OUT
COUNT3 = ("h003_squat", ["c1", "c2", "c3"])
OPENSTAX = "그림: OpenStax 해부생리학 (CC BY 4.0), 한국어 라벨 추가"

CFGS = {
    "s1": dict(
        kind="cards", out="h003s1_knee_quiz", tag="계단, 연구로 보면", sub="무릎이 더 힘든 건?",
        card=[("계단에서 무릎이", BLK), ("더 힘든 건", BLK), ("내려갈 때?", "box")],
        source="Kutzner 외 2010 · 인공 무릎에 측정기를 넣은 5명",
        safety="내려올 땐 난간을 잡고 천천히 · 무릎이 계속 아프면 병원과 상의",
        lines={
            "h1": "계단에서 무릎이 더 힘든 건, 오를 때일까요, 내려갈 때일까요?",
            "q1": "숨은 오를 때 더 차지요. 그럼 무릎은요? 셋 세고 알려 드릴게요.",
            "l1": "정답은, 내려갈 때입니다.",
            "l2": "인공 무릎 수술을 받은 다섯 분의 무릎 안에서, 힘을 직접 잰 연구가 있어요.",
            "l3": "몸무게를 100으로 치면, 그냥 서 있을 땐 107, 평지를 걸을 땐 261.",
            "l4": "계단을 오를 땐 316, 그리고 내려갈 땐, 346이었습니다.",
            "l5": "내려갈 땐 허벅지 앞 근육이, 브레이크를 잡으면서 버티거든요.",
            "l6": "그런데 칼로리는, 내려갈 때가 오를 때의 절반쯤입니다.",
            "e1": "그래서 오를 땐 계단, 내려올 땐 엘리베이터. 무릎을 아끼는 요령이에요. 다시 여쭤볼게요,",
        },
        order=["l1", "l2", "l3", "l4", "l5", "l6"],
        reuse=COUNT3,
        sub_text={"l1": "정답은, 【내려갈 때입니다.】",
                  "l4": "계단을 오를 땐 316, 그리고 【내려갈 땐, 346이었습니다.】",
                  "e1": "그래서 【오를 땐 계단, 내려올 땐 엘리베이터.】 무릎을 아끼는 요령이에요. 다시 여쭤볼게요,"},
    ),
    "s2": dict(
        kind="squat", out="h003s2_tv_ad_squat", sub="의자 잡고 미니 스쿼트",
        card=[("의자 잡고", BLK), ("미니 스쿼트", BLK), ("다섯 번", "box")],
        source="영국 국민보건서비스(NHS) 근력 운동 안내 참고",
        safety="바퀴 없는 튼튼한 의자 등받이를 두 손으로 · 무릎이 아프거나 어지러우면 멈추기",
        lines={
            "h1": "광고 나오면, 의자 잡고 미니 스쿼트 다섯 번 해 보세요.",
            "m1": "쓰는 근육은 엉덩이와 허벅지 앞. 계단 오를 때 몸을 밀어 올리는 근육이에요.",
            "a1": "등받이는 두 손으로, 발은 골반 너비. 무릎은 엄지발가락 위로.",
            "a2": "앉을 것처럼 엉덩이를 뒤로. 내려갈 땐 하나, 둘, 셋. 올라올 땐 하나.",
            "e1": "무릎이 불편한 날은, 의자 앉았다 일어나기로. 다음 광고에도,",
        },
        reuse=("h003_squat", ["c0", "c1", "c2", "c3"]),
        sub_text={"m1": "쓰는 근육은 【엉덩이와 허벅지 앞.】 계단 오를 때 몸을 밀어 올리는 근육이에요.",
                  "a1": "등받이는 두 손으로, 발은 골반 너비. 【무릎은 엄지발가락 위로.】",
                  "a2": "앉을 것처럼 엉덩이를 뒤로. 【내려갈 땐 하나, 둘, 셋. 올라올 땐 하나.】"},
    ),
    "s3": dict(
        kind="cards", out="h003s3_onefoot_squat", tag="계단 한 칸, 몸 안에서는", sub="운동으로 치면 뭘까?",
        card=[("계단 한 칸이", BLK), ("한 발 스쿼트", "box"), ("한 번?", BLK)],
        source=OPENSTAX,
        safety="난간을 잡고 한 칸씩 · 가슴이 답답하거나 어지러우면 바로 멈추기",
        lines={
            "h1": "아파트 계단 한 칸, 운동으로 치면 뭘까요?",
            "q1": "스쿼트 한 번일까요, 아니면 그보다 힘든 걸까요? 셋 세고 알려 드릴게요.",
            "l1": "비유하자면, 한 발 스쿼트 한 번입니다.",
            "l2": "한 발을 윗칸에 올리고 몸을 밀어 올릴 때, 엉덩이 큰 근육이 엔진처럼 밀어 주고,",
            "l3": "허벅지 앞 근육이, 굽은 무릎을 쭉 펴 줍니다.",
            "l4": "종아리는 발끝으로 한 번 더 밀어 주고요,",
            "l5": "엉덩허리근은 다리를 들어서, 다음 칸에 올려 줍니다.",
            "l6": "그런데 이 일을, 한쪽 다리가 혼자 해요. 내 몸무게 전체를요.",
            "l7": "그래서 계단 180칸을 오르시면, 한 발 스쿼트를 양쪽 아흔 번씩 하신 셈이에요.",
            "e1": "헬스장에서 이렇게 시키면 다들 도망가시는데, 계단은 관리비에 이미 들어 있지요. 다시 여쭤볼게요,",
        },
        order=["l1", "l2", "l3", "l4", "l5", "l6", "l7"],
        reuse=COUNT3,
        sub_text={"l1": "비유하자면, 【한 발 스쿼트 한 번입니다.】",
                  "l2": "한 발을 윗칸에 올리고 몸을 밀어 올릴 때, 【엉덩이 큰 근육이】 엔진처럼 밀어 주고,",
                  "l3": "【허벅지 앞 근육이,】 굽은 무릎을 쭉 펴 줍니다.",
                  "l4": "【종아리는】 발끝으로 한 번 더 밀어 주고요,",
                  "l5": "【엉덩허리근은】 다리를 들어서, 다음 칸에 올려 줍니다.",
                  "l7": "그래서 계단 180칸을 오르시면, 【한 발 스쿼트를 양쪽 아흔 번씩】 하신 셈이에요."},
    ),
    "s4": dict(
        kind="cards", out="h003s4_apt_steps", tag="우리 아파트 계단, 연구로 보면", sub="하루 몇 칸이면 될까?",
        card=[("계단, 하루", BLK), ("몇 칸이면", BLK), ("될까요?", "box")],
        source="Song 외, Atherosclerosis 2023 · 영국 45만여 명, 12년 반",
        safety="숨은 조금 차게, 말은 할 수 있게 · 가슴이 답답하면 멈추고 병원과 상의",
        lines={
            "h1": "계단, 하루 몇 칸쯤 오르는 분들에게서 차이가 보였을까요?",
            "q1": "50계단일까요, 500계단일까요? 셋 세고 알려 드릴게요.",
            "l1": "영국 사람 45만여 명을 12년 반 동안 지켜본 연구에서, 하루 약 50계단 넘게 오른 분들은,",
            "l2": "심혈관병 위험이 16~23% 낮게 나타났습니다.",
            "l3": "그보다 훨씬 많이 오른다고, 더 낮아지지는 않았고요.",
            "l4": "그럼 50계단은 우리 집에서 몇 층일까요? 한 층이 몇 칸인지 세어 보시면 딱 나옵니다.",
            "l5": "60킬로그램인 분이 15센티미터 계단 50칸을 오르면, 들어 올린 일의 양으로 쳐서 쌀 20킬로그램 포대 세 개를, 7미터 반 들어 올린 셈이에요.",
            "e1": "오늘 올라가시면서 한 칸씩 세어 보세요. 그럼 다시 여쭤볼게요,",
        },
        order=["l1", "l2", "l3", "l4", "l5"],
        reuse=COUNT3,
        sub_text={"l1": "영국 사람 45만여 명을 12년 반 동안 지켜본 연구에서, 【하루 약 50계단 넘게】 오른 분들은,",
                  "l2": "심혈관병 위험이 【16~23% 낮게】 나타났습니다.",
                  "l4": "그럼 50계단은 우리 집에서 몇 층일까요? 【한 층이 몇 칸인지】 세어 보시면 딱 나옵니다."},
    ),
}
SAY_MORE = [("500계단", "오백 계단"), ("45만여", "사십오만여"), ("다섯 분", "다섯 분")]
SID, CFG, VOICE, MOD = None, None, None, None
COUNT_REPS = []


def speak(s):
    s = s.replace("【", "").replace("】", "")
    for a, b in SAY_MORE + T3.SAY:
        s = s.replace(a, b)
    return s


def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    src_dir, keys = CFG["reuse"]
    for k in keys:
        shutil.copy(os.path.join(HERE, "assets", "voice", src_dir, f"{k}.wav"), os.path.join(VOICE, f"{k}.wav"))
    for k, s in CFG["lines"].items():
        p = os.path.join(VOICE, f"{k}.wav")
        if (want is None or k not in want) and os.path.exists(p):
            continue
        raw = os.path.join(VOICE, f"_raw_{k}.wav")
        TTS.tts(speak(s), raw)
        TTS.trim(raw, p)
        os.remove(raw)
        print(k, round(TTS.dur(p), 2), flush=True)
    meta = {f[:-4]: round(TTS.dur(os.path.join(VOICE, f)), 3) for f in sorted(os.listdir(VOICE)) if f.endswith(".wav")}
    json.dump(meta, open(os.path.join(VOICE, "durations.json"), "w"), ensure_ascii=False, indent=1)
    return meta


_DUR = {}


def dur_of(k):
    if not _DUR:
        p = os.path.join(VOICE, "durations.json")
        if os.path.exists(p):
            _DUR.update(json.load(open(p)))
    return _DUR.get(k, 1.0)


# ───────────────────────── 시간표 ─────────────────────────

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
    for k in CFG["order"]:
        add(k, [(k, 0.15)], 0.15 + d(k) + 0.35)
    add("end", [("e1", 0.15)], 0.15 + d("e1") + CARD_OUT + 0.2)
    return TL


def tl_squat(Sq):
    d = dur_of
    TL, reps = [], []
    seg = Sq.seg
    COUNT_REPS.clear()

    def add(s):
        s["t0"] = sum(x["dur"] for x in TL)
        TL.append(s)
        return s

    st = CARD_IN + CARD_FADE + 0.1
    add(seg("hook", st + d("h1") + 0.3, [("h1", st)], tv="ad"))
    s = add(seg("muscle", 0.2 + d("m1") + 0.5, [("m1", 0.2)], tv="ad"))
    reps.append((s["t0"] + 0.5, 1.0))                     # 근육 설명 중 천천히 한 번(몸 위 노란 빛)
    add(seg("a1", 0.2 + d("a1") + 0.4, [("a1", 0.2)], tv="ad"))
    s = add(seg("a2", max(0.2 + d("a2") + 0.4, 0.3 + Sq.REP_D + 0.1), [("a2", 0.2)], tv="ad"))
    reps.append((s["t0"] + 0.3, 1.0))
    go = 0.2 + d("c0") + 0.3
    voice = [("c0", 0.2)]
    for i in range(5):
        r0 = go + i * Sq.REP_D
        voice += [("c1", r0 - 0.05), ("c2", r0 + 0.95), ("c3", r0 + 1.95), ("c1", r0 + Sq.DOWN_D + Sq.BOT_D - 0.05)]
    s = add(seg("count", go + 5 * Sq.REP_D - Sq.TOP_D + 0.5, voice, tv="count", go=go))
    for i in range(5):
        reps.append((s["t0"] + go + i * Sq.REP_D, 1.0))
        COUNT_REPS.append(s["t0"] + go + i * Sq.REP_D)
    add(seg("end", 0.2 + d("e1") + CARD_OUT + 0.2, [("e1", 0.2)], tv="ad"))
    reps.sort()
    return TL, dict(reps=reps, shallow=[])


# ───────────────────────── 그리기 도구 ─────────────────────────

def tc(d, xy, s, f, fill=INK, anchor="mm"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def box(d, b, fill=WHT, outline=INK, w=6, r=34):
    d.rounded_rectangle(b, r, fill=fill, outline=outline, width=w)


def pop(x):
    x = max(0.0, min(1.0, x))
    return 1 + 0.25 * math.sin(math.pi * x) if x < 1 else 1.0


def up_arrow(d, x, y0, y1, col, w=22, head=48):
    HS.arrow(d, (x, y0), (x, y1), col, w, head)


def options(d, items, y0=760, gap=118):
    for i, lab in enumerate(items):
        y = y0 + i * gap
        box(d, [120, y - 50, W - 120, y + 50], fill=WHT, outline=GREEN, w=6, r=30)
        tc(d, (W / 2, y), lab, F(BHS, 62), GREEN)


def count_circle(d, lt):
    k = int(lt - 0.1) if lt > 0.1 else 0
    word = ["하나", "둘", "셋!"][min(2, k)]
    bump = 1 + 0.12 * max(0.0, 1 - ((lt - 0.1) % 1.0) / 0.25)
    cx = W / 2
    d.ellipse([cx - 300, 200, cx + 300, 800], fill=GREEN)
    tc(d, (cx, 500), word, F(BHS, int(220 * bump)), YEL)


def small(d, y, s):
    tc(d, (W / 2, y), s, S.fit_font(PX, s, W - 80, 34), GRAY)


def plate_v(im, key, rows, lt, y=110):
    """해부도 해설판(그림은 OpenStax 그대로)을 가로 1080에 맞춰 띄우고 오른쪽 이름표 줄만 강조."""
    f, y1, step = HS.PLATES[key]
    sc = W / 1600
    p = HS.img(os.path.join(HS.KB1, f), (W, int(900 * sc)))
    im.alpha_composite(p, (0, y))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    a = max(0.0, min(1.0, (lt - 0.2) / 0.35))
    for r in rows:
        yc = y + (y1 + step * (r - 1)) * sc
        dl.rounded_rectangle([975 * sc, yc - step * 0.5 * sc, 1585 * sc, yc + step * 0.54 * sc], 10,
                             fill=(255, 212, 0, int(110 * a)), outline=(230, 0, 18, int(255 * a)), width=5)
    im.alpha_composite(lay)
    return y + int(900 * sc)


ANAT_DIR = os.path.join(HERE, "assets", "expert", "commons_ko")
# (그림, 자를 곳, 고리(중심x, 중심y, 반지름x, 반지름y) — 자른 그림 기준). 앞 둘은 미니 스쿼트 수업판, 종아리는 계단 수업판과 같음
ANAT = {"glute": ("1105_back_ko.png", (560, 580, 830, 850), (125, 115, 58, 68), "큰볼기근 (엉덩이 큰 근육)"),
        "quad": ("1105_front_ko.png", (560, 620, 820, 950), (130, 150, 62, 112), "넙다리네갈래근 (허벅지 앞)"),
        "calf": ("1105_back_ko.png", (590, 920, 780, 1180), (85, 100, 40, 82), "종아리 (장딴지근, 가자미근)"),
        "psoas": ("1105_front_ko.png", (560, 520, 860, 820), (135, 120, 36, 60), "엉덩허리근 (골반 앞 깊은 곳)")}
_ANAT_IM = {}


def anat_big(im, key, cy, size, lt):
    f, crop, (rx, ry, rw, rh), name = ANAT[key]
    if key not in _ANAT_IM:
        _ANAT_IM[key] = Image.open(os.path.join(ANAT_DIR, f)).convert("RGBA").crop(crop)
    src = _ANAT_IM[key]
    sc = size / max(src.size)
    tile = src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)
    x, y = int(W / 2 - tile.width / 2), int(cy - tile.height / 2)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x - 14, y - 14, x + tile.width + 14, y + tile.height + 14], 26, fill=WHT, outline=GREEN, width=6)
    im.alpha_composite(tile, (x, y))
    a = max(0.0, min(1.0, (lt - 0.2) / 0.35))
    g = 1 + 0.05 * math.sin(lt * 6)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    cx_, cy_ = x + rx * sc, y + ry * sc
    dl.ellipse([cx_ - rw * sc * g, cy_ - rh * sc * g, cx_ + rw * sc * g, cy_ + rh * sc * g], outline=(255, 212, 0, int(255 * a)), width=12)
    im.alpha_composite(lay)
    return y + tile.height + 14, name


def note_chip(d, y, s, fg=INK, bg=YEL):
    f = S.fit_font(BHS, s, W - 140, 60)
    w = f.getlength(s)
    hgt = f.size + 34
    d.rounded_rectangle([W / 2 - w / 2 - 34, y - hgt / 2, W / 2 + w / 2 + 34, y + hgt / 2], int(hgt / 2), fill=bg)
    tc(d, (W / 2, y + 2), s, f, fg)


def window_v(im, name, b):
    HS.window(im, ImageDraw.Draw(im), name, b)


def stairs_v(d, x0, y0, n, w, h, nums=0):
    HS.stairs(d, x0, y0, n, w, h, nums=nums)


# ───────────────────────── 카드 장면 ─────────────────────────

KNEE = [("서 있기", 107, (190, 190, 190)), ("평지\n걷기", 261, (150, 190, 170)),
        ("계단\n오르기", 316, GREEN), ("계단\n내려가기", 346, RED)]


def knee_bars(d, show, hl=False):
    x0, x1, ybase, top = 90, W - 90, 760, 230
    bw = (x1 - x0) / 4
    d.line([(x0, ybase), (x1, ybase)], fill=INK, width=5)
    for i, (name, v, col) in enumerate(KNEE):
        if i >= show:
            continue
        x = x0 + i * bw
        yt = ybase - (ybase - top) * v / 380
        d.rectangle([x + bw * 0.16, yt, x + bw * 0.84, ybase], fill=col)
        tc(d, (x + bw / 2, yt - 44), str(v), F(BHS, 66), RED if (hl and i == 3) else INK)
        for j, ln in enumerate(name.split("\n")):
            tc(d, (x + bw / 2, ybase + 48 + j * 56), ln, F(BHS if i == 3 else PX, 44), RED if i == 3 else INK)


def s1_scene(im, d, n, lt, seg):
    cx = W / 2
    if n in ("hook", "quiz"):
        stairs_v(d, 140, 700, 6, 120, 90)
        up_arrow(d, 300, 640, 300, GREEN)
        tc(d, (300, 250), "오를 때?", F(BHS, 60), GREEN)
        up_arrow(d, 820, 250, 620, RED)
        tc(d, (840, 200), "내려갈 때?", F(BHS, 60), RED)
        if n == "quiz":
            options(d, ["① 오를 때", "② 내려갈 때"])
    elif n == "count":
        count_circle(d, lt)
    elif n == "l1":
        k = pop(lt / 0.45)
        box(d, [90, 260, W - 90, 640], fill=YEL, outline=INK, w=8, r=40)
        tc(d, (cx, 360), "정답", F(BHS, int(70 * k)), INK)
        tc(d, (cx, 510), "내려갈 때", F(BHS, int(150 * k)), RED)
        stairs_v(d, 340, 920, 5, 80, 50)
        up_arrow(d, 760, 700, 880, RED, 16, 38)
    elif n == "l2":
        box(d, [110, 170, W - 110, 820])
        # 무릎 그림 대신 단순한 표지(전문 그림을 직접 그리지 않음)
        tc(d, (cx, 300), "무릎 안에 측정기", F(BHS, 88), GREEN)
        tc(d, (cx, 450), "인공 무릎 수술을 받은", F(PX, 56), INK)
        tc(d, (cx, 590), "5명", F(BHS, 150), RED)
        tc(d, (cx, 720), "걷기 · 계단 · 앉기를 직접 잼", F(PX, 44), GRAY)
    elif n in ("l3", "l4"):
        tc(d, (cx, 90), "무릎에 걸리는 힘 (몸무게 = 100)", F(BHS, 54), GREEN)
        show = 2 if n == "l3" else (3 if lt < seg["dur"] * 0.5 else 4)
        knee_bars(d, show, hl=(n == "l4" and show == 4))
        small(d, 960, "Kutzner 외, J Biomech 2010 · 인공 무릎에 측정기를 넣은 5명")
    elif n == "l5":
        tc(d, (cx, 110), "내려갈 땐 '브레이크'", F(BHS, 80), RED)
        dn = (lt * 0.3) % 1.0
        HS.egg_tray(d, cx, 330 + 260 * dn, 1.5)
        up_arrow(d, 210, 300, 640, RED, 18, 44)
        tc(d, (cx, 760), "깨지지 않게, 천천히 내려놓듯", F(PX, 52), INK)
        note_chip(d, 880, "허벅지 앞 근육이 버티면, 무릎엔 큰 힘")
    elif n == "l6":
        tc(d, (cx, 110), "계단 한 칸의 칼로리", F(BHS, 72), GREEN)
        for i, (lab, v, col, unit) in enumerate((("오르기", "0.1", GREEN, "kcal 남짓"), ("내려가기", "0.05", RED, "kcal"))):
            x = 290 + i * 500
            box(d, [x - 220, 210, x + 220, 700])
            tc(d, (x, 300), lab, F(BHS, 64), col)
            tc(d, (x, 470), v, F(BHS, 150), col)
            tc(d, (x, 610), unit, F(PX, 46), INK)
        note_chip(d, 810, "내려갈 땐 칼로리 절반쯤")
        small(d, 960, "Teh·Aziz, MSSE 2002 (한 칸 0.11 · 0.05 kcal)")
    else:
        HS.apartment(d, 90, 900, floors=6, fw=300, fh=120)
        k = (lt * 0.3) % 1.0
        up_arrow(d, 250, 860, 860 - 600 * min(1, k * 1.4), GREEN)
        up_arrow(d, 460, 200, 200 + 600 * min(1, k * 1.4), (230, 170, 0))
        box(d, [600, 260, W - 40, 680])
        tc(d, (800, 350), "오를 땐", F(PX, 50), INK)
        tc(d, (800, 430), "계단", F(BHS, 80), GREEN)
        tc(d, (800, 530), "내려올 땐", F(PX, 50), INK)
        tc(d, (800, 610), "엘리베이터", F(BHS, 66), (190, 140, 0))


def s3_scene(im, d, n, lt, seg):
    cx = W / 2
    if n in ("hook", "quiz"):
        window_v(im, "stepup_push", (60, 40, 620, 600))
        d = ImageDraw.Draw(im)
        tc(d, (840, 260), "한 칸", F(BHS, 90), GREEN)
        tc(d, (840, 400), "= ?", F(BHS, 150), RED)
        if n == "quiz":
            options(d, ["① 스쿼트 한 번", "② 그보다 힘든 것"])
        else:
            tc(d, (cx, 760), "아파트 계단 한 칸 오르기", F(PX, 56), INK)
    elif n == "count":
        count_circle(d, lt)
    elif n == "l1":
        k = pop((lt - 0.9) / 0.45) if lt > 0.9 else 0.0
        box(d, [80, 180, W - 80, 820], fill=YEL, outline=INK, w=8, r=40)
        tc(d, (cx, 290), "계단 한 칸 =", F(BHS, 84), INK)
        tc(d, (cx, 450), "스쿼트 한 번", F(BHS, 100), INK if not k else (150, 150, 150))
        if k:
            d.line([(220, 450), (W - 220, 450)], fill=RED, width=10)
            tc(d, (cx, 640), "한 발 스쿼트 한 번", F(BHS, int(96 * k)), RED)
        small(d, 900, "운동 구조로 비유한 것")
    elif n in ("l2", "l3", "l4", "l5"):
        key, note = {"l2": ("glute", "몸을 밀어 올리는 엔진"), "l3": ("quad", "굽은 무릎을 쭉 펴 줌"),
                     "l4": ("calf", "발끝으로 한 번 더 밀기"), "l5": ("psoas", "다리를 들어 다음 칸에")}[n]
        tc(d, (cx, 50), "계단 오를 때 일하는 근육", F(BHS, 54), GREEN)
        yb, name = anat_big(im, key, 400, 560, lt)
        d = ImageDraw.Draw(im)
        note_chip(d, yb + 60, name, fg=INK, bg=YEL)
        tc(d, (cx, yb + 150), note, F(BHS, 56), RED)
        small(d, 965, OPENSTAX)
    elif n == "l6":
        window_v(im, "stepup_push", (40, 60, 600, 620))
        d = ImageDraw.Draw(im)
        box(d, [600, 160, W - 40, 560])
        tc(d, (820, 250), "한쪽 다리가", F(PX, 52), INK)
        tc(d, (820, 360), "몸무게", F(BHS, 84), GREEN)
        tc(d, (820, 470), "전체를", F(BHS, 84), GREEN)
        up_arrow(d, 820, 760, 600, RED, 20, 46)
        tc(d, (cx, 860), "혼자 밀어 올림", F(BHS, 70), RED)
    elif n == "l7":
        box(d, [80, 180, W - 80, 820])
        tc(d, (cx, 300), "계단 180칸 =", F(BHS, 90), GREEN)
        tc(d, (cx, 470), "한 발 스쿼트", F(BHS, 96), INK)
        tc(d, (cx, 650), "양쪽 90번씩", F(BHS, 120), RED)
    else:
        d.rectangle([300, 140, 780, 820], fill=(170, 175, 170), outline=(110, 115, 110), width=6)
        d.rounded_rectangle([370, 60, 710, 125], 12, fill=GREEN)
        tc(d, (540, 92), "계단실", F(BHS, 44), WHT)
        box(d, [100, 420, W - 100, 760], fill=YEL, outline=INK, w=8, r=40)
        tc(d, (cx, 520), "관리비에 이미 포함된", F(BHS, 66), INK)
        tc(d, (cx, 660), "운동 기구", F(BHS, 110), RED)


def s4_scene(im, d, n, lt, seg):
    cx = W / 2
    if n in ("hook", "quiz"):
        stairs_v(d, 90, 640, 8, 105, 62, nums=8)
        tc(d, (300, 160), "하루", F(PX, 60), INK)
        tc(d, (300, 260), "몇 칸?", F(BHS, 100), RED)
        if n == "quiz":
            options(d, ["① 50계단", "② 500계단"])
    elif n == "count":
        count_circle(d, lt)
    elif n == "l1":
        box(d, [90, 150, W - 90, 520])
        tc(d, (cx, 240), "영국 45만여 명", F(BHS, 80), GREEN)
        tc(d, (cx, 350), "12년 반 지켜봄", F(PX, 58), INK)
        tc(d, (cx, 450), "(2023년 발표)", F(PX, 40), GRAY)
        k = pop((lt - 1.5) / 0.45) if lt > 1.5 else 0
        if k:
            box(d, [90, 590, W - 90, 870], fill=YEL, outline=INK, w=8, r=40)
            tc(d, (cx, 670), "하루 약", F(PX, 56), INK)
            tc(d, (cx, 780), "50계단 넘게", F(BHS, int(110 * k)), RED)
    elif n == "l2":
        tc(d, (cx, 150), "하루 약 50계단 넘게 오른 분들", F(BHS, 56), GREEN)
        box(d, [90, 240, W - 90, 760], fill=YEL, outline=INK, w=8, r=40)
        tc(d, (cx, 350), "심혈관병 위험", F(BHS, 76), INK)
        tc(d, (cx, 520), "16~23%", F(BHS, 170), RED)
        tc(d, (cx, 680), "낮게 나타남", F(BHS, 76), INK)
        small(d, 860, "관찰 연구 · '함께 나타났다'는 뜻 (원인이라고 단정하진 않음)")
    elif n == "l3":
        tc(d, (cx, 120), "많이 오를수록 계속 좋아질까?", F(BHS, 60), GREEN)
        rows = [("하루 약 50계단 넘게", "낮아짐", GREEN), ("그보다 훨씬 많이", "더 낮아지진 않음", RED)]
        for i, (a, b, col) in enumerate(rows):
            y = 330 + i * 250
            box(d, [90, y - 95, W - 90, y + 95])
            tc(d, (cx, y - 38), a, F(PX, 52), INK)
            tc(d, (cx, y + 40), b, F(BHS, 66), col)
        note_chip(d, 870, "꼭대기층까지 매일 안 가셔도 돼요")
    elif n == "l4":
        k = min(10, int(lt * 2.4) + 1)
        stairs_v(d, 60, 900, 10, 90, 48, nums=k)
        box(d, [560, 70, W - 50, 370])
        tc(d, (800, 150), "한 층 = ?칸", F(BHS, 70), GREEN)
        tc(d, (800, 250), "50계단 =", F(PX, 50), INK)
        tc(d, (800, 320), "우리 집 몇 층?", F(BHS, 58), RED)
    elif n == "l5":
        tc(d, (cx, 80), "들어 올린 일의 양으로 치면", F(BHS, 58), GREEN)
        box(d, [80, 150, W - 80, 380])
        tc(d, (cx, 215), "60kg · 15cm 계단 · 50칸", F(PX, 52), INK)
        tc(d, (cx, 310), "= 7.5m 올라감", F(BHS, 80), GREEN)
        up = 0.5 + 0.5 * math.sin(lt * 1.6)
        for i in range(3):
            HS.rice_sack(d, 280 + i * 260, 640 - 70 * up, 1.2)
        up_arrow(d, 1010, 800, 540, RED, 14, 36)
        tc(d, (cx, 860), "쌀 20kg 포대 3개를 7.5m", F(BHS, 60), RED)
        small(d, 950, "물리 계산 (몸이 쓰는 에너지와는 달라요)")
    else:
        stairs_v(d, 90, 860, 8, 105, 56, nums=int(min(8, lt * 2.5)))
        box(d, [560, 120, W - 50, 400], fill=YEL, outline=INK, w=8, r=36)
        tc(d, (800, 210), "오늘은", F(PX, 54), INK)
        tc(d, (800, 310), "한 칸씩 세기", F(BHS, 66), RED)


SCENES = {"s1": s1_scene, "s3": s3_scene, "s4": s4_scene}


def cards_scene(t):
    seg = MOD.seg_at(t)
    lt = t - seg["t0"]
    im = Image.new("RGBA", (W, S.SCN_H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    SCENES[SID](im, d, seg["name"], lt, seg)
    return im, seg, lt


# ───────────────────────── 미니 스쿼트 장면 (S2) ─────────────────────────

def squat_scene(t):
    seg = MOD.seg_at(t)
    lt = t - seg["t0"]
    cam = MOD.WIDE
    im, front_leg = MOD.background(cam)
    c, xy = MOD.char_layer(t, cam)
    im.alpha_composite(c, xy)
    im.alpha_composite(front_leg)
    pose, info = MOD.pose_at(t)
    n = seg["name"]
    if n == "muscle":
        a = min(1.0, lt / 0.4)
        MOD.muscle_glow(im, pose, cam, a)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        pulse = math.sin(2 * math.pi * t * 1.2)
        MOD.draw_anat(lay, dl, "glute", 215, 70, 210, a, pulse)
        MOD.draw_anat(lay, dl, "quad", 238, 400, 230, a, pulse)
        im.alpha_composite(lay)
    elif n == "count" and info["q"] > 0.05:
        MOD.muscle_glow(im, pose, cam, 0.85 * min(1.0, info["q"] * 1.5))
    return im.crop(S.CROP).resize((W, S.SCN_H), Image.LANCZOS), seg, lt


def rep_no(t):
    n = 0
    for i, at in enumerate(COUNT_REPS):
        if at - 0.05 <= t:
            n = i + 1
    return n


def count_value(seg, lt):
    if CFG["kind"] != "squat" or seg.get("tv") != "count":
        return None
    n = rep_no(seg["t0"] + lt)
    return f"{n}/5" if n else None


_ORIG_SUB = S.draw_sub


def draw_sub(im, seg, lt):
    d = ImageDraw.Draw(im)
    bx = [40, S.SUB_Y0, W - 40, S.SUB_Y1]
    if seg.get("tv") == "count" and CFG["kind"] == "squat":
        t = seg["t0"] + lt
        n = rep_no(t)
        if n:
            q, ph, u = MOD.squat_at(t)
            if ph == "down":
                top, big = "내려가며", ("하나", "둘", "셋")[min(2, int(u * 3))]
            elif ph == "bottom":
                top, big = "내려가며", "셋"
            elif ph == "up":
                top, big = "올라오며", "하나"
            else:
                top, big = "일어서서", "엉덩이 꽉"
            cy = (bx[1] + bx[3]) / 2
            d.rounded_rectangle(bx, 30, fill=(20, 40, 32, 236))
            d.text((W * 0.26, cy), f"{n}번", font=F(BHS, 150), fill=YEL, anchor="mm")
            col = (255, 170, 170) if top == "내려가며" else WHT
            d.text((W * 0.70, cy - 62), top, font=F(PX, 54), fill=col, anchor="mm")
            d.text((W * 0.70, cy + 40), big, font=S.fit_font(BHS, big, 520, 118), fill=col, anchor="mm")
            return
    if seg.get("quiz"):
        return
    _ORIG_SUB(im, dict(seg, tv="ad") if seg.get("tv") == "count" else seg, lt)


def tag_header(img, cy, size):
    """운동 시리즈가 아닌 편(S1·S3·S4)은 초록 꼬리표에 그 편의 말."""
    d = ImageDraw.Draw(img)
    s = CFG["tag"]
    f = S.fit_font(BHS, s, W - 160, int(size * 1.1))
    w = f.getlength(s)
    bh = size * 1.75
    d.rounded_rectangle([(W - w) / 2 - size * 0.5, cy - bh / 2, (W + w) / 2 + size * 0.5, cy + bh / 2], radius=bh / 2.6, fill=GREEN)
    d.text((W / 2, cy + 2), s, font=f, fill=YEL, anchor="mm")


def lesson_frame(t):
    sc, seg, lt = cards_scene(t) if CFG["kind"] == "cards" else squat_scene(t)
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    im.alpha_composite(sc, (0, S.SCN_Y))
    if CFG["kind"] == "squat":
        S.draw_tv(im, seg.get("tv", "ad"), seg, lt)
    S.draw_header(im)
    d = ImageDraw.Draw(im)
    d.rectangle([0, S.SAFE_Y, W, S.SAFE_Y + 64], fill=INK + (255,))
    d.text((W / 2, S.SAFE_Y + 32), CFG["safety"], font=S.fit_font(PB, CFG["safety"], W - 60, 36), fill=WHT, anchor="mm")
    draw_sub(im, seg, lt)
    return im.convert("RGB")


class CardsMod:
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


def setup(sid, need_tl=True):
    global SID, CFG, VOICE, MOD
    SID, CFG = sid, CFGS[sid]
    VOICE = os.path.join(HERE, "assets", "voice", f"h003{sid}")
    S.SID, S.CFG, S.VOICE = "h003" + sid, CFG, VOICE
    S.ALL_LINES = dict(CFG["lines"])
    S.dur_of = dur_of
    S.count_value = count_value
    S.CROP = (180, 10, 1120, 880)
    if CFG["kind"] == "cards":
        S.header_tag = tag_header
    if not need_tl:
        return
    if CFG["kind"] == "squat":
        import h003_squat_lesson as Sq
        Sq.VOICE, Sq._DUR, Sq._TAIL, Sq._ENV = VOICE, None, None, None
        TL, ev = tl_squat(Sq)
        Sq.TL, Sq.EV, Sq.TOTAL = TL, ev, sum(s["dur"] for s in TL)
        MOD = Sq
        S.ALL_LINES.setdefault("c0", Sq.LINES["c0"])   # 같이 세기 전 '시작.' 자막
    else:
        MOD = CardsMod()
    S.MOD = MOD
    S.lesson_frame = lesson_frame


if __name__ == "__main__":
    sid, cmd = sys.argv[1], sys.argv[2]
    if cmd == "tts":
        setup(sid, need_tl=False)
        print(make_tts(set(sys.argv[3:]) or None))
        sys.exit()
    setup(sid)
    if cmd == "info":
        for s in MOD.TL:
            print(f"{s['t0']:6.1f} {s['dur']:5.1f} {s['name']}")
        print(f"길이 {MOD.TOTAL:.1f}초")
    elif cmd == "still":
        for x in sys.argv[3:]:
            p = os.path.join(OUT, f"_h003{sid}_still_{x}.png")
            S.frame(float(x)).save(p)
            print(p)
    elif cmd == "thumb":
        p = os.path.join(OUT, f"h003{sid}_thumb.png")
        S.card().save(p)
        print(p)
    elif cmd == "render":
        S.render()
