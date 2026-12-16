"""H001 B6 운동 2 — 의자 앉았다 일어나기 따라하기 수업 (트레이너 수업형, 1080p).

흐름(트레이너 대사 틀 = 운동처방 KB 2부 13장):
  ① 준비(의자·벽·발) → ② 첫 시연(요점 두 개: 바닥을 밀어내듯 / 앉을 땐 셋) → ③ 단계(두 손 → 한 손 → 팔짱)
  → ④ 같이 다섯 번(숫자·숨만) → ⑤ 세트 끝 칭찬 + 딱 하나 → ⑥ 주의·멈춤 신호 → ⑦ 세 칸(안전하게·얼마나·습관으로)
근거: 대본 docs/h001_fall_script.md 77~86-1, 동작 카드 M002, 채널 원칙 5장(세 칸), '올릴 땐 하나, 내릴 땐 셋'(운동처방 KB 1부 6장)
움직임: 실측 모션 캡처 곡선(trainer_motion._RISE/_LOWER)을 수업 박자에 맞춰 늘이고, 앉을 때 끝으로 갈수록 느리게(털썩 없이).
팔: 허벅지 위에 손(설명할 때) / 의자 짚기(두 손·한 손, 두 관절 IK로 손이 의자에 붙음) / 팔짱.

python3 h001_sts_lesson.py tts            → assets/voice/h001_sts/*.wav
python3 h001_sts_lesson.py still 12.5     → output/_sts_still.png (그 시각 한 장)
python3 h001_sts_lesson.py check          → 앉기 빠르기 검사(motion.reference 규칙)
python3 h001_sts_lesson.py render         → output/h001_sts_lesson.mp4
"""
import json
import math
import os
import subprocess
import sys
import time
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import exercise_scene as ES  # noqa: E402
import h001_tts as TTS  # noqa: E402
import trainer_motion as M  # noqa: E402
import trainer_rig as R  # noqa: E402

W, H, FPS = 1920, 1080, 30
CREAM, GREEN, YELLOW, INK, RED = (255, 248, 231), (31, 107, 79), (255, 212, 0), (34, 34, 34), (230, 0, 18)
LGREEN, WHITE, GRAY = (221, 235, 227), (255, 255, 255), (150, 150, 150)
VOICE = os.path.join(HERE, "assets", "voice", "h001_sts")
OUT = os.path.join(HERE, "output")
BHS = os.path.join(HERE, "assets", "fonts", "BlackHanSans-Regular.ttf")
PX = os.path.join(ROOT, "assets", "fonts", "Pretendard-ExtraBold.ttf")
PB = os.path.join(ROOT, "assets", "fonts", "Pretendard-Bold.ttf")
SAFETY = "벽에 붙인 바퀴 없는 의자에서 · 가슴이 아프거나 어지러우면 바로 멈추고 앉아 쉬세요"

# ───────────────────────── 대사 (대본 77~86-1을 수업 순서로) ─────────────────────────
LINES = {
    "s01": "두 번째는 의자에 앉았다 일어나기입니다. 일어서는 힘, 다리와 엉덩이 힘을 기르는 운동이에요.",
    "s02": "준비부터 할게요. 바퀴 없는 의자를 벽에 붙여 두세요. 의자가 밀리지 않게요.",
    "s03": "의자 앞쪽에 걸터앉으시고요. 발은 어깨너비, 발바닥은 바닥에 꾹 붙입니다.",
    "s04": "제가 먼저 한 번 보여 드릴게요. 요점은 딱 두 개입니다.",
    "s05": "하나. 바닥을 밀어내듯 일어납니다. 숨은 '후' 내쉬면서요.",
    "s06": "둘. 앉을 땐 셋을 세며 천천히. 엉덩이를 뒤로 빼면서 내려옵니다.",
    "s07": "처음엔 어색해도 괜찮아요. 몇 번 하다 보면 몸이 알아서 합니다.",
    "s08": "처음엔 두 손으로 허벅지를 짚고, 밀면서 일어나셔도 괜찮습니다.",
    "s09": "익숙해지면 한 손만 짚고,",
    "s10": "그다음엔 두 팔을 가슴 앞에 엇갈려 모으고, 손 없이 일어납니다.",
    "s11": "손이 하나씩 줄어드는 게 실력이 느는 겁니다. 오늘은 편한 단계로, 저와 같이 다섯 번 해 볼게요.",
    "c0": "숨 내쉬면서, 일어나요.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.", "c4": "넷.", "c5": "다섯.",
    "c_slow": "천천히, 내려와요.",
    "s13": "잘하셨어요. 딱 하나만 기억하세요. 앉을 때, 천천히.",
    "s14": "털썩 앉거나, 반동을 주거나, 숨을 참거나, 무릎이 안쪽으로 모이면, 속도를 늦춰서 다시 해 보세요.",
    "s15": "가슴이 아프거나 답답할 때, 어지러울 때, 관절이 콕콕 찌르듯 아플 때는 바로 멈추고 앉아서 쉬세요. 계속되면 꼭 병원에 말씀하시고요.",
    "s16": "횟수는 할 수 있는 만큼부터, 익숙해지면 열 번까지. 일주일에 사흘 이상, 드라마 광고 시간마다 해 보세요.",
    "s17": "다음 단계는 이렇게, 네 칸으로 올라갑니다.",
    "s18": "일 단계. 두 손으로 허벅지를 짚고, 밀면서 일어나기.",
    "s19": "이 단계. 한 손만 허벅지에 짚고 일어나기.",
    "s20": "삼 단계. 팔짱을 끼고, 손 없이 일어나기.",
    "s21": "사 단계. 팔짱을 끼고, 앉을 때 넷까지 세며 더 천천히 내려오기.",
    "s22": "지금 단계에서 열 번이 사흘 연속 쉬우시면, 그때 한 칸만 올라가세요.",
    "s23": "올라간 날은, 다시 할 수 있는 만큼부터 시작하시고요.",
}
SUBTEXT = {"s05": "하나. 【바닥을 밀어내듯】 일어납니다. 숨은 '후' 내쉬면서요.",
           "s06": "둘. 【앉을 땐 셋】을 세며 천천히. 엉덩이를 뒤로 빼면서 내려옵니다.",
           "s13": "잘하셨어요. 딱 하나만 기억하세요. 【앉을 때, 천천히.】"}


def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    meta = {}
    for k, s in LINES.items():
        p = os.path.join(VOICE, f"{k}.wav")
        if (want and k not in want) and os.path.exists(p):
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




