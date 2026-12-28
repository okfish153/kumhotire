"""H004 B6 따라하기 — 앞모습 수업판 두 편 (트레이너 수업형, 1080p 30fps).

  sideleg = 의자 잡고 다리 옆으로 들기 (대본 docs/h004_hiking_script.md 62~63번, 근거 D1 NHS Strength exercises: Sideways leg lift
            — 의자 등받이에 손, 오른 다리를 편한 만큼 옆으로, 허리·엉덩이 곧게, 오른쪽으로 기울지 않게, 양쪽 5번)
  sidestep = 거실 게걸음 (64~65번, 근거 D2 NHS Balance exercises: Sideways walking — 발 모으고 무릎 살짝 굽혀,
            천천히 한 발을 옆으로, 다른 발을 붙이기, 엉덩이가 처지지 않게, 한쪽으로 10걸음)
틀: h003_squat_lesson.py(소개 → 일하는 근육 → 준비 → 요점 두 개 → 박자 → 웃음 → 같이 → 칭찬 → 흔한 실수 → 멈춤 → 세 칸 → 단계)
몸: 앞모습 리그 trainer_front.py(골반은 늘 수평, 실수 보여 주기에서만 몸통을 기울임)
근육: KB 운동처방 1부 5-2 중간볼기근(다리 옆으로 벌림, 한 발로 설 때 골반 수평), 그림 OpenStax 1105 뒷모습(CC BY 4.0, 한국어 라벨 추가판)
박자 '내릴 땐 셋'·'한 걸음에 하나 둘'은 채널 제안(동작 도서관 신장성 규칙), 주 2일 이상은 KB(WHO 근력 권장)

python3 h004_front_lesson.py sideleg tts | still 20 | check | render
python3 h004_front_lesson.py sidestep tts | still 20 | check | render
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
import trainer_front as TF  # noqa: E402
import trainer_rig as RG  # noqa: E402

W, H, FPS = L.W, L.H, L.FPS
CREAM, GREEN, YELLOW, INK, RED = L.CREAM, L.GREEN, L.YELLOW, L.INK, L.RED
LGREEN, WHITE, GRAY = L.LGREEN, L.WHITE, L.GRAY
BHS, PX, PB = L.BHS, L.PX, L.PB
F, fade, rgba, pill, leader = L.F, L.fade, L.rgba, L.pill, L.leader
panel_box, panel_title, smooth01, PANEL = L.panel_box, L.panel_title, L.smooth01, L.PANEL
WOOD, WOOD_D, WOOD_L = ES.WOOD, ES.WOOD_D, ES.WOOD_L
OUT = os.path.join(HERE, "output")
ANAT = os.path.join(HERE, "assets", "expert", "commons_ko")
COUNT_SRC = os.path.join(HERE, "assets", "voice", "h001_tandem")       # 하나~열(같은 목소리)
FLOOR0 = L.FLOOR0 - 62                                                # 발이 자막 상자 위로 보이게 바닥을 올림
FS = 0.47                                                               # 앞모습 기준 그림 배율(옆모습 리그와 키를 맞춤)
WIDE, DEMO, LOW, CLOSE = T.WIDE, T.DEMO, T.LOW, T.CLOSE
cam_at, to_screen = T.cam_at, T.to_screen

MODE = None
CFG = {}

# ───────────────────────── 대사 ─────────────────────────
SAFE_LINE = "최근에 넘어지셨거나 자주 어지러우시면, 꼭 두 손으로 잡고 옆에 다른 사람이 있을 때 하세요."
COUNTS = {f"c{i}": t for i, t in enumerate(["시작.", "하나.", "둘.", "셋.", "넷.", "다섯.", "여섯.", "일곱.", "여덟.", "아홉.", "열."])}

LINES_SIDELEG = {
    "s01": "첫 번째는 의자 잡고 다리 옆으로 들기입니다. 산길에서 휘청이지 않게, 골반 옆 근육을 깨우는 동작이에요.",
    "s02": "쓰는 근육부터 볼게요. 엉덩이 옆, 바지 옆주머니 조금 위. 중간볼기근입니다.",
    "s03": "다리를 옆으로 들어 올리고, 한 발로 설 때 골반이 기울지 않게 잡아 주는 근육이에요. 그래서 드는 쪽도, 버티는 쪽도 같이 일합니다.",
    "s04": "준비할게요. 바퀴 없는 튼튼한 의자 등받이를 두 손으로 잡고, 발은 편하게 모아 바르게 서세요.",
    "s05": SAFE_LINE,
    "s06": "제가 먼저 보여 드릴게요. 요점은 딱 두 개입니다.",
    "s07": "하나. 다리는 높이보다, 몸을 곧게. 편한 만큼만 옆으로 드세요.",
    "s08": "둘. 드는 쪽으로 몸이 기울지 않게. 허리와 엉덩이는 바르게 세운 채로요.",
    "s09": "박자는 이렇게요. 들 땐 하나. 내릴 땐 하나, 둘, 셋. 천천히 내려야 근육이 더 일합니다.",
    "s10": "다리를 너무 높이 드실 필요는 없어요. 발레 공연 하시는 거 아니니까요.",
    "s11": "이제 저와 같이, 오른 다리부터 다섯 번 해 볼게요. 숨은 참지 말고, 소리 내어 같이 세요.",
    "s12": "이번엔 왼 다리. 다섯 번 갑니다.",
    "s13": "잘하셨어요. 딱 하나만 기억하세요. 다리는 높이보다, 몸을 곧게.",
    "s14": "몸이 옆으로 기울거나, 다리를 휙 던지듯 올리고 있다면, 높이를 낮추고 천천히 다시 해 보세요.",
    "s15": "엉덩이나 허리가 찌르듯 아프거나, 가슴이 답답하거나 어지러우면, 바로 멈추고 의자에 앉아 쉬세요. 계속 아프면 병원과 상의하시고요.",
    "s16": "양쪽 다섯 번씩, 내릴 땐 셋. 일주일에 이틀 이상. 텔레비전 광고 시간에 하시면 딱 좋아요.",
    "s21": "지금 강도가 사흘 연속 편하시면, 그때 한 칸 위 강도로 올라가세요.",
    "s22": "강도는 세 가지예요. 내 몸에 맞는 걸 골라서 하시면 됩니다.",
    "s23": "쉬움. 의자를 두 손으로 잡고, 다리를 조금만 드세요. 더 힘든 날은 의자에 앉아서 무릎을 벌렸다 모으기만 해도 됩니다.",
    "s24": "보통. 두 손으로 잡고, 편한 만큼 옆으로. 양쪽 다섯 번씩, 오늘 같이 할 강도예요.",
    "s25": "어려움. 의자를 한 손으로만 잡고, 반대쪽 다리를 들어서 내릴 때 셋 세며 천천히. 균형까지 함께 씁니다.",
    "s26": "어느 강도든, 몸은 곧게, 골반은 수평이에요.",
}
SUB_SIDELEG = {
    "s02": "쓰는 근육부터 볼게요. 엉덩이 옆, 바지 옆주머니 조금 위. 【중간볼기근입니다.】",
    "s07": "하나. 【다리는 높이보다, 몸을 곧게.】 편한 만큼만 옆으로 드세요.",
    "s08": "둘. 【드는 쪽으로 몸이 기울지 않게.】 허리와 엉덩이는 바르게 세운 채로요.",
    "s09": "박자는 이렇게요. 【들 땐 하나. 내릴 땐 하나, 둘, 셋.】 천천히 내려야 근육이 더 일합니다.",
    "s13": "잘하셨어요. 딱 하나만 기억하세요. 【다리는 높이보다, 몸을 곧게.】",
}

LINES_SIDESTEP = {
    "g01": "두 번째는 거실 게걸음, 옆으로 걷기입니다. 산길에서 옆으로 한 발 디딜 때 버티는 힘을 길러요.",
    "g02": "이번에도 일하는 건 골반 옆 근육, 중간볼기근이에요.",
    "g03": "발을 옆으로 내딛는 쪽은 다리를 벌리고, 남은 쪽은 골반이 처지지 않게 잡아 줍니다.",
    "g04": "준비할게요. 거실 바닥의 물건을 치우고, 발을 모으고 서세요. 옆에서 보면 이렇게, 무릎은 살짝 굽힙니다.",
    "g05": "최근에 넘어지셨거나 자주 어지러우시면, 꼭 벽에 손을 대고 옆에 다른 사람이 있을 때 하세요.",
    "g06": "먼저 보여 드릴게요. 요점은 두 개예요.",
    "g07": "하나. 골반 높이 그대로. 엉덩이가 아래로 처지지 않게요.",
    "g08": "둘. 한 발을 옆으로 천천히, 다른 발은 따라와서 붙이기.",
    "g09": "박자는 한 걸음에 하나, 둘. 하나에 벌리고, 둘에 붙입니다.",
    "g10": "꽃게는 원래 옆으로 걷죠. 오늘은 우리도 꽃게가 되는 날입니다. 손주가 보면 분명 따라 할 거예요.",
    "g11": "이제 같이 해 볼게요. 저는 보통 강도로 할게요. 먼저 이쪽으로 열 걸음. 숨은 참지 말고, 소리 내어 세요.",
    "g12": "돌아오면서 열 걸음. 이번엔 반대쪽 발이 먼저 나갑니다.",
    "g13": "잘하셨어요. 딱 하나만 기억하세요. 골반 높이 그대로, 꽃게처럼.",
    "g14": "엉덩이가 아래로 처지거나, 발을 끌거나, 몸이 앞으로 숙여진다면, 걸음을 작게 하고 천천히 다시 해 보세요.",
    "g15": "엉덩이나 무릎이 찌르듯 아프거나, 가슴이 답답하거나 어지러우면, 바로 멈추고 의자에 앉아 쉬세요. 계속 아프면 병원과 상의하시고요.",
    "g16": "한쪽으로 열 걸음씩, 또는 거실 끝에서 끝까지. 일주일에 이틀 이상. 광고 시간에 거실 한 번 왕복이면 딱 좋아요.",
    "g17": "지금 강도가 사흘 연속 편하시면, 그때 한 칸 위 강도로 올라가세요.",
    "g22": "강도는 세 가지예요. 내 몸에 맞는 걸 골라서 하시면 됩니다. 옆에서 보면 무릎 굽히는 정도가 잘 보여요.",
    "g23": "쉬움. 벽을 마주 보고 손바닥을 대고, 무릎은 아주 살짝. 작은 걸음으로 다섯 걸음.",
    "g24": "보통. 손을 떼고, 무릎을 살짝 굽혀서 한쪽으로 열 걸음. 오늘 같이 할 강도예요.",
    "g25": "어려움. 무릎을 조금 더 굽혀서, 거실 끝에서 끝까지. 굽힐수록 힘이 더 듭니다.",
    "g26": "어느 강도든, 무릎은 발끝 방향으로, 허리는 곧게, 골반 높이는 그대로예요.",
}
SUB_SIDESTEP = {
    "g02": "이번에도 일하는 건 골반 옆 근육, 【중간볼기근이에요.】",
    "g07": "하나. 【골반 높이 그대로.】 엉덩이가 아래로 처지지 않게요.",
    "g08": "둘. 【한 발을 옆으로 천천히, 다른 발은 따라와서 붙이기.】",
    "g09": "박자는 【한 걸음에 하나, 둘.】 하나에 벌리고, 둘에 붙입니다.",
    "g13": "잘하셨어요. 딱 하나만 기억하세요. 【골반 높이 그대로, 꽃게처럼.】",
}

LINES, SUBTEXT, VOICE, SAFETY = {}, {}, "", ""


def setup(mode):
    global MODE, LINES, SUBTEXT, VOICE, SAFETY, TL, TOTAL, EV, _DUR
    MODE = mode
    if mode == "sideleg":
        LINES = dict(LINES_SIDELEG, **COUNTS)
        SUBTEXT = SUB_SIDELEG
        SAFETY = "바퀴 없는 튼튼한 의자 등받이를 두 손으로 · 아프거나 어지러우면 멈추세요"
    else:
        LINES = dict(LINES_SIDESTEP, **COUNTS)
        SUBTEXT = SUB_SIDESTEP
        SAFETY = "바닥의 물건은 치우고 · 힘들면 벽에 손을 대고 · 아프거나 어지러우면 멈추세요"
    VOICE = os.path.join(HERE, "assets", "voice", f"h004_{mode}")
    _DUR = None
    TL, TOTAL, EV = build_timeline()


def make_tts(want=None):
    os.makedirs(VOICE, exist_ok=True)
    meta = {}
    for k, s in LINES.items():
        p = os.path.join(VOICE, f"{k}.wav")
        if k in COUNTS:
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


# ───────────────────────── 동작 시간 ─────────────────────────
# 다리 옆으로 들기: 들 땐 하나(1초) · 잠깐 · 내릴 땐 셋(3초) · 쉬기
UP_D, TOP_D, DOWN_D, REST_D = 1.0, 0.35, 3.0, 0.75
REP_D = UP_D + TOP_D + DOWN_D + REST_D
LIFT_MAX = 25.0                     # 편한 만큼(약 25°)
# 게걸음: 한 걸음 = 하나(벌리기) + 둘(붙이기)
STEP_D = 1.5
STEP_W = 110.0                      # 한 걸음 폭(기준 그림 px ≈ 12~13cm)
KNEE = 1.0                          # 무릎 살짝 굽힘(게걸음 내내)
X_START = 250.0                     # 게걸음 시작 위치(월드 x, 발 가운데)


def seg(name, dur, voice=(), cam=(WIDE, WIDE), panel=None, step=None, **kw):
    s = dict(name=name, dur=dur, voice=list(voice), cam=cam, panel=panel, step=step)
    s.update(kw)
    return s


def build_timeline():
    d = dur_of
    TL_ = []
    ev = dict(reps=[], steps=[])
    t = 0.0

    def add(s):
        nonlocal t
        s["t0"] = t
        TL_.append(s)
        t += s["dur"]
        return s

    def line_seg(name, key, panel, cam=(DEMO, DEMO), extra=0.6, minimum=0.0, **kw):
        return add(seg(name, max(0.3 + d(key) + extra, minimum), [(key, 0.3)], cam=cam, panel=panel, **kw))

    if MODE == "sideleg":
        def rep(at, side, depth=1.0, tilt=0.0):
            ev["reps"].append((at, side, depth, tilt))

        line_seg("intro", "s01", "intro", cam=(WIDE, (1.03, 640, 472)))
        s = add(seg("muscle", 0.3 + d("s02") + 0.4 + d("s03") + 0.8, [("s02", 0.3), ("s03", 0.3 + d("s02") + 0.4)],
                    cam=(DEMO, DEMO), panel="muscle"))
        rep(s["t0"] + 0.3 + d("s02") + 0.6, "R", 1.0)
        line_seg("prep", "s04", "prep", cam=((1.03, 640, 472), (1.06, 655, 480)))
        line_seg("safe", "s05", "safe", cam=(DEMO, DEMO))
        line_seg("points", "s06", "points", cam=(WIDE, DEMO), extra=0.5)
        s = line_seg("demo1", "s07", "demo", minimum=REP_D + 0.6)
        rep(s["t0"] + 0.5, "R", 1.0)
        s = line_seg("demo2", "s08", "demo", minimum=REP_D + 0.6)
        rep(s["t0"] + 0.5, "L", 1.0)
        s = line_seg("tempo", "s09", "tempo", cam=(DEMO, (1.1, 640, 478)), extra=0.8)
        rep(s["t0"] + 0.3 + key_frac("s09", "들 땐") * d("s09"), "R", 1.0)
        line_seg("lv0", "s22", "level", level=None, extra=0.6)
        for k, (line, side, depth, hands) in enumerate((("s23", "R", 0.6, "two"), ("s24", "R", 1.0, "two"),
                                                         ("s25", "L", 1.0, "one"))):
            s = line_seg(f"lv{k + 1}", line, "level", level=k, extra=0.8, minimum=REP_D + 1.0, hands=hands)
            rep(s["t0"] + 0.9, side, depth)
        s = line_seg("lv4", "s26", "level", level=None, extra=0.6, minimum=REP_D + 0.6)
        rep(s["t0"] + 0.4, "L", 1.0)
        line_seg("joke", "s10", "joke")
        line_seg("invite", "s11", "invite", cam=(LOW, CLOSE), extra=0.5)
        for side, key in (("R", None), ("L", "s12")):
            voice = []
            go = 0.3
            if key:
                voice.append((key, 0.3))
                go = 0.3 + d(key) + 0.5
            else:
                voice.append(("c0", 0.3))
                go = 0.3 + d("c0") + 0.35
            for i in range(5):
                r0 = go + i * REP_D
                voice += [("c1", r0 - 0.05), ("c1", r0 + UP_D + TOP_D - 0.05), ("c2", r0 + UP_D + TOP_D + 0.95),
                          ("c3", r0 + UP_D + TOP_D + 1.95)]
            s = add(seg(f"count{side}", go + 5 * REP_D + 0.3, voice, cam=(WIDE, (1.04, 640, 475)), panel="count",
                        go=go, side=side))
            for i in range(5):
                rep(s["t0"] + go + i * REP_D, side, 1.0)
        line_seg("praise", "s13", "praise", cam=(CLOSE, (1.24, 630, 480)))
        s = line_seg("faults", "s14", "faults", minimum=2 * REP_D + 0.4)
        rep(s["t0"] + 0.3, "R", 1.0, tilt=7.0)            # 실수: 드는 쪽으로 몸이 기움
        rep(s["t0"] + 0.3 + REP_D, "R", 0.7, tilt=0.0)    # 다시: 낮게, 곧게
        line_seg("stop", "s15", "stop", cam=(DEMO, (1.1, 640, 475)))
        line_seg("dose", "s16", "dose", cam=(WIDE, (1.03, 640, 475)), extra=0.8)
        line_seg("next4", "s21", "next", step=None, cam=(DEMO, (1.05, 640, 472)), extra=1.6)
    else:
        pos = [X_START]                                   # 현재 발 가운데 위치(월드 x)

        def steps(at, n, direction, faults=False):
            for i in range(n):
                ev["steps"].append((at + i * STEP_D, pos[0], direction, faults))
                pos[0] += direction * STEP_W * FS

        line_seg("intro", "g01", "intro", cam=(WIDE, (1.03, 640, 472)))
        s = add(seg("muscle", 0.3 + d("g02") + 0.4 + d("g03") + 0.8, [("g02", 0.3), ("g03", 0.3 + d("g02") + 0.4)],
                    cam=(DEMO, DEMO), panel="muscle"))
        steps(s["t0"] + 0.3 + d("g02") + 0.5, 2, +1)
        s = line_seg("prep", "g04", "prep", cam=(WIDE, WIDE), view="side", knee0=0.0, knee=1.0, extra=1.2)
        s["knee_at"] = 0.3 + key_frac("g04", "무릎은") * d("g04")
        line_seg("safe", "g05", "safe")
        steps(TL_[-1]["t0"] + 0.4, 2, -1)
        line_seg("points", "g06", "points", cam=(WIDE, DEMO), extra=0.5)
        s = line_seg("demo1", "g07", "demo", minimum=2 * STEP_D + 0.6)
        steps(s["t0"] + 0.4, 2, +1)
        s = line_seg("demo2", "g08", "demo", minimum=2 * STEP_D + 0.6)
        steps(s["t0"] + 0.4, 2, -1)
        s = line_seg("tempo", "g09", "tempo", cam=(DEMO, (1.1, 640, 478)), extra=0.8)
        k0 = s["t0"] + 0.3 + key_frac("g09", "하나에") * d("g09")
        steps(k0, 1, +1)
        steps(k0 + STEP_D, 1, -1)
        line_seg("lv0", "g22", "level", cam=(WIDE, WIDE), view="side", knee=0.0, level=None, extra=0.6)
        for k, (line, kn, wall) in enumerate((("g23", 0.3, True), ("g24", 1.0, False), ("g25", 2.4, False))):
            line_seg(f"lv{k + 1}", line, "level", cam=(WIDE, WIDE), view="side", knee0=0.0, knee=kn, knee_at=0.4,
                     wall=wall, side_steps=True, level=k, extra=1.0, minimum=4 * STEP_D)
        s = line_seg("lv4", "g26", "level", cam=(DEMO, DEMO), level=None, extra=0.6, minimum=2 * STEP_D + 0.6)
        steps(s["t0"] + 0.4, 1, +1)
        steps(s["t0"] + 0.4 + STEP_D, 1, -1)
        s = line_seg("joke", "g10", "joke")
        steps(s["t0"] + 0.6, 2, +1)
        steps(s["t0"] + 0.6 + 2 * STEP_D, 2, -1)
        line_seg("invite", "g11", "invite", cam=(LOW, CLOSE), extra=0.5)
        for direction, key in ((+1, None), (-1, "g12")):
            voice = []
            if key:
                voice.append((key, 0.3))
                go = 0.3 + d(key) + 0.5
            else:
                voice.append(("c0", 0.3))
                go = 0.3 + d("c0") + 0.35
            for i in range(10):
                voice.append((f"c{i + 1}", go + i * STEP_D - 0.05))
            s = add(seg("countR" if direction > 0 else "countL", go + 10 * STEP_D + 0.4, voice,
                        cam=(WIDE, WIDE), panel="count", go=go, side=direction))
            steps(s["t0"] + go, 10, direction)
        line_seg("praise", "g13", "praise", cam=(CLOSE, (1.24, 630, 480)))
        s = line_seg("faults", "g14", "faults", minimum=4 * STEP_D + 0.4)
        steps(s["t0"] + 0.3, 2, +1, faults=True)          # 실수: 엉덩이가 처짐(한쪽 골반이 내려감)
        steps(s["t0"] + 0.3 + 2 * STEP_D, 2, -1)          # 다시: 작게, 골반 수평
        line_seg("stop", "g15", "stop", cam=(DEMO, (1.1, 640, 475)))
        line_seg("dose", "g16", "dose", cam=(WIDE, (1.03, 640, 475)), extra=0.8)
        line_seg("next4", "g17", "next", step=None, cam=(DEMO, (1.05, 640, 472)), extra=1.6)
    tot = 0.0
    for sg in TL_:
        sg["t0"] = tot
        tot += sg["dur"]
    ev["reps"].sort()
    ev["steps"].sort()
    return TL_, tot, ev


TL, TOTAL, EV = [], 0.0, {}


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


# ───────────────────────── 시각 → 자세 ─────────────────────────

def lift_at(t):
    """(각도 비율 0~1, 들기 다리, 단계, 단계 진행, 기울기)."""
    for at, side, depth, tilt in EV["reps"]:
        lt = t - at
        if 0 <= lt < REP_D:
            if lt < UP_D:
                u = lt / UP_D
                return depth * smooth01(u), side, "up", u, tilt * smooth01(u)
            lt -= UP_D
            if lt < TOP_D:
                return depth, side, "top", lt / TOP_D, tilt
            lt -= TOP_D
            if lt < DOWN_D:
                u = lt / DOWN_D
                return depth * (1 - smooth01(u)), side, "down", u, tilt * (1 - smooth01(u))
            return 0.0, side, "rest", (lt - DOWN_D) / REST_D, 0.0
    return 0.0, None, None, 0.0, 0.0


def step_state(t):
    """게걸음: (발 가운데 월드 x, 오른발·왼발 (기준 그림 x 오프셋, 들기), 몸 px, 단계, 진행, 실수 여부, 방향)."""
    base = X_START
    cur = None
    for at, x0, direction, faults in EV["steps"]:
        if t >= at:
            base = x0 + direction * STEP_W * FS
            cur = (at, x0, direction, faults)
        else:
            break
    halfR, halfL = TF.ANK["R"][0] - TF.MID_X, TF.ANK["L"][0] - TF.MID_X
    if cur is None or t >= cur[0] + STEP_D:
        return base, {"R": (halfR, 0.0), "L": (halfL, 0.0)}, 0.0, None, 0.0, False, 0
    at, x0, direction, faults = cur
    u = (t - at) / STEP_D
    lead, trail = ("L", "R") if direction > 0 else ("R", "L")
    D = STEP_W * direction
    feet = {"R": [halfR, 0.0], "L": [halfL, 0.0]}
    # 하나: 앞발 벌리기(0~0.45), 둘: 뒷발 붙이기(0.55~1.0) — 기준 위치는 걸음 시작 때 발 가운데
    if u < 0.45:
        k = smooth01(u / 0.45)
        feet[lead][0] += D * k
        feet[lead][1] = 24 * math.sin(math.pi * min(1, u / 0.45))
    else:
        feet[lead][0] += D
    if u > 0.55:
        k = smooth01((u - 0.55) / 0.45)
        feet[trail][0] += D * k
        feet[trail][1] = 18 * math.sin(math.pi * min(1, (u - 0.55) / 0.45))
    px = D * smooth01(min(1, max(0, (u - 0.08) / 0.86)))
    ph = "open" if u < 0.5 else "close"
    return x0, {k: tuple(v) for k, v in feet.items()}, px, ph, u, faults, direction


def base_pose(t):
    s = seg_at(t)
    lt = t - s["t0"]
    p = TF.stand_pose()
    breath = 0.8 * math.sin(2 * math.pi * t / 4.2)
    info = dict(seg=s, lt=lt)
    if MODE == "sideleg":
        q, side, ph, u, tilt = lift_at(t)
        if side:
            p["lift"][side] = LIFT_MAX * q
            p["px"] = (7.0 if side == "R" else -7.0) * q    # 버티는 다리 쪽으로 무게 조금
            p["tilt"] = (-tilt if side == "R" else tilt)    # 실수: 드는 쪽(화면에서 그 다리 쪽)으로 기움
        p["drop"] = breath * 0.4
        info.update(q=q, side=side, ph=ph, u=u, tilt=tilt, world_x=CFG["x"])
    else:
        x0, feet, px, ph, u, faults, direction = step_state(t)
        p["knee"] = KNEE
        p["foot"] = {k: (TF.MID_X + feet[k][0], feet[k][1]) for k in feet}
        p["px"] = px
        grounded = {k: TF.MID_X + feet[k][0] for k in feet if feet[k][1] < 0.5}
        drop = TF.LEG_L["R"] * 0.035 * KNEE
        dd = 0.0
        for k, fx in grounded.items():
            dx = fx - (TF.HIP[k][0] + px)
            Lk = TF.LEG_L[k] * (1 - 0.035 * KNEE)
            dd = max(dd, Lk - math.sqrt(max(1.0, Lk * Lk - dx * dx)))
        p["drop"] = drop + dd + breath * 0.4
        if faults and ph is not None:
            # 실수: 발을 든 쪽 골반이 아래로 처짐(몸통이 기울어 보임)
            sag = 6.0 * math.sin(math.pi * u)
            p["tilt"] = sag if direction > 0 else -sag
        info.update(ph=ph, u=u, faults=faults, direction=direction, world_x=x0)
    return p, info


def pose_at(t):
    return base_pose(t)


# ───────────────────────── 그리기 ─────────────────────────

def origin_of(cam, world_x):
    return to_screen(cam, (world_x, FLOOR0))


CHAIR_ONE_DX = -190.0                 # 한 손만 잡을 때: 의자를 트레이너 오른쪽(화면 왼쪽)으로 옮김(기준 그림 px)


def chair_drawer(cam, cv_off, dx=0.0):
    """앞에서 본 바퀴 없는 나무 의자(트레이너 앞). 기준 그림 좌표로 정하고 화면으로 옮김."""
    s = FS * cam[0]
    o = origin_of(cam, CFG["x"])
    o = (o[0] + dx * s, o[1])
    to = lambda x, y: (o[0] + (x - TF.MID_X) * s - cv_off[0], o[1] + (y - TF.SOLE_Y) * s - cv_off[1])

    def draw(cv):
        d = ImageDraw.Draw(cv)
        # 뒤 다리(바닥 닿는 곳이 조금 위 = 더 멀리)
        for x in (18, 374):
            a, b = to(x, 1090), to(x + 20, TF.SOLE_Y + 2)
            d.rectangle([a[0], a[1], b[0], b[1]], fill=WOOD_D)
        # 등받이 기둥
        for x in (12, 372):
            a, b = to(x, 812), to(x + 28, 1060)
            d.rectangle([a[0], a[1], b[0], b[1]], fill=WOOD_D)
        # 등받이 위 가로대
        a, b = to(4, 812), to(408, 850)
        d.rounded_rectangle([a[0], a[1], b[0], b[1]], max(2, int(8 * s)), fill=WOOD)
        a, b = to(10, 814), to(402, 820)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=WOOD_L)
        # 앉는 판(윗면 + 앞 모서리)
        p = [to(-2, 1040), to(414, 1040), to(424, 1062), to(-12, 1062)]
        d.polygon(p, fill=WOOD_L)
        a, b = to(-12, 1062), to(424, 1094)
        d.rounded_rectangle([a[0], a[1], b[0], b[1]], max(2, int(6 * s)), fill=WOOD)
        # 앞 다리(가까우니 바닥 닿는 곳이 더 아래)
        for x in (-10, 396):
            a, b = to(x, 1094), to(x + 26, TF.SOLE_Y + 38)
            d.rectangle([a[0], a[1], b[0], b[1]], fill=WOOD_D)
    return draw


_BG = {}


def background(cam):
    key = tuple(round(v, 3) for v in cam)
    if key in _BG:
        return _BG[key].copy()
    s = FS * cam[0]
    floor = to_screen(cam, (0, FLOOR0))[1]
    bg = ES.backdrop(W, H, floor - 70 * s)
    # 걸레받이(벽과 바닥 사이 가는 띠)
    d = ImageDraw.Draw(bg)
    yb = floor - 70 * s
    d.rectangle([0, yb - 16 * s, W, yb], fill=(236, 226, 205, 255))
    if MODE == "sideleg":
        o = origin_of(cam, CFG["x"])
        bg.alpha_composite(ES.floor_shadow(W, H, o[0], o[1] + 30 * s, 300 * s * 1.1, alpha=60))
    if len(_BG) > 24:                                  # 카메라가 움직이는 구간마다 새 배경이 쌓이지 않게(메모리)
        _BG.clear()
    _BG[key] = bg
    return bg.copy()


def char_box(cam, t):
    s = FS * cam[0]
    if MODE == "sideleg":
        o = origin_of(cam, CFG["x"])
        return int(max(0, o[0] - 440 * s)), int(max(0, o[1] - 1500 * s)), int(min(W, o[0] + 330 * s)), int(min(H, o[1] + 70 * s))
    return 0, int(max(0, to_screen(cam, (0, FLOOR0))[1] - 1500 * s)), PANEL[0] - 10, H


def char_layer(t, cam, sub=5, shutter=0.5):
    s = FS * cam[0]
    x0, y0, x1, y1 = char_box(cam, t)
    p0, _ = pose_at(t - shutter / FPS / 2)
    p1, _ = pose_at(t + shutter / FPS / 2)
    mv = abs(p0["px"] - p1["px"]) + abs(p0["drop"] - p1["drop"]) + abs(p0["tilt"] - p1["tilt"]) * 8
    for k in ("R", "L"):
        a, b = p0["lift"][k] or 0.0, p1["lift"][k] or 0.0
        mv += abs(a - b) * 10
        mv += abs(p0["foot"][k][0] - p1["foot"][k][0]) + abs(p0["foot"][k][1] - p1["foot"][k][1])
    n = 1 if mv < 1.0 else (3 if mv < 5 else sub)
    acc = None
    for k in range(n):
        tt = t + (shutter / FPS * (k / n - 0.5) if n > 1 else 0)
        pose, info = pose_at(tt)
        o = origin_of(cam, info["world_x"])
        sg = seg_at(tt)
        one = MODE == "sideleg" and sg.get("hands") == "one"
        chair = chair_drawer(cam, (x0, y0), CHAIR_ONE_DX if one else 0.0) if MODE == "sideleg" else None
        cv = TF.render(pose, (o[0] - x0, o[1] - y0), s, (x1 - x0, y1 - y0), chair_fn=chair,
                       hands=("R",) if one else True)
        arr = np.asarray(cv).astype(np.float32) / 255.0
        arr[..., :3] *= arr[..., 3:4]
        acc = arr if acc is None else acc + arr
    acc /= n
    a = np.clip(acc[..., 3:4], 1e-6, 1)
    rgb = np.clip(acc[..., :3] / a, 0, 1)
    img = Image.fromarray((np.dstack([rgb, acc[..., 3:4]]) * 255).astype(np.uint8), "RGBA")
    return img, (x0, y0)


def feet_shadow(im, pose, info, cam):
    if MODE != "sidestep":
        return
    s = FS * cam[0]
    o = origin_of(cam, info["world_x"])
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in ("R", "L"):
        fx, fl = pose["foot"][k]
        cx = o[0] + (fx + pose["px"] * 0 - TF.MID_X) * s
        cx = o[0] + (fx - TF.MID_X) * s
        r = 62 * s * (1 - min(0.4, fl / 60))
        d.ellipse([cx - r, o[1] - r * 0.2, cx + r, o[1] + r * 0.2], fill=(80, 60, 40, int(70 * (1 - min(0.5, fl / 50)))))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6 * s)))


# ── 해부도 조각(OpenStax 1105 뒷모습, 한국어 라벨판) ──
ANAT_CROP = ("1105_back_ko.png", (380, 600, 800, 880), (168, 85, 56, 40), "중간볼기근")
_ANAT = {}


def anat_tile(size):
    if size not in _ANAT:
        f, box, ring, name = ANAT_CROP
        im = Image.open(os.path.join(ANAT, f)).convert("RGBA").crop(box)
        sc = size / max(im.size)
        _ANAT[size] = (im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS), sc)
    return _ANAT[size]


def draw_anat(im, d, x, y, size, a, pulse=0.0):
    if a <= 0:
        return
    tile, sc = anat_tile(size)
    t2 = tile.copy()
    t2.putalpha(t2.getchannel("A").point(lambda v: int(v * a)))
    d.rounded_rectangle([x - 8, y - 8, x + tile.size[0] + 8, y + tile.size[1] + 8], 18, fill=rgba(WHITE, a),
                        outline=rgba(GREEN, a), width=4)
    im.alpha_composite(t2, (int(x), int(y)))
    _, _, (rx0, ry0, rw, rh), name = ANAT_CROP
    cx, cy = x + rx0 * sc, y + ry0 * sc
    g = 1 + 0.06 * pulse
    d.ellipse([cx - rw * sc * g, cy - rh * sc * g, cx + rw * sc * g, cy + rh * sc * g], outline=rgba(YELLOW, a), width=8)
    return tile.size


def muscle_glow(im, pose, info, cam, a, sides=("R", "L"), weights=None):
    """앞모습 몸 위, 골반 옆(엉덩관절 바깥 위)에 노란 빛."""
    if a <= 0:
        return
    s = FS * cam[0]
    o = origin_of(cam, info["world_x"])
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    for k in sides:
        w_ = (weights or {}).get(k, 1.0)
        bx = (72 if k == "R" else 340) + pose["px"]
        by = 742 + pose["drop"]
        cx, cy = o[0] + (bx - TF.MID_X) * s, o[1] + (by - TF.SOLE_Y) * s
        rx, ry = 40 * s, 56 * s
        dd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(255, 212, 0, int(170 * a * w_)))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(12 * s)))


def pelvis_line(d, pose, info, cam, a, bad=False):
    if a <= 0:
        return
    s = FS * cam[0]
    o = origin_of(cam, info["world_x"])
    pc = (TF.PELVIS_C[0] + pose["px"], TF.PELVIS_C[1] + pose["drop"])
    ang = math.radians(pose["tilt"])
    hw = 230
    pts = []
    for sg in (-1, 1):
        x = pc[0] + sg * hw * math.cos(ang)
        y = pc[1] + sg * hw * math.sin(ang)
        pts.append((o[0] + (x - TF.MID_X) * s, o[1] + (y - TF.SOLE_Y) * s))
    col = RED if bad else YELLOW
    d.line(pts, fill=rgba(col, a), width=7)
    for p in pts:
        d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=rgba(col, a))
    lab = "골반 수평" if not bad else "기울어짐"
    pill(d, (pts[1][0] + 18, pts[1][1]), lab, F(PX, 32), fg=WHITE if bad else INK, bg=RED if bad else YELLOW, a=a,
         anchor="lm")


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
        d.text((x0 + 86, y), txt, font=F(PX, 46), fill=rgba(INK, a), anchor="lm")


def texts():
    if MODE == "sideleg":
        return dict(
            tag="따라하기 1", t1="의자 잡고", t2="다리 옆으로 들기",
            sub1="산길에서 휘청이지 않게", sub2="골반 옆 근육 깨우기", subkey=("s01", "산길"),
            m1=("다리를 옆으로", "s03", "다리를"), m2=("한 발로 설 때 골반 수평", "s03", "한 발로"),
            m3=("드는 쪽도, 버티는 쪽도", "s03", "그래서"),
            prep=[("바퀴 없는 튼튼한 의자", "s04", "바퀴"), ("등받이를 두 손으로", "s04", "두 손"), ("발은 모아 바르게", "s04", "발은")],
            points=[("다리는 높이보다", "몸을 곧게, 편한 만큼만"), ("기울지 않게", "허리·엉덩이 바르게")],
            pkey=("s06", "두 개"), demo_keys=("s07", "s08"),
            tempo=[("↑", "들 땐", "하나", "s09", "들 땐"), ("↓", "내릴 땐", "하나, 둘, 셋", "s09", "내릴 땐")],
            tempo_note=("천천히 내려야 근육이 더 일해요", "s09", "천천히"),
            joke=("너무 높이 안 들어도 돼요", "발레 공연 아니니까요", "s10", "발레"),
            invite=("양쪽 5번", "들 땐 하나 · 내릴 땐 셋"),
            praise=("다리는 높이보다", "몸을 곧게"), praise_key=("s13", "다리는"),
            faults=[("몸이 옆으로 기울기", "기울거나"), ("다리를 휙 던지듯", "던지듯")], fault_fix=("→ 낮게, 천천히", "낮추고"),
            fkey="s14", stop=[("엉덩이·허리가 찌르듯 아플 때", "s15", "엉덩이나"), ("가슴 답답 · 어지러울 때", "s15", "가슴이")],
            stop_key=("s15", "의자에"), stop2=("s15", "계속"),
            dose=[("안전하게", "등받이 두 손 · 바퀴 없는 의자"), ("얼마나", "양쪽 5번 · 내릴 땐 셋 · 주 2일"), ("습관으로", "TV 광고 시간")],
            dose_keys=(("s16", "양쪽"), ("s16", "텔레비전")),
            next=["쉬움: 두 손, 조금만 들기", "보통: 두 손, 양쪽 5번", "어려움: 한 손, 내릴 때 셋"],
            next_rule="지금 강도가 3일 연속 편하면 → 한 칸 위로", next_key=("s21", "사흘"), safe_key="s05")
    return dict(
        tag="따라하기 2", t1="거실", t2="게걸음",
        sub1="산길에서 옆으로 디딜 때", sub2="버티는 힘 기르기", subkey=("g01", "산길"),
        m1=("내딛는 쪽은 다리를 벌리고", "g03", "발을"), m2=("남은 쪽은 골반을 잡고", "g03", "남은"),
        m3=("골반 옆 근육, 중간볼기근", "g02", "골반"),
        prep=[("바닥의 물건 치우기", "g04", "물건"), ("발 모으고 서기", "g04", "발을"), ("무릎은 살짝", "g04", "무릎은")],
        points=[("골반 높이 그대로", "엉덩이가 처지지 않게"), ("벌리고, 붙이고", "한 발 옆으로 → 따라 붙이기")],
        pkey=("g06", "두 개"), demo_keys=("g07", "g08"),
        tempo=[("↔", "하나에", "벌리고", "g09", "하나에"), ("→←", "둘에", "붙이기", "g09", "둘에")],
        tempo_note=("한 걸음 = 하나, 둘", "g09", "한 걸음"),
        joke=("오늘은 우리도 꽃게", "손주도 따라 할 거예요", "g10", "손주"),
        invite=("한쪽 10걸음", "하나에 벌리고 · 둘에 붙이기"),
        praise=("골반 높이 그대로", "꽃게처럼"), praise_key=("g13", "골반"),
        faults=[("엉덩이가 처지기", "처지거나"), ("발을 끌기", "끌거나"), ("몸이 앞으로 숙여지기", "숙여진다면")],
        fault_fix=("→ 작게, 천천히", "작게"), fkey="g14",
        stop=[("엉덩이·무릎이 찌르듯 아플 때", "g15", "엉덩이나"), ("가슴 답답 · 어지러울 때", "g15", "가슴이")],
        stop_key=("g15", "의자에"), stop2=("g15", "계속"),
        dose=[("안전하게", "물건 치우기 · 힘들면 벽 짚기"), ("얼마나", "한쪽 10걸음씩 · 주 2일"), ("습관으로", "광고 시간 거실 왕복")],
        dose_keys=(("g16", "한쪽"), ("g16", "광고")),
        next=["쉬움: 벽에 손바닥, 다섯 걸음", "보통: 손 떼고, 10걸음씩", "어려움: 무릎 조금 더, 끝까지"],
        next_rule="지금 강도가 3일 연속 편하면 → 한 칸 위로", next_key=("g17", "사흘"), safe_key="g05")


def draw_panel(im, d, seg, lt, info, t):
    p = seg["panel"]
    X = texts()
    cx = (PANEL[0] + PANEL[2]) / 2
    if p == "intro":
        a = fade(lt, 0.2, 0.5)
        panel_box(d, a=a)
        pill(d, (cx, 190), X["tag"], F(BHS, 56), fg=YELLOW, bg=GREEN, a=a)
        d.text((cx, 330), X["t1"], font=F(BHS, 84), fill=rgba(INK, a), anchor="mm")
        d.text((cx, 445), X["t2"], font=F(BHS, 96 if len(X["t2"]) > 4 else 120), fill=rgba(GREEN, a), anchor="mm")
        b = fade(lt, key_time(X["subkey"][0], X["subkey"][1], seg))
        d.rounded_rectangle([PANEL[0] + 50, 560, PANEL[2] - 50, 700], 30, fill=rgba(LGREEN, b))
        d.text((cx, 600), X["sub1"], font=F(PX, 42), fill=rgba(GREEN, b), anchor="mm")
        d.text((cx, 660), X["sub2"], font=F(BHS, 46), fill=rgba(INK, b), anchor="mm")
    elif p == "muscle":
        panel_box(d)
        panel_title(d, "일하는 근육")
        a1 = fade(lt, 0.3)
        pulse = math.sin(2 * math.pi * t / 1.2)
        sz = draw_anat(im, d, PANEL[0] + 175, 160, 420, a1, pulse)
        if sz:
            pill(d, (PANEL[0] + 175 + sz[0] / 2, 160 + sz[1] + 40), "중간볼기근", F(BHS, 44), fg=INK, bg=YELLOW, a=a1)
            d.text((PANEL[0] + 175 + sz[0] / 2, 160 + sz[1] + 92), "뒤에서 본 모습, 엉덩이 옆 위쪽",
                   font=F(PX, 26), fill=rgba(GRAY, a1), anchor="mm")
        for i, key in enumerate(("m1", "m2", "m3")):
            txt, line, w = X[key]
            b = fade(lt, key_time(line, w, seg))
            y = 585 + i * 66
            d.rounded_rectangle([PANEL[0] + 36, y - 28, PANEL[2] - 36, y + 28], 22, fill=rgba(YELLOW if i == 2 else LGREEN, b))
            d.text((cx, y), txt, font=F(PX, 38), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 790), "그림: OpenStax · CC BY 4.0 · 한국어 라벨 추가", font=F(PX, 22), fill=rgba(GRAY, a1), anchor="mm")
    elif p == "prep":
        panel_box(d)
        panel_title(d, "준비")
        check_list(d, [(txt, key_time(line, w, seg)) for txt, line, w in X["prep"]], lt, y0=250, gap=120)
    elif p == "safe":
        panel_box(d, outline=RED)
        panel_title(d, "이런 분은", color=RED)
        a = fade(lt, 0.3)
        d.text((cx, 260), "최근에 넘어지셨거나", font=F(PX, 46), fill=rgba(INK, a), anchor="mm")
        d.text((cx, 330), "자주 어지러우시면", font=F(PX, 46), fill=rgba(INK, a), anchor="mm")
        b = fade(lt, key_time(X["safe_key"], "꼭", seg))
        d.rounded_rectangle([PANEL[0] + 40, 420, PANEL[2] - 40, 620], 30, fill=rgba(LGREEN, b))
        d.text((cx, 480), "두 손으로 잡고" if MODE == "sideleg" else "벽에 손을 대고", font=F(BHS, 58), fill=rgba(GREEN, b), anchor="mm")
        d.text((cx, 560), "옆에 사람 있을 때", font=F(BHS, 58), fill=rgba(INK, b), anchor="mm")
    elif p in ("points", "demo"):
        panel_box(d)
        panel_title(d, "요점 딱 두 개")
        act = 0 if p == "points" else (1 if seg["name"] == "demo1" else 2)
        for i, (big, small) in enumerate(X["points"]):
            at = 0.0 if p == "demo" else key_time(X["pkey"][0], X["pkey"][1], seg) + 0.4 + 0.5 * i
            a = fade(lt, at)
            y = 235 + i * 235
            on = act == i + 1
            d.rounded_rectangle([PANEL[0] + 40, y - 80, PANEL[2] - 40, y + 110], 30, fill=rgba(GREEN if on else LGREEN, a))
            d.text((PANEL[0] + 80, y - 10), f"{i + 1}", font=F(BHS, 100), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 165, y - 18), big, font=F(BHS, 58), fill=rgba(WHITE if on else INK, a), anchor="lm")
            d.text((PANEL[0] + 167, y + 58), small, font=F(PX, 38), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
        if p == "points":
            a = fade(lt, key_time(X["pkey"][0], "보여", seg))
            d.text((cx, 740), "먼저 보고 → 같이 해요", font=F(PX, 46), fill=rgba(GREEN, a), anchor="mm")
    elif p == "tempo":
        panel_box(d)
        panel_title(d, "박자")
        for i, (arr, head, big, line, w) in enumerate(X["tempo"]):
            a = fade(lt, key_time(line, w, seg))
            y0 = 190 + i * 210
            d.rounded_rectangle([PANEL[0] + 40, y0, PANEL[2] - 40, y0 + 180], 30, fill=rgba(GREEN if i == 0 else LGREEN, a))
            d.text((PANEL[0] + 80, y0 + 90), arr, font=F(PB, 90), fill=rgba(YELLOW if i == 0 else GREEN, a), anchor="lm")
            d.text((PANEL[0] + 220, y0 + 55), head, font=F(PX, 44), fill=rgba(WHITE if i == 0 else INK, a), anchor="lm")
            d.text((PANEL[0] + 220, y0 + 125), big, font=F(BHS, 60), fill=rgba(YELLOW if i == 0 else GREEN, a), anchor="lm")
        txt, line, w = X["tempo_note"]
        c = fade(lt, key_time(line, w, seg))
        d.rounded_rectangle([PANEL[0] + 40, 630, PANEL[2] - 40, 760], 30, fill=rgba(YELLOW, c))
        d.text((cx, 695), txt, font=F(BHS, 46), fill=rgba(INK, c), anchor="mm")
    elif p == "joke":
        panel_box(d)
        a = fade(lt, 0.2)
        big, small, line, w = X["joke"]
        d.text((cx, 300), big, font=F(BHS, 64), fill=rgba(GREEN, a), anchor="mm")
        b = fade(lt, key_time(line, w, seg))
        d.rounded_rectangle([PANEL[0] + 40, 440, PANEL[2] - 40, 610], 30, fill=rgba(LGREEN, b))
        d.text((cx, 525), small, font=F(BHS, 52), fill=rgba(INK, b), anchor="mm")
    elif p == "invite":
        panel_box(d)
        d.text((cx, 230), "같이 해요", font=F(BHS, 96), fill=GREEN, anchor="mm")
        a = fade(lt, 0.6)
        big, small = X["invite"]
        d.text((cx, 440), big, font=F(BHS, 150), fill=rgba(RED, a), anchor="mm")
        d.text((cx, 650), small, font=F(PX, 42), fill=rgba(INK, a), anchor="mm")
    elif p == "count":
        draw_count(d, seg, lt, info, cx)
    elif p == "level":
        draw_levels(d, seg, lt, cx)
    elif p == "praise":
        panel_box(d)
        d.text((cx, 220), "잘하셨어요!", font=F(BHS, 90), fill=GREEN, anchor="mm")
        a = fade(lt, key_time(X["praise_key"][0], "딱", seg))
        d.text((cx, 360), "딱 하나만", font=F(PX, 56), fill=rgba((80, 80, 80), a), anchor="mm")
        b = fade(lt, key_time(*X["praise_key"], seg))
        d.rounded_rectangle([PANEL[0] + 50, 440, PANEL[2] - 50, 720], 30, fill=rgba(YELLOW, b))
        d.text((cx, 520), X["praise"][0], font=F(BHS, 66), fill=rgba(INK, b), anchor="mm")
        d.text((cx, 640), X["praise"][1], font=F(BHS, 92), fill=rgba(RED, b), anchor="mm")
    elif p == "faults":
        panel_box(d)
        panel_title(d, "이러면 멈추고 다시")
        for i, (txt, w) in enumerate(X["faults"]):
            a = fade(lt, key_time(X["fkey"], w, seg))
            y = 250 + i * 120
            xx = PANEL[0] + 70
            d.ellipse([xx, y - 34, xx + 68, y + 34], fill=rgba(RED, a))
            d.line([(xx + 20, y - 14), (xx + 48, y + 14)], fill=rgba(WHITE, a), width=8)
            d.line([(xx + 48, y - 14), (xx + 20, y + 14)], fill=rgba(WHITE, a), width=8)
            d.text((xx + 100, y), txt, font=F(PX, 46), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, key_time(X["fkey"], X["fault_fix"][1], seg))
        d.text((cx, 730), X["fault_fix"][0], font=F(PX, 50), fill=rgba(GREEN, a), anchor="mm")
    elif p == "stop":
        panel_box(d, outline=RED)
        panel_title(d, "바로 멈추세요", color=RED)
        for i, (txt, line, w) in enumerate(X["stop"]):
            a = fade(lt, key_time(line, w, seg))
            y = 250 + i * 90
            d.ellipse([PANEL[0] + 58, y - 11, PANEL[0] + 80, y + 11], fill=rgba(RED, a))
            d.text((PANEL[0] + 100, y), txt, font=F(PX, 44), fill=rgba(INK, a), anchor="lm")
        b = fade(lt, key_time(*X["stop_key"], seg))
        pill(d, (cx, 480), "의자에 앉아 쉬기", F(BHS, 54), fg=WHITE, bg=GREEN, a=b)
        e = fade(lt, key_time(*X["stop2"], seg))
        d.rounded_rectangle([PANEL[0] + 36, 580, PANEL[2] - 36, 760], 26, fill=rgba((253, 236, 236), e))
        d.text((cx, 635), "계속 아프면", font=F(PX, 44), fill=rgba(RED, e), anchor="mm")
        d.text((cx, 705), "병원과 상의", font=F(BHS, 58), fill=rgba(INK, e), anchor="mm")
    elif p == "dose":
        panel_box(d)
        ats = (0.2, key_time(*X["dose_keys"][0], seg), key_time(*X["dose_keys"][1], seg))
        for i, (head, body) in enumerate(X["dose"]):
            a = fade(lt, ats[i])
            y = 110 + i * 190
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[2] - 36, y + 165], 26, fill=rgba(LGREEN, a))
            d.rounded_rectangle([PANEL[0] + 36, y, PANEL[0] + 250, y + 165], 26, fill=rgba(GREEN, a))
            d.text((PANEL[0] + 143, y + 83), head, font=F(BHS, 48), fill=rgba(YELLOW, a), anchor="mm")
            d.text((PANEL[0] + 272, y + 83), body, font=F(PX, 32), fill=rgba(INK, a), anchor="lm")
        a = fade(lt, seg["dur"] - 1.2)
        d.text((cx, 730), "단계는 →", font=F(PX, 52), fill=rgba(GREEN, a), anchor="mm")
    elif p == "next":
        panel_box(d)
        panel_title(d, "강도 올리기")
        act = seg["step"]
        for i, txt in enumerate(X["next"]):
            y = 235 + i * 125
            a = 1.0 if seg["name"] != "next0" else fade(lt, 0.3 + 0.35 * i)
            on = act == i
            done = act is not None and i < act
            fill = GREEN if on else (LGREEN if done or act is None else (243, 243, 243))
            d.rounded_rectangle([PANEL[0] + 36, y - 52, PANEL[2] - 36, y + 52], 26, fill=rgba(fill, a))
            d.text((PANEL[0] + 84, y), f"{i + 1}", font=F(BHS, 66), fill=rgba(YELLOW if on else GREEN, a), anchor="mm")
            d.text((PANEL[0] + 140, y), txt, font=F(BHS, 40), fill=rgba(WHITE if on else INK, a), anchor="lm")
        if seg["name"] == "next4":
            a = fade(lt, key_time(*X["next_key"], seg))
            d.rounded_rectangle([PANEL[0] + 36, 620, PANEL[2] - 36, 720], 24, fill=rgba(YELLOW, a))
            d.text((cx, 670), X["next_rule"], font=F(PX, 34), fill=rgba(INK, a), anchor="mm")
    return d


def draw_count(d, seg, lt, info, cx):
    panel_box(d)
    el = lt - seg["go"]
    if MODE == "sideleg":
        side = "오른 다리" if seg["side"] == "R" else "왼 다리"
        n = 0 if el < 0 else min(5, int(el / REP_D) + 1)
        d.text((cx, 135), f"{side} 5번", font=F(BHS, 64), fill=GREEN, anchor="mm")
        for i in range(5):
            x = PANEL[0] + 130 + i * 110
            done = el >= (i + 1) * REP_D - REST_D
            cur = n == i + 1 and not done
            d.ellipse([x - 40, 200, x + 40, 280], fill=GREEN if done else (YELLOW if cur else (235, 235, 235)),
                      outline=GREEN, width=4)
            d.text((x, 240), str(i + 1), font=F(BHS, 44), fill=YELLOW if done else INK, anchor="mm")
        ph, u = info.get("ph"), info.get("u", 0)
        if el >= 5 * REP_D - REST_D:
            d.text((cx, 470), "다섯 번!", font=F(BHS, 120), fill=GREEN, anchor="mm")
        elif ph in ("up", "top") and el > 0:
            d.text((cx, 380), "↑ 들 땐", font=F(PX, 46), fill=GREEN, anchor="mm")
            d.text((cx, 500), "하나", font=F(BHS, 150), fill=GREEN, anchor="mm")
        elif ph == "down":
            k = min(2, int(u * 3))
            d.text((cx, 380), "↓ 내릴 땐", font=F(PX, 46), fill=GREEN, anchor="mm")
            d.text((cx, 500), ("하나", "둘", "셋")[k], font=F(BHS, 150), fill=RED, anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 790], 26, fill=LGREEN)
        d.text((cx, 708), "몸은 곧게 · 편한 만큼만", font=F(PX, 40), fill=INK, anchor="mm")
        d.text((cx, 756), "힘들면 조금만 들어도 OK", font=F(PX, 36), fill=GREEN, anchor="mm")
    else:
        n = 0 if el < 0 else min(10, int(el / STEP_D) + 1)
        arrow = "→" if seg["side"] > 0 else "←"
        d.text((cx - 90, 135), arrow, font=F(PB, 64), fill=GREEN, anchor="mm")
        d.text((cx + 30, 135), "10걸음", font=F(BHS, 64), fill=GREEN, anchor="mm")
        for i in range(10):
            x = PANEL[0] + 95 + (i % 5) * 145
            y = 215 + (i // 5) * 95
            done = el >= (i + 1) * STEP_D
            cur = n == i + 1 and not done
            d.ellipse([x - 36, y - 36, x + 36, y + 36], fill=GREEN if done else (YELLOW if cur else (235, 235, 235)),
                      outline=GREEN, width=4)
            d.text((x, y), str(i + 1), font=F(BHS, 40), fill=YELLOW if done else INK, anchor="mm")
        if el >= 10 * STEP_D:
            d.text((cx, 500), "열 걸음!", font=F(BHS, 120), fill=GREEN, anchor="mm")
        elif el >= 0:
            ph = info.get("ph")
            d.text((cx, 440), "하나, 벌리고" if ph == "open" else "둘, 붙이고", font=F(BHS, 76),
                   fill=RED if ph == "open" else GREEN, anchor="mm")
            d.text((cx, 545), f"{n}걸음째", font=F(PX, 48), fill=INK, anchor="mm")
        d.rounded_rectangle([PANEL[0] + 40, 670, PANEL[2] - 40, 790], 26, fill=LGREEN)
        d.text((cx, 708), "골반 높이 그대로 · 무릎 살짝", font=F(PX, 40), fill=INK, anchor="mm")
        d.text((cx, 756), "힘들면 벽에 손을 대고 OK", font=F(PX, 36), fill=GREEN, anchor="mm")


def draw_scene_marks(im, d, seg, lt, info, pose, cam):
    p = seg["panel"]
    name = seg["name"]
    if MODE == "sideleg":
        side, q = info.get("side"), info.get("q", 0.0)
        if p == "prep":
            a = fade(lt, key_time("s04", "등받이", seg))
            s = FS * cam[0]
            o = origin_of(cam, CFG["x"])
            top = (o[0] + (410 - TF.MID_X) * s, o[1] + (830 - TF.SOLE_Y) * s)
            frm = (top[0] + 150, top[1] - 130)
            leader(d, frm, (top[0] - 6, top[1] - 4), a)
            pill(d, frm, "의자 등받이", F(PX, 40), a=a, anchor="lm")
        if p == "muscle":
            a = fade(lt, key_time("s02", "엉덩이", seg))
            w = {"R": 1.0, "L": 0.6} if side == "R" and q > 0.05 else None
            muscle_glow(im, pose, info, cam, a, weights=w)
        if p == "count" and side and q > 0.05:
            w = {side: 1.0, ("L" if side == "R" else "R"): 0.55}
            muscle_glow(im, pose, info, cam, min(1.0, q * 1.5) * 0.85, weights=w)
        if name in ("demo2", "count" + (seg.get("side") or "")) or (name == "demo2"):
            pass
        if name == "demo2" or (p == "count" and q > 0.1):
            a = (fade(lt, key_time("s08", "몸이", seg)) if name == "demo2" else 0.9) * min(1.0, q * 2 + 0.3)
            pelvis_line(d, pose, info, cam, a)
        if p == "level" and side and q > 0.1:
            pelvis_line(d, pose, info, cam, min(1.0, q * 2))
            if seg.get("level") == 2:
                a = fade(lt, 0.6)
                s = FS * cam[0]
                o = origin_of(cam, CFG["x"])
                js, _ = TF.joints_screen(pose, o, s)
                Hh = js["L"]["H"]
                pill(d, (Hh[0] + 150, Hh[1] - 170), "한 손만", F(BHS, 40), fg=INK, bg=YELLOW, a=a, anchor="lm")
        if name == "faults" and side:
            bad = info.get("tilt", 0) > 0.5
            pelvis_line(d, pose, info, cam, min(1.0, q * 2), bad=bad)
        if name == "demo1" and q > 0.1:
            a = min(1.0, (q - 0.1) / 0.3) * fade(lt, key_time("s07", "편한", seg))
            s = FS * cam[0]
            o = origin_of(cam, CFG["x"])
            js, _ = TF.joints_screen(pose, o, s)
            A = js[side]["A"]
            pill(d, (A[0] - 20, A[1] - 70), "편한 만큼", F(PX, 36), a=a, anchor="rm")
        if name in ("countR", "countL") and lt < 2.5:
            a = fade(lt, 0.2) * (1 - fade(lt, 2.0))
            s = FS * cam[0]
            o = origin_of(cam, CFG["x"])
            js, _ = TF.joints_screen(pose, o, s)
            k = seg["side"]
            A = js[k]["A"]
            pill(d, (A[0] + (-30 if k == "R" else 30), A[1] - 60), "오른 다리" if k == "R" else "왼 다리", F(BHS, 40),
                 fg=INK, bg=YELLOW, a=a, anchor="rm" if k == "R" else "lm")
    else:
        if p == "muscle" and info.get("ph"):
            a = fade(lt, key_time("g03", "발을", seg))
            lead = "L" if info["direction"] > 0 else "R"
            muscle_glow(im, pose, info, cam, a, weights={lead: 1.0, ("R" if lead == "L" else "L"): 1.0})
        if p == "count" and info.get("ph"):
            lead = "L" if info["direction"] > 0 else "R"
            stance = "R" if lead == "L" else "L"
            muscle_glow(im, pose, info, cam, 0.75, weights={lead: 0.7, stance: 1.0})
        if name in ("demo1",) or p == "count":
            a = fade(lt, key_time("g07", "골반", seg)) if name == "demo1" else 0.85
            pelvis_line(d, pose, info, cam, a)
        if name == "faults":
            bad = abs(pose["tilt"]) > 0.6
            pelvis_line(d, pose, info, cam, 1.0, bad=bad)
        if name == "demo2" and info.get("ph"):
            s = FS * cam[0]
            o = origin_of(cam, info["world_x"])
            js, _ = TF.joints_screen(pose, o, s)
            lead = "L" if info["direction"] > 0 else "R"
            A = js[lead]["A"]
            txt = "하나, 벌리고" if info["ph"] == "open" else "둘, 붙이고"
            pill(d, (A[0], A[1] - 120), txt, F(BHS, 40), fg=INK, bg=YELLOW, a=1.0)
        if name.startswith("count") and lt < 2.5:
            a = fade(lt, 0.2) * (1 - fade(lt, 2.0))
            arrow = "이쪽으로 →" if seg["side"] > 0 else "← 돌아오며"
            pill(d, (to_screen(cam, (info["world_x"], FLOOR0))[0], 70), arrow, F(PX, 46), fg=INK, bg=YELLOW, a=a)


def draw_sub(d, seg, lt):
    f = F(PX, 62)
    for k, off in seg["voice"]:
        if k.startswith("c") and k[1:].isdigit():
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
    if MODE == "sidestep":
        cam = (cam[0], 640.0, cam[2])                  # 게걸음은 좌우로 움직이니 카메라 가로 위치 고정
    im = background(cam)
    pose, info = pose_at(t)
    side = seg.get("view") == "side"
    if side:
        side_scene(im, seg, lt, t, cam)
    else:
        feet_shadow(im, pose, info, cam)
        c, xy = char_layer(t, cam)
        im.alpha_composite(c, xy)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = SafeDraw(ImageDraw.Draw(lay))
    if not side:
        draw_scene_marks(lay, d, seg, lt, info, pose, cam)
    d = SafeDraw(ImageDraw.Draw(lay))
    draw_panel(lay, d, seg, lt, info, t)
    d = SafeDraw(ImageDraw.Draw(lay))
    d.rectangle([0, H - 52, W, H], fill=INK + (255,))
    d.text((W / 2, H - 26), SAFETY, font=F(PB, 30), fill=WHITE, anchor="mm")
    draw_sub(d, seg, lt)
    im.alpha_composite(lay)
    return im.convert("RGB")



# ───────────────────────── 옆모습(게걸음: 무릎 굽히는 정도 보여 주기) ─────────────────────────
S0S = T.S0
SX0, SAY = T.X0, T.AY
LEG_S = T.LS + T.LT
SIDE_DY = -62                       # 앞모습처럼 바닥을 올림(발이 자막 위로)
KNEE_WORD = {0: "곧게", 1: "아주 살짝", 2: "살짝", 3: "조금 더"}
_WALL_X = None


def wall_x():
    global _WALL_X
    if _WALL_X is None:
        p = RG.side_points(dict(T.STAND, near={"uarm": 0, "farm": 0}), (SX0, SAY), S0S)
        _WALL_X = p["S"][0] + 0.86 * (T.LA1 + T.LA2)
    return _WALL_X


def knee_q(seg, lt):
    k1 = seg.get("knee", 1.0)
    k0 = seg.get("knee0", k1)
    if k0 == k1:
        return k1
    return k0 + (k1 - k0) * smooth01((lt - seg.get("knee_at", 0.3)) / 1.2)


def side_pose(t, seg):
    lt = t - seg["t0"]
    q = knee_q(seg, lt)
    ln = lf = 0.0
    if seg.get("side_steps"):
        ts = lt - 1.8
        if ts > 0:
            u = (ts % STEP_D) / STEP_D
            if u < 0.45:
                ln = 7 * S0S * math.sin(math.pi * u / 0.45)
            elif u > 0.55:
                lf = 6 * S0S * math.sin(math.pi * (u - 0.55) / 0.45)
    An, Af = (SX0, SAY - ln), (SX0 - 6 * S0S, SAY - lf)
    drop = 0.035 * q * LEG_S                          # 앞모습과 같은 양(다리 길이의 3.5% × 강도)
    back = 0.55 * drop                                # 엉덩이는 조금 뒤로(무릎이 발끝을 크게 넘지 않게)
    sway = 0.25 * math.sin(2 * math.pi * t / 3.7)
    hy0 = SAY - math.sqrt(max(1.0, (LEG_S * 0.9975) ** 2 - T.HIP_DX0 ** 2))
    hx, hy = SX0 + T.HIP_DX0 - back + sway, hy0 + drop
    sh, th, _ = T.ik_leg(An, (hx, hy))
    shf, thf, _ = T.ik_leg(Af, (hx, hy))
    pose = dict(T.STAND)
    pose.update(thigh=th, shank=sh, foot=0.0)
    lean = 9.0 * q
    pose["pelvis"] = T.STAND["pelvis"] + lean
    pose["spine"] = T.STAND["spine"]
    pose["head"] = T.STAND["head"] - lean * 0.6
    pose["breath"] = 0.5 * math.sin(2 * math.pi * t / 4.2)
    pose["tail"] = 0.0
    pose["_far"] = dict(A=Af, shank=shf, thigh=thf, foot=0.0)
    pose["_An"] = An
    p = RG.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, S0S)
    S = p["S"]
    Sf = (S[0] - 6 * S0S, S[1] - 2 * S0S)
    tot = pose["pelvis"] + pose["spine"]
    hang = dict(uarm=0.3 * tot + 1 + 0.6 * pose["breath"], farm=0.3 * tot + 8, hand=0.3 * tot + 10)
    if seg.get("wall"):
        for side, Sx in (("near", S), ("far", Sf)):
            T_ = (wall_x() - 5 * S0S + (-6 * S0S if side == "far" else 0), S[1] + 46 * S0S)
            uu, ff = L.ik2(Sx, T_, T.LA1, T.LA2)
            pose[side] = dict(uarm=uu, farm=ff, hand=HAND_WALL)
    else:
        pose["near"], pose["far"] = dict(hang), dict(hang)
    pose["far_vis"] = True
    return pose, dict(q=q)


HAND_WALL = -172.0                   # 손바닥을 벽에 세워 댄 각도(리그 기준, 그림 보고 맞춤)


def side_layer(t, seg, cam):
    s = S0S * cam[0]
    A = to_screen(cam, (SX0, SAY))
    x0, x1 = int(max(0, A[0] - 520 * s)), int(min(W, A[0] + 760 * s))
    y0, y1 = int(max(0, A[1] - 1500 * s + SIDE_DY)), int(min(H, A[1] + 130 * s + SIDE_DY))
    pose, _ = side_pose(t, seg)
    c = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    sc = lambda pt: (to_screen(cam, pt)[0] - x0, to_screen(cam, pt)[1] + SIDE_DY - y0)
    An, Af = sc(pose["_An"]), sc(pose["_far"]["A"])
    pp = RG.side_points(dict(pose, near={"uarm": 0, "farm": 0}), An, s)
    T.draw_far_leg(c, pose["_far"], Af, pp["H"], s, T.FAR_TINT)
    RG.draw_side(c, pose, An, s)
    return RG.to_image(c), (x0, y0), pose


def side_scene(im, seg, lt, t, cam):
    s = S0S * cam[0]
    floor = to_screen(cam, (0, L.FLOOR0))[1] + SIDE_DY
    d = ImageDraw.Draw(im)
    if seg.get("wall"):
        wx = to_screen(cam, (wall_x(), 0))[0]
        d.rectangle([wx, 0, W if wx > PANEL[0] else min(PANEL[0] - 20, wx + 70 * s), floor + 6], fill=(226, 214, 190, 255))
        d.rectangle([wx, 0, wx + 6 * s, floor + 6], fill=(205, 190, 160, 255))
        d.rectangle([wx, floor - 30 * s, min(PANEL[0] - 20, wx + 70 * s), floor + 6], fill=(214, 200, 172, 255))
    A = to_screen(cam, (SX0, SAY))
    im.alpha_composite(ES.floor_shadow(W, H, A[0] + 20 * s, floor + 4, 240 * s, alpha=55))
    lay, xy, pose = side_layer(t, seg, cam)
    im.alpha_composite(lay, xy)
    # 무릎 각도 표시
    sc = lambda pt: (to_screen(cam, pt)[0], to_screen(cam, pt)[1] + SIDE_DY)
    pp = RG.side_points(dict(pose, near={"uarm": 0, "farm": 0}), sc(pose["_An"]), s)
    Hh, K, Ak = pp["H"], pp["K"], pp["A"]
    q = knee_q(seg, lt)
    a = min(1.0, max(0.0, q / 0.3)) if seg.get("knee0") is not None or q > 0 else 0.0
    dd = ImageDraw.Draw(im)
    ang = math.degrees(math.acos(max(-1, min(1, ((Hh[0] - K[0]) * (Ak[0] - K[0]) + (Hh[1] - K[1]) * (Ak[1] - K[1]))
                                         / (math.dist(Hh, K) * math.dist(Ak, K) + 1e-6)))))
    flex = max(0.0, 180 - ang)
    if a > 0:
        a1 = math.degrees(math.atan2(Hh[1] - K[1], Hh[0] - K[0]))
        a2 = math.degrees(math.atan2(Ak[1] - K[1], Ak[0] - K[0]))
        r = 46 * cam[0]
        lo, hi = sorted((a1, a2))
        if hi - lo > 180:
            lo, hi = hi, lo + 360
        dd.arc([K[0] - r, K[1] - r, K[0] + r, K[1] + r], lo, hi, fill=rgba(YELLOW, a), width=7)
        lvl = seg.get("level")
        word = KNEE_WORD[lvl + 1] if lvl is not None else ("살짝" if q > 0.5 else "곧게")
        pill(dd, (K[0] + 70, K[1] - 10), f"무릎 {word}", F(PX, 36), fg=INK, bg=YELLOW, a=a, anchor="lm")
    pill(dd, (A[0] - 330, 120), "옆에서 본 모습", F(PX, 36), fg=WHITE, bg=GREEN, a=fade(lt, 0.1))
    if seg.get("side_steps") and lt > 1.8:
        dd.text((A[0] + 60, floor + 2), "↕ 제자리에서 옆으로 한 걸음씩", font=F(PX, 28), fill=(110, 100, 80), anchor="lm")
    return flex


LEVELS_STEP = [("쉬움", "벽에 손바닥", "무릎 아주 살짝 · 작은 걸음 다섯"),
               ("보통", "손 떼고", "무릎 살짝 · 한쪽 10걸음"),
               ("어려움", "손 떼고", "무릎 조금 더 · 거실 끝까지")]
LEVELS_LEG = [("쉬움", "두 손으로 잡고", "조금만 들기 · 힘든 날은 앉아서"),
              ("보통", "두 손으로 잡고", "편한 만큼 · 양쪽 5번"),
              ("어려움", "한 손만 잡고", "반대쪽 다리 · 내릴 때 셋")]


def draw_levels(d, seg, lt, cx):
    panel_box(d)
    panel_title(d, "강도 세 가지")
    act = seg.get("level")
    for i, (nm, hand, rest) in enumerate(LEVELS_LEG if MODE == "sideleg" else LEVELS_STEP):
        y = 240 + i * 150
        a = fade(lt, 0.3 + 0.3 * i) if seg["name"] == "lv0" else 1.0
        on = act == i
        fill = GREEN if on else (LGREEN if act is None or (act is not None and i < act) else (243, 243, 243))
        d.rounded_rectangle([PANEL[0] + 36, y - 62, PANEL[2] - 36, y + 62], 26, fill=rgba(fill, a))
        d.text((PANEL[0] + 80, y), nm, font=F(BHS, 46), fill=rgba(YELLOW if on else GREEN, a), anchor="lm")
        d.text((PANEL[0] + 250, y - 22), hand, font=F(PX, 38), fill=rgba(WHITE if on else INK, a), anchor="lm")
        d.text((PANEL[0] + 250, y + 26), rest, font=F(PX, 30), fill=rgba(YELLOW if on else (80, 80, 80), a), anchor="lm")
    if seg["name"] == "lv4":
        a = fade(lt, 0.4)
        d.rounded_rectangle([PANEL[0] + 36, 690, PANEL[2] - 36, 780], 24, fill=rgba(YELLOW, a))
        d.text((cx, 735), "몸은 곧게 · 골반은 수평" if MODE == "sideleg" else "무릎은 발끝 방향 · 허리 곧게 · 골반 수평",
               font=F(PX, 32), fill=rgba(INK, a), anchor="mm")
    elif act is not None:
        hard = "균형까지 함께 써요" if MODE == "sideleg" else "굽힐수록 힘이 더 들어요"
        d.text((cx, 735), hard if act == 2 else ("오늘 같이 할 강도" if act == 1 else "처음이면 여기부터"),
               font=F(PX, 38), fill=GREEN, anchor="mm")


# ───────────────────────── 검사 · 렌더 ─────────────────────────

def check():
    print(f"[{MODE}] 길이 {TOTAL:.1f}초, 구간 {len(TL)}개")
    if MODE == "sideleg":
        worst_tilt = max(abs(base_pose(i / 10)[0]["tilt"]) for i in range(int(TOTAL * 10))
                         if seg_at(i / 10)["name"] != "faults")
        print(f"실수 구간 밖 몸통 기울기 최대 {worst_tilt:.1f}° (0이어야 함)")
        print(f"다리 최대 각도 {LIFT_MAX:.0f}°, 내릴 때 {DOWN_D:.0f}초·들 때 {UP_D:.0f}초")
        reps = [r for r in EV["reps"] if seg_at(r[0] + 0.1)["name"].startswith("count")]
        print(f"같이 하기 반복: 오른 {sum(1 for r in reps if r[1] == 'R')}번 · 왼 {sum(1 for r in reps if r[1] == 'L')}번")
    else:
        xs = []
        for i in range(int(TOTAL * 10)):
            p, info = base_pose(i / 10)
            xs.append(info["world_x"] + p["px"] * FS)
        sx = [to_screen(WIDE, (x, 0))[0] for x in xs]
        print(f"몸 가운데 화면 x 범위 {min(sx):.0f} ~ {max(sx):.0f} (패널 시작 {PANEL[0]}보다 충분히 왼쪽이어야 함)")
        tilts = [abs(base_pose(i / 10)[0]["tilt"]) for i in range(int(TOTAL * 10)) if seg_at(i / 10)["name"] != "faults"]
        print(f"실수 구간 밖 골반 기울기 최대 {max(tilts):.1f}°")
        n = sum(1 for s in EV["steps"] if seg_at(s[0] + 0.1)["name"].startswith("count"))
        print(f"같이 하기 걸음 수 {n} (20이어야 함), 걸음 폭 ≈ {STEP_W / 8.84:.0f}cm")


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
    out = out or os.path.join(OUT, f"h004_{MODE}_lesson.mp4")
    build = os.path.join(OUT, f"_build_{MODE}")
    os.makedirs(build, exist_ok=True)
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


CFG["x"] = 560.0                                       # 다리 옆으로 들기: 트레이너(발 가운데) 월드 x

if __name__ == "__main__":
    mode = sys.argv[1]
    cmd = sys.argv[2] if len(sys.argv) > 2 else "render"
    setup(mode)
    if cmd == "tts":
        make_tts(set(sys.argv[3:]) or None)
        setup(mode)
    elif cmd == "still":
        for a in sys.argv[3:]:
            frame(float(a)).save(os.path.join(OUT, f"_{mode}_still_{a}.png"))
    elif cmd == "check":
        check()
    elif cmd == "render":
        render()
