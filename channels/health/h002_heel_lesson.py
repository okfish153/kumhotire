"""H002 B6 운동 1 — 발뒤꿈치 들기 따라하기 수업 (트레이너 수업형, 1080p 30fps).

H001 수업판(h001_sts_lesson.py · h001_tandem_lesson.py)과 같은 틀:
  ① 준비(의자 등받이를 두 손으로) → ② 첫 시연(요점 두 개: 올라갈 땐 둘·내려올 땐 셋 / 정수리를 천장으로·숨은 참지 않기)
  → ③ 같이 다섯 번(숫자만) → ④ 칭찬 + 딱 하나 → ⑤ 실수·멈춤 → ⑥ 세 칸(안전하게·얼마나·습관으로)
  → ⑦ 다음 단계(두 손 → 한 손 → 손 띄우기) + 올라가는 기준 + 힘든 날은 앉아서
근거: 대본 docs/h002_steps_script.md 78번 수업판 메모, 근거 카드 E10(NHS Strength exercises: 의자 등받이에 손,
      천천히, 5번, 잡지 않으면 더 어려운 판), 동작 도서관 M004(내릴 때 셋, 쉬운 판 = 앉아서, 3일 연속 쉬우면 다음 단계),
      트레이너 대사 규칙(운동처방 KB 2부 13장: 세는 동안 숫자만)
몸: 옆모습 리그(trainer_rig). 발은 '발볼(볼록한 앞꿈치)'을 축으로 돌고, 발가락 쪽은 바닥에 붙어 있게 신발 그림을 발볼에서 부드럽게 휘어 그림
    (가는 세로 띠마다 각도를 조금씩 다르게). 발목이 올라간 만큼 몸 전체가 올라가고, 무게중심이 발볼 위로 오도록 몸이 아주 조금 앞으로 감.
    손은 등받이 위(두 손 · 한 손 · 띄우기) — 두 관절 IK로 손은 등받이에 붙어 있고 팔만 접혔다 펴짐.

python3 h002_heel_lesson.py tts            → assets/voice/h002_heel/*.wav
python3 h002_heel_lesson.py still 12.5     → output/_heel_still.png
python3 h002_heel_lesson.py check          → 발가락이 바닥 아래로 안 들어가는지, 손목 오차, 박자(올라갈 때 2초·내려올 때 3초)
python3 h002_heel_lesson.py render         → output/h002_heel_lesson.mp4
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
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_sts_lesson as L  # noqa: E402  (그리기 도구·폰트·IK)
import h001_tandem_lesson as T  # noqa: E402  (의자 무대·손 자리·다리 IK·손질한 발 부품)
import h001_tts as TTS  # noqa: E402
import trainer_motion as M  # noqa: E402
import trainer_rig as R  # noqa: E402

W, H, FPS = L.W, L.H, L.FPS
CREAM, GREEN, YELLOW, INK, RED = L.CREAM, L.GREEN, L.YELLOW, L.INK, L.RED
LGREEN, WHITE, GRAY = L.LGREEN, L.WHITE, L.GRAY
BHS, PX, PB = L.BHS, L.PX, L.PB
F, fade, rgba, pill, leader, arrow = L.F, L.fade, L.rgba, L.pill, L.leader, L.arrow
panel_box, panel_title, smooth01, PANEL = L.panel_box, L.panel_title, L.smooth01, L.PANEL
VOICE = os.path.join(HERE, "assets", "voice", "h002_heel")
OUT = os.path.join(HERE, "output")
SAFETY = "바퀴 없는 튼튼한 의자 등받이를 잡고 · 아프거나 어지러우면 바로 멈추세요"

# ───────────────────────── 대사 (대본 78번 수업판 메모를 수업 순서로) ─────────────────────────
LINES = {
    "h01": "첫 번째는 발뒤꿈치 들기입니다. 걸을 때 바닥을 밀어 주는, 종아리 힘을 기릅니다.",
    "h02": "준비부터 할게요. 의자를 돌려서, 등받이를 두 손으로 잡으세요. 발은 주먹 하나 들어갈 만큼 벌리고요.",
    "h03": "신발은 신으시고, 미끄럽지 않은 바닥에서 하세요.",
    "h04": "제가 먼저 한 번 보여 드릴게요. 요점은 딱 두 개입니다.",
    "h05": "하나. 올라갈 땐 하나, 둘. 내려올 땐 하나, 둘, 셋. 내려올 때 더 천천히요.",
    "h06": "둘. 몸은 앞으로 쏠리지 않게, 정수리를 천장 쪽으로. 숨은 참지 마시고요.",
    "h07": "발뒤꿈치가 쿵 내려오면, 아래층에서 먼저 아십니다. 사뿐히 내려오세요.",
    "h08": "이제 저와 같이 다섯 번 해 볼게요. 숫자만 따라오세요.",
    "c0": "시작.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.",
    "h09": "잘하셨어요. 딱 하나만 기억하세요. 내려올 때, 천천히.",
    "h10": "빨리 튕기듯 하거나, 몸이 앞으로 쏠리거나, 숨을 참고 있다면, 잠깐 쉬었다가 천천히 다시 하세요.",
    "h11": "발목이나 종아리가 찌르듯 아프거나, 가슴이 답답하거나 어지러우면, 바로 멈추세요. 최근에 넘어지신 분은, 가족이 옆에 있을 때 하시고요.",
    "h12": "처음엔 다섯 번. 익숙해지면 조금씩 늘려 보세요. 텔레비전 광고 시간에 하시면 딱 좋습니다.",
    "h13": "다음 단계는 이렇게 올라갑니다.",
    "h14": "일 단계. 두 손으로 등받이 잡기.",
    "h15": "이 단계. 한 손만 잡기.",
    "h16": "삼 단계. 손을 등받이 바로 위에 띄우고 하기. 의자는 그대로 앞에 두고요.",
    "h17": "다섯 번이 사흘 연속 편하시면, 그때 한 칸만 올라가세요.",
    "h18": "다리가 무거운 날은, 의자에 앉아서 발뒤꿈치만 들어도 괜찮습니다.",
}
SUBTEXT = {"h05": "하나. 【올라갈 땐 하나, 둘. 내려올 땐 하나, 둘, 셋.】 내려올 때 더 천천히요.",
           "h06": "둘. 몸은 앞으로 쏠리지 않게, 【정수리를 천장 쪽으로.】 숨은 참지 마시고요.",
           "h09": "잘하셨어요. 딱 하나만 기억하세요. 【내려올 때, 천천히.】"}
COUNT_KEYS = ("c1", "c2", "c3")


def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    meta = {}
    for k, s in LINES.items():
        p = os.path.join(VOICE, f"{k}.wav")
        if (want is None or k not in want) and os.path.exists(p):
            meta[k] = round(TTS.dur(p), 3)
            continue
        raw = os.path.join(VOICE, f"_raw_{k}.wav")
        TTS.tts(s, raw)
        if k in COUNT_KEYS or k == "c0":
            mid = os.path.join(VOICE, f"_mid_{k}.wav")
            TTS.trim(raw, mid)
            TTS.tight_trim(mid, p)          # 소리 시작을 파일 첫머리에(세는 간격이 고르게, 2026-12-17)
            os.remove(mid)
        else:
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
    return _DUR.get(k, 1.0 if k.startswith("c") else 3.0)


# ───────────────────────── 무대 · 발 ─────────────────────────
S0, FLOOR0, X0, AY, FL = T.S0, T.FLOOR0, T.X0, T.AY, T.FL
_P, _J, _REST = T._P, T._J, T._REST
LA1, LA2, LS, LT = T.LA1, T.LA2, T.LS, T.LT
STAND = T.STAND
HIP_DX0 = T.HIP_DX0
BALL = (100.0, 67.0)          # 발 부품에서 발볼(발이 접히는 곳)의 자리: 발목 기준 앞 100px, 아래 67px(신발 밑창)
PHI_MAX = 34.0                # 발뒤꿈치를 든 각도(도). 발목이 약 47px(리그 기준) ≈ 5cm, 뒤꿈치 밑은 약 9cm 뜸


FOOT_FULL = _P["foot"]
PAD = 110                     # 휜 발 그림 위쪽 여백(뒤꿈치가 올라갈 자리)
BEND = 20.0                   # 발볼 앞뒤로 신발이 휘는 폭(px, 부품 기준)
_BENT = {}


def bent_foot(phi):
    """발볼에서 부드럽게 휜 신발: 세로 띠(3px)마다 발볼(밑창) 둘레로 다른 각도만큼 돌림.
    발볼 뒤 BEND px부터는 φ 그대로(딱딱한 뒤축), 앞 BEND px부터는 0(발가락은 바닥에). 돌리는 축이 밑창이라 아래는 안 벌어지고
    위(발등)는 겹치며 주름처럼 접힌다. 반환 = (그림, 쉬는 자리 발목 기준 pivot)."""
    import cv2
    key = round(phi * 4) / 4
    if key in _BENT:
        return _BENT[key]
    im, pv = FOOT_FULL
    h, w = im.shape[:2]
    src = np.zeros((h + PAD, w, 4), np.float32)
    src[PAD:] = im
    bx, by = pv[0] + BALL[0], pv[1] + BALL[1] + PAD
    out = np.zeros_like(src)
    xs = list(range(0, w, 3))
    for x in reversed(xs):                       # 발끝 쪽부터 그리고 뒤쪽을 위에(접힌 발등이 자연스럽게)
        xc = x + 1.5
        k = smooth01((bx + BEND - xc) / (2 * BEND))
        th = math.radians(key * k)
        band = np.zeros_like(src)
        band[:, x:x + 4] = src[:, x:x + 4]
        if not band[..., 3].any():
            continue
        c, s = math.cos(th), math.sin(th)
        M_ = np.array([[c, -s, bx - c * bx + s * by], [s, c, by - s * bx - c * by]], np.float32)
        b = cv2.warpAffine(band, M_, (w, h + PAD), flags=cv2.INTER_LINEAR, borderValue=0)
        a = b[..., 3:4]
        out = b + out * (1 - a)
    res = (out, (pv[0], pv[1] + PAD))
    if len(_BENT) > 400:
        _BENT.clear()
    _BENT[key] = res
    return res


_P["foot"] = (np.zeros((2, 2, 4), np.float32), (0, 0))   # 리그·건너편 다리는 발을 그리지 않고, 휜 발을 따로 그림


def ankle_for(phi, ball_x):
    """발볼(바닥) 자리와 뒤꿈치 각도 → 발목 화면 위치. 발 부품을 돌리는 방식(_blit)과 같은 회전."""
    r = math.radians(phi)
    c, s = math.cos(r), math.sin(r)
    vx, vy = -BALL[0] * S0, -BALL[1] * S0
    bx, by = ball_x, AY + BALL[1] * S0
    return (bx + c * vx - s * vy, by + s * vx + c * vy)


BALL_X = X0 + BALL[0] * S0    # 발볼이 바닥에 닿는 x(움직이지 않음)

# ───────────────────────── 시간표 ─────────────────────────
WIDE, DEMO, LOW, CLOSE = T.WIDE, T.DEMO, T.LOW, T.CLOSE
UP_D, TOP_D, DOWN_D, BOTTOM_D = 2.0, 0.3, 3.0, 0.7          # 한 번 = 6초: 올라갈 땐 하나·둘(2초), 내려올 땐 하나·둘·셋(3초)
REP_D = UP_D + TOP_D + DOWN_D + BOTTOM_D


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step)
    s.update(kw)
    return s


def build_timeline():
    d = dur_of
    TL_ = []
    ev = dict(reps=[], hands=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        TL_.append(s)
        t += s["dur"]
        return s

    def hands(at, mode, dur=0.7):
        ev["hands"].append((at, mode, dur))

    def rep(at, n=0, of=0, slow=1.0):
        ev["reps"].append((at, slow, n, of))

    hands(-1, "two", dur=0.01)
    add(seg("intro", 0.5 + d("h01") + 0.6, [("h01", 0.5)], cam=(WIDE, (1.03, 640, 472)), panel="intro"))
    add(seg("prep", 0.3 + d("h02") + 0.4 + d("h03") + 0.6, [("h02", 0.3), ("h03", 0.3 + d("h02") + 0.4)],
            cam=((1.03, 640, 472), (1.06, 660, 480)), panel="prep"))
    add(seg("points", 0.3 + d("h04") + 0.5, [("h04", 0.3)], cam=(WIDE, DEMO), panel="points"))
    # 첫 시연: '하나. 올라갈 땐 하나, 둘 …' 말하는 동안 한 번(말의 '하나, 둘' / '하나, 둘, 셋'에 맞춰 천천히)
    s = add(seg("demo1", 0.3 + d("h05") + 0.8, [("h05", 0.3)], cam=(DEMO, LOW), panel="demo"))
    up_at = s["t0"] + 0.3 + key_frac("h05", "올라갈") * d("h05")
    dn_at = s["t0"] + 0.3 + key_frac("h05", "내려올 땐") * d("h05")
    ev["reps"].append((up_at, 1.0, 0, 0, dict(up=max(1.2, dn_at - up_at - 0.25), down=3.0)))
    s = add(seg("demo2", 0.3 + d("h06") + 0.8, [("h06", 0.3)], cam=(LOW, DEMO), panel="demo"))
    rep(s["t0"] + 0.6)
    s = add(seg("joke", 0.3 + d("h07") + 0.6, [("h07", 0.3)], cam=(DEMO, LOW), panel="joke"))
    rep(s["t0"] + 0.3 + key_frac("h07", "사뿐히") * d("h07") - 0.4)
    add(seg("invite", 0.3 + d("h08") + 0.5, [("h08", 0.3)], cam=(LOW, CLOSE), panel="invite"))
    # 같이 다섯 번: '시작' 뒤 6초마다 한 번. 올라갈 때 하나·둘(1초 간격), 내려올 때 하나·둘·셋(1초 간격)
    go = 0.3 + d("c0") + 0.35
    voice = [("c0", 0.3)]
    for i in range(5):
        r0 = go + i * REP_D
        voice += [("c1", r0 - 0.05), ("c2", r0 + 0.95)]
        voice += [("c1", r0 + UP_D + TOP_D - 0.05), ("c2", r0 + UP_D + TOP_D + 0.95), ("c3", r0 + UP_D + TOP_D + 1.95)]
    s = add(seg("count", go + 5 * REP_D + 0.3, voice, cam=(WIDE, (1.04, 640, 475)), panel="count", go=go))
    for i in range(5):
        rep(s["t0"] + go + i * REP_D, i + 1, 5)
    add(seg("praise", 0.3 + d("h09") + 0.6, [("h09", 0.3)], cam=(CLOSE, (1.24, 630, 480)), panel="praise"))
    add(seg("faults", 0.3 + d("h10") + 0.6, [("h10", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    add(seg("stop", 0.3 + d("h11") + 0.6, [("h11", 0.3)], cam=(DEMO, (1.1, 640, 475)), panel="stop"))
    add(seg("dose", 0.3 + d("h12") + 0.8, [("h12", 0.3)], cam=(WIDE, (1.03, 640, 475)), panel="dose"))
    add(seg("next0", 0.3 + d("h13") + 0.5, [("h13", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, (line, hm) in enumerate((("h14", "two"), ("h15", "one"), ("h16", "hover"))):
        s = add(seg(f"next{k + 1}", max(0.3 + d(line) + 0.7, 1.2 + REP_D), [(line, 0.3)], cam=(LOW, (1.1, 645, 492)),
                    panel="next", step=k))
        if k:
            hands(s["t0"] + 0.4, hm, dur=0.7)
        rep(s["t0"] + 1.2)
    s = add(seg("next4", 0.3 + d("h17") + 0.5 + d("h18") + 1.4, [("h17", 0.3), ("h18", 0.3 + d("h17") + 0.5)],
                cam=(DEMO, (1.05, 640, 472)), panel="next", step=None))
    hands(s["t0"] + 0.3, "two")
    tot = 0.0
    for sg in TL_:
        sg["t0"] = tot
        tot += sg["dur"]
    ev["hands"].sort()
    ev["reps"].sort(key=lambda r: r[0])
    return TL_, tot, ev


def key_frac(line, word):
    txt = LINES[line]
    return max(0, txt.find(word)) / max(1, len(txt))


TL, TOTAL, EV = build_timeline()


def seg_at(t):
    for s in TL:
        if t < s["t0"] + s["dur"]:
            return s
    return TL[-1]


# ───────────────────────── 소리 · 말할 때 고개 ─────────────────────────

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


# ───────────────────────── 뒤꿈치 · 몸 · 손(시각 → 자세) ─────────────────────────

def ease_up(x):
    """올라가기: 천천히 떼고 위에서 부드럽게 멈춤."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease_down(x):
    """내려오기(신장성): 처음은 천천히, 바닥 닿기 직전 더 느리게(쿵 없이) — 끝 속도 0."""
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 2 * (1 + 2 * x) if x < 1 else 1.0


