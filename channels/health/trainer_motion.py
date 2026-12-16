"""트레이너 움직임 엔진 — 지식 베이스의 몸 원리로 자연스러운 동작을 만든다.

근거(지식 베이스 → 움직임 규칙):
- 운동처방 KB 1부 2-10 협응: 일어서기 = 상체 앞으로 → 엉덩이 들기 → 무릎 펴기 (관절마다 시작 시각을 어긋나게)
- 1부 2-8 균형·기저면: 엉덩이는 몸 무게중심이 발(기저면) 위로 넘어온 뒤에 뜬다 → 무게중심을 계산해 숙이는 각도를 정함
- 1부 3장 큰볼기근: "엉덩이를 뒤로 빼며 앉고, 엉덩이로 밀며 일어서기" → 앉을 때 골반이 먼저 뒤로, 일어설 때 엉덩이 폄이 마지막
- 1부 6장 신장성 수축: "올릴 땐 하나, 내릴 땐 셋" → 일어서기 1.3초, 앉기 3초, 털썩 없이 마지막에 더 느리게
- 1부 2-9·7-6 코어 + 대본 79-1: 일어서기 전 숨 들이쉬고 배에 힘, 일어날 때 '후' 내쉼 → 가슴 부풂·꺼짐
- 1부 7장 닫힌 사슬: 발은 바닥에 고정, 무릎은 발끝 방향으로만 조금 나감(정강이 10° 안팎)
- 참고 영상 프레임 분석(docs/motion_library/mocap/refs): 앉음 엉덩이·무릎 90°, 엉덩이 뜰 때 상체 35~40°, 정강이 10~15°,
  중간 상체 20°·무릎 45°, 6편 모두 팔걸이 없는 의자·팔짱
- 사람다움: 최소 저크(minimum-jerk) 곡선, 시선은 앞(고개가 상체 숙임의 60%를 되돌림), 포니테일은 머리를 늦게 따라옴(감쇠 용수철),
  서 있을 때도 숨과 아주 작은 흔들림
"""
import math

import numpy as np

import trainer_rig as R


def mj(x):
    """최소 저크 곡선 0→1 (사람 팔다리의 자연스러운 속도 모양)."""
    x = min(1.0, max(0.0, x))
    return x ** 3 * (10 - 15 * x + 6 * x * x)


