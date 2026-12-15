"""검사기 시험용 합성 동작: 의자 앉았다 일어나기 (옆에서 약간 비스듬히 찍은 모양).

정답을 아는 오류 7가지를 일부러 심는다 → 검사기가 찾아내는지 확인 (test_anatomy.py).

사용: python3 -m motion.synthetic 출력.json
"""

from __future__ import annotations

import json
import sys

import numpy as np

from . import skeleton as S

FPS = 30.0
W, H = 1920, 1080
SEC = 12.0

# 몸 치수 (미터)
SHANK, THIGH, TRUNK, UARM, FARM = 0.42, 0.43, 0.52, 0.30, 0.27
HIP_HALF, SH_HALF = 0.09, 0.18

# 열쇠 장면: (초, 정강이 기울기, 허벅지 각, 몸통 숙임, 팔 올림, 팔꿈치 굽힘)
KEYS = [
    (0.0, 10, 80, 5, 20, 30), (1.5, 10, 80, 5, 20, 30), (2.3, 14, 80, 30, 45, 25),
    (3.8, 0, 0, 0, 10, 15), (5.0, 0, 0, 0, 10, 15), (5.8, 12, 45, 25, 40, 25),
    (6.8, 10, 80, 5, 20, 30), (8.0, 10, 80, 5, 20, 30), (8.8, 14, 80, 30, 45, 25),
    (10.3, 0, 0, 0, 10, 15), (12.0, 0, 0, 0, 10, 15),
]

# 심는 오류 (정답표)
ANSWERS = {
    "무릎 꺾임 방향": dict(frames=(75, 87), target="오른무릎"),
    "뼈 길이": dict(frames=(200, 204), target="왼정강이"),
    "가려짐": dict(frames=(250, 300), target="오른팔꿈치"),
    "좌우 바뀜": dict(frames=(280, 284), target="다리"),
    "발 미끄러짐": dict(frames=(320, 345), target="오른뒤꿈치"),
    "튐": dict(frames=(150, 150), target="왼손목"),
    "짧은 가림(메움)": dict(frames=(60, 66), target="왼손목"),
}


def _interp_keys(t: float) -> np.ndarray:
    ts = [k[0] for k in KEYS]
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(KEYS) - 2))
    a, b = np.array(KEYS[i][1:], float), np.array(KEYS[i + 1][1:], float)
    u = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1)
    u = 0.5 - 0.5 * np.cos(np.pi * u)  # 부드럽게 시작·끝
    return a + (b - a) * u


def pose(t: float) -> np.ndarray:
    """절대 3D 좌표 (33,3). x 앞, y 아래, z 옆(카메라 반대쪽이 +). 바닥 y=0."""
    th_s, phi, lam, arm, elb = np.radians(_interp_keys(t))
    P = np.zeros((33, 3))
    for side, z in (("L", -HIP_HALF), ("R", HIP_HALF)):
        ankle = np.array([0.0, -0.08, z])
        knee = ankle + SHANK * np.array([np.sin(th_s), -np.cos(th_s), 0])
        hip = knee + THIGH * np.array([-np.sin(phi), -np.cos(phi), 0])
        heel = ankle + np.array([-0.06, 0.07, 0])
        toe = ankle + np.array([0.17, 0.075, 0])
        idx = dict(L=(S.L_HIP, S.L_KNEE, S.L_ANKLE, S.L_HEEL, S.L_TOE), R=(S.R_HIP, S.R_KNEE, S.R_ANKLE, S.R_HEEL, S.R_TOE))[side]
        for j, p in zip(idx, (hip, knee, ankle, heel, toe)):
            P[j] = p
    hip_mid = S.mid(P[S.L_HIP], P[S.R_HIP])
    trunk = np.array([np.sin(lam), -np.cos(lam), 0])
    sh_mid = hip_mid + TRUNK * trunk
    for side, z, (sh, el, wr) in (("L", -SH_HALF, (S.L_SHOULDER, S.L_ELBOW, S.L_WRIST)),
                                  ("R", SH_HALF, (S.R_SHOULDER, S.R_ELBOW, S.R_WRIST))):
        s = sh_mid + np.array([0, 0, z])
        down = -trunk
        fwd = np.array([np.cos(lam), np.sin(lam), 0])
        u = down * np.cos(arm) + fwd * np.sin(arm)
        e = s + UARM * u
        f = down * np.cos(arm + elb) + fwd * np.sin(arm + elb)
        P[sh], P[el], P[wr] = s, e, e + FARM * f
        for k in ((17, 19, 21) if side == "L" else (18, 20, 22)):
            P[k] = P[wr] + FARM * 0.12 * f
    head = sh_mid + 0.22 * trunk + 0.05 * np.array([np.cos(lam), np.sin(lam), 0])
    P[S.NOSE] = head + np.array([0.09, 0.0, 0])
    for j, dz in ((1, -0.02), (2, -0.03), (3, -0.04), (4, 0.02), (5, 0.03), (6, 0.04)):
        P[j] = head + np.array([0.07, -0.03, dz])
    P[S.L_EAR], P[S.R_EAR] = head + [0, -0.01, -0.07], head + [0, -0.01, 0.07]
    P[9], P[10] = head + [0.08, 0.04, -0.02], head + [0.08, 0.04, 0.02]
    return P