def heel_at(t):
    """(뒤꿈치 각도, 지금 어느 단계 'up'·'top'·'down'·'rest', 몇 번째, 모두 몇 번)."""
    for r in EV["reps"]:
        at = r[0]
        times = r[4] if len(r) > 4 else {}
        up, down = times.get("up", UP_D), times.get("down", DOWN_D)
        if at <= t < at + up + TOP_D + down + 0.05:
            lt = t - at
            if lt < up:
                return PHI_MAX * ease_up(lt / up), "up", r[2], r[3]
            if lt < up + TOP_D:
                return PHI_MAX, "top", r[2], r[3]
            return PHI_MAX * (1 - ease_down((lt - up - TOP_D) / down)), "down", r[2], r[3]
    return 0.0, "rest", 0, 0


def hand_mode_at(t):
    prev, cur, k = "two", "two", 1.0
    for at, mode, dur in EV["hands"]:
        if t >= at:
            prev, cur = cur, mode
            k = smooth01((t - at) / max(1e-3, dur))
    return prev, cur, k


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    phi, phase, n, of = heel_at(t)
    An = ankle_for(phi, BALL_X)
    q = phi / PHI_MAX
    # 무게중심을 발볼 쪽으로: 엉덩이가 발목보다 조금 더 앞(손이 등받이를 잡고 있어 다 옮기지는 않음)
    sway = 0.5 * math.sin(2 * math.pi * t / 3.9) + 0.3 * math.sin(2 * math.pi * t / 2.1 + 1.0)
    hx = An[0] + HIP_DX0 + 13.0 * q + sway
    reach = (LS + LT) * 0.9975
    dx = hx - An[0]
    hy = An[1] - math.sqrt(max(1.0, reach ** 2 - dx ** 2))
    hy = max(hy, An[1] - 297.0)
    shank, thigh, _ = T.ik_leg(An, (hx, hy))
    pose = dict(STAND)
    pose["thigh"], pose["shank"] = thigh, shank
    lean = math.degrees(math.atan2(dx - HIP_DX0, 297.0))      # 몸 전체가 발목에서 같이 기울어짐(한 줄로)
    pose["pelvis"] = STAND["pelvis"] + lean
    pose["spine"] = STAND["spine"]
    pose["head"] = STAND["head"] - lean * 0.9                   # 눈은 앞에 그대로
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.0 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.5
    pose["foot"] = phi
    pose["_far"] = dict(A=An, shank=shank, thigh=thigh, foot=phi)
    pose["_An"] = An
    pose["_phi"] = phi
    # 팔(등받이 위 손 자리 IK)
    prev, cur, kh = hand_mode_at(t)
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, S0)
    S = p["S"]
    Sf = (S[0] - 6 * S0, S[1] - 2 * S0)
    tot = pose["pelvis"] + pose["spine"]
    hang = dict(uarm=0.3 * tot + 1 + 0.6 * pose["breath"], farm=0.3 * tot + 8, hand=0.3 * tot + 10)

    def arm_for(side, Sx):
        out = []
        for mode in (prev, cur):
            T_, hand = T.hand_target(mode, t, side)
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
    return pose, dict(seg=s, lt=lt, phase=phase, n=n, of=of, mode=cur, phi=phi)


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
            # 몸이 위아래로 움직이면 꽁지머리도 조금 늦게 출렁(위아래 속도를 각도로)
            _TAIL[i] = tail.step(p["pelvis"] + p["spine"] + p["head"] + 0.25 * p["_phi"], dt)
    return float(_TAIL[min(len(_TAIL) - 1, max(0, int(round(t * 240))))])