def dur_of(k):
    return json.load(open(os.path.join(VOICE, "durations.json"))).get(k, 1.0)   # 아직 안 만든 줄은 임시 1초


# ───────────────────────── 움직임 ─────────────────────────
RISE_D, HOLD_D, LOWER_D = 1.9, 0.7, 4.3      # 일어서기 1.9초(숙임 포함), 서서 끝까지 펴고 멈춤, 앉기 4.3초(내릴 땐 셋 + 앉은 뒤 천천히 세우기)
PRE_F, HIP_F = 0.14, 0.50                     # 앉기 시간 나눔: 숙이며 무릎 굽힘 14% · 엉덩이 내려감 50% · 닿은 뒤 상체 세움 36%
TOUCH_F = PRE_F + HIP_F                       # 엉덩이가 의자에 닿는 진행률(셋 세기는 여기서 끝)


def lower_warp(x):
    """앉기 진행률(실측 곡선 위치). 실측 곡선은 0~0.38 숙이며 무릎 굽힘, 0.38~0.77 엉덩이가 내려감, 0.77~1 상체 세움.
    엉덩이가 내려가는 구간을 늘리고 의자에 닿을 때 속도가 0에 가깝게(털썩 없이, 내릴 땐 셋).
    닿은 뒤 상체를 세우는 마지막 동작도 1.5초쯤 천천히(2026-12-16 사용자: "마지막 순간 동작이 너무 빠름")."""
    x = min(1.0, max(0.0, x))
    if x < PRE_F:
        q = x / PRE_F
        return 0.38 * q * (1.5 - 0.5 * q)          # 끝 속도가 다음 구간 첫 속도와 비슷하게
    if x < TOUCH_F:
        y = (x - PRE_F) / HIP_F
        return 0.38 + 0.39 * (1 - (1 - y) ** 1.6)
    y = (x - TOUCH_F) / (1 - TOUCH_F)
    return 0.77 + 0.23 * M.mj(y)


def m_to_pose(m):
    total = m["total"]
    spine = -3.0 + 0.22 * (total - 4.0)
    return dict(pelvis=total - spine, spine=spine, thigh=m["thigh"], shank=m["shank"],
                head=-0.4 * (total - 4) + 0.45 * m["head_m"])


SEAT_M, STAND_M = dict(M._RISE[0]), dict(M._RISE[-1])


class Rep:
    """한 번: start(초)에 일어서기 시작. lower_at을 주면 그때 앉기 시작(말에 맞춤)."""

    def __init__(self, start, lower_at=None, rise=RISE_D, hold=HOLD_D, lower=LOWER_D):
        self.t0, self.rise, self.lower = start, rise, lower
        self.t1 = start + rise
        self.t2 = lower_at if lower_at is not None else self.t1 + hold
        self.t3 = self.t2 + lower

    def m(self, t):
        if t <= self.t0:
            return None
        if t < self.t1:
            return M._sample(M._RISE, (t - self.t0) / self.rise), "rise", (t - self.t0) / self.rise
        if t < self.t2:
            return STAND_M, "stand", (t - self.t1) / max(1e-3, self.t2 - self.t1)
        if t < self.t3:
            u = (t - self.t2) / self.lower
            return M._sample(M._LOWER, lower_warp(u)), "lower", u
        return None

    def breath(self, t):
        """일어서기 전 들이쉬고(배에 힘), 일어설 때 '후' 내쉬고, 앉으면서 다시 보통 숨."""
        return M.track([(self.t0 - 0.7, 0), (self.t0 - 0.05, 1.0), (self.t1, -1.0), (self.t2, -0.4),
                        (self.t2 + 1.5, 0.5), (self.t3 + 0.6, 0.0)], t)


def ik2(S, T, l1, l2, back=True):
    """어깨 S → 손목 T, 팔꿈치는 뒤(화면 왼쪽)로 굽게. 각도는 리그 규칙(연직 아래 기준, 앞 +)."""
    dx, dy = T[0] - S[0], T[1] - S[1]
    d = max(abs(l1 - l2) + 1e-3, min(l1 + l2 - 1e-3, math.hypot(dx, dy)))
    base = math.atan2(dy, dx)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    cands = []
    for sgn in (1, -1):
        ex, ey = S[0] + l1 * math.cos(base + sgn * a), S[1] + l1 * math.sin(base + sgn * a)
        cands.append((ex, ey))
    E = min(cands, key=lambda e: e[0]) if back else max(cands, key=lambda e: e[0])
    ang = lambda p, q: math.degrees(math.atan2(q[0] - p[0], q[1] - p[1]))
    tx, ty = S[0] + dx / math.hypot(dx, dy) * d, S[1] + dy / math.hypot(dx, dy) * d
    return ang(S, E), ang(E, (tx, ty))


