"""H001 B6 운동 1 — 일자로 서기 세 칸 사다리 따라하기 수업 (트레이너 수업형, 1080p).

의자 앉았다 일어나기 수업판(h001_sts_lesson.py)과 같은 틀:
  ① 준비(의자 등받이 앞) → ② 첫 시연(요점 두 개: 앞의 한 점 / 발은 떼지 않기) → ③ 세 칸(나란히 → 반 일자 → 일자)
  → ④ 같이 10초, 발 바꿔 한 번 더(숫자만) → ⑤ 칭찬 + 딱 하나 → ⑥ 실수·멈춤 → ⑦ 세 칸(안전하게·얼마나·습관으로)
  → ⑧ 다음 단계 네 칸 + 올라가는 기준
근거: 대본 docs/h001_fall_script.md 65~73(옛 문장), 동작 카드 M001, CDC STEADI 4단계 균형 검사 [F8], 트레이너 대사 규칙(운동처방 KB 2부 13장)
몸: 옆모습 리그(trainer_rig) + 건너편 다리를 따로(어둡게) 그려 발 앞뒤 자리를 보여 준다.
    발은 한 번에 한 발만 옮기고(들고 → 내려놓기), 엉덩이는 두 발 사이를 따라가며 서는 자리가 좁을수록 앞뒤로 더 흔들린다.
    손은 의자 등받이 위(짚기·한 손·띄우기·더 멀리) — 두 관절 IK로 손이 등받이에 붙어 있고 몸만 흔들린다.

python3 h001_tandem_lesson.py tts            → assets/voice/h001_tandem/*.wav
python3 h001_tandem_lesson.py still 12.5     → output/_tandem_still.png
python3 h001_tandem_lesson.py check          → 발 자리 검사(일자에서 앞발 뒤꿈치 = 뒷발 발끝, 손이 닿는지)
python3 h001_tandem_lesson.py render         → output/h001_tandem_lesson.mp4
python3 h001_tandem_lesson.py export_long    → 롱폼 65번 자리에 넣기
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
import exercise_scene as ES  # noqa: E402
import h001_feet_ladder as FEET  # noqa: E402
import h001_sts_lesson as L  # noqa: E402  (그리기 도구·폰트·패널 틀을 같이 씀)
import h001_tts as TTS  # noqa: E402
import trainer_motion as M  # noqa: E402
import trainer_rig as R  # noqa: E402

W, H, FPS = L.W, L.H, L.FPS
CREAM, GREEN, YELLOW, INK, RED = L.CREAM, L.GREEN, L.YELLOW, L.INK, L.RED
LGREEN, WHITE, GRAY = L.LGREEN, L.WHITE, L.GRAY
BHS, PX, PB = L.BHS, L.PX, L.PB
F, fade, rgba, pill, leader, arrow = L.F, L.fade, L.rgba, L.pill, L.leader, L.arrow
panel_box, panel_title, smooth01, PANEL = L.panel_box, L.panel_title, L.smooth01, L.PANEL
VOICE = os.path.join(HERE, "assets", "voice", "h001_tandem")
OUT = os.path.join(HERE, "output")
SAFETY = "튼튼한 의자 등받이를 바로 앞에 두고 · 어지럽거나 최근 넘어지셨다면 혼자 하지 마세요"

# ───────────────────────── 대사 (대본 65~73 + 동작 카드 M001을 수업 순서로) ─────────────────────────
LINES = {
    "f01": "첫 번째는 방금 도전한 일자로 서기입니다. 10초가 아직 어려우셔도 괜찮아요. 세 칸 사다리로 올라가면 됩니다.",
    "f02": "준비부터 할게요. 튼튼한 의자 등받이를 바로 앞에 두고 서세요. 싱크대 앞도 좋습니다.",
    "f04": "제가 먼저 한 번 보여 드릴게요. 요점은 딱 두 개입니다.",
    "f05": "하나. 앞의 한 점을 봅니다. 눈은 뜨고요.",
    "f06": "둘. 발은 떼지 않습니다. 몸은 조금 흔들려도 괜찮아요. 발만 그대로.",
    "f07": "이제 세 칸으로 올라가 볼게요. 아까 균형 검사에 나오는 순서 그대로입니다.",
    "f08": "첫째 칸, 두 발을 나란히 붙이고 서기. 처음엔 두 손으로 등받이를 짚으셔도 됩니다.",
    "f09": "둘째 칸, 반 일자. 한 발을 반 발짝 앞으로, 앞발 안쪽이 뒷발 엄지발가락에 닿게요.",
    "f10": "셋째 칸, 일자. 앞발 뒤꿈치를 뒷발 발끝에 붙입니다. 손은 등받이 바로 위에 띄워 두세요.",
    "f11": "흔들려서 손이 등받이에 닿아도 괜찮아요. 잠깐 짚었다가, 다시 띄우면 됩니다.",
    "f12": "오늘은 편한 칸에서, 저와 같이 열을 세어 볼게요. 발을 바꿔서 두 번입니다.",
    "c0": "앞의 한 점 보고, 시작.",
    "c1": "하나.", "c2": "둘.", "c3": "셋.", "c4": "넷.", "c5": "다섯.",
    "c6": "여섯.", "c7": "일곱.", "c8": "여덟.", "c9": "아홉.", "c10": "열.",
    "f13": "발 바꿔서, 한 번 더요.",
    "f14": "잘하셨어요. 딱 하나만 기억하세요. 눈은, 앞의 한 점.",
    "f15": "눈을 감거나, 발밑을 내려다보거나, 의자에 몸을 기대고 있다면, 잠깐 멈추고 앞의 한 점부터 다시 보세요.",
    "f16": "어지럽거나 크게 휘청하면, 바로 두 손으로 등받이를 잡으세요. 최근에 넘어지셨거나 어지럼이 있는 분은, 가족이 옆에 있을 때 하시고요.",
    "f17": "칸마다 10초씩, 발을 바꿔서 두 번. 매일 하시고, 달력에 오늘의 초를 적어 두세요.",
    "f18": "다음 단계는 이렇게, 네 칸으로 올라갑니다.",
    "f19": "일 단계. 두 발 나란히 붙이고 서기.",
    "f20": "이 단계. 반 일자, 한 발을 반 발짝 앞으로.",
    "f21": "삼 단계. 일자, 앞발 뒤꿈치를 뒷발 발끝에.",
    "f22": "사 단계. 일자로 서서, 띄운 손을 등받이에서 조금씩 더 멀리. 익숙해지면 손을 내려 봅니다. 의자는 그대로 바로 앞에 두고요.",
    "f23": "한 칸에서 10초가 사흘 연속 편하시면, 그때 한 칸만 올라가세요.",
    "f24": "서두르지 않으셔도 됩니다. 흔들리는 날은 한 칸 내려와도 괜찮아요.",
}
SUBTEXT = {"f05": "하나. 【앞의 한 점】을 봅니다. 눈은 뜨고요.",
           "f06": "둘. 【발은 떼지 않습니다.】 몸은 조금 흔들려도 괜찮아요. 발만 그대로.",
           "f14": "잘하셨어요. 딱 하나만 기억하세요. 【눈은, 앞의 한 점.】"}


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
    return _DUR.get(k, 1.0)


# ───────────────────────── 무대(기준 좌표 = 카메라 배율 1) ─────────────────────────
S0, FLOOR0 = L.SCALE0, L.FLOOR0
X0 = 560.0                                   # 뒷발(나란히일 때 두 발) 발목 x
AY = FLOOR0 - (1490 - 1425) * S0             # 발목 높이
FL = 200 * S0                                # 발 길이(뒤꿈치 55 + 발끝 145, 리그 기준)
SEAT_Y = FLOOR0 - 343 * S0                   # 의자 앉는 면(앉았다 일어나기 수업판과 같은 의자)
BX = X0 + 150.0                              # 의자 뒤 다리·등받이 기둥 x(일자에서 앞발 끝이 앉는 판 밑으로 조금 들어감)
FRONT_X = BX + 360 * S0
TOP_Y = SEAT_Y - 470 * S0                    # 등받이 위
TOP_X = BX - 1 * S0
O = L.O

_META, _P = R._load("side")
_J, _REST = _META["joints"], _META["rest"]


def _clean_parts():
    """이 수업에서만 쓰는 부품 손질(기준 그림에서 잘라 온 흔적):
    ① 발: 기준 그림의 건너편 신발 일부와 바닥 그림자 조각이 붙어 있음 → 이쪽 신발 윤곽만 남김(건너편 발은 따로 그림)
    ② 손: 기준 그림에서 손이 검정 바지 앞에 있어 가장자리에 바지 색 테두리 → 어두운 테두리를 지움(손이 크림 바탕 앞에 옴)"""
    import cv2
    im, pv = _P["foot"]
    # 신발 윤곽: 발등 선(목 → 발끝)을 부드러운 곡선으로 다시 긋고, 빈 곳은 둘레 신발 색으로 메움
    top = [(110, 0), (111, 14), (122, 21), (140, 30), (160, 42), (178, 54), (193, 65), (203, 75), (207, 84)]
    xs = np.array([q[0] for q in top], float)
    ys = np.array([q[1] for q in top], float)
    tt = np.linspace(0, 1, len(top))
    tf = np.linspace(0, 1, 60)
    curve = list(zip(np.interp(tf, tt, xs), np.interp(tf, tt, ys)))
    poly = np.array([(14, 0)] + curve + [(200, 92), (170, 97), (100, 98), (40, 92), (18, 86), (14, 60)], np.int32)
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.fillPoly(m, [poly], 1)
    a = im[..., 3]
    rgb = np.clip(im[..., :3] / np.maximum(a, 1e-4)[..., None], 0, 1)
    hole = (a < 0.9).astype(np.uint8)            # 밖도 모두 '모름'으로 둬야 신발 색으로만 메워짐
    rgb8 = cv2.inpaint((rgb * 255).astype(np.uint8), hole, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    na = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    _P["foot"] = (np.dstack([rgb8 * na[..., None], na]).astype(np.float32), pv)
    # ③ 정강이: 발목 옆에 기준 그림의 건너편 신발 끈 부분이 붙어 있음 → 바지 앞선(x≥118) 아래쪽을 지움
    im, pv = _P["shank"]
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    cut = np.clip((xx - 116) / 3.0, 0, 1) * np.clip((yy - 270) / 3.0, 0, 1)
    _P["shank"] = (im * (1 - cut)[..., None].astype(np.float32), pv)
    im, pv = _P["hand"]
    a = np.maximum(im[..., 3], 1e-4)
    bright = (im[..., :3] / a[..., None]).mean(2)
    keep = np.clip((bright - 0.30) / 0.15, 0, 1)
    keep = cv2.erode(keep, np.ones((2, 2), np.uint8))
    _P["hand"] = (im * keep[..., None], pv)


_clean_parts()
LS = math.dist(_J["A"], _J["K"]) * S0       # 정강이
LT = math.dist(_J["H"], _J["K"]) * S0       # 허벅지
LA1 = math.dist(_J["S"], _J["E"]) * S0      # 위팔
LA2 = math.dist(_J["E"], _J["W"]) * S0      # 아래팔
STAND = L.m_to_pose(L.STAND_M)
HIP_DX0 = 7.5                                # 바로 섰을 때 엉덩관절이 발목보다 앞(기준 좌표 px)

STANCES = {"side": (0.0, 0.0), "semi": (0.5, 0.0), "tandem": (1.0, 0.0), "tandem_l": (0.0, 1.0)}
# (이쪽 발 = 오른발, 건너편 발 = 왼발)의 발목 자리, 발 길이 단위. 옆에서 보면 오른쪽 옆모습 → 이쪽이 오른발
STANCE_NAME = {"side": "두 발 나란히", "semi": "반 일자", "tandem": "일자 (오른발 앞)", "tandem_l": "일자 (왼발 앞)"}

# 손 자리(손목 목표, 기준 좌표). on = 등받이 짚기, hover = 바로 위에 띄움, far = 더 멀리, hang = 내림
HAND_ON = (TOP_X - 30 * S0 * 2, TOP_Y - 12 * S0)
HAND_HOVER = (TOP_X - 26 * S0 * 2, TOP_Y - 78 * S0)


# ───────────────────────── 시간표 ─────────────────────────
WIDE = (1.0, 640.0, 480.0)
DEMO = (1.06, 640.0, 470.0)
LOW = (1.08, 645.0, 490.0)                   # 단계 보여 줄 때(몸 전체 + 왼쪽에 발 돋보기)
CLOSE = (1.2, 630.0, 470.0)


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step, counts=[])
    s.update(kw)
    return s


STEP_D = 1.0                                 # 한 발 옮기기(들고·옮기고·내려놓기)


def build_timeline():
    d = dur_of
    T = []
    ev = dict(steps=[], hands=[], wobble=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        T.append(s)
        t += s["dur"]
        return s

    def step(at, foot, to):                  # 절대 시각
        ev["steps"].append((at, STEP_D, foot, to))

    def hands(at, mode, dur=0.7):
        ev["hands"].append((at, mode, dur))

    hands(-1, "two", dur=0.01)
    add(seg("intro", 0.5 + d("f01") + 0.6, [("f01", 0.5)], cam=(WIDE, (1.03, 640, 472)), panel="intro"))
    add(seg("prep", 0.3 + d("f02") + 0.6, [("f02", 0.3)], cam=((1.03, 640, 472), (1.06, 660, 480)), panel="prep"))
    add(seg("points", 0.3 + d("f04") + 0.5, [("f04", 0.3)], cam=(WIDE, DEMO), panel="points"))
    # 첫 시연: '하나. 앞의 한 점' 동안 오른발을 일자로 옮기고 손을 띄움, '둘. 발은 떼지 않기' 동안 흔들림
    f06_at = 0.2 + d("f05") + 0.5
    s = add(seg("demo", f06_at + d("f06") + 1.4, [("f05", 0.2), ("f06", f06_at)], cam=(DEMO, DEMO), panel="demo"))
    step(s["t0"] + 0.9, "near", 1.0)
    hands(s["t0"] + 2.2, "hover")
    ev["wobble"].append((s["t0"] + f06_at + 1.6, 2.6, 1.0))
    s = add(seg("lvl0", 0.3 + d("f07") + 0.5, [("f07", 0.3)], cam=(DEMO, LOW), panel="ladder", step=None))
    step(s["t0"] + 0.5, "near", 0.0)
    hands(s["t0"] + 1.6, "two")
    for k, (line, stance, hm) in enumerate((("f08", 0.0, "two"), ("f09", 0.5, "one"), ("f10", 1.0, "hover"))):
        s = add(seg(f"lvl{k + 1}", 0.3 + d(line) + 0.9, [(line, 0.3)],
                    cam=(LOW, LOW), panel="ladder", step=k))
        if k:
            step(s["t0"] + 0.35 + d(line) * 0.25, "near", stance)
            hands(s["t0"] + 0.3 + d(line) * (0.05 if k == 1 else 0.62), hm)
    s = add(seg("touch", 0.3 + d("f11") + 0.8, [("f11", 0.3)], cam=(LOW, DEMO), panel="ladder", step=2))
    ev["wobble"].append((s["t0"] + 0.4, 1.6, 2.2))                # 크게 휘청 → 손이 등받이에 닿음
    hands(s["t0"] + 0.9, "on", dur=0.35)
    hands(s["t0"] + 0.3 + d("f11") * 0.72, "hover", dur=0.8)
    add(seg("invite", 0.3 + d("f12") + 0.5, [("f12", 0.3)], cam=(DEMO, CLOSE), panel="invite"))

    def count_seg(name, voice, c_start, foot_label):
        go = c_start + d("c0") + 0.15            # 이때부터 10초(숫자는 1초마다, 대사 규칙: 세는 동안 숫자만)
        voice = list(voice) + [("c0", c_start)] + [(f"c{i}", go + i - 0.08) for i in range(1, 11)]   # 소리 시작이 숫자판과 같이
        sg = seg(name, go + 10.9, voice, cam=(WIDE, (1.04, 640, 475)), panel="count", foot=foot_label)
        sg["go"] = go
        return sg

    add(count_seg("count1", [], 0.3, "오른발 앞"))
    # 발 바꾸기: 오른발 뒤로(나란히) → 왼발 앞으로(일자), 다 옮긴 뒤 시작
    s = add(count_seg("count2", [("f13", 0.3)], max(0.3 + d("f13") + 0.25, 0.35 + 2 * STEP_D + 0.45), "왼발 앞"))
    step(s["t0"] + 0.35, "near", 0.0)
    step(s["t0"] + 0.35 + STEP_D + 0.15, "far", 1.0)
    s = add(seg("praise", 0.3 + d("f14") + 0.6, [("f14", 0.3)], cam=(CLOSE, (1.24, 630, 480)), panel="praise"))
    step(s["t0"] + 0.4, "far", 0.0)
    hands(s["t0"] + 1.0, "two")
    add(seg("faults", 0.3 + d("f15") + 0.6, [("f15", 0.3)], cam=(DEMO, DEMO), panel="faults"))
    s = add(seg("stop", 0.3 + d("f16") + 0.6, [("f16", 0.3)], cam=(DEMO, (1.1, 640, 475)), panel="stop"))
    hands(s["t0"] + 0.3 + d("f16") * 0.22, "grip", dur=0.3)
    hands(s["t0"] + 0.3 + d("f16") * 0.6, "two", dur=0.8)
    ev["wobble"].append((s["t0"] + 0.3 + d("f16") * 0.08, 1.2, 1.6))
    add(seg("dose", 0.3 + d("f17") + 0.8, [("f17", 0.3)], cam=(WIDE, (1.03, 640, 475)), panel="dose"))
    add(seg("next0", 0.3 + d("f18") + 0.5, [("f18", 0.3)], cam=(DEMO, DEMO), panel="next", step=None))
    for k, (line, stance, hm) in enumerate((("f19", 0.0, "two"), ("f20", 0.5, "one"), ("f21", 1.0, "hover"),
                                            ("f22", 1.0, "far"))):
        s = add(seg(f"next{k + 1}", 0.3 + d(line) + 0.7, [(line, 0.3)], cam=(LOW, (1.1, 645, 492)),
                    panel="next", step=k))
        if k in (1, 2):
            step(s["t0"] + 0.4, "near", stance)
        if k:
            hands(s["t0"] + 0.5 + (STEP_D if k in (1, 2) else 0.0), hm, dur=1.0 if k == 3 else 0.7)
        if k == 3:                            # '익숙해지면 손을 내려 봅니다'
            hands(s["t0"] + 0.3 + d(line) * 0.52, "hang", dur=1.2)
    s = add(seg("next5", 0.3 + d("f23") + 0.4 + d("f24") + 1.2, [("f23", 0.3), ("f24", 0.3 + d("f23") + 0.4)],
                cam=(DEMO, (1.05, 640, 472)), panel="next", step=None))
    hands(s["t0"] + 0.3, "two")               # 손을 먼저 등받이에 짚고 → 발을 나란히
    step(s["t0"] + 1.2, "near", 0.0)
    tot = 0.0
    for sg in T:
        sg["t0"] = tot
        tot += sg["dur"]
    ev["steps"].sort()
    ev["hands"].sort()
    return T, tot, ev


TL, TOTAL, EV = build_timeline()


def seg_at(t):
    for s in TL:
        if t < s["t0"] + s["dur"]:
            return s
    return TL[-1]


# ───────────────────────── 소리 · 말할 때 고개 ─────────────────────────

def build_audio():
    sr = TTS.SR
    buf = np.zeros(int((TOTAL + 1) * sr), np.float32)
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


# ───────────────────────── 발 · 엉덩이 · 손(시각 → 자세) ─────────────────────────

def feet_at(t):
    """(이쪽 발목 오프셋, 건너편 발목 오프셋)[발 길이 단위], 들린 높이(px), 옮기는 발, 진행률."""
    pos = {"near": 0.0, "far": 0.0}
    lift = {"near": 0.0, "far": 0.0}
    moving, k_mov = None, 0.0
    for at, dur, foot, to in EV["steps"]:
        if t >= at + dur:
            pos[foot] = to
        elif t > at:
            k = (t - at) / dur
            # 무게 옮기기(0~0.25) → 들고 옮기고(0.25~0.85) → 내려놓기
            q = smooth01((k - 0.22) / 0.63)
            pos[foot] = pos[foot] + (to - pos[foot]) * q
            lift[foot] = 26 * S0 * math.sin(math.pi * min(1.0, max(0.0, (k - 0.2) / 0.62))) ** 1.2
            moving, k_mov = foot, k
            break
    return pos, lift, moving, k_mov


def wobble_at(t):
    v = 0.0
    for at, dur, amp in EV["wobble"]:
        if at < t < at + dur:
            u = (t - at) / dur
            v += amp * math.sin(2 * math.pi * u * 1.5) * math.sin(math.pi * u) ** 0.7
    return v


HAND_FACTOR = {"two": 0.45, "grip": 0.3, "on": 0.45, "one": 0.7, "hover": 1.0, "far": 1.2, "hang": 1.2}


def hand_mode_at(t):
    """(이전 모드, 지금 모드, 섞는 비율)."""
    prev, cur, k = "two", "two", 1.0
    for at, mode, dur in EV["hands"]:
        if t >= at:
            prev, cur = cur, mode
            k = smooth01((t - at) / max(1e-3, dur))
    return prev, cur, k


def ik_leg(A, Hp, knee_fwd=True):
    """발목 A → 엉덩관절 Hp: 리그 각도(shank: 위쪽 연직 기준, thigh: 아래쪽 연직 기준)."""
    dx, dy = Hp[0] - A[0], Hp[1] - A[1]
    d = max(abs(LS - LT) + 1e-3, min(LS + LT - 1e-3, math.hypot(dx, dy)))
    base = math.atan2(dy, dx)
    a = math.acos(max(-1, min(1, (LS * LS + d * d - LT * LT) / (2 * LS * d))))
    cands = [(A[0] + LS * math.cos(base + sg * a), A[1] + LS * math.sin(base + sg * a)) for sg in (1, -1)]
    K = max(cands, key=lambda p: p[0]) if knee_fwd else min(cands, key=lambda p: p[0])
    Hr = (A[0] + dx / math.hypot(dx, dy) * d, A[1] + dy / math.hypot(dx, dy) * d)
    shank = math.degrees(math.atan2(K[0] - A[0], -(K[1] - A[1])))
    thigh = math.degrees(math.atan2(K[0] - Hr[0], K[1] - Hr[1]))
    return shank, thigh, K


def stance_amp(pos):
    w = abs(pos["near"] - pos["far"])
    return 0.35 + 0.85 * min(1.0, w)


def hand_target(mode, t, side):
    bob = (1.6 * math.sin(2 * math.pi * t / 2.3 + (0.7 if side == "far" else 0)) * S0,
           1.3 * math.sin(2 * math.pi * t / 1.7 + 0.4) * S0)
    if mode in ("two", "on", "grip"):
        x, y = HAND_ON
        return (x + (-6 * S0 if side == "far" else 0), y + (4 * S0 if mode == "grip" else 0)), 72.0
    if mode == "one":
        if side == "near":
            return HAND_ON, 72.0
        return None, None
    if mode == "hover":
        x, y = HAND_HOVER
        return (x + bob[0] + (-6 * S0 if side == "far" else 0), y + bob[1]), 48.0
    if mode == "far":                         # 띄운 자리에서 몸 쪽으로 반쯤(아래 arm_for에서 내린 팔과 섞음)
        x, y = HAND_HOVER
        return (x + bob[0] * 1.5 + (-6 * S0 if side == "far" else 0), y + bob[1]), 40.0
    return None, None


def base_pose(t, nods=True):
    s = seg_at(t)
    lt = t - s["t0"]
    pos, lift, moving, k_mov = feet_at(t)
    An = (X0 + pos["near"] * FL, AY - lift["near"])
    Af = (X0 + pos["far"] * FL, AY - lift["far"])
    # 엉덩이: 두 발 사이(+바로 섰을 때 앞쪽 7.5px), 한 발을 옮길 땐 서 있는 발 쪽으로
    mid = (An[0] + Af[0]) / 2
    if moving:
        stand_x = Af[0] if moving == "near" else An[0]
        w = math.sin(math.pi * min(1.0, k_mov)) ** 0.8 * 0.75
        mid = mid * (1 - w) + stand_x * w
    prev, cur, kh = hand_mode_at(t)
    amp = stance_amp(pos) * (HAND_FACTOR[prev] * (1 - kh) + HAND_FACTOR[cur] * kh)
    # 앞뒤 흔들림(발목 전략): 느린 사인 몇 개 + 가끔 바로잡는 작은 움직임
    sway = amp * (0.9 * math.sin(2 * math.pi * t / 3.7) + 0.55 * math.sin(2 * math.pi * t / 1.9 + 1.1)
                  + 0.3 * math.sin(2 * math.pi * t / 1.13 + 2.3)) + wobble_at(t)
    hip_h = 297.0                             # 바로 섰을 때 발목→엉덩관절 높이(기준 좌표 px)
    hx = mid + HIP_DX0 + sway * 2.4
    reach = (LS + LT) * 0.9975
    dxm = max(abs(hx - An[0]), abs(hx - Af[0]))
    hy = AY - math.sqrt(max(1.0, reach ** 2 - dxm ** 2))
    hy = max(hy, AY - hip_h)
    shank_n, thigh_n, _ = ik_leg(An, (hx, hy))
    shank_f, thigh_f, _ = ik_leg(Af, (hx, hy))
    pose = dict(STAND)
    pose["thigh"], pose["shank"] = thigh_n, shank_n
    lean = sway * 0.55                        # 몸 전체가 발목에서 같이 기울어짐(조금 덜)
    pose["pelvis"] = STAND["pelvis"] + lean
    pose["spine"] = STAND["spine"]
    pose["head"] = STAND["head"] - lean * 0.9  # 눈은 앞의 한 점에 그대로
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    if nods:
        e = env_at(t)
        pose["head"] += 2.0 * e * (0.55 + 0.45 * math.sin(2 * math.pi * t * 1.6)) - 0.5
    # 발 앞꿈치: 들 때 발끝이 살짝 내려가고(떼기) 내려놓기 전 발끝이 올라감
    def foot_pitch(foot):
        if moving != foot:
            return 0.0
        k = k_mov
        return 10 * math.sin(math.pi * min(1, max(0, (k - 0.2) / 0.35))) - 6 * math.sin(math.pi * min(1, max(0, (k - 0.55) / 0.35)))
    pose["foot"] = foot_pitch("near")
    pose["_far"] = dict(A=Af, shank=shank_f, thigh=thigh_f, foot=foot_pitch("far"))
    pose["_An"] = An
    # 팔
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
                arm = dict(uarm=uu, farm=ff, hand=hand)
                if mode == "far":
                    arm = {k_: arm[k_] * 0.5 + hang[k_] * 0.5 for k_ in arm}
                out.append(arm)
        a, b = out
        # 손을 옮길 때는 살짝 들어 올렸다 내려놓는 길(가운데서 팔꿈치가 조금 더 굽음)
        lift_k = math.sin(math.pi * kh) if prev != cur else 0.0
        r = {k_: a[k_] * (1 - kh) + b[k_] * kh for k_ in a}
        r["farm"] += 10 * lift_k
        return r

    pose["near"] = arm_for("near", S)
    pose["far"] = arm_for("far", Sf)
    pose["far_vis"] = True
    return pose, dict(seg=s, lt=lt, pos=pos, moving=moving, mode=cur)


_TAIL = None


def tail_at(t):
    global _TAIL
    if _TAIL is None:
        dt = 1 / 240
        n = int((TOTAL + 1) / dt)
        tail = M.Ponytail()
        _TAIL = np.zeros(n, np.float32)
        for i in range(n):
            p, _ = base_pose(i * dt, nods=False)
            _TAIL[i] = tail.step(p["pelvis"] + p["spine"] + p["head"], dt)
    return float(_TAIL[min(len(_TAIL) - 1, max(0, int(round(t * 240))))])


def pose_at(t):
    p, info = base_pose(t)
    p["tail"] = tail_at(t)
    return p, info


# ───────────────────────── 그리기 ─────────────────────────

def cam_at(seg, lt):
    a, b = seg["cam"]
    k = smooth01(lt / max(1e-3, seg["dur"]))
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def to_screen(cam, p):
    z, cx, cy = cam
    return ((p[0] - cx) * z + O[0], (p[1] - cy) * z + O[1])


_BG = {}


def chair_geo(cam):
    s = S0 * cam[0]
    return dict(s=s, seat_y=to_screen(cam, (0, SEAT_Y))[1], front_x=to_screen(cam, (FRONT_X, 0))[0],
                floor=to_screen(cam, (0, FLOOR0))[1], bx=to_screen(cam, (BX, 0))[0])


def background(cam):
    key = tuple(round(v, 3) for v in cam)
    if key in _BG:
        return _BG[key][0].copy(), _BG[key][1]
    g = chair_geo(cam)
    s = g["s"]
    bg = ES.backdrop(W, H, g["floor"] - 40 * s)
    mid = to_screen(cam, (X0 + FL / 2, AY))
    bg.alpha_composite(ES.floor_shadow(W, H, mid[0] + 20 * s, g["floor"], 300 * s))
    chair = ES.chair_layer(W, H, g["seat_y"], g["front_x"], g["floor"], s)
    bg.alpha_composite(chair)
    # 발 앞의 의자 뒤 다리(가까운 쪽)는 사람 발보다 앞에 있으니 따로 떼어 둔다
    x0, x1 = int(g["bx"] - 22 * s), int(g["bx"] + 36 * s)
    y0 = int(g["seat_y"] + 34 * s)
    front_leg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if x1 > x0:
        front_leg.paste(chair.crop((x0, y0, x1, H)), (x0, y0))
    if len(_BG) > 64:
        _BG.clear()
    _BG[key] = (bg, front_leg)
    return bg.copy(), front_leg


def draw_far_leg(canvas, far, A, H_, s, tint):
    """건너편 다리(왼다리): 발 → 정강이 → 허벅지. 엉덩관절은 이쪽 다리와 같은 자리."""
    layer = np.zeros_like(canvas)
    K = np.add(A, R._vec(far["shank"], math.dist(_J["A"], _J["K"]) * s, up=True))
    R._blit(layer, _P["foot"], None, A, far["foot"], s)
    R._blit(layer, _P["shank"], None, tuple(K), far["shank"] - _REST["shank"], s)
    R._blit(layer, _P["thigh"], None, H_, -(far["thigh"] - _REST["thigh"]), s)
    R._smooth_joint(layer, tuple(K), s, 70, 22)
    layer[..., :3] *= tint
    a = layer[..., 3:4]
    canvas[..., :3] = layer[..., :3] + canvas[..., :3] * (1 - a)
    canvas[..., 3:4] = a + canvas[..., 3:4] * (1 - a)


FAR_TINT = np.array([0.7, 0.7, 0.74], np.float32)


def draw_char(c, pose, cam, off):
    s = S0 * cam[0]
    An = to_screen(cam, pose["_An"])
    An = (An[0] - off[0], An[1] - off[1])
    far = pose["_far"]
    Af = to_screen(cam, far["A"])
    Af = (Af[0] - off[0], Af[1] - off[1])
    p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, s)
    draw_far_leg(c, far, Af, p["H"], s, FAR_TINT)
    R.draw_side(c, pose, An, s)


def char_layer(t, cam, sub=5, shutter=0.5):
    z = cam[0]
    s = S0 * z
    A = to_screen(cam, (X0 + FL / 2, AY))
    x0, x1 = int(max(0, A[0] - 520 * s)), int(min(W, A[0] + 760 * s))
    y0, y1 = int(max(0, A[1] - 1500 * s)), int(min(H, A[1] + 130 * s))
    p0, _ = pose_at(t - shutter / FPS / 2)
    p1, _ = pose_at(t + shutter / FPS / 2)
    keys = ("pelvis", "thigh", "shank", "head", "tail", "foot")
    mv = max(abs(p0[k] - p1[k]) for k in keys)
    mv = max(mv, abs(p0["_far"]["shank"] - p1["_far"]["shank"]), abs(p0["_far"]["A"][0] - p1["_far"]["A"][0]) / 2,
             abs(p0["_An"][0] - p1["_An"][0]) / 2)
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
            txt = LINES[k]
            i = max(0, txt.find(word))
            return off + dur_of(k) * i / max(1, len(txt))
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


_SHOES = {}


def shoe(left, k):
    key = (left, round(k, 3))
    if key not in _SHOES:
        spr = FEET.LEFT if left else FEET.RIGHT
        _SHOES[key] = spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)
    return _SHOES[key]


def feet_top(im, cx, cy, pos, k=0.42, a=1.0, tape=False, contact=True):
    """위에서 본 두 발: 오른발 = 이쪽 발. 위가 앞. pos = 발목 오프셋(발 길이 단위)."""
    fl, fw = FEET.FL * k, FEET.FW * k
    w = abs(pos["near"] - pos["far"])
    lat = fw * 0.52 * (1 - smooth01((w - 0.5) / 0.5))
    mid = (pos["near"] + pos["far"]) / 2
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if tape:
        d.rectangle([cx - 12, cy - fl * 1.12, cx + 12, cy + fl * 1.12], fill=(255, 255, 255, int(230 * a)),
                    outline=(200, 190, 170, int(255 * a)), width=2)
        d.text((cx + 70, cy + fl * 0.95), "줄 위에 선 것처럼", font=F(PX, 30), fill=rgba((120, 110, 90), a), anchor="lm")
    for left, off, sx in ((True, pos["far"], -1), (False, pos["near"], 1)):
        sp = shoe(left, k)
        y = cy - (off - mid) * fl
        x = cx + sx * lat
        sh = Image.new("RGBA", sp.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, int(45 * a)), (0, 0), sp)
        lay.alpha_composite(sh, (int(x - sp.width / 2 + 5), int(y - sp.height / 2 + 7)))
        if a < 1:
            sp = sp.copy()
            sp.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
        lay.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2)))
    d = ImageDraw.Draw(lay)
    d.text((cx - lat - fw * 0.5 - 18, cy - (pos["far"] - mid) * fl), "왼발", font=F(PX, 30), fill=rgba(GRAY, a), anchor="rm")
    d.text((cx + lat + fw * 0.5 + 18, cy - (pos["near"] - mid) * fl), "오른발", font=F(PX, 30), fill=rgba(GRAY, a), anchor="lm")
    if contact and w > 0.25:
        front = "near" if pos["near"] > pos["far"] else "far"
        yy = cy - (pos[front] - mid) * fl + fl * 0.5 if w > 0.75 else cy - (pos[front] - mid) * fl + fl * 0.28
        r = 22
        d.ellipse([cx - r, yy - r, cx + r, yy + r], outline=rgba(RED, a), width=6)
    im.alpha_composite(lay)


LADDER = ["두 발 나란히", "반 일자", "일자"]
LADDER_HINT = ["두 손으로 등받이 짚기 OK", "앞발 안쪽 ↔ 뒷발 엄지", "앞발 뒤꿈치 ↔ 뒷발 발끝"]
NEXT = ["두 발 나란히", "반 일자", "일자 (손은 띄우기)", "일자 + 손 멀리, 내리기"]
FAULTS = [("눈 감기", "눈을"), ("발밑 내려다보기", "발밑을"), ("의자에 몸 기대기", "의자에")]
STOPS = [("어지러울 때", "어지럽거나"), ("크게 휘청할 때", "크게")]


def draw_panel(im, d, seg, lt, info):
    p = seg["panel"]
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), "운동 1", F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), "일자로 서기", font=F(BHS, 104), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time("f01", "10초", seg))
        d.text((cx, 470), "10초가 어려워도 괜찮아요", font=F(PX, 48), fill=rgba((90, 90, 90), b), anchor="mm")
        c = fade(lt, key_time("f01", "세 칸", seg))
        d.rounded_rectangle([PANEL[0] + 60, 560, PANEL[2] - 60, 720], 30, fill=rgba(GREEN, c))
        d.text((cx, 640), "세 칸 사다리", font=F(BHS, 80), fill=rgba(YELLOW, c), anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        check_list(d, [("튼튼한 의자 등받이를", key_time("f02", "튼튼한", seg)),
                       ("바로 앞에 두고 서기", key_time("f02", "바로", seg)),
                       ("싱크대 앞도 좋아요", key_time("f02", "싱크대", seg))], lt, y0=250, gap=120)
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0
        if p == "demo":
            act = 1 if lt < key_time("f06", "둘", seg) else 2
        for i, (big, small, at) in enumerate([
                ("앞의 한 점 보기", "눈은 뜨고", 0.0 if p == "demo" else key_time("f04", "두 개", seg) + 0.4),
                ("발은 떼지 않기", "몸은 흔들려도 괜찮아요", 0.0 if p == "demo" else key_time("f04", "두 개", seg) + 0.9)]):
            a = fade(lt, at)
            y = 250 + i * 270
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 90, PANEL[2] - 40, y + 130], 30, fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 18), f"{i + 1}", font=F(BHS, 110), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 170, y - 22), big, font=F(BHS, 72), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 172, y + 68), small, font=F(PX, 44), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time("f04", "보여", seg))
            d.text((cx, 750), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
    elif p == "ladder":
        panel_box(d)
        panel_title(d, "세 칸 사다리")
        act = seg["step"]
        for i, txt in enumerate(LADDER):
            y = 222 + i * 96
            a = 1.0 if seg["name"] != "lvl0" else fade(lt, 0.4 + 0.4 * i)
            on = act == i
            done = act is not None and i < act
            future = act is not None and i > act
            fill = GREEN if on else (LGREEN if done or act is None else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 40, PANEL[2] - 36, y + 40], 22, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}칸", font=F(BHS, 46), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 150, y), txt, font=F(BHS, 50), fill=rgba(WHITE if on else (GRAY if future else INK), a), anchor="lm")
        feet_top(im, cx - 30, 600, info["pos"], k=0.34, tape=act == 2 or seg["name"] == "touch")
        d = ImageDraw.Draw(im)
        if act is not None:
            hint = LADDER_HINT[act] if seg["name"] != "touch" else "손이 닿으면 → 다시 띄우기"
            a = fade(lt, 0.5)
            d.rounded_rectangle([PANEL[0] + 36, 742, PANEL[2] - 36, 795], 20, fill=rgba(YELLOW, a))
            d.text((cx, 769), hint, font=F(PX, 36), fill=rgba(INK, a), anchor="mm")
        return d
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("f12", "열을", seg))
        d.text((cx, 440), "10초", font=F(BHS, 220), fill=rgba(RED, a), anchor="mm")
        b = fade(lt, key_time("f12", "편한", seg))
        d.text((cx, 620), "편한 칸에서", font=F(PX, 56), fill=rgba(INK, b), anchor="mm")
        c = fade(lt, key_time("f12", "바꿔서", seg))
        d.text((cx, 710), "발 바꿔서 두 번", font=F(PX, 56), fill=rgba(GREEN, c), anchor="mm")
    elif p == "count":
        panel_box(d)
        go = seg["go"]
        el = lt - go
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
            bump = 0.0
            if el > 0 and (el % 1.0) < 0.3:
                bump = math.sin(math.pi * (el % 1.0) / 0.3)
            d.text((ccx, ccy + 6), str(n), font=F(BHS, int(190 * (1 + 0.1 * bump))), fill=RED if n else (200, 200, 200), anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 680, PANEL[2] - 40, 780], 26, fill=LGREEN)
        d.text((cx, 730), "눈은 앞의 한 점 · 발은 그대로", font=F(PX, 42), fill=INK, anchor="mm")
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time("f14", "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time("f14", "눈은", seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), "눈은", font=F(BHS, 90), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), "앞의 한 점", font=F(BHS, 104), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 잠깐 멈추고")
        for i, (txt, w) in enumerate(FAULTS):
            a = fade(lt, key_time("f15", w, seg))
            y = 260 + i * 130
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 54), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("f15", "앞의", seg))
        d.text((cx, 730), "→ 앞의 한 점부터 다시", font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 잡으세요", color=RED)
        for i, (txt, w) in enumerate(STOPS):
            a = fade(lt, key_time("f16", w, seg))
            y = 250 + i * 105
            d.text((PANEL[0] + 60, y), "•", font=F(BHS, 60), fill=rgba(RED, a), anchor="lm")
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 52), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time("f16", "두 손으로", seg))
        pill(d, (cx, 500), "두 손으로 등받이 잡기", F(BHS, 54), fg=WHITE, bg=GREEN, a=a)
        b = fade(lt, key_time("f16", "최근에", seg))
        d.rounded_rectangle([PANEL[0] + 36, 600, PANEL[2] - 36, 780], 26, fill=rgba((253, 236, 236), b))
        d.text((cx, 650), "최근 넘어짐 · 어지럼이 있다면", font=F(PX, 42), fill=rgba(RED, b), anchor="mm")
        d.text((cx, 725), "가족이 옆에 있을 때", font=F(BHS, 56), fill=rgba(INK, b), anchor="mm")
    elif p == "dose":
        panel_box(d)
        rows = [("안전하게", "의자 등받이 앞 · 눈은 뜨고", 0.2),
                ("얼마나", "칸마다 10초 · 발 바꿔 2번", key_time("f17", "칸마다", seg)),
                ("습관으로", "매일 · 달력에 오늘의 초", key_time("f17", "매일", seg))]
        for i, (head, body, at) in enumerate(rows):
            a = fade(lt, at)
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 275, y + 83), body, font=F(PX, 38), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, seg["dur"] - 1.2)
        d.text((cx, 730), "다음 단계는 →", font=F(PX, 52), fill=rgba(GREEN, a), anchor="mm")
    elif p == "next":
        panel_box(d)
        panel_title(d, "다음 단계")
        act = seg["step"]
        for i, txt in enumerate(NEXT):
            y = 228 + i * 122
            a = 1.0 if seg["name"] != "next0" else fade(lt, 0.3 + 0.35 * i)
            on = act == i
            done = act is not None and i < act
            fill = GREEN if on else (LGREEN if done or act is None else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 52, PANEL[2] - 36, y + 52], 26, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}", font=F(BHS, 66), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 50), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if seg["name"] == "next5":
            a = fade(lt, key_time("f23", "10초", seg))
            d.rounded_rectangle([PANEL[0] + 36, 650, PANEL[2] - 36, 790], 26, fill=rgba(YELLOW, a))
            d.text((cx, 692), "10초가 3일 연속 편하면 → 한 칸 위로", font=F(PX, 40), fill=rgba(INK, a), anchor="mm")
            b2 = fade(lt, key_time("f24", "흔들리는", seg))
            d.text((cx, 748), "흔들리는 날은 한 칸 내려와도 OK", font=F(PX, 38), fill=rgba((90, 70, 0), b2), anchor="mm")
    return d


def gaze_mark(d, pose, cam, a):
    """'앞의 한 점': 눈높이 앞쪽(패널 왼쪽)에 노란 점 + 시선 점선."""
    if a <= 0:
        return
    pts = points_screen(pose, cam)
    n = pts["N"]
    eye = (n[0] + 40 * S0 * cam[0] * 2 * 0.5 + 20, n[1] - 62 * S0 * cam[0] * 2 * 0.5)
    tx, ty = PANEL[0] - 95, eye[1] - 8
    L_ = math.hypot(tx - eye[0], ty - eye[1])
    for i in range(0, int(L_) - 40, 26):
        k0, k1 = i / L_, min(1.0, (i + 13) / L_)
        d.line([(eye[0] + (tx - eye[0]) * k0, eye[1] + (ty - eye[1]) * k0),
                (eye[0] + (tx - eye[0]) * k1, eye[1] + (ty - eye[1]) * k1)], fill=rgba(GREEN, 0.7 * a), width=5)
    for r, col in ((34, INK), (29, YELLOW), (12, RED)):
        d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=rgba(col, a))
    d.text((tx, ty - 62), "앞의 한 점", font=F(PX, 36), fill=rgba(INK, a), anchor="mm")


def draw_scene_marks(d, seg, lt, info, pose, cam):
    g = chair_geo(cam)
    s = g["s"]
    p = seg["panel"]
    name = seg["name"]
    if p == "prep":
        a = fade(lt, key_time("f02", "튼튼한", seg))
        top = to_screen(cam, (TOP_X, TOP_Y))
        frm = (top[0] + 170, top[1] - 120)
        leader(d, frm, (top[0] + 4, top[1] + 10), a)
        pill(d, frm, "의자 등받이", F(PX, 40), a=a, anchor="lm")
    # 앞의 한 점: 요점을 말할 때부터 같이 세기까지
    ga = 0.0
    if name == "demo":
        ga = fade(lt, key_time("f05", "앞의", seg))
    elif p in ("count", "praise") or name == "touch":
        ga = 1.0 if p == "count" else (fade(lt, key_time("f14", "눈은", seg)) if p == "praise" else 0.6)
    elif name == "faults":
        ga = fade(lt, key_time("f15", "앞의", seg))
    gaze_mark(d, pose, cam, ga)
    if name == "demo":
        a = fade(lt, key_time("f06", "발은", seg)) * (1 - fade(lt, seg["dur"] - 0.4))
        if a > 0:
            for foot in ("near", "far"):
                A = to_screen(cam, ((X0 + info["pos"][foot] * FL) + 40 * S0, AY + 20 * S0))
                d.ellipse([A[0] - 14, A[1] - 6, A[0] + 14, A[1] + 22], fill=rgba(RED, a))
            A = to_screen(cam, (X0 + FL * 0.5 + 40 * S0, AY))
            pill(d, (A[0] - 220, A[1] - 40), "발은 그대로", F(PX, 42), fg=WHITE, bg=RED, a=a, anchor="rm")
            b = fade(lt, key_time("f06", "몸은", seg)) * (1 - fade(lt, seg["dur"] - 0.4))
            pts = points_screen(pose, cam)
            h = pts["N"]
            hy = h[1] - 150
            for sx in (-1, 1):
                arrow(d, (h[0] - 20 + sx * 30, hy), (h[0] - 20 + sx * 100, hy), b, w=10, head=26)
            pill(d, (h[0] - 140, hy), "흔들려도 OK", F(PX, 40), a=b, anchor="rm")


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


MAG_C, MAG_R, MAG_K = (225, 560), 165, 2.3


def mag_alpha(seg, lt):
    """발 돋보기를 보여 줄 때: 단계 시연·같이 세기·다음 단계(1~4)."""
    n, p = seg["name"], seg["panel"]
    if n == "demo":
        a = fade(lt, 0.6, 0.4)
    elif p in ("ladder", "count") or (p == "next" and seg["step"] is not None):
        a = 1.0 if n not in ("lvl0", "next1") else fade(lt, 0.3, 0.4)
    else:
        return 0.0
    nxt = None
    for i, s_ in enumerate(TL):
        if s_ is seg and i + 1 < len(TL):
            nxt = TL[i + 1]
    if nxt is not None and mag_alpha_raw(nxt) == 0:
        a *= 1 - fade(lt, seg["dur"] - 0.4, 0.4)
    return a


def mag_alpha_raw(seg):
    n, p = seg["name"], seg["panel"]
    return 1.0 if n == "demo" or p in ("ladder", "count") or (p == "next" and seg["step"] is not None) else 0.0


def magnifier(im, cam, a, info=None, lt=0.0):
    if a <= 0:
        return
    # 두 발(뒤 발꿈치 ~ 앞 발끝)이 다 들어오게 가운데와 배율을 맞춤
    pos = info["pos"] if info else {"near": 0.0, "far": 0.0}
    lo = X0 + min(pos.values()) * FL - 60 * S0
    hi = X0 + max(pos.values()) * FL + 150 * S0
    z = cam[0]
    k = min(2.3, (2 * MAG_R - 40) / ((hi - lo) * z))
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
    # 돋보기와 발을 잇는 가는 선
    d.line([(x + MAG_R * 0.7, y + MAG_R * 0.7), (box[0] + 4, c[1])], fill=rgba(GREEN, 0.5 * a), width=3)
    d.rectangle(box, outline=rgba(GREEN, 0.5 * a), width=3)
    # 발이 닿는 곳: 반 일자 = 앞발 안쪽 ↔ 뒷발 엄지 / 일자 = 앞발 뒤꿈치 ↔ 뒷발 발끝
    if info is not None and not info["moving"]:
        front, back = max(info["pos"].values()), min(info["pos"].values())
        if front - back > 0.25:
            px = X0 + back * FL + (145 if front - back > 0.75 else 120) * S0
            q = to_screen(cam, (px, AY + 18 * S0))
            mx, my = x + (q[0] - c[0]) * k, y + (q[1] - c[1]) * k
            pa = a * (0.65 + 0.35 * math.sin(lt * 2 * math.pi / 1.2) ** 2)
            r = 34
            d.ellipse([mx - r, my - r, mx + r, my + r], outline=rgba(RED, pa), width=7)
    pill(d, (x, y - MAG_R - 10), "발 자리", F(PX, 38), a=a)
    im.alpha_composite(lay)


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
    d = draw_panel(lay, d, seg, lt, info) or d
    d = ImageDraw.Draw(lay)
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im.convert("RGB")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def check():
    """① 일자: 앞발 뒤꿈치(발목-55) = 뒷발 발끝(발목+145) ② 손목이 목표에 닿는지(IK 오차) ③ 발을 옮기는 동안 엉덩이가 서 있는 발 위."""
    heel, toe = M.heel_toe((0, 0), S0)
    gap = (FL + heel) - toe
    print(f"일자 발 간격(앞발 뒤꿈치 - 뒷발 발끝): {gap:.1f}px (0이면 딱 붙음)")
    worst = 0.0
    for i in range(int(TOTAL * 10)):
        t = i / 10
        pose, info = base_pose(t, nods=False)
        prev, cur, kh = hand_mode_at(t)
        if kh < 1 or cur not in ("two", "on", "one", "grip"):
            continue
        p = R.side_points(pose, pose["_An"], S0)
        T_, _ = hand_target(cur, t, "near")
        worst = max(worst, math.dist(p["W"], T_))
    print(f"등받이 짚은 손목 최대 오차: {worst:.1f}px (기준 좌표, 2px 아래면 붙어 있음)")
    for at, dur, foot, to in EV["steps"]:
        pose, info = base_pose(at + dur * 0.5, nods=False)
        p = R.side_points(dict(pose, near={"uarm": 0, "farm": 0}), pose["_An"], S0)
        st = pose["_far"]["A"][0] if foot == "near" else pose["_An"][0]
        print(f"  {at:6.1f}초 {foot} 발 옮김 → {to}: 엉덩이-서 있는 발목 {p['H'][0] - st:+.1f}px")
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
    out = out or os.path.join(OUT, "h001_tandem_lesson.mp4")
    build = os.path.join(OUT, "_build_tandem")
    os.makedirs(build, exist_ok=True)
    tail_at(0)
    env_at(0)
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
    for f_ in os.listdir(build):
        os.remove(os.path.join(build, f_))
    os.rmdir(build)
    print(f"{out}  {TOTAL:.1f}초  렌더 {time.time() - t_start:.0f}초")


def export_long():
    """H001 롱폼(h001_fall.py)의 65번 자리에 넣기: 영상 소리를 line_65.wav로, 옛 66~73은 timing.json에서 뺌."""
    vid = os.path.join(OUT, "h001_tandem_lesson.mp4")
    vdir = os.path.join(HERE, "assets", "voice", "h001")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-vn", "-ac", "1", "-ar", str(TTS.SR),
                    os.path.join(vdir, "line_65.wav")], check=True)
    mp = os.path.join(vdir, "timing.json")
    meta = json.load(open(mp, encoding="utf-8"))
    for k in ("66", "67", "68", "69", "70", "71", "72", "73"):
        meta.pop(k, None)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                       "-of", "csv=p=0", vid]).decode())
    meta["65"] = {"dur": round(d, 3), "text": "〔일자로 서기 수업판 영상〕 [F8][F12]", "video": "output/h001_tandem_lesson.mp4"}
    json.dump(meta, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("65", meta["65"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "tts":
        make_tts(set(sys.argv[2:]) or None)
    elif cmd == "still":
        frame(float(sys.argv[2])).save(os.path.join(OUT, "_tandem_still.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        render()
    elif cmd == "export_long":
        export_long()