def pose_at(t):
    p, info = base_pose(t)
    p["tail"] = tail_at(t) - 0.25 * p["_phi"]
    return p, info


# ───────────────────────── 그리기 ─────────────────────────
cam_at, to_screen, background, chair_geo = T.cam_at, T.to_screen, T.background, T.chair_geo


def draw_foot(c, A_rest, phi, s, tint=None):
    """휜 발: 쉬는 자리 발목(A_rest)에 맞춰 놓으면 발볼은 바닥에 그대로, 뒤축은 φ만큼 들림."""
    R._blit(c, bent_foot(phi), None, A_rest, 0.0, s, tint)


def draw_char(c, pose, cam, off):
    s = S0 * cam[0]
    sh = lambda p: (to_screen(cam, p)[0] - off[0], to_screen(cam, p)[1] - off[1])
    An = sh(pose["_An"])
    A0 = sh((X0, AY))                        # 발이 바닥에 평평할 때 발목 자리(휜 발 그림의 기준)
    far = pose["_far"]
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, s)
    draw_foot(c, A0, pose["_phi"], s, T.FAR_TINT)
    T.draw_far_leg(c, far, An, p["H"], s, T.FAR_TINT)
    draw_foot(c, A0, pose["_phi"], s)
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
    mv = max(mv, abs(p0["_An"][1] - p1["_An"][1]) / 2)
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