def smooth01(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Body:
    """자세 + 팔. 기준 좌표(카메라 배율 1)에서 계산하고 그릴 때 카메라로 옮긴다."""

    def __init__(self, ankle, scale):
        self.ankle, self.scale = ankle, scale
        meta, _ = R._load("side")
        J = meta["joints"]
        self.l1 = math.dist(J["S"], J["E"]) * scale
        self.l2 = math.dist(J["E"], J["W"]) * scale
        self.rest = meta["rest"]
        self.seat_y, self.front_x, ps = M.seat_geometry(ankle, scale)
        seated = m_to_pose(SEAT_M)
        p = R.side_points(dict(seated, near={"uarm": 0, "farm": 0}), ankle, scale)
        # 의자 짚는 자리: 앉은 엉덩이 옆, 앉는 판 앞쪽(손목은 판 위 손 두께만큼)
        self.seat_hand = (p["H"][0] + 70 * scale, self.seat_y - 22 * scale)

    def arms(self, pose, mode, phase="seat", u=0.0):
        p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), self.ankle, self.scale)
        S = p["S"]
        Sf = (S[0] - 6 * self.scale, S[1] - 2 * self.scale)
        tot = pose["pelvis"] + pose["spine"]
        b = pose.get("breath", 0)
        # 늘어뜨린 팔은 몸통이 아니라 중력(연직) 쪽으로: 숙여도 거의 아래로 처진다
        hang = dict(uarm=0.3 * tot + 1 + 0.6 * b, farm=0.3 * tot + 8 + 0.8 * b, hand=0.3 * tot + 10)
        cross = dict(uarm=tot + 32 + 0.6 * b, farm=tot + 118)
        # 허벅지를 짚은 손: 일어설 때 허벅지를 밀며 위로 미끄러지다 거의 다 서면 떨어지고, 앉을 때 다시 허벅지로
        if phase == "rise":
            slide, w = 0.22 * smooth01(u / 0.85), 1 - smooth01((u - 0.72) / 0.22)
        elif phase == "stand":
            slide, w = 0.22, 0.0
        elif phase == "lower":
            slide, w = 0.22 * (1 - smooth01((u - 0.25) / 0.6)), smooth01((u - 0.08) / 0.35)
        else:
            slide, w = 0.0, 1.0

        def on_thigh(Sx, back_off=0.0):
            th = math.radians(pose["thigh"])
            d = (math.sin(th), math.cos(th))
            nrm = (d[1], -d[0])
            k = 0.47 - back_off - slide
            T = (p["H"][0] + (p["K"][0] - p["H"][0]) * k + nrm[0] * 52 * self.scale,
                 p["H"][1] + (p["K"][1] - p["H"][1]) * k + nrm[1] * 52 * self.scale)
            uu, f = ik2(Sx, T, self.l1, self.l2)
            a = dict(uarm=uu, farm=f, hand=pose["thigh"] - 4)
            return {k_: a[k_] * w + hang[k_] * (1 - w) for k_ in a}

        if mode == "crossed":
            return dict(arms="crossed", near=cross)
        if mode == "thighs":       # 앉아서 설명할 때: 두 손을 허벅지 위에
            w, slide = 1.0, 0.0
            return dict(near=on_thigh(S), far=on_thigh(Sf, 0.05))
        if mode == "two":
            return dict(near=on_thigh(S), far=on_thigh(Sf, 0.05))
        if mode == "one":          # 한 손: 이쪽 손만 허벅지(건너편 팔은 몸 건너편이라 안 보임)
            return dict(near=on_thigh(S), far_vis=False)
        return dict(near=hang, far=hang)


# ───────────────────────── 카메라 ─────────────────────────
SCALE0, FLOOR0, ANKLE_X0 = 0.5, 835, 600
O = (600.0, 480.0)                     # 화면 기준점(인물 자리)
WIDE = (1.0, 600.0, 480.0)
DEMO = (1.07, 600.0, 470.0)
FEET = (1.85, 650.0, 690.0)
CLOSE = (1.22, 600.0, 520.0)           # 앉아서 말할 때(서는 장면에는 쓰지 않음)


def cam_at(seg, lt):
    a, b = seg["cam"]
    k = smooth01(lt / max(1e-3, seg["dur"]))
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def to_screen(cam, p):
    z, cx, cy = cam
    return ((p[0] - cx) * z + O[0], (p[1] - cy) * z + O[1])


# ───────────────────────── 시간표 ─────────────────────────

def seg(name, dur, voice=(), reps=(), arms="thighs", cam=(WIDE, WIDE), panel=None, step=None, start="seat",
        ncount=3):
    return dict(name=name, dur=dur, voice=list(voice), reps=list(reps), arms=arms, cam=cam, panel=panel,
                step=step, start=start, ncount=ncount)