def track(keys, t):
    """keys: [(시각, 값)] — 구간마다 최소 저크로 잇는다."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * mj((t - t0) / (t1 - t0))
    return keys[-1][1]


# ───────── 의자 앉았다 일어나기 한 번 (5초) ─────────
REP = 5.0
T_SEATOFF, T_STAND, T_DOWN, T_TOUCH = 1.05, 2.3, 2.6, 4.75
# 관절별 키 (시각, 각도). 상체가 먼저, 엉덩이가 그다음, 무릎은 엉덩이보다 조금 늦게 다 펴진다.
SEATED = dict(pelvis=7.0, spine=-3.0, thigh=88.0, shank=6.0)
KEYS = {
    "pelvis": [(0.0, 7), (0.35, 9), (1.05, 41), (1.7, 17), (2.3, 2.5), (2.6, 2.5), (3.4, 24), (4.3, 37), (4.75, 32), (5.0, 7)],
    "spine":  [(0.0, -3), (0.35, -4), (1.05, 8), (1.8, 2), (2.3, 0), (2.6, 0), (3.6, 6), (4.75, 6), (5.0, -3)],
    "thigh":  [(0.0, 88), (1.05, 87.5), (1.75, 40), (2.3, 0), (2.6, 0), (3.5, 42), (4.35, 80), (4.75, 88), (5.0, 88)],
    "shank":  [(0.0, 6), (0.5, 9), (1.05, 16), (1.75, 8), (2.3, 1), (2.6, 1), (3.5, 9), (4.35, 14), (4.75, 8), (5.0, 6)],
    "breath": [(0.0, 0), (0.45, 1), (1.0, 1), (2.2, -1), (2.6, -0.6), (3.6, 0.6), (4.75, 0.2), (5.0, 0)],
}
# 무게중심 계산용 몸 부위 무게 비율 (Winter 인체 계측 표를 단순화)
MASS = {"head": 0.081, "chest": 0.30, "pelvis": 0.20, "thigh": 0.20, "shank": 0.093, "foot": 0.029, "arm": 0.097}


def com_x(pose, ankle, scale):
    p = R.side_points(pose, ankle, scale)
    mid = lambda a, b, f=0.5: (p[a][0] * (1 - f) + p[b][0] * f)
    xs = {"head": p["N"][0] + 18 * scale * math.sin(math.radians(p["_dh"])) , "chest": mid("L", "N"),
          "pelvis": mid("H", "L", 0.3), "thigh": mid("H", "K", 0.43), "shank": mid("K", "A", 0.43),
          "foot": p["A"][0] + 45 * scale, "arm": mid("S", "E")}
    return sum(MASS[k] * xs[k] for k in MASS)


def heel_toe(ankle, scale):
    return ankle[0] - 55 * scale, ankle[0] + 145 * scale


# ───────── 실측 모션 캡처(CMU) 구동 ─────────
# 일어서기 = 114_04, 앉기 = 113_15 (mocap_sts_build.py). 곡선 모양은 실측 그대로, 길이만 맞춘다.
import json as _json
import os as _os

_MC = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "docs/motion_library/mocap/cmu")
_RISE = _json.load(open(f"{_MC}/sts_rise.json"))["frames"]
_LOWER = _json.load(open(f"{_MC}/sts_lower.json"))["frames"]
# 5초 한 번: 숨 들이쉬고(0~0.15) → 일어서기 2.1초 → 서서 잠깐 → 앉기 2.3초 → 앉아 숨 고르기
MC_RISE = (0.15, 2.25)
MC_LOWER = (2.55, 4.85)


def _sample(frames, u):
    """u: 0~1 진행률 → 120fps 실측 프레임 사이를 선형 보간."""
    x = min(1.0, max(0.0, u)) * (len(frames) - 1)
    i = int(x)
    j = min(i + 1, len(frames) - 1)
    f = x - i
    return {k: frames[i][k] * (1 - f) + frames[j][k] * f for k in frames[i]}


def mocap_angles(t):
    t = t % REP
    if t < MC_RISE[0]:
        r = _RISE[0]
    elif t <= MC_RISE[1]:
        r = _sample(_RISE, (t - MC_RISE[0]) / (MC_RISE[1] - MC_RISE[0]))
    elif t < MC_LOWER[0]:
        r = _RISE[-1]
    elif t <= MC_LOWER[1]:
        r = _sample(_LOWER, (t - MC_LOWER[0]) / (MC_LOWER[1] - MC_LOWER[0]))
    else:
        r = _LOWER[-1]
    return r


def sts_pose(t, arms="crossed", source="mocap"):
    """한 번(0~REP초) 안의 자세. source=mocap: 실측 곡선 / keys: 손으로 짠 키."""
    t = t % REP
    if source == "keys":
        pose = {k: track(v, t) for k, v in KEYS.items()}
        total = pose["pelvis"] + pose["spine"]
        pose["head"] = -0.6 * (total - 4)
    else:
        m = mocap_angles(t)
        total = m["total"]
        spine = -3.0 + 0.22 * (total - 4.0)      # 숙임의 22%는 등(가슴), 나머지는 엉덩관절
        pose = dict(pelvis=total - spine, spine=spine, thigh=m["thigh"], shank=m["shank"],
                    breath=track(KEYS["breath"], t))
        # 시선: 실측 고개 움직임의 절반 + 앞을 보려는 보정
        pose["head"] = -0.4 * (total - 4) + 0.45 * m["head_m"]
    if arms == "crossed":
        # 팔은 가슴에 붙어 상체와 함께 돈다. 옆에서 본 팔짱: 팔꿈치가 몸 앞·명치 높이로 나오고(위팔 = 상체선 + 32°),
        # 아래팔 묶음이 가슴 앞으로 살짝 올라간다(상체선 + 118°).
        # 예전 값(+10°, +76°)은 똑바로 앉으면 팔꿈치가 옆구리에 붙고 소매가 허리 높이 몸통에 묻혀 '팔이 잘린' 듯 보였다(2026-12-16 사용자 지적)
        tot = pose["pelvis"] + pose.get("spine", 0)
        b = pose.get("breath", 0)
        pose.update(arms="crossed", near=dict(uarm=tot + 32 + 0.6 * b, farm=tot + 118))
    return pose


def seat_geometry(ankle, scale):
    """앉은 자세에서 엉덩이가 닿는 의자 높이와 앞 모서리."""
    p = R.side_points(dict(SEATED), ankle, scale)
    seat_y = p["H"][1] + 50 * scale
    front_x = p["K"][0] - 95 * scale
    return seat_y, front_x, p


def check_balance(ankle=(0, 0), scale=1.0):
    """엉덩이가 뜨는 순간 무게중심이 발 위(뒤꿈치~발끝의 30% 지점보다 앞)에 있는지."""
    # 실측: 엉덩이가 뜨는 순간 = 엉덩이 높이 진행률이 처음 2%를 넘는 시각
    heel, toe = heel_toe(ankle, scale)
    need = heel + 0.3 * (toe - heel)
    for i in range(400):
        t = MC_RISE[0] + (MC_RISE[1] - MC_RISE[0]) * i / 400
        if mocap_angles(t)["hip_s"] > 0.12:
            break
    c = com_x(sts_pose(t), ankle, scale)
    return c, need, c >= need, round(t, 3)


class Ponytail:
    """머리 움직임을 늦게 따라오는 감쇠 용수철(초당 프레임 단위로 차례대로 부른다)."""

    def __init__(self, k=60.0, c=7.0):
        self.k, self.c, self.a, self.v, self.prev = k, c, 0.0, 0.0, None

    def step(self, head_world, dt):
        # 머리끈 아래 머리카락은 중력으로 아래를 향하려 한다 → 머리 회전의 40%만 따라감
        target = -0.6 * head_world
        if self.prev is None:
            self.a = target
        acc = self.k * (target - self.a) - self.c * self.v
        if self.prev is not None:
            acc -= 0.8 * (head_world - self.prev) / dt * self.c   # 머리가 갑자기 돌면 반대로 살짝 처짐
        self.v += acc * dt
        self.a += self.v * dt
        self.prev = head_world
        return self.a


def standing_idle(t):
    """서서 설명할 때: 숨(4초 주기)과 아주 작은 몸 흔들림."""
    br = math.sin(2 * math.pi * t / 4.0)
    sway = 0.8 * math.sin(2 * math.pi * t / 6.3) + 0.4 * math.sin(2 * math.pi * t / 2.9)
    return dict(pelvis=3.1 + 0.3 * sway, spine=0.2 * br, thigh=0.4 * sway, shank=1.8 + 0.5 * sway,
                uarm=0.5 + 0.6 * br, farm=10.3 + 0.8 * br, head=-0.5 * sway, breath=br)


if __name__ == "__main__":
    print("무게중심 x, 필요한 x, 통과:", check_balance())