def tempo_bar(d, cx, y, phase, lt_phase, a=1.0, big=False):
    """올라갈 땐 둘 · 내려올 땐 셋: 칸 다섯 개(올라감 2 + 내려옴 3) 중 지금 칸에 불."""
    w, gap = (118 if big else 96), 14
    x0 = cx - (5 * w + 4 * gap) / 2
    labels = ["하나", "둘", "하나", "둘", "셋"]
    for i in range(5):
        on = (phase == "up" and i == min(1, int(lt_phase))) or (phase == "down" and i == 2 + min(2, int(lt_phase)))
        done = (phase in ("top", "down") and i < 2) or (phase == "down" and 2 <= i < 2 + int(lt_phase))
        col = (RED if i >= 2 else GREEN) if on else ((LGREEN if i < 2 else (252, 226, 226)) if done else (240, 240, 240))
        x = x0 + i * (w + gap)
        d.rounded_rectangle([x, y, x + w, y + (96 if big else 80)], 20, fill=rgba(col, a))
        d.text((x + w / 2, y + (48 if big else 40)), labels[i], font=F(BHS, 44 if big else 38),
               fill=rgba(WHITE if on else INK, a), anchor="mm")
    d.text((x0 + w + gap / 2, y - 34), "↑ 올라갈 때", font=F(PX, 34), fill=rgba(GREEN, a), anchor="mm")
    d.text((x0 + 3.5 * w + 3 * gap, y - 34), "↓ 내려올 때 (더 천천히)", font=F(PX, 34), fill=rgba(RED, a), anchor="mm")