def build_timeline():
    d = dur_of
    T = []
    T.append(seg("intro", 0.5 + d("s01") + 0.7, [("s01", 0.5)], cam=(WIDE, (1.04, 600, 470)), panel="intro"))
    T.append(seg("chair", 0.3 + d("s02") + 0.6, [("s02", 0.3)], cam=((1.04, 600, 470), (1.06, 560, 480)), panel="chair"))
    T.append(seg("feet", 0.3 + d("s03") + 0.8, [("s03", 0.3)], cam=(FEET, (1.95, 650, 700)), panel="feet"))
    T.append(seg("points", 0.3 + d("s04") + 0.5, [("s04", 0.3)], arms="crossed", cam=(WIDE, DEMO), panel="points"))
    # 첫 시연: '바닥을 밀어내듯'에 맞춰 일어서고, '둘. 앉을 땐 셋'에 맞춰 앉기 시작
    s06_at = 0.2 + d("s05") + 0.5
    T.append(seg("demo", s06_at + max(d("s06"), 3.8) + 1.0, [("s05", 0.2), ("s06", s06_at)],
                 reps=[Rep(1.0, lower_at=s06_at + 0.75, lower=4.9)], arms="crossed", cam=(DEMO, DEMO), panel="demo"))
    T.append(seg("ok", 0.3 + d("s07") + 0.5, [("s07", 0.3)], arms="crossed", cam=(DEMO, CLOSE), panel="ok"))
    for k, (line, arms) in enumerate((("s08", "two"), ("s09", "one"), ("s10", "crossed"))):
        rep = Rep(0.5 + (0.6 if k == 2 else 0.0))
        T.append(seg(f"lvl{k + 1}", max(0.3 + d(line) + 0.4, rep.t3 + 0.5), [(line, 0.3)], reps=[rep], arms=arms,
                     cam=((1.02, 600, 475), (1.05, 600, 470)), panel="ladder", step=k))
    T.append(seg("invite", 0.3 + d("s11") + 0.5, [("s11", 0.3)], arms="crossed", cam=(CLOSE, DEMO), panel="invite"))
    # 같이 다섯 번: 숫자는 다 일어섰을 때, 반복 중에는 숫자와 숨만(대사 규칙 ②)
    voice, reps = [("c0", 0.3)], []
    t = 0.3 + d("c0") - 0.2
    for i in range(5):
        r = Rep(t)
        reps.append(r)
        voice.append((f"c{i + 1}", r.t1 - 0.1))
        if i == 2:
            voice.append(("c_slow", r.t2 + 0.3))
        t = r.t3 + 0.75
    T.append(seg("reps", t + 0.4, voice, reps=reps, arms="crossed", cam=(WIDE, (1.03, 600, 475)), panel="count"))
    T.append(seg("praise", 0.3 + d("s13") + 0.6, [("s13", 0.3)], cam=(CLOSE, (1.28, 600, 520)), panel="praise"))
    T.append(seg("faults", 0.3 + d("s14") + 0.6, [("s14", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    T.append(seg("stop", 0.3 + d("s15") + 0.6, [("s15", 0.3)], cam=(DEMO, (1.1, 600, 475)), panel="stop"))
    T.append(seg("dose", 0.3 + d("s16") + 0.8, [("s16", 0.3)], cam=(WIDE, (1.03, 600, 475)), panel="dose"))
    # 다음 단계: 칸마다 따로 말하고, 트레이너 자세도 그 칸으로 바꿔 보여 준다(4칸은 넷까지 세며 앉기를 실제로)
    T.append(seg("next0", 0.3 + d("s17") + 0.5, [("s17", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, (line, arms) in enumerate((("s18", "two"), ("s19", "one"), ("s20", "crossed"))):
        T.append(seg(f"next{k + 1}", 0.3 + d(line) + 0.6, [(line, 0.3)], arms=arms,
                     cam=((1.12, 600, 500), (1.16, 600, 505)), panel="next", step=k))
    r4 = Rep(0.3 + d("s21") * 0.35, lower=5.9)
    T.append(seg("next4", max(0.3 + d("s21") + 0.5, r4.t3 + 0.6), [("s21", 0.3)], reps=[r4], arms="crossed",
                 cam=(DEMO, DEMO), panel="next", step=3, ncount=4))
    T.append(seg("next5", 0.3 + d("s22") + 0.4 + d("s23") + 1.2, [("s22", 0.3), ("s23", 0.3 + d("s22") + 0.4)],
                 cam=(DEMO, (1.05, 600, 472)), panel="next", step=None))
    t = 0.0
    for s in T:
        s["t0"] = t
        t += s["dur"]
    return T, t


TL, TOTAL = build_timeline()


def seg_at(t):
    for s in TL:
        if t < s["t0"] + s["dur"]:
            return s
    return TL[-1]


# ───────────────────────── 소리 · 말할 때 고개 ─────────────────────────

def read_wav(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def build_audio():
    sr = TTS.SR
    buf = np.zeros(int((TOTAL + 1) * sr), np.float32)
    for s in TL:
        for k, off in s["voice"]:
            a = read_wav(os.path.join(VOICE, f"{k}.wav"))
            i = int((s["t0"] + off) * sr)
            buf[i:i + len(a)] += a
    buf = buf[:int(TOTAL * sr)]
    buf = buf / (np.abs(buf).max() or 1) * 0.89
    return buf


_ENV = None


def speech_env():
    """30fps마다 목소리 크기(0~1, 부드럽게) — 말할 때 고개가 살짝 끄덕이게."""
    global _ENV
    if _ENV is None:
        buf = build_audio()
        hop = TTS.SR // FPS
        n = len(buf) // hop
        rms = np.sqrt((buf[:n * hop].reshape(n, hop) ** 2).mean(1))
        rms = np.clip(rms / (np.percentile(rms[rms > 0.01], 90) if (rms > 0.01).any() else 1), 0, 1)
        k = np.exp(-np.arange(-6, 7) ** 2 / 8.0)
        _ENV = np.convolve(rms, k / k.sum(), "same")
    return _ENV


def env_at(t):
    e = speech_env()
    return float(e[min(len(e) - 1, max(0, int(t * FPS)))])


# ───────────────────────── 자세(시각 → pose) ─────────────────────────
BODY = Body((ANKLE_X0, FLOOR0 - (1490 - 1425) * SCALE0), SCALE0)


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    m, phase, u, rep = None, None, 0.0, None
    for r in s["reps"]:
        out = r.m(lt)
        if out:
            m, phase, u = out
            rep = r
            break
    if m is None:
        m = SEAT_M if s["start"] == "seat" else STAND_M
        phase = "seat"
    pose = m_to_pose(m)
    # 살아 있는 몸: 아주 작은 흔들림(앉아 있을 때) + 숨
    sway = 0.35 * math.sin(2 * math.pi * t / 5.3) + 0.2 * math.sin(2 * math.pi * t / 2.9 + 1.3)
    pose["pelvis"] += sway * (1.0 if phase == "seat" else 0.4)
    near_rep = min(s["reps"], key=lambda r: min(abs(lt - r.t0), abs(lt - r.t3)), default=None)
    if near_rep is not None and near_rep.t0 - 0.8 < lt < near_rep.t3 + 0.7:
        pose["breath"] = near_rep.breath(lt)
    else:
        pose["breath"] = 0.45 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.2 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.6
        pose["spine"] += 0.5 * e
    pose["foot"] = 0.0
    pose.update(BODY.arms(pose, s["arms"], phase, u))
    return pose, dict(seg=s, lt=lt, phase=phase, u=u, rep=rep)


_TAIL = None


def tail_at(t):
    """포니테일: 처음부터 끝까지 한 번에 미리 계산(조각 렌더해도 똑같이 이어짐)."""
    global _TAIL
    if _TAIL is None:
        dt = 1 / 240
        n = int((TOTAL + 1) / dt)
        tail = M.Ponytail()
        _TAIL = np.zeros(n, np.float32)
        for i in range(n):
            p, _ = base_pose(i * dt)
            _TAIL[i] = tail.step(p["pelvis"] + p["spine"] + p["head"], dt)
    return float(_TAIL[min(len(_TAIL) - 1, max(0, int(round(t * 240))))])


def pose_at(t):
    p, info = base_pose(t)
    p["tail"] = tail_at(t)
    return p, info


# ───────────────────────── 그리기: 배경 · 의자 · 인물 ─────────────────────────
_F = {}


def F(path, size):
    k = (path, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(path, size)
    return _F[k]


_BG = {}


def background(cam):
    key = tuple(round(v, 3) for v in cam)
    if key in _BG:
        return _BG[key].copy()
    z = cam[0]
    s = SCALE0 * z
    floor_y = to_screen(cam, (0, FLOOR0))[1]
    ankle = to_screen(cam, BODY.ankle)
    seat_y, front_x, _ = M.seat_geometry(ankle, s)
    bg = ES.backdrop(W, H, floor_y - 40 * s)
    # 벽(의자 등 뒤): 옆에서 보면 세로 벽면 + 걸레받이. '벽에 붙인 의자'가 보이게
    wall_x = front_x - 360 * s - 34 * s
    wl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wl)
    if wall_x > 0:
        dw.rectangle([0, 0, wall_x, floor_y + 6 * s], fill=(236, 226, 204, 255))
        for i in range(int(26 * s) + 1):
            a = int(60 * (1 - i / (26 * s + 1)))
            dw.line([(wall_x + i, 0), (wall_x + i, floor_y)], fill=(120, 100, 70, a))
        dw.rectangle([0, floor_y - 40 * s, wall_x, floor_y + 6 * s], fill=(214, 200, 172, 255))
        dw.line([(wall_x, 0), (wall_x, floor_y + 6 * s)], fill=(200, 186, 160, 255), width=max(1, int(3 * s)))
    bg.alpha_composite(wl)
    bg.alpha_composite(ES.floor_shadow(W, H, ankle[0] - 120 * s, floor_y, 330 * s))
    bg.alpha_composite(ES.chair_layer(W, H, seat_y, front_x, floor_y, s))
    if len(_BG) > 64:
        _BG.clear()
    _BG[key] = bg
    return bg.copy()


def char_layer(t, cam, sub=5, shutter=0.5):
    """인물만 잘린 캔버스에 그린다(빠르게). 움직임이 크면 셔터 180° 모션 블러."""
    z = cam[0]
    s = SCALE0 * z
    A = to_screen(cam, BODY.ankle)
    x0, x1 = int(max(0, A[0] - 760 * s)), int(min(W, A[0] + 620 * s))
    y0, y1 = int(max(0, A[1] - 1500 * s)), int(min(H, A[1] + 130 * s))
    p0, _ = pose_at(t - shutter / FPS / 2)
    p1, _ = pose_at(t + shutter / FPS / 2)
    keys = ("pelvis", "spine", "thigh", "shank", "head", "tail")
    moving = max(abs(p0[k] - p1[k]) for k in keys)
    for side in ("near", "far"):
        if side in p0 and side in p1:
            moving = max(moving, abs(p0[side]["uarm"] - p1[side]["uarm"]), abs(p0[side]["farm"] - p1[side]["farm"]))
    n = 1 if moving < 0.35 else (3 if moving < 1.5 else sub)
    acc = None
    for k in range(n):
        tt = t + (shutter / FPS * (k / n - 0.5) if n > 1 else 0)
        pose, _ = pose_at(tt)
        c = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
        R.draw_side(c, pose, (A[0] - x0, A[1] - y0), s)
        acc = c if acc is None else acc + c
    return R.to_image(acc / n), (x0, y0)


def points_screen(pose, cam):
    p = R.side_points(pose, BODY.ankle, SCALE0)
    return {k: to_screen(cam, v) for k, v in p.items() if not k.startswith("_")}


# ───────────────────────── 화면 글 · 화살표 ─────────────────────────
PANEL = (1090, 50, 1860, 805)


def geo(cam):
    s = SCALE0 * cam[0]
    A = to_screen(cam, BODY.ankle)
    seat_y, front_x, _ = M.seat_geometry(A, s)
    return dict(s=s, A=A, floor=to_screen(cam, (0, FLOOR0))[1], seat_y=seat_y, front_x=front_x,
                wall_x=front_x - 394 * s)


def fade(lt, at, d=0.3):
    return smooth01((lt - at) / d)


def rgba(c, a):
    return tuple(c[:3]) + (int(255 * max(0.0, min(1.0, a))),)


def pill(d, xy, text, font, fg=WHITE, bg=GREEN, a=1.0, anchor="mm", pad=(26, 14)):
    w = font.getlength(text)
    h = font.size
    x, y = xy
    if anchor == "lm":
        x += w / 2 + pad[0]
    elif anchor == "rm":
        x -= w / 2 + pad[0]
    box = [x - w / 2 - pad[0], y - h / 2 - pad[1], x + w / 2 + pad[0], y + h / 2 + pad[1] + 4]
    d.rounded_rectangle(box, int(h / 2 + pad[1]), fill=rgba(bg, a))
    d.text((x, y + 2), text, font=font, fill=rgba(fg, a), anchor="mm")
    return box


def leader(d, frm, to, a=1.0, color=GREEN, w=5):
    d.line([frm, to], fill=rgba(color, a), width=w)
    r = 9
    d.ellipse([to[0] - r, to[1] - r, to[0] + r, to[1] + r], fill=rgba(YELLOW, a), outline=rgba(color, a), width=4)


def arrow(d, p0, p1, a=1.0, color=YELLOW, w=14, head=34, outline=INK):
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    base = (p1[0] - head * math.cos(ang), p1[1] - head * math.sin(ang))
    l = (base[0] + head * 0.6 * math.cos(ang + math.pi / 2), base[1] + head * 0.6 * math.sin(ang + math.pi / 2))
    r = (base[0] - head * 0.6 * math.cos(ang + math.pi / 2), base[1] - head * 0.6 * math.sin(ang + math.pi / 2))
    d.line([p0, base], fill=rgba(outline, a), width=w + 6)
    d.polygon([p1, l, r], fill=rgba(outline, a))
    d.line([p0, base], fill=rgba(color, a), width=w)
    sh = 0.72
    c = (base[0] * (1 - 0.2) + p1[0] * 0.2, base[1] * 0.8 + p1[1] * 0.2)
    d.polygon([(c[0] + (p1[0] - c[0]) * sh, c[1] + (p1[1] - c[1]) * sh),
               (c[0] + (l[0] - c[0]) * sh, c[1] + (l[1] - c[1]) * sh),
               (c[0] + (r[0] - c[0]) * sh, c[1] + (r[1] - c[1]) * sh)], fill=rgba(color, a))


def curved_arrow(d, center, rad, a0, a1, a=1.0, color=YELLOW):
    pts = [(center[0] + rad * math.cos(math.radians(t)), center[1] + rad * math.sin(math.radians(t)))
           for t in np.linspace(a0, a1, 24)]
    d.line(pts[:-2], fill=rgba(INK, a), width=20, joint="curve")
    d.line(pts[:-2], fill=rgba(color, a), width=13, joint="curve")
    arrow(d, pts[-4], pts[-1], a, color, w=13, head=34)


def panel_box(d, outline=GREEN, a=1.0):
    x0, y0, x1, y1 = PANEL
    d.rounded_rectangle([x0 + 6, y0 + 10, x1 + 6, y1 + 10], 34, fill=rgba((0, 0, 0), 0.06 * a))
    d.rounded_rectangle(PANEL, 34, fill=rgba(WHITE, 0.96 * a), outline=rgba(outline, a), width=6)


def panel_title(d, text, color=GREEN, a=1.0):
    x0, y0, x1, _ = PANEL
    d.rounded_rectangle([x0, y0, x1, y0 + 120], 34, fill=rgba(color, a))
    d.rectangle([x0, y0 + 60, x1, y0 + 120], fill=rgba(color, a))
    d.text(((x0 + x1) / 2, y0 + 62), text, font=F(BHS, 64), fill=rgba(YELLOW, a), anchor="mm")


def key_time(line, word, seg):
    """대사 안에서 word가 나오는 대략의 시각(글자 비율) — 화면 글을 말과 같이 띄운다."""
    for k, off in seg["voice"]:
        if k == line:
            txt = LINES[k]
            i = max(0, txt.find(word))
            return off + dur_of(k) * i / max(1, len(txt))
    return 0.0


def check_list(d, items, lt, y0=225, gap=100, done_color=GREEN):
    x0 = PANEL[0] + 44
    for i, (txt, at) in enumerate(items):
        a = fade(lt, at)
        if a <= 0:
            continue
        y = y0 + i * gap
        d.ellipse([x0, y - 30, x0 + 60, y + 30], fill=rgba(done_color, a))
        d.text((x0 + 30, y + 1), str(i + 1), font=F(BHS, 44), fill=rgba(YELLOW, a), anchor="mm")
        d.text((x0 + 86, y), txt, font=F(PX, 50), fill=rgba(INK, a), anchor="lm")


def feet_topview(d, cx, cy, a):
    """발 어깨너비(위에서 본 모양) — 글자 카드용 단순 기호."""
    for sx in (-1, 1):
        x = cx + sx * 95
        d.rounded_rectangle([x - 30, cy - 55, x + 30, cy + 50], 30, fill=rgba((60, 60, 60), a))
        d.ellipse([x - 27, cy - 72, x + 27, cy - 32], fill=rgba((60, 60, 60), a))
    by = cy - 100
    d.line([(cx - 190, by), (cx + 190, by)], fill=rgba(GREEN, a), width=8)
    for sx in (-1, 1):
        d.line([(cx + sx * 190, by - 18), (cx + sx * 190, by + 18)], fill=rgba(GREEN, a), width=8)
    d.text((cx, by - 30), "어깨너비 (위에서 본 발)", font=F(PX, 34), fill=rgba(GREEN, a), anchor="mm")


STEPS = ["두 손으로 허벅지 짚기", "한 손만 짚기", "팔짱 끼고 손 없이", "팔짱 + 앉을 때 넷까지"]
FAULTS = [("털썩 앉기", "털썩"), ("반동 주기", "반동"), ("숨 참기", "숨을"), ("무릎이 안으로 모이기", "무릎이")]
STOPS = [("가슴이 아프거나 답답할 때", "가슴이"), ("어지러울 때", "어지러울"), ("관절이 콕콕 찌르듯 아플 때", "관절이")]


def rep_count(seg, lt):
    """일어선 순간 숫자가 올라간다."""
    return sum(1 for r in seg["reps"] if lt >= r.t1 - 0.1)


def draw_panel(d, seg, lt, info, pts):
    name, p = seg["name"], seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "운동 2", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "의자 앉았다", font=F(BHS, 96), fill=rgba(INK, a), anchor="mm")
        d.text((cx, 445), "일어나기", font=F(BHS, 96), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time("s01", "일어서는", seg))
        d.text((cx, 590), "일어서는 힘", font=F(PX, 56), fill=rgba(GREEN, b), anchor="mm")
        c = fade(lt, key_time("s01", "다리와", seg))
        d.text((cx, 680), "다리 · 엉덩이 힘", font=F(PX, 56), fill=rgba(GREEN, c), anchor="mm")
    elif p in ("chair", "feet"):
        panel_box(d)
        panel_title(d, "준비")
        items = [("바퀴 없는 의자", key_time("s02", "바퀴", seg) if p == "chair" else -1),
                 ("벽에 붙이기", key_time("s02", "벽에", seg) if p == "chair" else -1)]
        if p == "feet":
            items += [("의자 앞쪽에 걸터앉기", key_time("s03", "의자", seg)),
                      ("발은 어깨너비, 발바닥 꾹", key_time("s03", "발은", seg))]
            feet_topview(d, cx, 718, fade(lt, key_time("s03", "어깨너비", seg)))
        check_list(d, items, lt)
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0
        if p == "demo":
            act = 1 if lt < key_time("s06", "둘", seg) else 2
        for i, (big, small, at) in enumerate([
                ("바닥을 밀어내듯", "일어나기 · 숨은 '후'", 0.0 if p == "demo" else key_time("s04", "두 개", seg) + 0.4),
                ("앉을 땐 셋", "천천히 · 엉덩이 뒤로", 0.0 if p == "demo" else key_time("s04", "두 개", seg) + 0.9)]):
            a = fade(lt, at)
            y = 250 + i * 270
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 90, PANEL[2] - 40, y + 130], 30,
                                fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 18), f"{i + 1}", font=F(BHS, 110), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 170, y - 22), big, font=F(BHS, 72), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 172, y + 68), small, font=F(PX, 44), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time("s04", "보여", seg))
            d.text((cx, 750), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
    elif p == "ok":
        panel_box(d)
        d.text((cx, 330), "처음엔", font=F(BHS, 90), fill=GREEN, anchor="mm")
        d.text((cx, 450), "어색해도 괜찮아요", font=F(BHS, 80), fill=INK, anchor="mm")
        a = fade(lt, key_time("s07", "몇 번", seg))
        d.text((cx, 620), "몇 번 하면", font=F(PX, 54), fill=rgba((80, 80, 80), a), anchor="mm")
        d.text((cx, 700), "몸이 알아서 해요", font=F(PX, 54), fill=rgba((80, 80, 80), a), anchor="mm")
    elif p in ("ladder", "next"):
        panel_box(d)
        panel_title(d, "쉬운 단계부터" if p == "ladder" else "다음 단계")
        act = seg["step"]
        for i, txt in enumerate(STEPS):
            y = 228 + i * 122
            a = 1.0 if p == "ladder" or seg["name"] != "next0" else fade(lt, 0.3 + 0.35 * i)
            on = act == i
            done = act is not None and i < act
            future = p == "ladder" and i > act
            fill = GREEN if on else (LGREEN if done or (p == "next" and act is None) else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 52, PANEL[2] - 36, y + 52], 26, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}", font=F(BHS, 66), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 50), fill=rgba(WHITE if on else (GRAY if future else INK), a), anchor="lm")
        if p == "ladder" and act == 2:
            d.text((cx, 740), "손이 줄면 실력이 늘어요", font=F(PX, 46), fill=GREEN, anchor="mm")
        if seg["name"] == "next5":
            a = fade(lt, key_time("s22", "열 번", seg))
            d.rounded_rectangle([PANEL[0] + 36, 650, PANEL[2] - 36, 790], 26, fill=rgba(YELLOW, a))
            d.text((cx, 692), "10번이 3일 연속 쉬우면 → 한 칸 위로", font=F(PX, 42), fill=rgba(INK, a), anchor="mm")
            b2 = fade(lt, key_time("s23", "올라간", seg))
            d.text((cx, 748), "올라간 날은 할 수 있는 만큼부터", font=F(PX, 38), fill=rgba((90, 70, 0), b2), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 250), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("s11", "다섯", seg))
        d.text((cx, 470), "5번", font=F(BHS, 240), fill=rgba(RED, a), anchor="mm")
        b = fade(lt, key_time("s11", "편한", seg))
        d.text((cx, 690), "편한 단계로", font=F(PX, 56), fill=rgba(INK, b), anchor="mm")
    elif p == "count":
        panel_box(d)
        n = rep_count(seg, lt)
        d.text((cx, 145), "같이 해요", font=F(BHS, 64), fill=GREEN, anchor="mm")
        r = info["rep"]
        bump = 0.0
        for rr in seg["reps"]:
            if 0 <= lt - (rr.t1 - 0.1) < 0.35:
                bump = math.sin(math.pi * (lt - (rr.t1 - 0.1)) / 0.35)
        f = F(BHS, int(250 * (1 + 0.12 * bump)))
        d.text((cx - 60, 380), str(n), font=f, fill=RED if n else (210, 210, 210), anchor="mm")
        d.text((cx + 110, 420), "/ 5", font=F(BHS, 90), fill=INK, anchor="mm")
        ph = info["phase"]
        up_on, down_on = ph == "rise", ph == "lower"
        d.rounded_rectangle([PANEL[0] + 40, 560, PANEL[2] - 40, 650], 26, fill=GREEN if up_on else (243, 243, 243))
        d.text((cx, 605), "올릴 땐 하나", font=F(BHS, 56), fill=YELLOW if up_on else GRAY, anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 780], 26, fill=GREEN if down_on else (243, 243, 243))
        d.text((PANEL[0] + 80, 725), "내릴 땐 셋", font=F(BHS, 56), fill=YELLOW if down_on else GRAY, anchor="lm")
        k = min(3, int(info["u"] / TOUCH_F * 3) + 1) if down_on else 0
        for i in range(3):
            x = PANEL[2] - 220 + i * 66
            on = i < k
            d.ellipse([x - 24, 701, x + 24, 749], fill=YELLOW if on else ((255, 255, 255) if down_on else (220, 220, 220)))
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("s13", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("s13", "앉을", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "앉을 때", font=F(BHS, 96), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "천천히", font=F(BHS, 110), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 천천히 다시")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("s14", w, seg))
            y = 250 + i * 125
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 54), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("s14", "속도를", seg))
        d.text((cx, 750), "→ 속도를 늦춰서 다시", font=F(PX, 48), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 멈추세요", color=RED)
        for i, (txt, w) in enumerate(STOPS):
            a = fade(lt, key_time("s15", w, seg))
            y = 260 + i * 120
            d.text((PANEL[0] + 60, y), "•", font=F(BHS, 60), fill=rgba(RED, a), anchor="lm")
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 50), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("s15", "앉아서", seg))
        pill(d, (cx, 640), "멈추고 앉아서 쉬기", F(BHS, 56), fg=WHITE, bg=GREEN, a=a)
        b = fade(lt, key_time("s15", "계속되면", seg))
        d.text((cx, 735), "계속되면 꼭 병원에", font=F(PX, 50), fill=rgba(RED, b), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "벽에 붙인 의자 · 아프면 멈춤", "s16", "횟수"),
                ("얼마나", "할 만큼 → 10번 · 주 3일 이상", "s16", "횟수"),
                ("습관으로", "드라마 광고 시간마다", "s16", "드라마")]
        for i, (head, body, line, w) in enumerate(rows):
            at = 0.2 if i == 0 else key_time(line, w if i == 2 else "열 번", seg)
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 275, y + 83), body, font=F(PX, 38), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, 1.5)
        d.text((cx, 730), "다음 단계는 →", font=F(BHS, 54), fill=rgba(GREEN, a), anchor="mm")