def make(seed: int = 7, inject: bool = True) -> dict:
    """inject=False면 오류 없이 떨림만 있는 깨끗한 동작 (오탐 시험용)."""
    rng = np.random.default_rng(seed)
    n = int(SEC * FPS)
    cam = np.radians(25)  # 옆에서 25° 비스듬히
    scale = 0.8 * H / 1.75
    img_seq, world_seq = [], []
    vis_all = np.where(np.isin(np.arange(33), [2, 5, 7, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31]), 0.95, 0.8)
    for i in range(n):
        P = pose(i / FPS)
        world = P - S.mid(P[S.L_HIP], P[S.R_HIP])
        x_img = (P[:, 0] * np.cos(cam) + P[:, 2] * np.sin(cam)) * scale + W * 0.45
        y_img = P[:, 1] * scale + H * 0.9
        img = np.stack([x_img / W, y_img / H, P[:, 2]], axis=1)
        vis = vis_all.copy()
        world = world + rng.normal(0, 0.006, world.shape)
        img[:, :2] += rng.normal(0, 0.0025, (33, 2))

        if inject and 75 <= i <= 87:  # 깊이 착각: 오른무릎이 뒤로 꺾인 3D (화면은 그대로)
            h, k, a = world[S.R_HIP], world[S.R_KNEE], world[S.R_ANKLE]
            ha = a - h
            proj = h + ha * np.dot(k - h, ha) / np.dot(ha, ha)
            world[S.R_KNEE] = 2 * proj - k
        if inject and 200 <= i <= 204:  # 왼발목이 정강이 방향으로 40% 멀리 (뼈 길이 튐)
            for arr, sc in ((world, 1.0), (img, 1.0)):
                v = arr[S.L_ANKLE, :2] - arr[S.L_KNEE, :2]
                arr[S.L_ANKLE, :2] = arr[S.L_KNEE, :2] + v * 1.4
            v3 = world[S.L_ANKLE] - world[S.L_KNEE]
            world[S.L_ANKLE] = world[S.L_KNEE] + v3 / np.linalg.norm(v3) * SHANK * 1.4
        if inject and 60 <= i <= 66:
            vis[S.L_WRIST] = 0.1
        if inject and 250 <= i <= 300:
            vis[S.R_ELBOW] = 0.3
        if inject and 280 <= i <= 284:  # 다리 이름 뒤바뀜
            for a, b in S.LEG_PAIRS:
                img[[a, b]] = img[[b, a]]
                world[[a, b]] = world[[b, a]]
        if inject and 320 <= i <= 345:  # 오른발 미끄러짐
            drift = (i - 320) / 25 * 0.03
            img[[S.R_HEEL, S.R_TOE], 0] += drift
        if inject and i == 150:  # 왼손목 튐
            img[S.L_WRIST, 1] -= 0.30
            world[S.L_WRIST, 1] -= 0.5
        img_seq.append(np.column_stack([img, vis]).round(5).tolist())
        world_seq.append(world.round(5).tolist())
    return dict(source="synthetic_sit_to_stand", fps=FPS, width=W, height=H, frames=n,
                image=img_seq, world=world_seq, answers=ANSWERS if inject else {})


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "synthetic_motion.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(make(), f)
    print(f"→ {out}")