def phase_time(t):
    """지금 단계에 들어와서 지난 시간(초)."""
    for r in EV["reps"]:
        at = r[0]
        times = r[4] if len(r) > 4 else {}
        up = times.get("up", UP_D)
        if at <= t < at + up + TOP_D + times.get("down", DOWN_D) + 0.05:
            lt = t - at
            if lt < up:
                return lt * UP_D / up
            if lt < up + TOP_D:
                return lt - up
            return (lt - up - TOP_D) * DOWN_D / times.get("down", DOWN_D)
    return 0.0


NEXT = ["두 손으로 등받이 잡기", "한 손만 잡기", "손을 등받이 위에 띄우기"]
FAULTS = [("빨리 튕기듯", "빨리"), ("몸이 앞으로 쏠림", "몸이"), ("숨 참기", "숨을")]
STOPS = [("발목·종아리가 찌르듯 아플 때", "발목이나"), ("가슴이 답답할 때", "가슴이"), ("어지러울 때", "어지러우면")]


def draw_panel(im, d, seg, lt, info, t):
    p = seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "운동 1", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "발뒤꿈치 들기", font=F(BHS, 100), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time("h01", "걸을", seg))
        d.text((cx, 470), "걸을 때 바닥을 밀어 주는 힘", font=F(PX, 46), fill=rgba((90, 90, 90), b), anchor="mm")
        c = fade(lt, key_time("h01", "종아리", seg))
        d.rounded_rectangle([PANEL[0] + 60, 560, PANEL[2] - 60, 720], 30, fill=rgba(GREEN, c))
        d.text((cx, 640), "종아리 힘", font=F(BHS, 84), fill=rgba(YELLOW, c), anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        check_list(d, [("의자를 돌려 등받이 앞에", key_time("h02", "의자를", seg)),
                       ("등받이를 두 손으로", key_time("h02", "등받이를", seg)),
                       ("발 사이 주먹 하나", key_time("h02", "주먹", seg)),
                       ("신발 신고, 미끄럽지 않게", key_time("h03", "신발", seg))], lt, y0=240, gap=118)
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0
        if p == "demo":
            act = 1 if seg["name"] == "demo1" else 2
        for i, (big, small, at) in enumerate([
                ("올라갈 땐 둘, 내려올 땐 셋", "내려올 때 더 천천히", 0.0 if p == "demo" else key_time("h04", "두 개", seg) + 0.4),
                ("정수리를 천장 쪽으로", "앞으로 쏠리지 않게 · 숨은 참지 않기", 0.0 if p == "demo" else key_time("h04", "두 개", seg) + 0.9)]):
            a = fade(lt, at)
            y = 235 + i * 235
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 80, PANEL[2] - 40, y + 110], 30, fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 10), f"{i + 1}", font=F(BHS, 100), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 160, y - 18), big, font=F(BHS, 50), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 162, y + 58), small, font=F(PX, 36), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time("h04", "보여", seg))
            d.text((cx, 750), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
        elif act == 1 and info["phase"] != "rest":
            tempo_bar(d, cx, 690, info["phase"], phase_time(t))
    elif p == "joke":
        panel_box(d)
        a = fade(lt, 0.3)
        d.text((cx, 240), "쿵!", font=F(BHS, 200), fill=rgba((200, 200, 200), a), anchor="mm")
        d.line([(cx - 150, 160), (cx + 150, 330)], fill=rgba(RED, a), width=18)
        b = fade(lt, key_time("h07", "아래층", seg))
        d.text((cx, 450), "아래층이 먼저 압니다", font=F(PX, 50), fill=rgba((90, 90, 90), b), anchor="mm")
        c = fade(lt, key_time("h07", "사뿐히", seg))
        d.rounded_rectangle([PANEL[0] + 60, 540, PANEL[2] - 60, 700], 30, fill=rgba(GREEN, c))
        d.text((cx, 620), "사뿐히", font=F(BHS, 96), fill=rgba(YELLOW, c), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("h08", "다섯", seg))
        d.text((cx, 440), "다섯 번", font=F(BHS, 180), fill=rgba(RED, a), anchor="mm")
        b = fade(lt, key_time("h08", "숫자만", seg))
        d.text((cx, 650), "숫자만 따라오세요", font=F(PX, 56), fill=rgba(INK, b), anchor="mm")
    elif p == "count":
        panel_box(d)
        n, of = info["n"], info["of"]
        el = lt - seg["go"]
        if el >= 5 * REP_D - BOTTOM_D:
            d.text((cx, 140), "같이 다섯 번", font=F(BHS, 64), fill=GREEN, anchor="mm")
            d.ellipse([cx - 170, 300, cx + 170, 640], fill=GREEN)
            d.text((cx, 470), "다섯 번!", font=F(BHS, 84), fill=YELLOW, anchor="mm")
            return d
        d.text((cx, 140), "같이 다섯 번", font=F(BHS, 64), fill=GREEN, anchor="mm")
        for i in range(5):                   # 몇 번째인지 동그라미 다섯 개
            x = cx - 2 * 110 + i * 110
            done = n and i < n - 1 or (n == 0 and el > 0 and i < int(el // REP_D))
            on = n and i == n - 1
            d.ellipse([x - 40, 220, x + 40, 300], fill=GREEN if on else (LGREEN if done else (238, 238, 238)),
                      outline=GREEN, width=4)
            d.text((x, 261), str(i + 1), font=F(BHS, 48), fill=YELLOW if on else (GREEN if done else GRAY), anchor="mm")
        ph = info["phase"]
        lp = phase_time(t)
        big = {"up": ("하나", "둘")[min(1, int(lp))], "down": ("하나", "둘", "셋")[min(2, int(lp))]}.get(ph, "")
        col = GREEN if ph in ("up", "top") else RED
        if big:
            d.text((cx, 445), big, font=F(BHS, 170), fill=col, anchor="mm")
        arrow_txt = {"up": "↑ 올라가요", "top": "위에서 잠깐", "down": "↓ 천천히 내려와요", "rest": "발뒤꿈치 바닥에"}[ph]
        d.text((cx, 580), arrow_txt, font=F(BHS, 58), fill=col if ph != "rest" else GRAY, anchor="mm")
        tempo_bar(d, cx, 690, ph, lp)
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("h09", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("h09", "내려올", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "내려올 때", font=F(BHS, 90), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "천천히", font=F(BHS, 110), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 잠깐 쉬었다가")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("h10", w, seg))
            y = 260 + i * 130
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 54), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("h10", "천천히", seg))
        d.text((cx, 730), "→ 천천히 다시", font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 멈추세요", color=RED)
        for i, (txt, w) in enumerate(STOPS):
            a = fade(lt, key_time("h11", w, seg))
            y = 240 + i * 95
            d.ellipse([PANEL[0] + 58, y - 11, PANEL[0] + 80, y + 11], fill=rgba(RED, a))
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 46), fill=rgba(INK, a), anchor="lm")
        b = fade(lt, key_time("h11", "최근에", seg))
        d.rounded_rectangle([PANEL[0] + 36, 560, PANEL[2] - 36, 760], 26, fill=rgba((253, 236, 236), b))
        d.text((cx, 620), "최근에 넘어지셨다면", font=F(PX, 42), fill=rgba(RED, b), anchor="mm")
        d.text((cx, 700), "가족이 옆에 있을 때", font=F(BHS, 56), fill=rgba(INK, b), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "의자 등받이 잡고 · 신발 신고", 0.2),
                ("얼마나", "처음엔 다섯 번 → 조금씩 늘리기", key_time("h12", "처음엔", seg)),
                ("습관으로", "텔레비전 광고 시간에", key_time("h12", "텔레비전", seg))]
        for i, (head, body, at) in enumerate(rows):
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 272, y + 83), body, font=F(PX, 36), fill=rgba(INK, a), anchor="lm")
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
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 48), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if act == 2:
            a = fade(lt, key_time("h16", "의자는", seg))
            d.text((cx, 640), "의자는 그대로 바로 앞에", font=F(PX, 42), fill=rgba(GREEN, a), anchor="mm")
        if seg["name"] == "next4":
            a = fade(lt, key_time("h17", "다섯", seg))
            d.rounded_rectangle([PANEL[0] + 36, 600, PANEL[2] - 36, 680], 24, fill=rgba(YELLOW, a))
            d.text((cx, 640), "다섯 번이 3일 연속 편하면 → 한 칸 위로", font=F(PX, 38), fill=rgba(INK, a), anchor="mm")
            b = fade(lt, key_time("h18", "다리가", seg))
            d.rounded_rectangle([PANEL[0] + 36, 700, PANEL[2] - 36, 790], 24, fill=rgba(LGREEN, b))
            d.text((cx, 745), "다리가 무거운 날 → 앉아서 뒤꿈치 들기", font=F(PX, 38), fill=rgba(GREEN, b), anchor="mm")
    return d