def draw_scene_marks(d, seg, lt, info, pose, cam):
    """인물·의자 위 표시: 이름표, 화살표, '후~', 셋 세기."""
    g = geo(cam)
    pts = points_screen(pose, cam)
    p = seg["panel"]
    s = g["s"]
    if p == "chair":
        a = fade(lt, key_time("s02", "바퀴", seg))
        leg = (g["front_x"] - 16 * s, g["floor"] - 60 * s)
        leader(d, (leg[0] + 150, leg[1] - 120), leg, a)
        pill(d, (leg[0] + 150, leg[1] - 120), "바퀴 없는 의자", F(PX, 40), a=a, anchor="lm")
        b = fade(lt, key_time("s02", "벽에", seg))
        if g["wall_x"] > 40:
            wt = (g["wall_x"] - 6, g["seat_y"] - 160 * s)
            arrow(d, (wt[0] + 230, wt[1]), (wt[0] + 20, wt[1]), b)
            pill(d, (wt[0] + 250, wt[1]), "벽에 붙이기", F(PX, 40), a=b, anchor="lm")
    if p == "feet":
        a = fade(lt, key_time("s03", "의자", seg))
        hp = (g["front_x"] - 40 * s, g["seat_y"] + 6)
        leader(d, (hp[0] + 360, hp[1] - 150), hp, a)
        pill(d, (hp[0] + 360, hp[1] - 150), "앞쪽에 걸터앉기", F(PX, 44), a=a, anchor="lm")
        b = fade(lt, key_time("s03", "발바닥", seg))
        ft = (g["A"][0] + 60 * s, g["floor"] - 6)
        arrow(d, (ft[0], ft[1] - 210), (ft[0], ft[1] - 40), b)
        pill(d, (ft[0] + 60, ft[1] - 170), "발바닥 꾹", F(PX, 44), a=b, anchor="lm")
    if p in ("demo", "count", "next") and info["rep"] is not None:
        r, ph, u = info["rep"], info["phase"], info["u"]
        if ph == "rise":
            a = min(smooth01(u / 0.15), 1 - smooth01((u - 0.85) / 0.15))
            ft = (g["A"][0] + 60 * s, g["floor"] - 10)
            if p == "demo":
                arrow(d, (ft[0] + 10, ft[1] - 200), (ft[0] + 10, ft[1] - 30), a)
                pill(d, (ft[0] + 60, ft[1] - 160), "바닥을 밀어내듯", F(PX, 44), a=a, anchor="lm")
            n = pts["N"]
            bx, by = n[0] + 150 * s * 2.0, n[1] - 40
            d.rounded_rectangle([bx - 10, by - 40, bx + 150, by + 40], 40, fill=rgba(WHITE, 0.92 * a),
                                outline=rgba(GREEN, a), width=4)
            d.text((bx + 70, by + 2), "후~", font=F(BHS, 52), fill=rgba(GREEN, a), anchor="mm")
        if ph == "lower":
            a = min(smooth01(u / 0.08), 1 - smooth01((u - 0.94) / 0.06))
            hp = pts["H"]
            if p == "demo":
                curved_arrow(d, (hp[0] + 10, hp[1] - 10), 120 * s * 2, 200, 120, a)
                pill(d, (hp[0] - 120 * s * 2 - 40, hp[1] - 180 * s * 2), "엉덩이 뒤로", F(PX, 44), a=a, anchor="rm")
            nc = seg.get("ncount", 3)
            k = min(nc, int(u / TOUCH_F * nc) + 1)
            words = ["하나", "둘", "셋", "넷"][:nc]
            x0 = g["A"][0] + 360 * s
            y0 = g["floor"] - 1150 * s
            x0 = min(x0, PANEL[0] - 70 - (nc - 1) * 112)
            for i in range(nc):
                on = i < k
                x = x0 + i * 112
                col = YELLOW if on else (235, 235, 235)
                d.ellipse([x - 50, y0 - 50, x + 50, y0 + 50], fill=rgba(col, a), outline=rgba(GREEN if on else (210, 210, 210), a), width=6)
                d.text((x, y0 + 2), words[i], font=F(BHS, 40), fill=rgba(INK if on else GRAY, a), anchor="mm")


