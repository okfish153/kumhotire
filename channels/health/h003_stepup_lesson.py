"""H003 B6 따라하기 2 — 계단 한 칸 오르내리기 수업 (트레이너 수업형, 1080p 30fps).

H001·H002·H003 수업판과 같은 틀(화면 틀·자막·렌더는 h003_squat_lesson.py와 같음, 그 파일은 안 고침):
  ① 소개 → ② 일하는 근육(오를 때 큰볼기근·넙다리네갈래근·종아리 / 내려올 때 넙다리네갈래근 브레이크) → ③ 준비(난간·벽 옆)
  → ④ 순서(오른발 올리고 → 왼발 모으고 → 오른발부터 내려오고 → 왼발 모으기) → ⑤ 박자(올라갈 땐 하나, 내려올 땐 셋)
  → ⑥ 같이 오른발부터 다섯 번 → 발 바꿔 왼발부터 다섯 번 → ⑦ 칭찬 + 딱 하나 → ⑧ 흔한 실수 → ⑨ 멈춤 신호 → ⑩ 세 칸 → ⑪ 단계 + 기준
근거: 대본 docs/h003_stairs_script.md 73번 수업판 메모, 근거 카드 C9(NHS Balance exercises: Step-up — 난간이 있거나 벽 옆의 계단,
      오른발 올리고 왼발 모으고 내려와 처음 자리로, 천천히 조절하며, 다리마다 5번까지), C2·C10(주 2일 이상, 천천히 늘리기),
      C6(Kutzner 2010: 내려갈 때 무릎 힘이 가장 큼 → 내려올 땐 더 천천히), 채널 박자 '내릴 땐 셋'
근육: KB 노인운동 1부 근육표, 운동처방 3부 18-4(오를 땐 짧아지며, 내려올 땐 늘어나며 버팀). 그림 OpenStax 1105(CC BY 4.0, 한국어 라벨판)
몸: 옆모습 리그. 발목 두 개를 따로 움직이고(계단 위·바닥), 엉덩관절 길을 정해 두 다리 IK. 뒤에 있는 발은 다리가 다 펴지면
    뒤꿈치가 들림. 먼 손(왼손)은 벽 쪽 경사 난간을 잡고 몸과 함께 미끄러짐, 가까운 손은 자연스럽게 내림.

python3 h003_stepup_lesson.py tts / still 30 / check / render  → output/h003_stepup_lesson.mp4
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
import exercise_scene as ES  # noqa: E402
import h001_sts_lesson as L  # noqa: E402
import h001_tandem_lesson as T  # noqa: E402
import h001_tts as TTS  # noqa: E402
import h003_squat_lesson as Q  # noqa: E402
import trainer_motion as M  # noqa: E402
import trainer_rig as R  # noqa: E402

W, H, FPS = L.W, L.H, L.FPS
CREAM, GREEN, YELLOW, INK, RED = L.CREAM, L.GREEN, L.YELLOW, L.INK, L.RED
LGREEN, WHITE, GRAY = L.LGREEN, L.WHITE, L.GRAY
BHS, PX, PB = L.BHS, L.PX, L.PB
F, fade, rgba, pill, leader = L.F, L.fade, L.rgba, L.pill, L.leader
panel_box, panel_title, smooth01, PANEL = L.panel_box, L.panel_title, L.smooth01, L.PANEL
VOICE = os.path.join(HERE, "assets", "voice", "h003_stepup")
COUNT_SRC = os.path.join(HERE, "assets", "voice", "h001_tandem")
OUT = os.path.join(HERE, "output")
SAFETY = "난간이 있는 계단이나 벽 옆에서 · 무릎이 아프거나 가슴이 답답하거나 어지러우면 멈추세요"

LINES = {
    "s01": "두 번째는 계단 한 칸 오르내리기입니다. 현관 턱이나, 계단 맨 아래 한 칸이면 충분해요.",
    "s02": "오를 때는 엉덩이 큰 근육과 허벅지 앞 근육이 몸을 밀어 올리고, 마지막에 종아리가 거들어요.",
    "s03": "내려올 때는 허벅지 앞 근육이 브레이크를 잡습니다. 그래서 내려올 땐 더 천천히요.",
    "s04": "준비할게요. 난간이 있는 계단이나 벽 옆에서, 난간을 잡고 서세요.",
    "s05": "제가 먼저 보여 드릴게요. 순서는 이렇습니다.",
    "s06": "오른발 올리고, 왼발 모으고. 오른발부터 내려오고, 왼발 모으고.",
    "s07": "올라갈 땐 하나, 내려올 땐 하나, 둘, 셋. 천천히, 조절하면서요.",
    "s08": "계단을 두 칸씩 성큼성큼 오르시던 분, 오늘은 참아 주세요. 한 칸이면 됩니다.",
    "s09": "이제 같이 해 볼게요. 오른발부터 다섯 번.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.", "c4": "넷.", "c5": "다섯.",
    "s10": "발 바꿔서, 왼발부터 다섯 번.",
    "s11": "잘하셨어요. 딱 하나만 기억하세요. 내려올 땐, 천천히.",
    "s12": "발뒤꿈치가 계단 밖으로 나가거나, 몸을 던지듯 오르거나, 털썩 내려오고 있다면, 잠깐 멈추고 천천히 다시 하세요.",
    "s13": "무릎이 찌르듯 아프거나, 가슴이 답답하거나, 어지러우면 바로 멈추고 쉬세요. 계속되면 병원과 상의하시고요.",
    "s14": "다리마다 다섯 번까지, 일주일에 이틀 이상. 집에 들어오는 길에, 계단 맨 아래 칸에서 하시면 됩니다.",
    "s15": "단계는 이렇게 올라갑니다.",
    "s16": "일 단계. 두 손으로 난간 잡고 천천히.",
    "s17": "이 단계. 한 손으로 난간 잡고, 다리마다 다섯 번.",
    "s18": "삼 단계. 아파트 한 층을 난간 잡고 올라가기. 내려올 땐 엘리베이터도 괜찮아요.",
    "s19": "지금 단계가 사흘 연속 편하시면, 그때 한 칸만 올라가세요.",
}
SUBTEXT = {"s02": "오를 때는 【엉덩이 큰 근육과 허벅지 앞 근육이】 몸을 밀어 올리고, 마지막에 【종아리가】 거들어요.",
           "s03": "내려올 때는 【허벅지 앞 근육이 브레이크를】 잡습니다. 그래서 내려올 땐 더 천천히요.",
           "s06": "【오른발 올리고, 왼발 모으고. 오른발부터 내려오고, 왼발 모으고.】",
           "s07": "【올라갈 땐 하나, 내려올 땐 하나, 둘, 셋.】 천천히, 조절하면서요.",
           "s11": "잘하셨어요. 딱 하나만 기억하세요. 【내려올 땐, 천천히.】"}
COPIED = ("c1", "c2", "c3", "c4", "c5")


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


# ───────────────────────── 무대 ─────────────────────────
S0, FLOOR0, X0, AY, FL = T.S0, T.FLOOR0, T.X0, T.AY, T.FL
LA1, LA2, LS, LT = T.LA1, T.LA2, T.LS, T.LT
STAND = T.STAND
HIP_DX0 = T.HIP_DX0
LEG = LS + LT
CM = 1430 * S0 / 165.0                 # 화면 px / cm (키 165cm 기준)
STEP_H = 17 * CM                       # 계단 한 칸 높이 17cm
STEP_X0 = X0 + FL * 1.02 + 6           # 계단 앞면(발끝 바로 앞)
STEP_D = 30 * CM                       # 디딤판 깊이 30cm
ASX = STEP_X0 + 7 * CM                 # 계단 위 발목 자리(뒤꿈치까지 디딤판 위)
FAR_DX = -6 * S0                       # 건너편 발은 조금 뒤(겹쳐 보이지 않게)
RAIL_H = 88 * CM                       # 난간 높이(디딤 모서리 기준)
REACH = LEG * 0.9975


def rail_y(x):
    """벽 쪽 경사 난간: 바닥 쪽은 바닥에서 88cm, 계단 위로 올라가면 같은 높이만큼 올라감."""
    k = min(1.0, max(0.0, (x - (STEP_X0 - 40 * CM)) / (80 * CM)))
    return FLOOR0 - RAIL_H - STEP_H * smooth01(k)


# 한 번 오르내리기 시간표(초)
P_LIFT, P_PUSH, P_BRING, P_TOP, P_DOWN1, P_DOWN2, P_REST = 0.9, 1.1, 0.8, 0.5, 1.7, 1.1, 0.5
REP_D = P_LIFT + P_PUSH + P_BRING + P_TOP + P_DOWN1 + P_DOWN2 + P_REST

WIDE = (1.0, 700.0, 470.0)
DEMO = (1.06, 700.0, 460.0)
LOW = (1.08, 705.0, 480.0)
CLOSE = (1.18, 690.0, 455.0)


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step)
    s.update(kw)
    return s


def build_timeline():
    d = dur_of
    TL_ = []
    ev = dict(reps=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        TL_.append(s)
        t += s["dur"]
        return s

    def rep(at, lead):
        ev["reps"].append((at, lead))

    add(seg("intro", 0.5 + d("s01") + 0.6, [("s01", 0.5)], cam=(WIDE, (1.03, 700, 462)), panel="intro"))
    s = add(seg("muscle", 0.3 + d("s02") + 0.4 + d("s03") + 0.8, [("s02", 0.3), ("s03", 0.3 + d("s02") + 0.4)],
                cam=(DEMO, DEMO), panel="muscle", mus_split=0.3 + d("s02") + 0.2))
    rep(s["t0"] + 0.6, "near")
    rep(s["t0"] + 0.3 + d("s02") + 0.4, "near")
    add(seg("prep", 0.3 + d("s04") + 0.6, [("s04", 0.3)], cam=((1.03, 700, 462), (1.06, 715, 470)), panel="prep"))
    add(seg("points", 0.3 + d("s05") + 0.5, [("s05", 0.3)], cam=(WIDE, DEMO), panel="order"))
    s = add(seg("order", max(0.3 + d("s06") + 0.6, REP_D + 0.8), [("s06", 0.3)], cam=(DEMO, DEMO), panel="order"))
    rep(s["t0"] + 0.35, "near")
    s = add(seg("tempo", max(0.3 + d("s07") + 0.6, REP_D + 0.6), [("s07", 0.3)], cam=(DEMO, (1.1, 705, 468)), panel="tempo"))
    rep(s["t0"] + 0.3, "near")
    add(seg("joke", 0.3 + d("s08") + 0.6, [("s08", 0.3)], cam=(DEMO, DEMO), panel="joke"))
    add(seg("invite", 0.3 + d("s09") + 0.5, [("s09", 0.3)], cam=(LOW, CLOSE), panel="invite"))

    def count_seg(name, pre, lead, label):
        go = pre
        voice = []
        for i in range(5):
            top = go + i * REP_D + P_LIFT + P_PUSH + P_BRING - 0.2
            voice.append((f"c{i + 1}", top))
        sg = seg(name, go + 5 * REP_D + 0.3, voice, cam=(WIDE, (1.04, 700, 466)), panel="count", go=go, lead=lead, label=label)
        return sg

    s = add(count_seg("count1", 0.4, "near", "오른발부터"))
    for i in range(5):
        rep(s["t0"] + s["go"] + i * REP_D, "near")
    s = add(count_seg("count2", 0.3 + d("s10") + 0.4, "far", "왼발부터"))
    s["voice"].insert(0, ("s10", 0.3))
    for i in range(5):
        rep(s["t0"] + s["go"] + i * REP_D, "far")
    add(seg("praise", 0.3 + d("s11") + 0.6, [("s11", 0.3)], cam=(CLOSE, (1.24, 690, 465)), panel="praise"))
    add(seg("faults", 0.3 + d("s12") + 0.6, [("s12", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    add(seg("stop", 0.3 + d("s13") + 0.6, [("s13", 0.3)], cam=(DEMO, (1.1, 700, 465)), panel="stop"))
    add(seg("dose", 0.3 + d("s14") + 0.8, [("s14", 0.3)], cam=(WIDE, (1.03, 700, 465)), panel="dose"))
    add(seg("next0", 0.3 + d("s15") + 0.5, [("s15", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, line in enumerate(("s16", "s17", "s18")):
        s = add(seg(f"next{k + 1}", max(0.3 + d(line) + 0.7, REP_D + 0.5 if k == 1 else 0), [(line, 0.3)],
                    cam=(LOW, (1.1, 705, 480)), panel="next", step=k))
        if k == 1:
            rep(s["t0"] + 0.4, "near")
    add(seg("next4", 0.3 + d("s19") + 1.4, [("s19", 0.3)], cam=(DEMO, (1.05, 700, 462)), panel="next", step=None))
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


# ───────────────────────── 시각 → 발·엉덩이 ─────────────────────────

def lerp(a, b, k):
    return a + (b - a) * k


def arc(p0, p1, k, clear):
    """발목 길. 올라갈 때: 먼저 들고(위) → 앞으로 → 내려놓기. 내려갈 때: 먼저 뒤로(모서리를 벗어나고) → 내려놓기."""
    up = p1[1] < p0[1] - 1
    down = p1[1] > p0[1] + 1
    if up:
        ky = smooth01(min(1.0, k / 0.55))
        kx = smooth01(max(0.0, (k - 0.18) / 0.82))
        bump = clear * math.sin(math.pi * min(1.0, k / 0.9)) if k < 0.9 else 0.0
    elif down:
        kx = smooth01(min(1.0, k / 0.6))
        ky = smooth01(max(0.0, (k - 0.35) / 0.65))
        bump = clear * math.sin(math.pi * min(1.0, k / 0.5)) if k < 0.5 else 0.0
    else:
        kx = ky = smooth01(k)
        bump = clear * math.sin(math.pi * k)
    return (lerp(p0[0], p1[0], kx), lerp(p0[1], p1[1], ky) - bump)


SOLE = 7.5 * CM          # 발목 ↔ 밑창 높이


def hip_over(ax, ay, lean_dx=0.0):
    return (ax + HIP_DX0 + lean_dx, ay - math.sqrt(max(1.0, REACH ** 2 - (HIP_DX0 + lean_dx) ** 2)))


FLOOR_N, FLOOR_F = (X0, AY), (X0 + FAR_DX, AY)
STEP_N, STEP_F = (ASX, AY - STEP_H), (ASX + FAR_DX, AY - STEP_H)
H_FLOOR = hip_over(X0, AY)
H_STEP = hip_over(ASX, AY - STEP_H)


def mid_hip():
    """내려오는 중간: 앞발은 바닥, 뒷발은 계단 위 → 두 다리가 닿는 자리 중 엉덩이가 높은 곳."""
    x = lerp(H_FLOOR[0], H_STEP[0], 0.42)
    y_floor = AY - math.sqrt(max(1.0, (REACH * 0.985) ** 2 - (x - X0) ** 2))
    y_step = (AY - STEP_H) - math.sqrt(max(1.0, (REACH * 0.985) ** 2 - (x - ASX) ** 2))
    return (x, max(y_floor, y_step))


H_MID = mid_hip()


def feet_at(t):
    """반환: 가까운 발목, 먼 발목, 엉덩관절, 상체 숙임(도), 단계 이름, 단계 진행, 이끄는 발."""
    for at, lead in EV["reps"]:
        lt = t - at
        if not (0 <= lt < REP_D):
            continue
        Lf, Ls = (FLOOR_N, STEP_N) if lead == "near" else (FLOOR_F, STEP_F)   # 이끄는 발
        Tf, Ts = (FLOOR_F, STEP_F) if lead == "near" else (FLOOR_N, STEP_N)   # 따라오는 발
        ph = None
        if lt < P_LIFT:
            k = lt / P_LIFT
            la, ta, hp, lean, ph = arc(Lf, Ls, k, 14 * CM), Tf, H_FLOOR, 4 * smooth01(k), "lift"
        elif lt < P_LIFT + P_PUSH:
            k = (lt - P_LIFT) / P_PUSH
            e = smooth01(k)
            la, ta = Ls, Tf
            hp = (lerp(H_FLOOR[0], H_STEP[0], e), lerp(H_FLOOR[1], H_STEP[1], e) + 18 * CM * math.sin(math.pi * e) * 0.35)
            lean, ph = 4 + 10 * math.sin(math.pi * e), "push"
        elif lt < P_LIFT + P_PUSH + P_BRING:
            k = (lt - P_LIFT - P_PUSH) / P_BRING
            la, ta, hp, lean, ph = Ls, arc(Tf, Ts, k, 9 * CM), H_STEP, 4 * (1 - k), "bring"
        elif lt < P_LIFT + P_PUSH + P_BRING + P_TOP:
            k = (lt - P_LIFT - P_PUSH - P_BRING) / P_TOP
            la, ta, hp, lean, ph = Ls, Ts, H_STEP, 0.0, "top"
        elif lt < REP_D - P_REST - P_DOWN2:
            k = (lt - (P_LIFT + P_PUSH + P_BRING + P_TOP)) / P_DOWN1
            e = smooth01(k)
            la = arc(Ls, Lf, k, 6 * CM)
            ta = Ts
            hp = (lerp(H_STEP[0], H_MID[0], e), lerp(H_STEP[1], H_MID[1], e))
            lean, ph = 9 * math.sin(math.pi * min(1, e * 1.2)), "down1"
        elif lt < REP_D - P_REST:
            k = (lt - (REP_D - P_REST - P_DOWN2)) / P_DOWN2
            e = smooth01(k)
            la = Lf
            ta = arc(Ts, Tf, k, 6 * CM)
            hp = (lerp(H_MID[0], H_FLOOR[0], e), lerp(H_MID[1], H_FLOOR[1], e))
            lean, ph = 3 * (1 - e), "down2"
        else:
            k = (lt - (REP_D - P_REST)) / P_REST
            la, ta, hp, lean, ph = Lf, Tf, H_FLOOR, 0.0, "rest"
        if lead == "near":
            return la, ta, hp, lean, ph, k, lead
        return ta, la, hp, lean, ph, k, lead
    return FLOOR_N, FLOOR_F, H_FLOOR, 0.0, None, 0.0, None


def leg_angles(A, Hp, on_ground):
    """다리 IK. 바닥(또는 계단)에 있는 발이 다 펴져도 닿지 않으면 뒤꿈치를 들어(발목이 엉덩이 쪽으로) 맞춤."""
    dist = math.dist(A, Hp)
    foot = 0.0
    if dist > REACH:
        # 다리가 다 펴져도 닿지 않으면 발목을 엉덩이 쪽으로 끌어옴(바닥 발 = 뒤꿈치 들기, 공중 발 = 발이 다리를 따라옴).
        # 이걸 안 하면 IK가 짧은 다리로 무릎을 잡아 허벅지와 정강이가 무릎에서 떨어져 보임(2026-12-20 사용자 지적).
        over = dist - REACH
        ux, uy = (Hp[0] - A[0]) / dist, (Hp[1] - A[1]) / dist
        A = (A[0] + ux * over, A[1] + uy * over)
        if on_ground:
            foot = min(28.0, over / (FL * 0.62) * 57.3)    # 발끝을 축으로 뒤꿈치가 든 만큼 발이 기욺
    sh, th, K = T.ik_leg(A, Hp)
    return A, sh, th, foot


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    An0, Af0, hp, lean, ph, k, lead = feet_at(t)
    sway = 0.22 * (0.9 * math.sin(2 * math.pi * t / 3.7) + 0.55 * math.sin(2 * math.pi * t / 1.9 + 1.1))
    hp = (hp[0] + sway * 1.4, hp[1])
    ground_n = An0[1] in (AY, AY - STEP_H)
    ground_f = Af0[1] in (AY, AY - STEP_H)
    An, sh_n, th_n, foot_n = leg_angles(An0, hp, ground_n)
    Af, sh_f, th_f, foot_f = leg_angles(Af0, hp, ground_f)
    # 공중에 뜬 발은 발끝이 살짝 아래
    if not ground_n:
        foot_n = 8.0
    if not ground_f:
        foot_f = 8.0
    pose = dict(STAND)
    pose["thigh"], pose["shank"], pose["foot"] = th_n, sh_n, foot_n
    far = dict(A=Af, shank=sh_f, thigh=th_f, foot=foot_f)
    pose["pelvis"] = STAND["pelvis"] + lean * 0.8 + sway * 0.4
    pose["spine"] = STAND["spine"] + lean * 0.2
    pose["head"] = STAND["head"] - lean * 0.7
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.0 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.5
    pose["_far"] = far
    pose["_An"] = An
    pose["_an_raw"], pose["_af_raw"] = An0, Af0
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, S0)
    S = p["S"]
    Sf = (S[0] - 6 * S0, S[1] - 2 * S0)
    # 먼 손: 난간(몸 앞쪽 25cm쯤을 잡고 함께 미끄러짐)
    hx = Sf[0] + 24 * CM
    Tg = (hx, rail_y(hx) - 2 * S0)
    uu, ff = L.ik2(Sf, Tg, LA1, LA2)
    pose["far"] = dict(uarm=uu, farm=ff, hand=60.0)
    tot = pose["pelvis"] + pose["spine"]
    swing = 3.0 * math.sin(2 * math.pi * t / 2.6)
    pose["near"] = dict(uarm=0.3 * tot + 1 + 0.6 * pose["breath"] + swing, farm=0.3 * tot + 10 + swing, hand=0.3 * tot + 12)
    pose["far_vis"] = True
    return pose, dict(seg=s, lt=lt, ph=ph, k=k, lead=lead, hip=hp, rail=Tg)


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
cam_at, to_screen = T.cam_at, T.to_screen
_BG = {}


def background(cam):
    key = tuple(round(v, 3) for v in cam)
    if key in _BG:
        return _BG[key].copy()
    z = cam[0]
    s = S0 * z
    floor = to_screen(cam, (0, FLOOR0))[1]
    bg = ES.backdrop(W, H, floor - 40 * s)
    d = ImageDraw.Draw(bg)
    # 벽 쪽 경사 난간(뒤): 기둥 두 개 + 둥근 손잡이 막대
    xs = np.linspace(X0 - 70 * CM, STEP_X0 + 90 * CM, 60)
    pts = [to_screen(cam, (x, rail_y(x))) for x in xs]
    for bx in (X0 - 45 * CM, STEP_X0 + 60 * CM):
        p0 = to_screen(cam, (bx, rail_y(bx)))
        d.line([p0, (p0[0], p0[1] + 22 * z)], fill=(150, 150, 150), width=max(2, int(6 * z)))
    d.line(pts, fill=(120, 84, 52), width=max(3, int(13 * z)), joint="curve")
    d.line([(x, y - 3 * z) for x, y in pts], fill=(170, 125, 82), width=max(1, int(4 * z)))
    # 계단 한 칸(옆에서 본 단면): 디딤판 + 앞면 + 미끄럼 방지 띠
    x0, y0 = to_screen(cam, (STEP_X0, FLOOR0 - STEP_H))
    x1, y1 = to_screen(cam, (STEP_X0 + STEP_D + 260 * CM, FLOOR0))
    d.rectangle([x0, y0, x1, y1], fill=(208, 200, 188))
    d.rectangle([x0, y0, x1, y0 + 6 * z], fill=(150, 142, 130))
    d.rectangle([x0, y0, x0 + 14 * CM * z, y0 + 5 * z], fill=(232, 190, 60))
    d.line([(x0, y0), (x0, y1)], fill=(160, 152, 140), width=max(2, int(4 * z)))
    mid = to_screen(cam, (X0 + FL / 2, AY))
    bg.alpha_composite(ES.floor_shadow(W, H, mid[0] + 20 * s, floor, 300 * s))
    if len(_BG) > 64:
        _BG.clear()
    _BG[key] = bg
    return bg.copy()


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
    x0, x1 = int(max(0, A[0] - 520 * s)), int(min(W, A[0] + 900 * s))
    y0, y1 = int(max(0, A[1] - 1650 * s)), int(min(H, A[1] + 130 * s))
    p0, _ = pose_at(t - shutter / FPS / 2)
    p1, _ = pose_at(t + shutter / FPS / 2)
    mv = max(abs(p0[k] - p1[k]) for k in ("pelvis", "thigh", "shank", "head", "tail", "foot"))
    mv = max(mv, abs(p0["_far"]["shank"] - p1["_far"]["shank"]), abs(p0["_far"]["thigh"] - p1["_far"]["thigh"]),
             math.dist(p0["_An"], p1["_An"]) / 2, math.dist(p0["_far"]["A"], p1["_far"]["A"]) / 2)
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


Q.ANAT_CROPS["calf"] = ("1105_back_ko.png", (590, 920, 780, 1180), (85, 100, 40, 82), "종아리")


def draw_anat_s(im, d, key, x, y, size, a, pulse=0.0):
    """작은 해부도 칸: 그림 + 노랑 고리 + 아래 이름(작은 글씨, 칸 폭 안)."""
    if a <= 0:
        return
    tile, sc = Q.anat_tile(key, size)
    t2 = tile.copy()
    t2.putalpha(t2.getchannel("A").point(lambda v: int(v * a)))
    w = 200
    ox = x + (w - tile.size[0]) / 2
    d.rounded_rectangle([x - 6, y - 6, x + w + 6, y + size + 6], 16, fill=rgba(WHITE, a), outline=rgba(GREEN, a), width=4)
    im.alpha_composite(t2, (int(ox), int(y)))
    _, _, (rx0, ry0, rw, rh), name = Q.ANAT_CROPS[key]
    cx, cy = ox + rx0 * sc, y + ry0 * sc
    g = 1 + 0.06 * pulse
    d.ellipse([cx - rw * sc * g, cy - rh * sc * g, cx + rw * sc * g, cy + rh * sc * g], outline=rgba(YELLOW, a), width=7)
    f = F(BHS, 34 if len(name) < 5 else 28)
    pill(d, (x + w / 2, y + size + 44), name, f, fg=INK, bg=YELLOW, a=a)


def muscle_glow(im, pose, cam, a, which):
    """몸 위 근육 자리 노란 빛: glute(엉덩이 뒤) · quad(허벅지 앞) · calf(종아리 뒤)."""
    if a <= 0:
        return
    pts = points_screen(pose, cam)
    Hh, K, A = pts["H"], pts["K"], pts["A"]
    z = cam[0]
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)

    def perp(P0, P1):
        ux, uy = P1[0] - P0[0], P1[1] - P0[1]
        n = math.hypot(ux, uy) or 1
        ux, uy = ux / n, uy / n
        px, py = -uy, ux
        if px < 0:
            px, py = -px, -py
        return ux, uy, px, py, n

    ux, uy, px, py, n = perp(Hh, K)
    if "quad" in which:
        for j in range(5):
            kk = 0.25 + j * 0.13
            cx, cy = Hh[0] + ux * n * kk + px * 22 * z, Hh[1] + uy * n * kk + py * 22 * z
            dd.ellipse([cx - 30 * z, cy - 30 * z, cx + 30 * z, cy + 30 * z], fill=(255, 212, 0, int(150 * a)))
    if "glute" in which:
        cx, cy = Hh[0] - px * 40 * z - ux * 6 * z, Hh[1] - py * 40 * z - uy * 6 * z
        dd.ellipse([cx - 46 * z, cy - 41 * z, cx + 46 * z, cy + 41 * z], fill=(255, 212, 0, int(160 * a)))
    if "calf" in which:
        ux, uy, px, py, n = perp(K, A)
        for j in range(3):
            kk = 0.22 + j * 0.15
            cx, cy = K[0] + ux * n * kk - px * 16 * z, K[1] + uy * n * kk - py * 16 * z
            dd.ellipse([cx - 22 * z, cy - 22 * z, cx + 22 * z, cy + 22 * z], fill=(255, 212, 0, int(150 * a)))
    lay = lay.filter(ImageFilter.GaussianBlur(12 * z))
    im.alpha_composite(lay)


def key_time(line, word, seg):
    for k, off in seg["voice"]:
        if k == line:
            return off + dur_of(k) * key_frac(k, word)
    return 0.0


ORDER = ["오른발 올리고", "왼발 모으고", "오른발부터 내려오고", "왼발 모으기"]
ORDER_PH = {"lift": 0, "push": 0, "bring": 1, "top": 1, "down1": 2, "down2": 3, "rest": 3}
NEXT = ["두 손으로 난간 잡고", "한 손, 다리마다 5번", "아파트 한 층 오르기"]
FAULTS = [("뒤꿈치가 계단 밖으로", "발뒤꿈치가"), ("몸을 던지듯 오르기", "던지듯"), ("털썩 내려오기", "털썩")]


def order_list(d, lt, info, seg, appear=None):
    cx = (PANEL[0] + PANEL[2]) / 2
    cur = ORDER_PH.get(info["ph"]) if info["ph"] else None
    if info["lead"] == "far":
        names = ["왼발 올리고", "오른발 모으고", "왼발부터 내려오고", "오른발 모으기"]
    else:
        names = ORDER
    for i, txt in enumerate(names):
        a = 1.0 if appear is None else fade(lt, appear[i])
        y = 215 + i * 112
        on = cur == i
        d.rounded_rectangle([PANEL[0] + 40, y - 46, PANEL[2] - 40, y + 46], 24, fill=rgba(GREEN if on else LGREEN, a))
        d.text((PANEL[0] + 86, y), f"{i + 1}", font=F(BHS, 56), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
        d.text((PANEL[0] + 136, y), txt, font=F(BHS, 46), fill=rgba(WHITE if on else INK, a), anchor="lm")
        d.text((PANEL[2] - 70, y), "↑" if i < 2 else "↓", font=F(PB, 54), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
    return cx


def draw_panel(im, d, seg, lt, info, t):
    p = seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "따라하기 2", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "계단 한 칸", font=F(BHS, 96), fill=rgba(INK, a), anchor="mm")
        d.text((cx, 445), "오르내리기", font=F(BHS, 96), fill=rgba(GREEN, a), anchor="mm")
        b = fade(lt, key_time("s01", "현관", seg))
        d.rounded_rectangle([PANEL[0] + 50, 560, PANEL[2] - 50, 700], 30, fill=rgba(LGREEN, b))
        d.text((cx, 630), "현관 턱 · 계단 맨 아래 한 칸", font=F(PX, 42), fill=rgba(GREEN, b), anchor="mm")
    elif p == "muscle":
        panel_box(d)
        down = lt >= seg["mus_split"]
        panel_title(d, "내려올 때 = 브레이크" if down else "오를 때 일하는 근육")
        pulse = math.sin(2 * math.pi * t / 1.2)
        if not down:
            a1 = fade(lt, key_time("s02", "엉덩이", seg))
            a2 = fade(lt, key_time("s02", "허벅지", seg))
            a3 = fade(lt, key_time("s02", "종아리", seg))
            draw_anat_s(im, d, "glute", PANEL[0] + 34, 190, 196, a1, pulse)
            draw_anat_s(im, d, "quad", PANEL[0] + 262, 190, 196, a2, pulse)
            draw_anat_s(im, d, "calf", PANEL[0] + 478, 190, 196, a3, pulse)
        else:
            a = fade(lt, seg["mus_split"])
            Q.draw_anat(im, d, "quad", PANEL[0] + 60, 180, 300, a, pulse)
            d.text((PANEL[0] + 520, 300), "늘어나며", font=F(BHS, 52), fill=rgba(GREEN, a), anchor="mm")
            d.text((PANEL[0] + 520, 370), "버팀", font=F(BHS, 52), fill=rgba(GREEN, a), anchor="mm")
            b = fade(lt, key_time("s03", "천천히", seg))
            d.rounded_rectangle([PANEL[0] + 36, 640, PANEL[2] - 36, 770], 26, fill=rgba(YELLOW, b))
            d.text((cx, 705), "내려올 땐 더 천천히", font=F(BHS, 54), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 600), "그림: OpenStax · CC BY 4.0 · 한국어 라벨 추가", font=F(PX, 22), fill=GRAY, anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        Q.check_list(d, [("난간 있는 계단", key_time("s04", "난간이", seg)),
                         ("또는 벽 옆", key_time("s04", "벽", seg)),
                         ("난간을 잡고 서기", key_time("s04", "잡고", seg))], lt, y0=250, gap=120)
    elif p == "order":
        panel_box(d)
        panel_title(d, "순서")
        if seg["name"] == "points":
            order_list(d, lt, info, seg, appear=[0.5, 0.8, 1.1, 1.4])
        else:
            order_list(d, lt, info, seg)
    elif p == "tempo":
        panel_box(d)
        panel_title(d, "박자")
        a = fade(lt, key_time("s07", "올라갈", seg))
        d.rounded_rectangle([PANEL[0] + 40, 190, PANEL[2] - 40, 370], 30, fill=rgba(LGREEN, a))
        d.text((PANEL[0] + 80, 280), "↑", font=F(PB, 110), fill=rgba(GREEN, a), anchor="lm")
        d.text((PANEL[0] + 190, 245), "올라갈 땐", font=F(PX, 44), fill=rgba(INK, a), anchor="lm")
        d.text((PANEL[0] + 190, 315), "하나", font=F(BHS, 62), fill=rgba(GREEN, a), anchor="lm")
        b = fade(lt, key_time("s07", "내려올", seg))
        d.rounded_rectangle([PANEL[0] + 40, 400, PANEL[2] - 40, 580], 30, fill=rgba(GREEN, b))
        d.text((PANEL[0] + 80, 490), "↓", font=F(PB, 110), fill=rgba(YELLOW, b), anchor="lm")
        d.text((PANEL[0] + 190, 455), "내려올 땐", font=F(PX, 44), fill=rgba(WHITE, b), anchor="lm")
        d.text((PANEL[0] + 190, 525), "하나, 둘, 셋", font=F(BHS, 62), fill=rgba(YELLOW, b), anchor="lm")
        c = fade(lt, key_time("s07", "천천히", seg))
        d.rounded_rectangle([PANEL[0] + 40, 620, PANEL[2] - 40, 760], 30, fill=rgba(YELLOW, c))
        d.text((cx, 690), "천천히, 조절하면서", font=F(BHS, 56), fill=rgba(INK, c), anchor="mm")
    elif p == "joke":
        panel_box(d)
        a = fade(lt, 0.2)
        d.text((cx, 260), "두 칸씩 성큼성큼?", font=F(BHS, 70), fill=rgba(RED, a), anchor="mm")
        b = fade(lt, key_time("s08", "참아", seg))
        d.text((cx, 380), "오늘은 참아 주세요", font=F(BHS, 64), fill=rgba(INK, b), anchor="mm")
        c = fade(lt, key_time("s08", "한 칸", seg))
        d.rounded_rectangle([PANEL[0] + 40, 480, PANEL[2] - 40, 640], 30, fill=rgba(YELLOW, c))
        d.text((cx, 560), "한 칸이면 됩니다", font=F(BHS, 64), fill=rgba(INK, c), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("s09", "다섯", seg))
        d.text((cx, 430), "5번", font=F(BHS, 200), fill=rgba(RED, a), anchor="mm")
        d.text((cx, 630), "오른발부터 → 발 바꿔서", font=F(PX, 46), fill=rgba(INK, a), anchor="mm")
    elif p == "count":
        panel_box(d)
        el = lt - seg["go"]
        d.text((cx, 120), "같이 5번", font=F(BHS, 60), fill=GREEN, anchor="mm")
        pill(d, (cx, 195), seg["label"], F(BHS, 42), fg=YELLOW, bg=GREEN)
        for i in range(5):
            x = PANEL[0] + 130 + i * 110
            done = el >= i * REP_D + P_LIFT + P_PUSH + P_BRING - 0.2
            d.ellipse([x - 38, 250, x + 38, 326], fill=GREEN if done else (235, 235, 235), outline=GREEN, width=4)
            d.text((x, 288), str(i + 1), font=F(BHS, 42), fill=YELLOW if done else INK, anchor="mm")
        if el > 0 and info["ph"]:
            cur = ORDER_PH[info["ph"]]
            up = cur < 2
            names = ORDER if seg["lead"] == "near" else ["왼발 올리고", "오른발 모으고", "왼발부터 내려오고", "오른발 모으기"]
            fn, fa = F(BHS, 54), F(PB, 54)
            wn = fn.getlength(names[cur])
            col = GREEN if up else RED
            d.text((cx + 30, 420), names[cur], font=fn, fill=col, anchor="mm")
            d.text((cx + 30 - wn / 2 - 16, 420), "↑" if up else "↓", font=fa, fill=col, anchor="rm")
            d.text((cx, 520), "올라갈 땐 하나" if up else "내려올 땐 천천히 · 셋", font=F(PX, 46), fill=INK, anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 790], 26, fill=LGREEN)
        d.text((cx, 708), "난간 잡고 · 발 전체를 디딤판에", font=F(PX, 38), fill=INK, anchor="mm")
        d.text((cx, 756), "힘들면 세 번만 해도 OK", font=F(PX, 36), fill=GREEN, anchor="mm")
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("s11", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("s11", "내려올", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "내려올 땐", font=F(BHS, 84), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "천천히", font=F(BHS, 110), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 멈추고 천천히")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("s12", w, seg))
            y = 260 + i * 130
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 48), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("s12", "천천히", seg))
        d.text((cx, 730), "→ 천천히 다시", font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 멈추세요", color=RED)
        for i, (txt, w) in enumerate((("무릎이 찌르듯 아플 때", "무릎이"), ("가슴이 답답할 때", "가슴이"), ("어지러울 때", "어지러우면"))):
            a = fade(lt, key_time("s13", w, seg))
            y = 240 + i * 85
            d.ellipse([PANEL[0] + 58, y - 11, PANEL[0] + 80, y + 11], fill=rgba(RED, a))
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 48), fill=rgba(INK, a), anchor="lm")
        e = fade(lt, key_time("s13", "계속", seg))
        d.rounded_rectangle([PANEL[0] + 36, 580, PANEL[2] - 36, 760], 26, fill=rgba((253, 236, 236), e))
        d.text((cx, 635), "계속되면", font=F(PX, 44), fill=rgba(RED, e), anchor="mm")
        d.text((cx, 705), "병원과 상의", font=F(BHS, 58), fill=rgba(INK, e), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "난간 · 벽 옆 · 발 전체를 디딤판에", 0.2),
                ("얼마나", "다리마다 5번까지 · 주 2일 이상", key_time("s14", "다리마다", seg)),
                ("습관으로", "들어오는 길, 계단 맨 아래 칸", key_time("s14", "집에", seg))]
        for i, (head, body, at) in enumerate(rows):
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 272, y + 83), body, font=F(PX, 31), fill=rgba(INK, a), anchor="lm")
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
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 46), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if act == 2:
            a = fade(lt, key_time("s18", "엘리베이터", seg))
            d.text((cx, 640), "내려올 땐 엘리베이터도 OK", font=F(PX, 42), fill=rgba(GREEN, a), anchor="mm")
        if seg["name"] == "next4":
            a = fade(lt, key_time("s19", "사흘", seg))
            d.rounded_rectangle([PANEL[0] + 36, 620, PANEL[2] - 36, 720], 24, fill=rgba(YELLOW, a))
            d.text((cx, 670), "3일 연속 편하면 → 한 칸 위로", font=F(PX, 40), fill=rgba(INK, a), anchor="mm")
    return d


def draw_scene_marks(im, d, seg, lt, info, pose, cam):
    p = seg["panel"]
    if p == "prep":
        a = fade(lt, key_time("s04", "난간", seg))
        rp = to_screen(cam, (X0 - 30 * CM, rail_y(X0 - 30 * CM)))
        frm = (rp[0] - 60, rp[1] - 110)
        leader(d, frm, (rp[0], rp[1] - 6), a)
        pill(d, frm, "난간", F(PX, 40), a=a, anchor="rm")
    if p == "muscle":
        if lt < seg["mus_split"]:
            muscle_glow(im, pose, cam, fade(lt, key_time("s02", "엉덩이", seg)), ("glute",))
            muscle_glow(im, pose, cam, fade(lt, key_time("s02", "허벅지", seg)), ("quad",))
            muscle_glow(im, pose, cam, fade(lt, key_time("s02", "종아리", seg)), ("calf",))
        else:
            muscle_glow(im, pose, cam, fade(lt, seg["mus_split"]), ("quad",))
    if p == "count" and info["ph"] == "push":
        muscle_glow(im, pose, cam, 0.75 * math.sin(math.pi * info["k"]), ("glute", "quad"))
    if p == "count" and info["ph"] in ("down1",):
        muscle_glow(im, pose, cam, 0.6 * math.sin(math.pi * info["k"]), ("quad",))
    if p in ("order", "count") and info["ph"] in ("top", "bring") and seg["name"] != "points":
        a = 0.85
        sx = to_screen(cam, (STEP_X0, FLOOR0 - STEP_H))
        pill(d, (sx[0] + 150, sx[1] - 230), "발 전체를 디딤판에", F(PX, 34), a=a, anchor="lm")


def draw_sub(d, seg, lt):
    f = F(PX, 62)
    for k, off in seg["voice"]:
        if k.startswith("c"):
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
    im = background(cam)
    c, xy = char_layer(t, cam)
    im.alpha_composite(c, xy)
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


def check():
    """① 발이 계단·바닥을 뚫지 않는지(밑창 높이) ② 난간 손이 닿는지 ③ 계단 위 서 있는 무릎·밀어 올릴 때 무릎 굽힘 ④ 길이."""
    worst_hand, min_clear, max_knee = 0.0, 1e9, 0.0
    for i in range(int(TOTAL * 15)):
        t = i / 15
        pose, info = base_pose(t, nods=False)
        p = R.side_points(pose, pose["_An"], S0)
        worst_hand = max(worst_hand, math.dist(p.get("Wf", p["W"]) if False else p["W"], p["W"]))
        # 공중 발: 발 앞부분이 계단 위(앞면보다 앞)에 있으면 밑창이 디딤판보다 위여야 함
        for A in (pose["_an_raw"], pose["_af_raw"]):
            toe = A[0] + 0.78 * FL
            if A[1] not in (AY, AY - STEP_H) and toe > STEP_X0 + 1:
                min_clear = min(min_clear, (FLOOR0 - STEP_H) - (A[1] + SOLE))
        if info["ph"] == "push" and info["k"] < 0.1:
            max_knee = max(max_knee, abs(pose["thigh"] + pose["shank"]))
    Sf = None
    pose, info = base_pose(0, nods=False)
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), pose["_An"], S0)
    Sf = (p["S"][0] - 6 * S0, p["S"][1] - 2 * S0)
    hx = Sf[0] + 24 * CM
    print(f"난간 손: 어깨 → 손 거리 {math.dist(Sf, (hx, rail_y(hx))):.0f}px / 팔 길이 {LA1 + LA2:.0f}px")
    print(f"발이 디딤판 위를 지날 때 밑창 여유 최소 {min_clear / CM:.1f}cm (0 이상이면 뚫지 않음)")
    print(f"밀어 올리기 시작할 때 앞 무릎 굽힘 약 {max_knee:.0f}°")
    gap = 0.0
    for i in range(int(TOTAL * 30)):
        pose, _ = base_pose(i / 30, nods=False)
        Hn = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), pose["_An"], S0)["H"]
        far = pose["_far"]
        K = np.add(far["A"], R._vec(far["shank"], LS, up=True))
        th = math.radians(far["thigh"])
        gap = max(gap, math.dist(K, (Hn[0] + math.sin(th) * LT, Hn[1] + math.cos(th) * LT)))
    print(f"먼 다리 무릎 틈(허벅지 끝 ↔ 정강이 위) 최대 {gap:.2f}px (0이면 붙어 있음)")
    print(f"계단 높이 {STEP_H / CM:.0f}cm, 한 번 {REP_D:.1f}초, 길이 {TOTAL:.1f}초")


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
    out = out or os.path.join(OUT, "h003_stepup_lesson.mp4")
    build = os.path.join(OUT, "_build_stepup")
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
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_stepup_still.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        render()