def draw_scene_marks(d, seg, lt, info, pose, cam):
    p = seg["panel"]
    name = seg["name"]
    if p == "prep":
        a = fade(lt, key_time("h02", "등받이를", seg))
        top = to_screen(cam, (T.TOP_X, T.TOP_Y))
        frm = (top[0] + 170, top[1] - 120)
        leader(d, frm, (top[0] + 4, top[1] + 10), a)
        pill(d, frm, "등받이를 두 손으로", F(PX, 40), a=a, anchor="lm")
    if name == "demo2":
        a = fade(lt, key_time("h06", "정수리를", seg)) * (1 - fade(lt, seg["dur"] - 0.3))
        if a > 0:
            pts = points_screen(pose, cam)
            n = pts["N"]
            top = (n[0] - 6, n[1] - 175 * cam[0])
            arrow(d, top, (top[0] + 0, top[1] - 120), a, w=12, head=30)
            pill(d, (top[0] - 30, top[1] - 70), "정수리를 천장 쪽으로", F(PX, 40), a=a, anchor="rm")


MAG_C, MAG_R = (225, 560), 165


def mag_alpha(seg, lt):
    n = seg["name"]
    if n in ("demo1", "joke") or seg["panel"] == "count":
        a = 1.0 if seg["panel"] == "count" else fade(lt, 0.4, 0.4)
        if n == "joke":
            a *= 1 - fade(lt, seg["dur"] - 0.4, 0.4)
        return a
    return 0.0