# ───────────────────────── 자막 · 안전 띠 ─────────────────────────

def wrap_tokens(text, font, maxw):
    toks, hl = [], False
    for part in __import__("re").split(r"(【|】)", text):
        if part == "【":
            hl = True
        elif part == "】":
            hl = False
        else:
            toks += [(w, hl) for w in part.split(" ") if w]
    rows, cur, cw = [], [], 0
    sp = font.getlength(" ")
    for w, h_ in toks:
        lw = font.getlength(w)
        if cur and cw + sp + lw > maxw:
            rows.append(cur)
            cur, cw = [], 0
        cur.append((w, h_))
        cw += (sp if len(cur) > 1 else 0) + lw
    if cur:
        rows.append(cur)
    return rows


def draw_sub(d, seg, lt):
    f = F(PX, 62)
    for k, off in seg["voice"]:
        if k.startswith("c") and k != "c0" and k != "c_slow":
            continue
        dd = dur_of(k)
        if not (off - 0.05 <= lt <= off + dd + 0.3):
            continue
        rows = wrap_tokens(SUBTEXT.get(k, LINES[k]), f, 1700)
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


def overlay(im, t):
    seg = seg_at(t)
    lt = t - seg["t0"]
    pose, info = pose_at(t)
    cam = cam_at(seg, lt)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_scene_marks(d, seg, lt, info, pose, cam)
    draw_panel(d, seg, lt, info, None)
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im


