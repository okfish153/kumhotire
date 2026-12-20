"""H003 B6 따라하기 1 — 의자 잡고 미니 스쿼트 수업 (트레이너 수업형, 1080p 30fps).

H001·H002 수업판과 같은 틀(한 발 서기 수업판 h002_onefoot_lesson.py를 틀로 씀, 그 파일은 안 고침):
  ① 소개(의자 앉았다 일어나기의 다음 단계) → ② 일하는 근육(해부도 + 몸 위 노란 빛) → ③ 준비(등받이 두 손, 발 골반 너비)
  → ④ 요점 두 개(무릎은 앞·엄지발가락 위로 / 허리는 펴고 편한 만큼만) → ⑤ 박자(내릴 땐 셋, 올릴 땐 하나, 일어서며 엉덩이 꽉)
  → ⑥ 같이 다섯 번 → ⑦ 칭찬 + 딱 하나 → ⑧ 흔한 실수 → ⑨ 멈춤 신호 → ⑩ 세 칸 → ⑪ 단계 + 기준
근거: 대본 docs/h003_stairs_script.md 71번 수업판 메모, 근거 카드 C8(NHS Strength exercises: Mini-squats — 등받이에 손,
      발 골반 너비, 편한 만큼 무릎 굽히기, 무릎은 앞으로·엄지발가락 위, 허리 펴기, 일어서며 엉덩이 조이기, 5번),
      C10(NHS: 주 2번 이상, 횟수는 천천히 늘리기), C2(WHO 근력 운동 주 2일 이상), 채널 박자 '내릴 땐 셋'(동작 도서관, 신장성)
근육: KB 노인운동 1부 근육표(큰볼기근 = 일어서기·계단 오르기, 넙다리네갈래근 = 무릎 펴기·앉을 때 브레이크),
      그림 OpenStax 1105(CC BY 4.0, 한국어 라벨 추가판 assets/expert/commons_ko/)
몸: 옆모습 리그. 두 발은 바닥에 고정, 엉덩이를 뒤·아래로(두 관절 IK, 무릎은 앞) + 상체를 조금 숙임. 손은 등받이에 고정.

python3 h003_squat_lesson.py tts         → assets/voice/h003_squat/*.wav
python3 h003_squat_lesson.py still 30    → output/_squat_still.png
python3 h003_squat_lesson.py check       → 손목 오차, 무릎 굽힘, 무릎이 발끝을 얼마나 넘는지
python3 h003_squat_lesson.py render      → output/h003_squat_lesson.mp4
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
import trainer_motion as M  # noqa: E402
import trainer_rig as R  # noqa: E402

W, H, FPS = L.W, L.H, L.FPS
CREAM, GREEN, YELLOW, INK, RED = L.CREAM, L.GREEN, L.YELLOW, L.INK, L.RED
LGREEN, WHITE, GRAY = L.LGREEN, L.WHITE, L.GRAY
BHS, PX, PB = L.BHS, L.PX, L.PB
F, fade, rgba, pill, leader, arrow = L.F, L.fade, L.rgba, L.pill, L.leader, L.arrow
panel_box, panel_title, smooth01, PANEL = L.panel_box, L.panel_title, L.smooth01, L.PANEL
VOICE = os.path.join(HERE, "assets", "voice", "h003_squat")
COUNT_SRC = os.path.join(HERE, "assets", "voice", "h002_heel")
OUT = os.path.join(HERE, "output")
SAFETY = "바퀴 없는 튼튼한 의자 등받이를 두 손으로 · 무릎이 아프거나 어지러우면 멈추세요"
ANAT = os.path.join(HERE, "assets", "expert", "commons_ko")

LINES = {
    "q01": "첫 번째는 의자 잡고 하는 미니 스쿼트입니다. 지난번 의자 앉았다 일어나기를 해 보셨다면, 그다음 단계예요.",
    "q02": "먼저 어떤 근육을 쓰는지 볼게요. 엉덩이 큰 근육, 큰볼기근. 그리고 허벅지 앞 근육, 넙다리네갈래근입니다.",
    "q03": "계단 오를 때 몸을 밀어 올리는 바로 그 근육이에요. 그래서 이 동작이 계단을 편하게 만들어 줍니다.",
    "q04": "준비할게요. 바퀴 없는 의자 등받이를 두 손으로 잡고, 발은 골반 너비로 벌리세요.",
    "q05": "제가 먼저 보여 드릴게요. 요점은 딱 두 개입니다.",
    "q06": "하나. 무릎은 앞을 보게, 엄지발가락 위로.",
    "q07": "둘. 허리는 쭉 펴고, 편한 만큼만 굽히세요. 깊이 앉지 않으셔도 됩니다.",
    "q08": "박자는 이렇게요. 내려갈 땐 하나, 둘, 셋. 올라올 땐 하나. 일어서면서 엉덩이를 꽉 조이세요.",
    "q09": "의자에 앉을 것처럼 엉덩이를 뒤로 빼면 돼요. 진짜로 앉으시면 안 됩니다. 의자가 저 앞에 있거든요.",
    "q10": "이제 저와 같이 다섯 번 해 볼게요.",
    "c0": "시작.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.",
    "q11": "잘하셨어요. 딱 하나만 기억하세요. 일어서면서, 엉덩이 꽉.",
    "q12": "무릎이 안쪽으로 모이거나, 허리가 굽거나, 아플 만큼 깊이 내려가고 있다면, 잠깐 멈추고 얕게 다시 해 보세요.",
    "q13": "무릎이 찌르듯 아프거나 어지러우면, 바로 멈추고 의자에 앉아 쉬세요. 계속 아프면 병원과 상의하시고요.",
    "q14": "다섯 번, 내려갈 땐 셋. 일주일에 이틀 이상. 텔레비전 광고 시간에 하시면 딱 좋아요.",
    "q15": "단계는 이렇게 올라갑니다.",
    "q16": "일 단계. 힘든 날은 의자 앉았다 일어나기.",
    "q17": "이 단계. 오늘 한 미니 스쿼트 다섯 번.",
    "q18": "삼 단계. 횟수를 조금씩 늘리기. 한 번에 확 늘리지 말고요.",
    "q19": "다섯 번이 사흘 연속 편하시면, 그때 한 칸만 올라가세요.",
}
SUBTEXT = {"q02": "먼저 어떤 근육을 쓰는지 볼게요. 【엉덩이 큰 근육, 큰볼기근.】 그리고 【허벅지 앞 근육, 넙다리네갈래근입니다.】",
           "q06": "하나. 【무릎은 앞을 보게, 엄지발가락 위로.】",
           "q07": "둘. 【허리는 쭉 펴고, 편한 만큼만】 굽히세요. 깊이 앉지 않으셔도 됩니다.",
           "q08": "박자는 이렇게요. 【내려갈 땐 하나, 둘, 셋. 올라올 땐 하나.】 일어서면서 엉덩이를 꽉 조이세요.",
           "q11": "잘하셨어요. 딱 하나만 기억하세요. 【일어서면서, 엉덩이 꽉.】"}
COPIED = ("c1", "c2", "c3")


def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    meta = {}
    for k, s in LINES.items():
        p = os.path.join(VOICE, f"{k}.wav")
        if k in COPIED:
            if not os.path.exists(p):
                shutil.copy(os.path.join(COUNT_SRC, f"{k}.wav"), p)
            meta[k] = round(TTS.dur(p), 3)
            continue
        if (want is None or k not in want) and os.path.exists(p):
            meta[k] = round(TTS.dur(p), 3)
            continue
        raw = os.path.join(VOICE, f"_raw_{k}.wav")
        TTS.tts(s, raw)
        TTS.trim(raw, p)
        os.remove(raw)
        meta[k] = round(TTS.dur(p), 3)
        print(k, meta[k], flush=True)
    json.dump(meta, open(os.path.join(VOICE, "durations.json"), "w"), ensure_ascii=False, indent=1)
    return meta


_DUR = None


def dur_of(k):
    global _DUR
    if _DUR is None:
        p = os.path.join(VOICE, "durations.json")
        _DUR = json.load(open(p)) if os.path.exists(p) else {}
    return _DUR.get(k, 0.5 if k.startswith("c") else 3.0)


def key_frac(line, word):
    txt = LINES[line]
    return max(0, txt.find(word)) / max(1, len(txt))


# ───────────────────────── 무대 · 동작 ─────────────────────────
S0, FLOOR0, X0, AY, FL = T.S0, T.FLOOR0, T.X0, T.AY, T.FL
LA1, LA2, LS, LT = T.LA1, T.LA2, T.LS, T.LT
STAND = T.STAND
HIP_DX0 = T.HIP_DX0
LEG = LS + LT
DROP = 0.145 * LEG           # 가장 깊을 때 엉덩관절이 내려가는 양(편한 만큼 = 무릎 약 60°)
BACK = 0.34 * LT             # 엉덩이를 뒤로 빼는 양(2026-12-20 검토: 앉을 것처럼 뒤로 → 무게중심 발 가운데, 무릎은 엄지발가락 위)
LEAN = 30.0                  # 상체 숙임: 엉덩관절에서만 접고 등은 곧게(정강이 각도와 비슷하게)
DOWN_D, BOT_D, UP_D, TOP_D = 3.0, 0.35, 1.0, 1.15   # 내릴 땐 셋(3초) · 올릴 땐 하나(1초)
REP_D = DOWN_D + BOT_D + UP_D + TOP_D

WIDE, DEMO, LOW, CLOSE = T.WIDE, T.DEMO, T.LOW, T.CLOSE


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step)
    s.update(kw)
    return s


def build_timeline():
    d = dur_of
    TL_ = []
    ev = dict(reps=[], shallow=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        TL_.append(s)
        t += s["dur"]
        return s

    def rep(at, depth=1.0):
        ev["reps"].append((at, depth))

    add(seg("intro", 0.5 + d("q01") + 0.6, [("q01", 0.5)], cam=(WIDE, (1.03, 640, 472)), panel="intro"))
    s = add(seg("muscle", 0.3 + d("q02") + 0.4 + d("q03") + 0.8, [("q02", 0.3), ("q03", 0.3 + d("q02") + 0.4)],
                cam=(DEMO, DEMO), panel="muscle"))
    # 근육 설명 중 천천히 한 번(어느 근육이 일하는지 몸 위에서 보이게)
    rep(s["t0"] + 0.3 + d("q02") + 0.5, 1.0)
    add(seg("prep", 0.3 + d("q04") + 0.6, [("q04", 0.3)], cam=((1.03, 640, 472), (1.06, 660, 480)), panel="prep"))
    add(seg("points", 0.3 + d("q05") + 0.5, [("q05", 0.3)], cam=(WIDE, DEMO), panel="points"))
    s = add(seg("demo1", 0.3 + d("q06") + 1.4, [("q06", 0.3)], cam=(DEMO, DEMO), panel="demo"))
    s = add(seg("demo2", max(0.3 + d("q07") + 0.6, REP_D + 0.6), [("q07", 0.3)], cam=(DEMO, DEMO), panel="demo"))
    rep(s["t0"] + 0.4, 0.75)
    s = add(seg("tempo", 0.3 + d("q08") + 0.8, [("q08", 0.3)], cam=(DEMO, (1.1, 640, 478)), panel="tempo"))
    # '내려갈 땐 하나, 둘, 셋. 올라올 땐 하나'에 맞춰 한 번
    rep(s["t0"] + 0.3 + key_frac("q08", "내려갈") * d("q08"), 1.0)
    add(seg("joke", 0.3 + d("q09") + 0.6, [("q09", 0.3)], cam=(DEMO, DEMO), panel="joke"))
    add(seg("invite", 0.3 + d("q10") + 0.5, [("q10", 0.3)], cam=(LOW, CLOSE), panel="invite"))
    go = 0.3 + d("c0") + 0.35
    voice = [("c0", 0.3)]
    for i in range(5):
        r0 = go + i * REP_D
        voice += [("c1", r0 - 0.05), ("c2", r0 + 0.95), ("c3", r0 + 1.95), ("c1", r0 + DOWN_D + BOT_D - 0.05)]
    s = add(seg("count", go + 5 * REP_D + 0.3, voice, cam=(WIDE, (1.04, 640, 475)), panel="count", go=go))
    for i in range(5):
        rep(s["t0"] + go + i * REP_D, 1.0)
    add(seg("praise", 0.3 + d("q11") + 0.6, [("q11", 0.3)], cam=(CLOSE, (1.24, 630, 480)), panel="praise"))
    add(seg("faults", 0.3 + d("q12") + 0.6, [("q12", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    add(seg("stop", 0.3 + d("q13") + 0.6, [("q13", 0.3)], cam=(DEMO, (1.1, 640, 475)), panel="stop"))
    add(seg("dose", 0.3 + d("q14") + 0.8, [("q14", 0.3)], cam=(WIDE, (1.03, 640, 475)), panel="dose"))
    add(seg("next0", 0.3 + d("q15") + 0.5, [("q15", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, line in enumerate(("q16", "q17", "q18")):
        s = add(seg(f"next{k + 1}", max(0.3 + d(line) + 0.7, REP_D * (0.8 if k == 0 else 1.0) + 0.6), [(line, 0.3)],
                    cam=(LOW, (1.1, 645, 492)), panel="next", step=k))
        rep(s["t0"] + 0.5, (0.45, 1.0, 1.0)[k])
    add(seg("next4", 0.3 + d("q19") + 1.4, [("q19", 0.3)], cam=(DEMO, (1.05, 640, 472)), panel="next", step=None))
    tot = 0.0
    for sg in TL_:
        sg["t0"] = tot
        tot += sg["dur"]
    ev["reps"].sort()
    return TL_, tot, ev


TL, TOTAL, EV = build_timeline()


def seg_at(t):
    for s in TL:
        if t < s["t0"] + s["dur"]:
            return s
    return TL[-1]


def build_audio():
    sr = TTS.SR
    buf = np.zeros(int((TOTAL + 2) * sr), np.float32)
    for s in TL:
        for k, off in s["voice"]:
            a = L.read_wav(os.path.join(VOICE, f"{k}.wav"))
            i = int((s["t0"] + off) * sr)
            buf[i:i + len(a)] += a
    buf = buf[:int(TOTAL * sr)]
    return buf / (np.abs(buf).max() or 1) * 0.89


_ENV = None


def env_at(t):
    global _ENV
    if _ENV is None:
        buf = build_audio()
        hop = TTS.SR // FPS
        n = len(buf) // hop
        rms = np.sqrt((buf[:n * hop].reshape(n, hop) ** 2).mean(1))
        rms = np.clip(rms / (np.percentile(rms[rms > 0.01], 90) if (rms > 0.01).any() else 1), 0, 1)
        k = np.exp(-np.arange(-6, 7) ** 2 / 8.0)
        _ENV = np.convolve(rms, k / k.sum(), "same")
    return float(_ENV[min(len(_ENV) - 1, max(0, int(t * FPS)))])


# ───────────────────────── 시각 → 자세 ─────────────────────────

def squat_at(t):
    """(깊이 0~1, 단계 'down'/'bottom'/'up'/'top'/None, 단계 안 진행 0~1)."""
    for at, depth in EV["reps"]:
        lt = t - at
        if 0 <= lt < REP_D:
            if lt < DOWN_D:
                u = lt / DOWN_D
                # 천천히 내려가다 바닥 근처에서 더 천천히(브레이크)
                return depth * smooth01(u) ** 0.95, "down", u
            lt -= DOWN_D
            if lt < BOT_D:
                return depth, "bottom", lt / BOT_D
            lt -= BOT_D
            if lt < UP_D:
                u = lt / UP_D
                return depth * (1 - smooth01(u)), "up", u
            return 0.0, "top", (lt - UP_D) / TOP_D
    return 0.0, None, 0.0


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    q, ph, u = squat_at(t)
    sway = 0.25 * (0.9 * math.sin(2 * math.pi * t / 3.7) + 0.55 * math.sin(2 * math.pi * t / 1.9 + 1.1))
    A0 = (X0, AY)
    stand_reach = LEG * 0.9975
    hx = X0 + HIP_DX0 + sway * 1.5 - BACK * q
    hy0 = AY - math.sqrt(max(1.0, stand_reach ** 2 - (X0 + HIP_DX0 - X0) ** 2))
    hy = hy0 + DROP * q
    sh, th, K = T.ik_leg(A0, (hx, hy))
    pose = dict(STAND)
    pose["thigh"], pose["shank"], pose["foot"] = th, sh, 0.0
    far = dict(A=(X0 - 6 * S0, AY), shank=sh, thigh=th, foot=0.0)
    lean = LEAN * q
    pose["pelvis"] = STAND["pelvis"] + lean + sway * 0.4    # 숙임은 모두 엉덩관절에서(허리는 곧게)
    pose["spine"] = STAND["spine"]
    pose["head"] = STAND["head"] - lean * 0.4           # 목은 몸통과 거의 한 줄, 시선은 1~2m 앞 바닥 쪽
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.0 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.5
    pose["_far"] = far
    pose["_An"] = A0
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), A0, S0)
    S = p["S"]
    Sf = (S[0] - 6 * S0, S[1] - 2 * S0)
    out = {}
    for side, Sx in (("near", S), ("far", Sf)):
        T_, hand = T.hand_target("two", t, side)
        uu, ff = L.ik2(Sx, T_, LA1, LA2)
        out[side] = dict(uarm=uu, farm=ff, hand=hand)
    pose["near"], pose["far"] = out["near"], out["far"]
    pose["far_vis"] = True
    return pose, dict(seg=s, lt=lt, q=q, ph=ph, u=u, hip=(hx, hy), K=K)


_TAIL = None


def tail_at(t):
    global _TAIL
    if _TAIL is None:
        dt = 1 / 240
        nn = int((TOTAL + 1) / dt)
        tail = M.Ponytail()
        _TAIL = np.zeros(nn, np.float32)
        for i in range(nn):
            p, _ = base_pose(i * dt, nods=False)
            _TAIL[i] = tail.step(p["pelvis"] + p["spine"] + p["head"], dt)
    return float(_TAIL[min(len(_TAIL) - 1, max(0, int(round(t * 240))))])


def pose_at(t):
    p, info = base_pose(t)
    p["tail"] = tail_at(t)
    return p, info


# ───────────────────────── 그리기 ─────────────────────────
cam_at, to_screen, background = T.cam_at, T.to_screen, T.background


def draw_char(c, pose, cam, off):
    s = S0 * cam[0]
    sh = lambda p: (to_screen(cam, p)[0] - off[0], to_screen(cam, p)[1] - off[1])
    An = sh(pose["_An"])
    far = pose["_far"]
    Af = sh(far["A"])
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, s)
    T.draw_far_leg(c, far, Af, p["H"], s, T.FAR_TINT)
    R.draw_side(c, pose, An, s)


def char_layer(t, cam, sub=5, shutter=0.5):
    z = cam[0]
    s = S0 * z
    A = to_screen(cam, (X0 + FL / 2, AY))
    x0, x1 = int(max(0, A[0] - 520 * s)), int(min(W, A[0] + 760 * s))
    y0, y1 = int(max(0, A[1] - 1500 * s)), int(min(H, A[1] + 130 * s))
    p0, _ = pose_at(t - shutter / FPS / 2)
    p1, _ = pose_at(t + shutter / FPS / 2)
    mv = max(abs(p0[k] - p1[k]) for k in ("pelvis", "thigh", "shank", "head", "tail", "foot"))
    for side in ("near", "far"):
        mv = max(mv, abs(p0[side]["uarm"] - p1[side]["uarm"]), abs(p0[side]["farm"] - p1[side]["farm"]))
    n = 1 if mv < 0.35 else (3 if mv < 1.5 else sub)
    acc = None
    for k in range(n):
        tt = t + (shutter / FPS * (k / n - 0.5) if n > 1 else 0)
        pose, _ = pose_at(tt)
        c = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
        draw_char(c, pose, cam, (x0, y0))
        acc = c if acc is None else acc + c
    return R.to_image(acc / n), (x0, y0)


def points_screen(pose, cam):
    p = R.side_points(pose, pose["_An"], S0)
    return {k: to_screen(cam, v) for k, v in p.items() if not k.startswith("_")}


# ── 해부도 조각(한국어 라벨판, OpenStax CC BY 4.0) ──
# (파일, 자를 칸, 노랑 고리(자른 그림 기준 x, y, rx, ry), 이름)
ANAT_CROPS = {
    "glute": ("1105_back_ko.png", (560, 580, 830, 850), (125, 115, 58, 68), "큰볼기근"),
    "quad": ("1105_front_ko.png", (560, 620, 820, 950), (130, 150, 62, 112), "넙다리네갈래근"),
}
_ANAT = {}


def anat_tile(key, size):
    if (key, size) not in _ANAT:
        f, box, ring, name = ANAT_CROPS[key]
        im = Image.open(os.path.join(ANAT, f)).convert("RGBA").crop(box)
        sc = size / max(im.size)
        _ANAT[(key, size)] = (im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS), sc)
    return _ANAT[(key, size)]


def draw_anat(im, d, key, x, y, size, a, pulse=0.0):
    if a <= 0:
        return
    tile, sc = anat_tile(key, size)
    t2 = tile.copy()
    t2.putalpha(t2.getchannel("A").point(lambda v: int(v * a)))
    d.rounded_rectangle([x - 8, y - 8, x + tile.size[0] + 8, y + tile.size[1] + 8], 18, fill=rgba(WHITE, a),
                        outline=rgba(GREEN, a), width=4)
    im.alpha_composite(t2, (int(x), int(y)))
    _, _, (rx0, ry0, rw, rh), name = ANAT_CROPS[key]
    cx, cy = x + rx0 * sc, y + ry0 * sc
    g = 1 + 0.06 * pulse
    d.ellipse([cx - rw * sc * g, cy - rh * sc * g, cx + rw * sc * g, cy + rh * sc * g], outline=rgba(YELLOW, a), width=8)
    pill(d, (x + tile.size[0] / 2, y + tile.size[1] + 40), name, F(BHS, 40), fg=INK, bg=YELLOW, a=a)


def muscle_glow(im, pose, cam, a, which=("glute", "quad")):
    """옆모습 몸 위에 일하는 근육 자리를 노란 빛으로(큰볼기근 = 엉덩이 뒤, 넙다리네갈래근 = 허벅지 앞)."""
    if a <= 0:
        return
    pts = points_screen(pose, cam)
    Hh, K = pts["H"], pts["K"]
    z = cam[0]
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    ux, uy = (K[0] - Hh[0]), (K[1] - Hh[1])
    n = math.hypot(ux, uy) or 1
    ux, uy = ux / n, uy / n
    px, py = -uy, ux                                  # 허벅지에 수직(앞쪽이 +)
    if px < 0:
        px, py = -px, -py
    if "quad" in which:
        for j in range(5):
            k = 0.25 + j * 0.13
            cx, cy = Hh[0] + ux * n * k + px * 22 * z, Hh[1] + uy * n * k + py * 22 * z
            r = 30 * z
            dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 212, 0, int(150 * a)))
    if "glute" in which:
        cx, cy = Hh[0] - px * 40 * z - ux * 6 * z, Hh[1] - py * 40 * z - uy * 6 * z
        r = 46 * z
        dd.ellipse([cx - r, cy - r * 0.9, cx + r, cy + r * 0.9], fill=(255, 212, 0, int(160 * a)))
    lay = lay.filter(ImageFilter.GaussianBlur(14 * z))
    im.alpha_composite(lay)


# ───────────────────────── 화면 글 ─────────────────────────

def key_time(line, word, seg):
    for k, off in seg["voice"]:
        if k == line:
            return off + dur_of(k) * key_frac(k, word)
    return 0.0


def check_list(d, items, lt, y0=225, gap=100):
    x0 = PANEL[0] + 44
    for i, (txt, at) in enumerate(items):
        a = fade(lt, at)
        if a <= 0:
            continue
        y = y0 + i * gap
        d.ellipse([x0, y - 30, x0 + 60, y + 30], fill=rgba(GREEN, a))
        d.text((x0 + 30, y + 1), str(i + 1), font=F(BHS, 44), fill=rgba(YELLOW, a), anchor="mm")
        d.text((x0 + 86, y), txt, font=F(PX, 48), fill=rgba(INK, a), anchor="lm")


def knee_front(d, cx, cy, a):
    """앞에서 본 무릎(무릎 살짝 굽힘): 무릎이 발끝 위(초록 ○) / 안쪽으로 모임(빨강 ×)."""
    if a <= 0:
        return
    g = (70, 70, 70)
    for j, ok in enumerate((True, False)):
        x = cx - 105 + j * 210
        col = GREEN if ok else RED
        for sgn in (-1, 1):
            hx, fx = x + sgn * 34, x + sgn * 40
            kx = x + sgn * (40 if ok else 10)
            d.line([(hx, cy - 100), (kx, cy)], fill=rgba(g, a), width=20)
            d.line([(kx, cy), (fx, cy + 100)], fill=rgba(g, a), width=18)
            d.ellipse([fx - 20 + sgn * 6, cy + 94, fx + 20 + sgn * 6, cy + 116], fill=rgba(g, a))
        d.rounded_rectangle([x - 52, cy - 165, x + 52, cy - 95], 22,
                            fill=rgba(GREEN if ok else (150, 150, 150), 0.3 * a))
        if ok:
            d.ellipse([x - 32, cy - 270, x + 32, cy - 206], outline=rgba(col, a), width=9)
        else:
            d.line([(x - 28, cy - 266), (x + 28, cy - 210)], fill=rgba(col, a), width=9)
            d.line([(x + 28, cy - 266), (x - 28, cy - 210)], fill=rgba(col, a), width=9)
    d.text((cx, cy + 150), "앞에서 본 모습", font=F(PX, 30), fill=rgba(GRAY, a), anchor="mm")


NEXT = ["힘든 날: 의자 앉았다 일어나기", "미니 스쿼트 다섯 번", "횟수 조금씩 늘리기"]
FAULTS = [("무릎이 안쪽으로 모이기", "무릎이"), ("허리가 굽기", "허리가"), ("아플 만큼 깊이", "깊이")]


def draw_panel(im, d, seg, lt, info, t):
    p = seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "따라하기 1", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "의자 잡고", font=F(BHS, 84), fill=rgba(INK, a), anchor="mm")
        d.text((cx, 440), "미니 스쿼트", font=F(BHS, 104), fill=rgba(GREEN, a), anchor="mm")
        b = fade(lt, key_time("q01", "지난번", seg))
        d.rounded_rectangle([PANEL[0] + 50, 560, PANEL[2] - 50, 700], 30, fill=rgba(LGREEN, b))
        d.text((cx, 600), "의자 앉았다 일어나기", font=F(PX, 42), fill=rgba(GREEN, b), anchor="mm")
        d.text((cx, 660), "그다음 단계", font=F(BHS, 46), fill=rgba(INK, b), anchor="mm")
    elif p == "muscle":
        panel_box(d)
        panel_title(d, "일하는 근육")
        a1 = fade(lt, key_time("q02", "엉덩이", seg))
        a2 = fade(lt, key_time("q02", "허벅지", seg))
        pulse = math.sin(2 * math.pi * t / 1.2)
        draw_anat(im, d, "glute", PANEL[0] + 40, 175, 300, a1, pulse)
        draw_anat(im, d, "quad", PANEL[0] + 380, 175, 300, a2, pulse)
        b = fade(lt, key_time("q03", "계단", seg))
        d.rounded_rectangle([PANEL[0] + 36, 640, PANEL[2] - 36, 780], 26, fill=rgba(YELLOW, b))
        d.text((cx, 685), "계단 오를 때", font=F(PX, 42), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 745), "몸을 밀어 올리는 근육", font=F(BHS, 46), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 610), "그림: OpenStax · CC BY 4.0 · 한국어 라벨 추가", font=F(PX, 22), fill=rgba(GRAY, a1), anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        check_list(d, [("바퀴 없는 의자", key_time("q04", "바퀴", seg)),
                       ("등받이를 두 손으로", key_time("q04", "두 손", seg)),
                       ("발은 골반 너비", key_time("q04", "골반", seg))], lt, y0=250, gap=120)
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0 if p == "points" else (1 if seg["name"] == "demo1" else 2)
        for i, (big, small, at) in enumerate([
                ("무릎은 앞", "엄지발가락 위로", 0.0 if p == "demo" else key_time("q05", "두 개", seg) + 0.4),
                ("허리는 쭉", "편한 만큼만 굽히기", 0.0 if p == "demo" else key_time("q05", "두 개", seg) + 0.9)]):
            a = fade(lt, at)
            y = 235 + i * 235
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 80, PANEL[2] - 40, y + 110], 30, fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 10), f"{i + 1}", font=F(BHS, 100), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 165, y - 18), big, font=F(BHS, 62), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 167, y + 58), small, font=F(PX, 40), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time("q05", "보여", seg))
            d.text((cx, 740), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
    elif p == "tempo":
        panel_box(d)
        panel_title(d, "박자")
        a = fade(lt, key_time("q08", "내려갈", seg))
        d.rounded_rectangle([PANEL[0] + 40, 190, PANEL[2] - 40, 370], 30, fill=rgba(GREEN, a))
        d.text((PANEL[0] + 80, 280), "↓", font=F(PB, 110), fill=rgba(YELLOW, a), anchor="lm")
        d.text((PANEL[0] + 190, 245), "내려갈 땐", font=F(PX, 44), fill=rgba(WHITE, a), anchor="lm")
        d.text((PANEL[0] + 190, 315), "하나, 둘, 셋", font=F(BHS, 62), fill=rgba(YELLOW, a), anchor="lm")
        b = fade(lt, key_time("q08", "올라올", seg))
        d.rounded_rectangle([PANEL[0] + 40, 400, PANEL[2] - 40, 580], 30, fill=rgba(LGREEN, b))
        d.text((PANEL[0] + 80, 490), "↑", font=F(PB, 110), fill=rgba(GREEN, b), anchor="lm")
        d.text((PANEL[0] + 190, 455), "올라올 땐", font=F(PX, 44), fill=rgba(INK, b), anchor="lm")
        d.text((PANEL[0] + 190, 525), "하나", font=F(BHS, 62), fill=rgba(GREEN, b), anchor="lm")
        c = fade(lt, key_time("q08", "엉덩이", seg))
        d.rounded_rectangle([PANEL[0] + 40, 620, PANEL[2] - 40, 760], 30, fill=rgba(YELLOW, c))
        d.text((cx, 690), "일어서며 엉덩이 꽉", font=F(BHS, 58), fill=rgba(INK, c), anchor="mm")
    elif p == "joke":
        panel_box(d)
        a = fade(lt, 0.2)
        d.text((cx, 260), "앉을 것처럼", font=F(BHS, 80), fill=rgba(GREEN, a), anchor="mm")
        d.text((cx, 370), "엉덩이를 뒤로", font=F(BHS, 80), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time("q09", "진짜로", seg))
        d.rounded_rectangle([PANEL[0] + 40, 470, PANEL[2] - 40, 640], 30, fill=rgba((253, 236, 236), b))
        d.text((cx, 525), "진짜로 앉으면 안 돼요", font=F(BHS, 52), fill=rgba(RED, b), anchor="mm")
        d.text((cx, 595), "의자는 저 앞에 있으니까요", font=F(PX, 40), fill=rgba(INK, b), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("q10", "다섯", seg))
        d.text((cx, 440), "5번", font=F(BHS, 220), fill=rgba(RED, a), anchor="mm")
        d.text((cx, 650), "내려갈 땐 셋 · 올라올 땐 하나", font=F(PX, 44), fill=rgba(INK, a), anchor="mm")
    elif p == "count":
        panel_box(d)
        el = lt - seg["go"]
        n = 0 if el < 0 else min(5, int(el / REP_D) + 1)
        d.text((cx, 135), "같이 5번", font=F(BHS, 64), fill=GREEN, anchor="mm")
        for i in range(5):
            x = PANEL[0] + 130 + i * 110
            done = el >= (i + 1) * REP_D - TOP_D
            cur = n == i + 1 and not done
            d.ellipse([x - 40, 200, x + 40, 280], fill=GREEN if done else (YELLOW if cur else (235, 235, 235)),
                      outline=GREEN, width=4)
            d.text((x, 240), str(i + 1), font=F(BHS, 44), fill=YELLOW if done else INK, anchor="mm")
        q, ph, u = info["q"], info["ph"], info["u"]
        if el >= 5 * REP_D - TOP_D:
            d.text((cx, 470), "다섯 번!", font=F(BHS, 120), fill=GREEN, anchor="mm")
        elif ph in ("down", "bottom"):
            k = min(2, int(u * 3)) if ph == "down" else 2
            d.text((cx, 380), "↓ 내려갈 땐", font=F(PX, 46), fill=GREEN, anchor="mm")
            d.text((cx, 500), ("하나", "둘", "셋")[k], font=F(BHS, 150), fill=RED, anchor="mm")
        elif ph in ("up", "top") and el > 0:
            d.text((cx, 380), "↑ 올라올 땐", font=F(PX, 46), fill=GREEN, anchor="mm")
            d.text((cx, 500), "하나", font=F(BHS, 150), fill=GREEN, anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 790], 26, fill=LGREEN)
        d.text((cx, 708), "무릎은 앞 · 허리는 쭉", font=F(PX, 40), fill=INK, anchor="mm")
        d.text((cx, 756), "힘들면 얕게만 해도 OK", font=F(PX, 36), fill=GREEN, anchor="mm")
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("q11", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("q11", "일어서면서", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "일어서면서", font=F(BHS, 80), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "엉덩이 꽉", font=F(BHS, 104), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 멈추고 얕게")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("q12", w, seg))
            y = 260 + i * 130
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 50), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("q12", "얕게", seg))
        d.text((cx, 730), "→ 얕게 다시", font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 멈추세요", color=RED)
        for i, (txt, w) in enumerate((("무릎이 찌르듯 아플 때", "무릎이"), ("어지러울 때", "어지러우면"))):
            a = fade(lt, key_time("q13", w, seg))
            y = 250 + i * 90
            d.ellipse([PANEL[0] + 58, y - 11, PANEL[0] + 80, y + 11], fill=rgba(RED, a))
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 50), fill=rgba(INK, a), anchor="lm")
        b = fade(lt, key_time("q13", "의자에", seg))
        pill(d, (cx, 480), "의자에 앉아 쉬기", F(BHS, 54), fg=WHITE, bg=GREEN, a=b)
        e = fade(lt, key_time("q13", "계속", seg))
        d.rounded_rectangle([PANEL[0] + 36, 580, PANEL[2] - 36, 760], 26, fill=rgba((253, 236, 236), e))
        d.text((cx, 635), "계속 아프면", font=F(PX, 44), fill=rgba(RED, e), anchor="mm")
        d.text((cx, 705), "병원과 상의", font=F(BHS, 58), fill=rgba(INK, e), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "바퀴 없는 의자 · 두 손으로", 0.2),
                ("얼마나", "5번 · 내릴 땐 셋 · 주 2일 이상", key_time("q14", "다섯", seg)),
                ("습관으로", "TV 광고 시간", key_time("q14", "텔레비전", seg))]
        for i, (head, body, at) in enumerate(rows):
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 272, y + 83), body, font=F(PX, 34), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, seg["dur"] - 1.2)
        d.text((cx, 730), "단계는 →", font=F(PX, 52), fill=rgba(GREEN, a), anchor="mm")
    elif p == "next":
        panel_box(d)
        panel_title(d, "단계")
        act = seg["step"]
        for i, txt in enumerate(NEXT):
            y = 235 + i * 125
            a = 1.0 if seg["name"] != "next0" else fade(lt, 0.3 + 0.35 * i)
            on = act == i
            done = act is not None and i < act
            fill = GREEN if on else (LGREEN if done or act is None else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 52, PANEL[2] - 36, y + 52], 26, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}", font=F(BHS, 66), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 44), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if act == 2:
            a = fade(lt, key_time("q18", "한 번에", seg))
            d.text((cx, 640), "한 번에 확 늘리지 않기", font=F(PX, 42), fill=rgba(GREEN, a), anchor="mm")
        if seg["name"] == "next4":
            a = fade(lt, key_time("q19", "다섯", seg))
            d.rounded_rectangle([PANEL[0] + 36, 620, PANEL[2] - 36, 720], 24, fill=rgba(YELLOW, a))
            d.text((cx, 670), "다섯 번이 3일 연속 편하면 → 한 칸 위로", font=F(PX, 36), fill=rgba(INK, a), anchor="mm")
    return d


def draw_scene_marks(im, d, seg, lt, info, pose, cam):
    p = seg["panel"]
    name = seg["name"]
    if p == "prep":
        a = fade(lt, key_time("q04", "등받이", seg))
        top = to_screen(cam, (T.TOP_X, T.TOP_Y))
        frm = (top[0] + 170, top[1] - 120)
        leader(d, frm, (top[0] + 4, top[1] + 10), a)
        pill(d, frm, "의자 등받이", F(PX, 40), a=a, anchor="lm")
    if p == "muscle":
        a = min(fade(lt, key_time("q02", "엉덩이", seg)), 1.0)
        b = fade(lt, key_time("q02", "허벅지", seg))
        muscle_glow(im, pose, cam, a, which=("glute",))
        muscle_glow(im, pose, cam, b, which=("quad",))
    if p == "count" and info["ph"] in ("up", "top") and info["seg"]["name"] == "count":
        k = (1 - info["u"]) if info["ph"] == "top" else 1.0
        muscle_glow(im, pose, cam, 0.8 * k, which=("glute",))
    if name in ("demo1",):
        a = fade(lt, key_time("q06", "무릎은", seg))
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        dd.rounded_rectangle([40, 230, 470, 800], 30, fill=rgba(WHITE, 0.92 * a), outline=rgba(GREEN, a), width=5)
        dd.text((255, 280), "무릎은 발끝 방향", font=F(BHS, 42), fill=rgba(GREEN, a), anchor="mm")
        knee_front(dd, 255, 610, a)
        im.alpha_composite(lay)
    if name in ("demo2", "tempo") and info["q"] > 0.3:
        a = min(1.0, (info["q"] - 0.3) / 0.3)
        pts = points_screen(pose, cam)
        K = pts["K"]
        toe = to_screen(cam, (M.heel_toe((X0, AY), S0)[1] - 4 * S0, AY))
        for y in range(int(K[1] - 10), int(toe[1]), 22):
            d.line([(toe[0], y), (toe[0], y + 11)], fill=rgba(GREEN, a), width=4)
        pill(d, (toe[0] + 20, K[1] - 40), "무릎 ≈ 엄지발가락 위", F(PX, 34), a=a, anchor="lm")
    if name == "demo2" and info["q"] > 0.3:
        a = min(1.0, (info["q"] - 0.3) / 0.3) * fade(lt, key_time("q07", "허리는", seg))
        pts = points_screen(pose, cam)
        Hh, Sx = pts["H"], pts["S"]
        d.line([Hh, Sx], fill=rgba(YELLOW, a), width=8)
        pill(d, (Sx[0] - 30, Sx[1] - 30), "허리는 쭉", F(PX, 36), a=a, anchor="rm")


def draw_sub(d, seg, lt):
    f = F(PX, 62)
    for k, off in seg["voice"]:
        if k.startswith("c") and k != "c0":
            continue
        dd = dur_of(k)
        if not (off - 0.05 <= lt <= off + dd + 0.3):
            continue
        rows = L.wrap_tokens(SUBTEXT.get(k, LINES[k]), f, 1700)
        pages = [rows[i:i + 2] for i in range(0, len(rows), 2)]
        wts = [sum(len(w) for r in pg for w, _ in r) for pg in pages]
        tot = sum(wts) or 1
        acc, pi = 0.0, len(pages) - 1
        for i, wgt in enumerate(wts):
            if lt - off < (acc + wgt) / tot * dd:
                pi = i
                break
            acc += wgt
        y1 = H - 62
        box_h = 2 * 82 + 30
        d.rounded_rectangle([60, y1 - box_h, W - 60, y1], 26, fill=(20, 40, 32, 236))
        rws = pages[pi]
        y = y1 - box_h / 2 - (len(rws) - 1) * 41
        sp = f.getlength(" ")
        for r in rws:
            rw = sum(f.getlength(w) for w, _ in r) + sp * (len(r) - 1)
            xx = W / 2 - rw / 2
            for w, h_ in r:
                d.text((xx, y), w, font=f, fill=YELLOW if h_ else WHITE, anchor="lm")
                xx += f.getlength(w) + sp
            y += 82


class SafeDraw:
    """ImageDraw 감싸기: 투명(알파 0)으로 칠하면 아래 흰 판에 구멍이 나므로, 거의 투명한 칠은 건너뜀."""

    def __init__(self, d):
        self._d = d

    def __getattr__(self, name):
        fn = getattr(self._d, name)
        if name not in ("rounded_rectangle", "rectangle", "ellipse", "line", "text", "pieslice", "polygon"):
            return fn

        def wrap(*a, **kw):
            cols = [kw.get(k) for k in ("fill", "outline") if kw.get(k) is not None]
            if cols and all(isinstance(c, tuple) and len(c) == 4 and c[3] < 3 for c in cols):
                return None
            return fn(*a, **kw)
        return wrap


def frame(t):
    seg = seg_at(t)
    lt = t - seg["t0"]
    cam = cam_at(seg, lt)
    im, front_leg = background(cam)
    c, xy = char_layer(t, cam)
    im.alpha_composite(c, xy)
    im.alpha_composite(front_leg)
    pose, info = pose_at(t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = SafeDraw(ImageDraw.Draw(lay))
    draw_scene_marks(lay, d, seg, lt, info, pose, cam)
    d = SafeDraw(ImageDraw.Draw(lay))
    d = draw_panel(lay, d, seg, lt, info, t) or d
    d = SafeDraw(ImageDraw.Draw(lay))
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im.convert("RGB")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def check():
    """① 손목 오차 ② 가장 깊을 때 무릎 굽힘·상체 숙임 ③ 무릎이 발끝을 넘는 정도 ④ 길이."""
    worst = 0.0
    for i in range(int(TOTAL * 10)):
        t = i / 10
        pose, info = base_pose(t, nods=False)
        p = R.side_points(pose, pose["_An"], S0)
        T_, _ = T.hand_target("two", t, "near")
        worst = max(worst, math.dist(p["W"], T_))
    print(f"손목 최대 오차: {worst:.1f}px")
    s = [x for x in TL if x["name"] == "count"][0]
    tb = s["t0"] + s["go"] + DOWN_D + 0.1
    pose, info = base_pose(tb, nods=False)
    knee = abs(pose["thigh"] + pose["shank"])
    p = R.side_points(pose, pose["_An"], S0)
    over = (p["K"][0] - M.heel_toe(pose["_An"], S0)[1]) / S0 / 1430 * 165
    print(f"가장 깊을 때: 무릎 굽힘 {knee:.0f}°, 정강이 앞 기울기 {pose['shank']:.0f}°, 골반 각도 {pose['pelvis']:.0f}°")
    print(f"무릎 ↔ 발끝: {over:+.1f}cm (+ = 발끝보다 앞)")
    print(f"엉덩관절 내려간 양 {DROP / S0 / 1430 * 165:.1f}cm, 뒤로 {BACK / S0 / 1430 * 165:.1f}cm")
    Hh, Sx = p["H"], p["S"]
    trunk = math.degrees(math.atan2(Sx[0] - Hh[0], Hh[1] - Sx[1]))
    cx = M.com_x(pose, pose["_An"], S0)
    heel, toe = M.heel_toe(pose["_An"], S0)
    print(f"몸통 앞기울기 {trunk:.0f}° (정강이 {pose['shank']:.0f}°와 비슷하면 좋음), 등 굽힘 {pose['spine'] - STAND['spine']:.1f}°, "
          f"목 젖힘 {-(pose['head'] - STAND['head']):.0f}°")
    print(f"무게중심 = 발 길이의 {(cx - heel) / (toe - heel) * 100:.0f}% (뒤꿈치 0 ~ 발끝 100, 팔을 등받이에 뻗은 채)")
    print(f"길이 {TOTAL:.1f}초")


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


def render(out=None, t0=0.0, t1=None):
    t_start = time.time()
    out = out or os.path.join(OUT, "h003_squat_lesson.mp4")
    build = os.path.join(OUT, "_build_squat")
    os.makedirs(build, exist_ok=True)
    tail_at(0)
    env_at(0)
    f0, f1 = int(t0 * FPS), int((t1 or TOTAL) * FPS)
    workers = int(os.environ.get("WORKERS", str(os.cpu_count() or 4)))
    step = math.ceil((f1 - f0) / workers)
    parts = [(f0 + k * step, min(f1, f0 + (k + 1) * step), os.path.join(build, f"p{k}.mp4")) for k in range(workers)]
    with Pool(workers) as pool:
        pool.map(render_part, parts)
    open(os.path.join(build, "list.txt"), "w").write("".join(f"file '{p[2]}'\n" for p in parts))
    sr = TTS.SR
    buf = build_audio()[int(t0 * sr):int((t1 or TOTAL) * sr)]
    wav = os.path.join(build, "voice.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(build, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    for f_ in os.listdir(build):
        os.remove(os.path.join(build, f_))
    os.rmdir(build)
    print(f"{out}  {TOTAL:.1f}초  렌더 {time.time() - t_start:.0f}초")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "tts":
        make_tts(set(sys.argv[2:]) or None)
    elif cmd == "still":
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_squat_still.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        render()