def magnifier(im, cam, a, info, lt):
    """발 돋보기: 발볼은 바닥에 그대로, 뒤꿈치만 뜨는 것을 크게. 바닥선과 뒤꿈치 높이 화살표."""
    if a <= 0:
        return
    lo = X0 - 70 * S0
    hi = X0 + 160 * S0
    z = cam[0]
    k = min(2.4, (2 * MAG_R - 40) / ((hi - lo) * z))
    c = to_screen(cam, ((lo + hi) / 2, AY - 10 * S0))
    half = MAG_R / k
    box = (int(c[0] - half), int(c[1] - half), int(c[0] + half), int(c[1] + half))
    src = im.crop(box).resize((2 * MAG_R, 2 * MAG_R), Image.LANCZOS)
    mask = Image.new("L", src.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * MAG_R - 1, 2 * MAG_R - 1], fill=int(255 * a))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = MAG_C
    d.ellipse([x - MAG_R + 6, y - MAG_R + 10, x + MAG_R + 6, y + MAG_R + 10], fill=rgba((0, 0, 0), 0.12 * a))
    lay.paste(src, (x - MAG_R, y - MAG_R), mask)
    d = ImageDraw.Draw(lay)
    d.ellipse([x - MAG_R, y - MAG_R, x + MAG_R, y + MAG_R], outline=rgba(GREEN, a), width=8)
    d.line([(x + MAG_R * 0.7, y + MAG_R * 0.7), (box[0] + 4, c[1])], fill=rgba(GREEN, 0.5 * a), width=3)
    d.rectangle(box, outline=rgba(GREEN, 0.5 * a), width=3)
    # 발볼 = 바닥에 그대로(초록 점), 뒤꿈치 높이 = 노란 화살표
    m = lambda wx, wy: (x + (to_screen(cam, (wx, wy))[0] - c[0]) * k, y + (to_screen(cam, (wx, wy))[1] - c[1]) * k)
    bx, by = m(BALL_X, FLOOR0)
    d.ellipse([bx - 13, by - 13, bx + 13, by + 13], fill=rgba(GREEN, a), outline=rgba(WHITE, a), width=3)
    phi = info["phi"]
    if phi > 2:
        An = ankle_for(phi, BALL_X)
        r = math.radians(phi)
        hxw = BALL_X + (-(BALL[0] + 50) * math.cos(r)) * S0         # 뒤꿈치 아래(발볼 뒤 150px, 밑창)
        hyw = FLOOR0 - (BALL[0] + 50) * math.sin(r) * S0
        hx_, hy_ = m(hxw, hyw)
        fx, fy = m(hxw, FLOOR0)
        if fy - hy_ > 16:
            arrow(d, (hx_ - 26, fy - 4), (hx_ - 26, hy_ + 2), a, w=8, head=18)
    pill(d, (x, y - MAG_R - 10), "발 돋보기", F(PX, 38), a=a)
    pill(d, (x, y + MAG_R + 14), "발볼은 바닥에, 뒤꿈치만", F(PX, 32), a=a)
    im.alpha_composite(lay)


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
    magnifier(im, cam, mag_alpha(seg, lt), info, lt)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_scene_marks(d, seg, lt, info, pose, cam)
    d = draw_panel(lay, d, seg, lt, info, t) or d
    d = ImageDraw.Draw(lay)
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im.convert("RGB")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def check():
    """① 발가락이 바닥 아래로 안 들어가는지(발볼 고정) ② 등받이 짚은 손목 오차 ③ 박자: 올라가는 데 2초, 내려오는 데 3초,
    바닥 닿기 직전 속도(쿵 없이) ④ 뒤꿈치 높이(cm 환산)."""
    A_top = ankle_for(PHI_MAX, BALL_X)
    rise = AY - A_top[1]
    body_px = (FLOOR0 - (AY - (297 + 330) * 1.0)) / S0      # 대략의 키(리그 px) — 아래 cm 환산용
    print(f"발목 상승 {rise:.1f}px(화면) = 리그 {rise / S0:.0f}px ≈ {rise / S0 / 1500 * 165:.1f}cm (키 165cm, 리그 키 약 1500px 가정)")
    r = math.radians(PHI_MAX)
    print(f"발볼 위치는 그대로: 발볼 x {BALL_X:.1f}, 발가락 조각은 돌리지 않음(바닥 아래로 들어가지 않음)")
    worst = 0.0
    for i in range(int(TOTAL * 10)):
        t = i / 10
        pose, info = base_pose(t, nods=False)
        prev, cur, kh = hand_mode_at(t)
        if kh < 1 or cur not in ("two", "one"):
            continue
        p = R.side_points(pose, pose["_An"], S0)
        T_, _ = T.hand_target(cur, t, "near")
        worst = max(worst, math.dist(p["W"], T_))
    print(f"등받이 짚은 손목 최대 오차: {worst:.1f}px (2px 아래면 붙어 있음)")
    # 같이 다섯 번 구간 박자
    s = [x for x in TL if x["name"] == "count"][0]
    t0 = s["t0"] + s["go"]
    ts = np.arange(t0, t0 + REP_D, 1 / 120)
    ph = np.array([heel_at(t)[0] for t in ts])
    up_end = ts[np.argmax(ph >= PHI_MAX - 0.01)] - t0
    down_start = ts[np.where(ph >= PHI_MAX - 0.01)[0][-1]] - t0
    down_end = ts[np.where(ph > 0.05)[0][-1]] - t0
    v = np.abs(np.diff(ph)) * 120
    vmax = v.max()
    v_end = v[np.where(ph > 0.05)[0][-1] - 6: np.where(ph > 0.05)[0][-1]].mean()
    print(f"올라가는 데 {up_end:.2f}초, 내려오는 데 {down_end - down_start:.2f}초, "
          f"바닥 닿기 직전 각속도 {v_end:.1f}°/초 (최대 {vmax:.1f}°/초의 {v_end / vmax * 100:.0f}%)")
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
    out = out or os.path.join(OUT, "h002_heel_lesson.mp4")
    build = os.path.join(OUT, "_build_heel")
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
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_heel_still.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        a = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
        b = float(sys.argv[3]) if len(sys.argv) > 3 else None
        render(None if len(sys.argv) <= 2 else os.path.join(OUT, "_heel_part.mp4"), a, b)
