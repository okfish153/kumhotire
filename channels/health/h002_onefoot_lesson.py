"""H002 B6 운동 2 — 한 발 서기 따라하기 수업 (트레이너 수업형, 1080p 30fps).

H001·H002 수업판과 같은 틀:
  ① 소개(균형 검사의 다음 칸) → ② 준비(등받이 앞, 처음엔 두 손) → ③ 요점 두 개(앞의 한 점 / 허리띠 수평·무릎 살짝)
  → ④ 발 들기 시연(발목 높이, 든 발은 서 있는 다리에 대지 않기) → ⑤ 같이 열(왼발 들고) → 발 바꿔 열(오른발 들고)
  → ⑥ 칭찬 + 딱 하나 → ⑦ 양쪽 세 번 안내 → ⑧ 실수·멈춤 → ⑨ 세 칸 → ⑩ 다음 단계(두 손 → 한 손 → 손끝) + 기준 + 기록
근거: 대본 docs/h002_steps_script.md 79번 수업판 메모, 근거 카드 E11(NHS Balance exercises·HSE: 벽/지지물에 손끝,
      골반 수평, 반대 무릎 살짝 굽힘, 5~10초, 양쪽 3번), F8(CDC STEADI 4단계의 4칸 = 한 발 서기, H001 근거 카드),
      동작 도서관 M003(눈 뜨고 앞의 한 점, 두 손 → 한 손 → 손가락, 10초를 3일 연속 쉽게 버티면 다음 단계)
몸: 옆모습 리그. 서 있는 다리는 무릎을 살짝 풀고, 든 다리는 무릎을 굽혀 발이 서 있는 다리 발목 높이쯤(두 관절 IK).
    한 발로 서면 앞뒤 흔들림이 두 발일 때보다 크고, 손을 덜 쓸수록 더 큼. 앞모습에서만 보이는 '허리띠 수평'은 패널 그림으로.
    숫자 c0~c10은 H001 일자로 서기 수업판의 소리 시작을 맞춘 판(assets/voice/h001_tandem)을 복사해 씀(같은 목소리·같은 문장).

python3 h002_onefoot_lesson.py tts         → assets/voice/h002_onefoot/*.wav
python3 h002_onefoot_lesson.py still 30    → output/_onefoot_still.png
python3 h002_onefoot_lesson.py check       → 손목 오차, 든 발 높이, 든 발이 서 있는 다리에 닿지 않는지
python3 h002_onefoot_lesson.py render      → output/h002_onefoot_lesson.mp4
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
from PIL import Image, ImageDraw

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
VOICE = os.path.join(HERE, "assets", "voice", "h002_onefoot")
COUNT_SRC = os.path.join(HERE, "assets", "voice", "h001_tandem")
OUT = os.path.join(HERE, "output")
SAFETY = "튼튼한 의자 등받이를 바로 앞에 두고 · 어지럽거나 최근 넘어지셨다면 혼자 하지 마세요"

LINES = {
    "o01": "두 번째는 한 발로 서기입니다. 지난 편에서 일자로 서기 해 보셨지요? 병원에서 쓰는 균형 검사에서, 그다음 칸이 바로 이겁니다.",
    "o02": "준비부터 할게요. 의자 등받이를 바로 앞에 두고, 처음엔 두 손으로 잡으세요.",
    "o03": "제가 먼저 한 번 보여 드릴게요. 요점은 딱 두 개입니다.",
    "o04": "하나. 눈은 뜨고, 앞의 한 점을 봅니다.",
    "o05": "둘. 허리띠가 기울지 않게. 서 있는 무릎은 살짝 풀어 두세요.",
    "o06": "이제 한쪽 발을 살짝 들어 보세요. 황새처럼 높이 안 드셔도 됩니다. 발목 높이면 충분해요.",
    "o07": "든 발은 서 있는 다리에 대지 않고요. 흔들려도 괜찮습니다.",
    "o08": "이제 저와 같이 열을 세어 볼게요. 다섯까지만 돼도 잘하신 거예요. 왼발부터 들게요.",
    "c0": "앞의 한 점 보고, 시작.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.", "c4": "넷.", "c5": "다섯.",
    "c6": "여섯.", "c7": "일곱.", "c8": "여덟.", "c9": "아홉.", "c10": "열.",
    "o09": "발 바꿔서, 반대쪽도요.",
    "o10": "잘하셨어요. 딱 하나만 기억하세요. 눈은, 앞의 한 점.",
    "o11": "원래는 양쪽 세 번씩입니다. 오늘 한 번씩 했으니, 광고 시간에 두 번만 더 해 보세요.",
    "o12": "눈을 감거나, 몸이 한쪽으로 기울거나, 발밑을 내려다보고 있다면, 잠깐 발을 내리고 앞의 한 점부터 다시 보세요.",
    "o13": "크게 휘청하면, 바로 발을 내리고 두 손으로 등받이를 잡으세요. 최근에 넘어지셨거나 어지럼이 있는 분은, 가족이 옆에 있을 때 하시고요.",
    "o14": "한쪽에 5초에서 10초, 양쪽 세 번씩. 광고 시간에 하시고, 몇 초 버티셨는지 오늘 걸음 수 옆에 같이 적어 두세요.",
    "o15": "다음 단계는 이렇게 올라갑니다.",
    "o16": "일 단계. 두 손으로 등받이 잡기.",
    "o17": "이 단계. 한 손만 잡기.",
    "o18": "삼 단계. 손끝만 살짝 대기. 의자는 그대로 앞에 두고요.",
    "o19": "열을 사흘 연속 편하게 넘기시면, 그때 한 칸만 올라가세요.",
    "o20": "다음 주에 다시 재 보면, 달라진 게 보이실 거예요.",
}
SUBTEXT = {"o04": "하나. 눈은 뜨고, 【앞의 한 점】을 봅니다.",
           "o05": "둘. 【허리띠가 기울지 않게.】 서 있는 무릎은 살짝 풀어 두세요.",
           "o06": "이제 한쪽 발을 살짝 들어 보세요. 황새처럼 높이 안 드셔도 됩니다. 【발목 높이면 충분해요.】",
           "o10": "잘하셨어요. 딱 하나만 기억하세요. 【눈은, 앞의 한 점.】"}
COPIED = ("c0",) + tuple(f"c{i}" for i in range(1, 11))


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
_P, _J, _REST = T._P, T._J, T._REST
LA1, LA2, LS, LT = T.LA1, T.LA2, T.LS, T.LT
STAND = T.STAND
HIP_DX0 = T.HIP_DX0
LIFT = 40.0 * S0 * 2       # 든 발목이 올라가는 높이(화면 px, 리그 80px ≈ 9cm) → 밑창이 서 있는 발목 높이쯤
LIFT_BACK = 22.0 * S0 * 2  # 든 발목이 뒤로 가는 양(무릎을 굽혀 발이 뒤로 살짝)
LIFT_D = 0.9               # 들기·내리기 걸리는 시간
# 손끝만 대기: 손목은 등받이 위로 조금, 손바닥은 거의 아래를 향해 손가락 끝이 등받이 위에 닿음
HAND_TIP = (T.TOP_X - 38 * S0, T.TOP_Y - 92 * S0)
HAND_FACTOR = {"two": 0.5, "one": 0.75, "tip": 1.0, "grip": 0.35}

# ───────────────────────── 시간표 ─────────────────────────
WIDE, DEMO, LOW, CLOSE = T.WIDE, T.DEMO, T.LOW, T.CLOSE


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step)
    s.update(kw)
    return s


def build_timeline():
    d = dur_of
    TL_ = []
    ev = dict(lifts=[], hands=[], wobble=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        TL_.append(s)
        t += s["dur"]
        return s

    def hands(at, mode, dur=0.7):
        ev["hands"].append((at, mode, dur))

    def lift(at, leg, hold):
        """leg = 'far'(왼발, 건너편) / 'near'(오른발, 이쪽). hold = 든 채로 있는 시간."""
        ev["lifts"].append((at, leg, hold))

    hands(-1, "two", dur=0.01)
    add(seg("intro", 0.5 + d("o01") + 0.6, [("o01", 0.5)], cam=(WIDE, (1.03, 640, 472)), panel="intro"))
    add(seg("prep", 0.3 + d("o02") + 0.6, [("o02", 0.3)], cam=((1.03, 640, 472), (1.06, 660, 480)), panel="prep"))
    add(seg("points", 0.3 + d("o03") + 0.5, [("o03", 0.3)], cam=(WIDE, DEMO), panel="points"))
    add(seg("demo1", 0.3 + d("o04") + 0.6, [("o04", 0.3)], cam=(DEMO, DEMO), panel="demo"))
    s = add(seg("demo2", 0.3 + d("o05") + 0.6, [("o05", 0.3)], cam=(DEMO, DEMO), panel="demo"))
    s = add(seg("lift", 0.3 + d("o06") + 0.3 + d("o07") + 0.9, [("o06", 0.3), ("o07", 0.3 + d("o06") + 0.3)],
                cam=(DEMO, DEMO), panel="lift"))
    hands(s["t0"] + 0.4, "one")
    at = s["t0"] + 0.3 + key_frac("o06", "살짝") * d("o06")
    lift(at, "far", s["t0"] + s["dur"] - at - LIFT_D - 0.5)
    add(seg("invite", 0.3 + d("o08") + 0.5, [("o08", 0.3)], cam=(LOW, CLOSE), panel="invite"))

    def count_seg(name, voice, c_start, leg_label):
        go = c_start + d("c0") + 0.15
        voice = list(voice) + [("c0", c_start)] + [(f"c{i}", go + i - 0.08) for i in range(1, 11)]
        sg = seg(name, go + 10.9 + LIFT_D, voice, cam=(WIDE, (1.04, 640, 475)), panel="count", foot=leg_label)
        sg["go"] = go
        return sg

    s = add(count_seg("count1", [], 0.3, "왼발 들고"))
    lift(s["t0"] + 0.3 + d("c0") * 0.35, "far", s["go"] - 0.3 - d("c0") * 0.35 - LIFT_D + 10.2)
    s = add(count_seg("count2", [("o09", 0.3)], 0.3 + d("o09") + 0.4, "오른발 들고"))
    lift(s["t0"] + s["go"] - LIFT_D - 0.5, "near", 0.5 + 10.2)
    add(seg("praise", 0.3 + d("o10") + 0.6, [("o10", 0.3)], cam=(CLOSE, (1.24, 630, 480)), panel="praise"))
    add(seg("three", 0.3 + d("o11") + 0.6, [("o11", 0.3)], cam=(DEMO, DEMO), panel="three"))
    add(seg("faults", 0.3 + d("o12") + 0.6, [("o12", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    s = add(seg("stop", 0.3 + d("o13") + 0.6, [("o13", 0.3)], cam=(DEMO, (1.1, 640, 475)), panel="stop"))
    # 시연: 발 들고 있다가 크게 휘청 → 발 내리고 두 손으로 잡기
    lift(s["t0"] - 0.2, "near", 0.9)
    ev["wobble"].append((s["t0"] + 0.2, 1.3, 1.8))
    hands(s["t0"] + 1.4, "two", dur=0.5)
    add(seg("dose", 0.3 + d("o14") + 0.8, [("o14", 0.3)], cam=(WIDE, (1.03, 640, 475)), panel="dose"))
    add(seg("next0", 0.3 + d("o15") + 0.5, [("o15", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, (line, hm) in enumerate((("o16", "two"), ("o17", "one"), ("o18", "tip"))):
        s = add(seg(f"next{k + 1}", max(0.3 + d(line) + 0.7, 1.1 + 2 * LIFT_D + 2.6), [(line, 0.3)],
                    cam=(LOW, (1.1, 645, 492)), panel="next", step=k))
        if k:
            hands(s["t0"] + 0.35, hm, dur=0.7)
        lift(s["t0"] + 1.1, "far", 2.4)
    s = add(seg("next4", 0.3 + d("o19") + 0.5 + d("o20") + 1.4, [("o19", 0.3), ("o20", 0.3 + d("o19") + 0.5)],
                cam=(DEMO, (1.05, 640, 472)), panel="next", step=None))
    hands(s["t0"] + 0.3, "two")
    tot = 0.0
    for sg in TL_:
        sg["t0"] = tot
        tot += sg["dur"]
    ev["hands"].sort()
    ev["lifts"].sort()
    return TL_, tot, ev


TL, TOTAL, EV = build_timeline()


def seg_at(t):
    for s in TL:
        if t < s["t0"] + s["dur"]:
            return s
    return TL[-1]


# ───────────────────────── 소리 ─────────────────────────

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

def lift_at(t):
    """(든 다리 'near'/'far'/None, 든 정도 0~1)."""
    for at, leg, hold in EV["lifts"]:
        end = at + LIFT_D + hold + LIFT_D
        if at <= t < end:
            lt = t - at
            if lt < LIFT_D:
                k = smooth01(lt / LIFT_D)
            elif lt < LIFT_D + hold:
                k = 1.0
            else:
                k = 1 - smooth01((lt - LIFT_D - hold) / LIFT_D)
            return leg, k
    return None, 0.0


def wobble_at(t):
    v = 0.0
    for at, dur, amp in EV["wobble"]:
        if at < t < at + dur:
            u = (t - at) / dur
            v += amp * math.sin(2 * math.pi * u * 1.5) * math.sin(math.pi * u) ** 0.7
    return v


def hand_mode_at(t):
    prev, cur, k = "two", "two", 1.0
    for at, mode, dur in EV["hands"]:
        if t >= at:
            prev, cur = cur, mode
            k = smooth01((t - at) / max(1e-3, dur))
    return prev, cur, k


def hand_target(mode, t, side):
    if mode == "tip":
        if side == "near":
            bob = 0.6 * math.sin(2 * math.pi * t / 2.3) * S0
            return (HAND_TIP[0] + bob, HAND_TIP[1]), 14.0
        return None, None
    return T.hand_target(mode, t, side)


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    leg, k = lift_at(t)
    prev, cur, kh = hand_mode_at(t)
    hf = HAND_FACTOR.get(prev, 0.5) * (1 - kh) + HAND_FACTOR.get(cur, 0.5) * kh
    amp = (0.35 + 0.9 * k) * hf
    sway = amp * (0.9 * math.sin(2 * math.pi * t / 3.7) + 0.55 * math.sin(2 * math.pi * t / 1.9 + 1.1)
                  + 0.3 * math.sin(2 * math.pi * t / 1.13 + 2.3)) + wobble_at(t)
    A0 = (X0, AY)
    hx = X0 + HIP_DX0 + sway * 2.4
    soft = 0.9975 - 0.002 * k                      # 한 발로 서면 서 있는 무릎을 살짝 풂(5° 안쪽)
    reach = (LS + LT) * soft
    hy = AY - math.sqrt(max(1.0, reach ** 2 - (hx - X0) ** 2))
    hy = max(hy, AY - 297.0)
    Al = (X0 - LIFT_BACK * k, AY - LIFT * k)        # 든 발목
    sh_s, th_s, _ = T.ik_leg(A0, (hx, hy))
    sh_l, th_l, _ = T.ik_leg(Al, (hx, hy))
    foot_l = 16.0 * k                               # 든 발은 발끝이 살짝 아래(힘 뺀 발목)
    pose = dict(STAND)
    if leg == "near":
        An, Af = Al, A0
        pose["thigh"], pose["shank"], pose["foot"] = th_l, sh_l, foot_l
        far = dict(A=Af, shank=sh_s, thigh=th_s, foot=0.0)
    else:
        An, Af = A0, Al
        pose["thigh"], pose["shank"], pose["foot"] = th_s, sh_s, 0.0
        far = dict(A=Af, shank=sh_l, thigh=th_l, foot=foot_l)
    lean = sway * 0.55
    pose["pelvis"] = STAND["pelvis"] + lean
    pose["spine"] = STAND["spine"]
    pose["head"] = STAND["head"] - lean * 0.9
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.0 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.5
    pose["_far"] = far
    pose["_An"] = An
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, S0)
    S = p["S"]
    Sf = (S[0] - 6 * S0, S[1] - 2 * S0)
    tot = pose["pelvis"] + pose["spine"]
    hang = dict(uarm=0.3 * tot + 1 + 0.6 * pose["breath"], farm=0.3 * tot + 8, hand=0.3 * tot + 10)

    def arm_for(side, Sx):
        out = []
        for mode in (prev, cur):
            T_, hand = hand_target(mode, t, side)
            if T_ is None:
                out.append(dict(hang))
            else:
                uu, ff = L.ik2(Sx, T_, LA1, LA2)
                out.append(dict(uarm=uu, farm=ff, hand=hand))
        a, b = out
        lift_k = math.sin(math.pi * kh) if prev != cur else 0.0
        r = {k_: a[k_] * (1 - kh) + b[k_] * kh for k_ in a}
        r["farm"] += 10 * lift_k
        return r

    pose["near"] = arm_for("near", S)
    pose["far"] = arm_for("far", Sf)
    pose["far_vis"] = True
    return pose, dict(seg=s, lt=lt, leg=leg, k=k, mode=cur, hip=(hx, hy), Al=Al)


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
cam_at, to_screen, background, chair_geo = T.cam_at, T.to_screen, T.background, T.chair_geo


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
    mv = max(mv, abs(p0["_far"]["shank"] - p1["_far"]["shank"]), abs(p0["_far"]["thigh"] - p1["_far"]["thigh"]))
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


def belt_level(d, cx, cy, a, lift_side=None):
    """앞에서 본 '허리띠 수평': 몸통 윤곽 + 수평 허리띠(초록 ○) / 기운 허리띠(빨강 ×)."""
    if a <= 0:
        return
    for j, (tilt, ok) in enumerate(((0, True), (9, False))):
        x = cx - 150 + j * 300
        col = GREEN if ok else RED
        # 다리 두 개(한쪽은 든 발)
        d.line([(x - 30, cy + 10), (x - 30, cy + 150)], fill=rgba((70, 70, 70), a), width=22)
        d.line([(x + 30, cy + 10 - (tilt * 2 if not ok else 0)), (x + 32, cy + 85)], fill=rgba((70, 70, 70), a), width=22)
        d.line([(x + 32, cy + 85), (x + 28, cy + 110)], fill=rgba((70, 70, 70), a), width=22)
        # 몸통
        d.rounded_rectangle([x - 62, cy - 150, x + 62, cy], 30, fill=rgba(GREEN if ok else (150, 150, 150), 0.25 * a))
        r = math.radians(tilt)
        bx, by = 78 * math.cos(r), 78 * math.sin(r)
        d.line([(x - bx, cy - 10 + by), (x + bx, cy - 10 - by)], fill=rgba(INK, a), width=16)
        if ok:
            d.ellipse([x - 40, cy - 250, x + 40, cy - 170], outline=rgba(col, a), width=10)
        else:
            d.line([(x - 34, cy - 244), (x + 34, cy - 176)], fill=rgba(col, a), width=10)
            d.line([(x + 34, cy - 244), (x - 34, cy - 176)], fill=rgba(col, a), width=10)
    d.text((cx, cy + 195), "앞에서 본 모습", font=F(PX, 32), fill=rgba(GRAY, a), anchor="mm")


NEXT = ["두 손으로 등받이 잡기", "한 손만 잡기", "손끝만 살짝 대기"]
FAULTS = [("눈 감기", "눈을"), ("몸이 한쪽으로 기울기", "몸이"), ("발밑 내려다보기", "발밑을")]
STOPS = [("크게 휘청할 때", "크게")]


def draw_panel(im, d, seg, lt, info, t):
    p = seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "운동 2", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "한 발로 서기", font=F(BHS, 104), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time("o01", "지난", seg))
        d.text((cx, 470), "지난 편 일자로 서기의 다음 칸", font=F(PX, 44), fill=rgba((90, 90, 90), b), anchor="mm")
        c = fade(lt, key_time("o01", "균형 검사", seg))
        d.rounded_rectangle([PANEL[0] + 50, 560, PANEL[2] - 50, 720], 30, fill=rgba(GREEN, c))
        for i, txt in enumerate(["나란히", "반 일자", "일자", "한 발"]):
            x = PANEL[0] + 120 + i * 175
            on = i == 3
            d.rounded_rectangle([x - 78, 600, x + 78, 680], 20, fill=rgba(YELLOW if on else LGREEN, c))
            d.text((x, 640), txt, font=F(BHS, 40), fill=rgba(INK if on else GREEN, c), anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        check_list(d, [("의자 등받이를", key_time("o02", "의자", seg)),
                       ("바로 앞에 두고", key_time("o02", "바로", seg)),
                       ("처음엔 두 손으로", key_time("o02", "처음엔", seg))], lt, y0=250, gap=120)
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0 if p == "points" else (1 if seg["name"] == "demo1" else 2)
        for i, (big, small, at) in enumerate([
                ("앞의 한 점 보기", "눈은 뜨고", 0.0 if p == "demo" else key_time("o03", "두 개", seg) + 0.4),
                ("허리띠는 수평", "서 있는 무릎은 살짝 풀기", 0.0 if p == "demo" else key_time("o03", "두 개", seg) + 0.9)]):
            a = fade(lt, at)
            y = 235 + i * 235
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 80, PANEL[2] - 40, y + 110], 30, fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 10), f"{i + 1}", font=F(BHS, 100), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 165, y - 18), big, font=F(BHS, 62), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 167, y + 58), small, font=F(PX, 40), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time("o03", "보여", seg))
            d.text((cx, 740), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
    elif p == "lift":
        panel_box(d)
        panel_title(d, "발 들기")
        a = fade(lt, key_time("o06", "발목", seg))
        d.text((cx, 250), "발목 높이면 충분", font=F(BHS, 72), fill=rgba(GREEN, a), anchor="mm")
        b = fade(lt, key_time("o06", "황새", seg))
        d.text((cx, 350), "황새처럼 높이 안 드셔도 돼요", font=F(PX, 42), fill=rgba((90, 90, 90), b), anchor="mm")
        c = fade(lt, key_time("o07", "든 발은", seg))
        d.rounded_rectangle([PANEL[0] + 40, 430, PANEL[2] - 40, 560], 26, fill=rgba(LGREEN, c))
        d.text((cx, 495), "든 발은 다리에 대지 않기", font=F(BHS, 52), fill=rgba(INK, c), anchor="mm")
        e = fade(lt, key_time("o07", "흔들려도", seg))
        d.rounded_rectangle([PANEL[0] + 40, 600, PANEL[2] - 40, 730], 26, fill=rgba(YELLOW, e))
        d.text((cx, 665), "흔들려도 괜찮아요", font=F(BHS, 56), fill=rgba(INK, e), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("o08", "열을", seg))
        d.text((cx, 420), "10초", font=F(BHS, 200), fill=rgba(RED, a), anchor="mm")
        b = fade(lt, key_time("o08", "다섯까지만", seg))
        d.text((cx, 600), "다섯까지만 돼도 잘하신 거예요", font=F(PX, 44), fill=rgba(INK, b), anchor="mm")
        c = fade(lt, key_time("o08", "왼발부터", seg))
        d.text((cx, 690), "왼발부터 → 발 바꿔서", font=F(PX, 50), fill=rgba(GREEN, c), anchor="mm")
    elif p == "count":
        panel_box(d)
        el = lt - seg["go"]
        n = 0 if el < 0 else min(10, int(el + 1e-6))
        d.text((cx, 135), "같이 10초", font=F(BHS, 64), fill=GREEN, anchor="mm")
        pill(d, (cx, 225), seg["foot"], F(BHS, 46), fg=YELLOW, bg=GREEN)
        r = 150
        ccx, ccy = cx, 470
        d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], fill=WHITE, outline=GREEN, width=12)
        if el > 0:
            d.pieslice([ccx - r + 16, ccy - r + 16, ccx + r - 16, ccy + r - 16], -90, -90 + 36 * min(10, el), fill=LGREEN)
        if el >= 10:
            d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], fill=GREEN)
            d.text((ccx, ccy), "10초!", font=F(BHS, 96), fill=YELLOW, anchor="mm")
        else:
            bump = math.sin(math.pi * (el % 1.0) / 0.3) if el > 0 and (el % 1.0) < 0.3 else 0.0
            d.text((ccx, ccy + 6), str(n), font=F(BHS, int(190 * (1 + 0.1 * bump))), fill=RED if n else (200, 200, 200), anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 790], 26, fill=LGREEN)
        d.text((cx, 708), "눈은 앞의 한 점 · 허리띠는 수평", font=F(PX, 40), fill=INK, anchor="mm")
        d.text((cx, 756), "다섯까지만 돼도 OK", font=F(PX, 36), fill=GREEN, anchor="mm")
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("o10", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("o10", "눈은", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "눈은", font=F(BHS, 90), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "앞의 한 점", font=F(BHS, 104), fill=rgba(RED, b), anchor="mm")
    elif p == "three":
        panel_box(d)
        panel_title(d, "양쪽 세 번씩")
        a = fade(lt, key_time("o11", "오늘", seg))
        for j, side in enumerate(("왼발", "오른발")):
            y = 270 + j * 150
            d.text((PANEL[0] + 70, y), side, font=F(BHS, 54), fill=INK, anchor="lm")
            for i in range(3):
                x = PANEL[0] + 330 + i * 130
                done = i == 0
                b = 1.0 if done else fade(lt, key_time("o11", "광고", seg) + 0.25 * i)
                d.ellipse([x - 48, y - 48, x + 48, y + 48], fill=rgba(GREEN if done else LGREEN, a if done else b),
                          outline=rgba(GREEN, a if done else b), width=5)
                d.text((x, y), "오늘" if done else "광고", font=F(PX, 30 if not done else 32),
                       fill=rgba(YELLOW if done else GREEN, a if done else b), anchor="mm")
        c = fade(lt, key_time("o11", "두 번만", seg))
        d.text((cx, 650), "광고 시간에 두 번만 더", font=F(BHS, 58), fill=rgba(RED, c), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 발 내리고 다시")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("o12", w, seg))
            y = 260 + i * 130
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 52), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("o12", "앞의", seg))
        d.text((cx, 730), "→ 앞의 한 점부터 다시", font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 잡으세요", color=RED)
        a = fade(lt, key_time("o13", "크게", seg))
        d.ellipse([PANEL[0] + 58, 239, PANEL[0] + 80, 261], fill=rgba(RED, a))
        d.text((PANEL[0] + 100, 250), "크게 휘청할 때", font=F(PX, 52), fill=rgba(INK, a), anchor="lm")
        b = fade(lt, key_time("o13", "발을", seg))
        pill(d, (cx, 370), "발 내리고", F(BHS, 54), fg=WHITE, bg=GREEN, a=b)
        c = fade(lt, key_time("o13", "두 손으로", seg))
        pill(d, (cx, 470), "두 손으로 등받이 잡기", F(BHS, 54), fg=WHITE, bg=GREEN, a=c)
        e = fade(lt, key_time("o13", "최근에", seg))
        d.rounded_rectangle([PANEL[0] + 36, 580, PANEL[2] - 36, 770], 26, fill=rgba((253, 236, 236), e))
        d.text((cx, 635), "최근 넘어짐 · 어지럼이 있다면", font=F(PX, 42), fill=rgba(RED, e), anchor="mm")
        d.text((cx, 712), "가족이 옆에 있을 때", font=F(BHS, 56), fill=rgba(INK, e), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "의자 등받이 앞 · 눈은 뜨고", 0.2),
                ("얼마나", "한쪽 5~10초 · 양쪽 세 번씩", key_time("o14", "한쪽에", seg)),
                ("습관으로", "광고 시간 · 걸음 수 옆에 초 적기", key_time("o14", "광고", seg))]
        for i, (head, body, at) in enumerate(rows):
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 272, y + 83), body, font=F(PX, 35), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, seg["dur"] - 1.2)
        d.text((cx, 730), "다음 단계는 →", font=F(PX, 52), fill=rgba(GREEN, a), anchor="mm")
    elif p == "next":
        panel_box(d)
        panel_title(d, "다음 단계")
        act = seg["step"]
        for i, txt in enumerate(NEXT):
            y = 235 + i * 125
            a = 1.0 if seg["name"] != "next0" else fade(lt, 0.3 + 0.35 * i)
            on = act == i
            done = act is not None and i < act
            fill = GREEN if on else (LGREEN if done or act is None else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 52, PANEL[2] - 36, y + 52], 26, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}", font=F(BHS, 66), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 50), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if act == 2:
            a = fade(lt, key_time("o18", "의자는", seg))
            d.text((cx, 640), "의자는 그대로 바로 앞에", font=F(PX, 42), fill=rgba(GREEN, a), anchor="mm")
        if seg["name"] == "next4":
            a = fade(lt, key_time("o19", "열을", seg))
            d.rounded_rectangle([PANEL[0] + 36, 600, PANEL[2] - 36, 680], 24, fill=rgba(YELLOW, a))
            d.text((cx, 640), "열이 3일 연속 편하면 → 한 칸 위로", font=F(PX, 40), fill=rgba(INK, a), anchor="mm")
            b = fade(lt, key_time("o20", "다음 주", seg))
            d.rounded_rectangle([PANEL[0] + 36, 700, PANEL[2] - 36, 790], 24, fill=rgba(LGREEN, b))
            d.text((cx, 745), "다음 주에 다시 재 보기", font=F(PX, 40), fill=rgba(GREEN, b), anchor="mm")
    return d


def gaze_mark(d, pose, cam, a):
    if a <= 0:
        return
    pts = points_screen(pose, cam)
    n = pts["N"]
    eye = (n[0] + 20 * cam[0] + 20, n[1] - 15.5 * cam[0] * 2)
    tx, ty = PANEL[0] - 95, eye[1] - 8
    L_ = math.hypot(tx - eye[0], ty - eye[1])
    for i in range(0, int(L_) - 40, 26):
        k0, k1 = i / L_, min(1.0, (i + 13) / L_)
        d.line([(eye[0] + (tx - eye[0]) * k0, eye[1] + (ty - eye[1]) * k0),
                (eye[0] + (tx - eye[0]) * k1, eye[1] + (ty - eye[1]) * k1)], fill=rgba(GREEN, 0.7 * a), width=5)
    for r, col in ((34, INK), (29, YELLOW), (12, RED)):
        d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=rgba(col, a))
    d.text((tx, ty - 62), "앞의 한 점", font=F(PX, 36), fill=rgba(INK, a), anchor="mm")


def draw_scene_marks(im, d, seg, lt, info, pose, cam):
    p = seg["panel"]
    name = seg["name"]
    if p == "prep":
        a = fade(lt, key_time("o02", "의자", seg))
        top = to_screen(cam, (T.TOP_X, T.TOP_Y))
        frm = (top[0] + 170, top[1] - 120)
        leader(d, frm, (top[0] + 4, top[1] + 10), a)
        pill(d, frm, "의자 등받이", F(PX, 40), a=a, anchor="lm")
    ga = 0.0
    if name == "demo1":
        ga = fade(lt, key_time("o04", "앞의", seg))
    elif p in ("count", "praise"):
        ga = 1.0 if p == "count" else fade(lt, key_time("o10", "눈은", seg))
    elif name == "faults":
        ga = fade(lt, key_time("o12", "앞의", seg))
    gaze_mark(d, pose, cam, ga)
    if name == "demo2":
        a = fade(lt, key_time("o05", "허리띠", seg))
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(lay)
        dd.rounded_rectangle([40, 230, 470, 800], 30, fill=rgba(WHITE, 0.92 * a), outline=rgba(GREEN, a), width=5)
        dd.text((255, 300), "허리띠는 수평", font=F(BHS, 46), fill=rgba(GREEN, a), anchor="mm")
        belt_level(dd, 255, 560, a)
        im.alpha_composite(lay)
        b = fade(lt, key_time("o05", "무릎", seg))
        if b > 0:
            pts = points_screen(pose, cam)
            K = pts["K"]
            pill(d, (K[0] - 60, K[1]), "무릎 살짝", F(PX, 40), a=b, anchor="rm")
            leader(d, (K[0] - 60, K[1]), (K[0] - 8, K[1]), b)
    if name in ("lift", "count1", "count2") and info["k"] > 0.6:
        a = fade(lt, key_time("o06", "발목", seg)) if name == "lift" else 0.85
        a *= min(1.0, (info["k"] - 0.6) / 0.3)
        # 든 발 밑창 높이 ↔ 서 있는 발목 높이: 점선 + '발목 높이'
        Al = info["Al"]
        sole = to_screen(cam, (Al[0], Al[1] + 33 * S0 * 2 * 0.5))
        ank = to_screen(cam, (X0, AY))
        y = (sole[1] + ank[1]) / 2
        for x in range(int(ank[0] - 150 * cam[0]), int(ank[0] + 110 * cam[0]), 22):
            d.line([(x, y), (x + 11, y)], fill=rgba(RED, a), width=4)
        pill(d, (ank[0] - 160 * cam[0], y - 44), "발목 높이", F(PX, 36), fg=WHITE, bg=RED, a=a, anchor="rm")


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
    d = ImageDraw.Draw(lay)
    draw_scene_marks(lay, d, seg, lt, info, pose, cam)
    d = ImageDraw.Draw(lay)
    d = draw_panel(lay, d, seg, lt, info, t) or d
    d = ImageDraw.Draw(lay)
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im.convert("RGB")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def check():
    """① 짚은 손목 오차 ② 든 발 높이(cm) ③ 든 다리 무릎 굽힘·서 있는 무릎 굽힘 ④ 든 발이 서 있는 다리에 닿지 않는지(발목 사이 거리)."""
    worst = 0.0
    for i in range(int(TOTAL * 10)):
        t = i / 10
        pose, info = base_pose(t, nods=False)
        prev, cur, kh = hand_mode_at(t)
        if kh < 1 or cur not in ("two", "one", "tip"):
            continue
        p = R.side_points(pose, pose["_An"], S0)
        T_, _ = hand_target(cur, t, "near")
        worst = max(worst, math.dist(p["W"], T_))
    print(f"짚은 손목 최대 오차: {worst:.1f}px")
    print(f"든 발목 높이 {LIFT:.1f}px(화면) = 리그 {LIFT / S0:.0f}px ≈ {LIFT / S0 / 1430 * 165:.1f}cm, 뒤로 {LIFT_BACK / S0 / 1430 * 165:.1f}cm")
    s = [x for x in TL if x["name"] == "count1"][0]
    pose, info = base_pose(s["t0"] + s["go"] + 5, nods=False)
    far = pose["_far"]
    knee_l = abs(far["thigh"] + far["shank"])          # 허벅지(아래 기준)와 정강이(위 기준) 사이 = 무릎 굽힘
    knee_s = abs(pose["thigh"] + pose["shank"])
    print(f"같이 세기 중: 든 다리 무릎 굽힘 {knee_l:.0f}°, 서 있는 무릎 굽힘 {knee_s:.0f}°")
    print(f"든 발목 ↔ 서 있는 발목 거리 {math.dist(far['A'], pose['_An']) / S0 / 1430 * 165:.1f}cm (닿지 않음)")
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
    out = out or os.path.join(OUT, "h002_onefoot_lesson.mp4")
    build = os.path.join(OUT, "_build_onefoot")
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
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_onefoot_still.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        render()