def frame(t):
    seg = seg_at(t)
    cam = cam_at(seg, t - seg["t0"])
    im = background(cam)
    c, xy = char_layer(t, cam)
    im.alpha_composite(c, xy)
    return overlay(im, t).convert("RGB")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def tempo_check():
    """앉기 빠르기: 엉덩이가 내려가는 시간(10% → 의자) ≥ 1.5초, 닿기 직전 속도/최고 속도 ≤ 0.5 (motion.reference 규칙)."""
    rows = []
    for s in TL:
        for k, r in enumerate(s["reps"]):
            ts = np.arange(r.t2 - 0.2, r.t3 + 0.3, 1 / 120)
            hy = []
            for t in ts:
                out = r.m(t)
                m = out[0] if out else SEAT_M
                p = R.side_points(dict(m_to_pose(m), near={"uarm": 0, "farm": 0}), BODY.ankle, SCALE0)
                hy.append(p["H"][1])
            hy = np.array(hy)
            top, bot = hy.min(), hy.max()
            frac = (hy - top) / (bot - top)
            i0 = int(np.argmax(frac > 0.10))
            i1 = int(np.argmax(frac > 0.98))
            v = np.abs(np.gradient(hy, ts))
            last = v[max(0, i1 - 18):i1 + 1].mean()
            rows.append((s["name"], k + 1, round(ts[i1] - ts[i0], 2), round(last / v.max(), 2)))
    return rows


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
    out = out or os.path.join(OUT, "h001_sts_lesson.mp4")
    build = os.path.join(OUT, "_build_sts")
    os.makedirs(build, exist_ok=True)
    tail_at(0)
    speech_env()
    f0, f1 = int(t0 * FPS), int((t1 or TOTAL) * FPS)
    workers = int(os.environ.get("WORKERS", "4"))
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
    print(f"{out}  {TOTAL:.1f}초  렌더 {time.time() - t_start:.0f}초")


def export_long():
    """H001 롱폼(h001_fall.py)의 77번 자리에 넣기: 영상 소리를 line_77.wav로, 길이·영상 경로를 timing.json에."""
    vid = os.path.join(OUT, "h001_sts_lesson.mp4")
    vdir = os.path.join(HERE, "assets", "voice", "h001")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-vn", "-ac", "1", "-ar", str(TTS.SR),
                    os.path.join(vdir, "line_77.wav")], check=True)
    mp = os.path.join(vdir, "timing.json")
    meta = json.load(open(mp, encoding="utf-8"))
    for k in ("78", "79", "79-1", "80", "81", "82", "83", "84", "86-1"):
        meta.pop(k, None)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "csv=p=0", vid]).decode())
    meta["77"] = {"dur": round(d, 3), "text": "〔따라하기 수업판 영상〕 [F6][F11]", "video": "output/h001_sts_lesson.mp4"}
    json.dump(meta, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("77", meta["77"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "tts":
        make_tts(set(sys.argv[2:]) or None)
    elif cmd == "still":
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_sts_still.png"))
    elif cmd == "check":
        for r in tempo_check():
            print(r)
    elif cmd == "render":
        render()
    elif cmd == "export_long":
        export_long()
