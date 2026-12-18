"""표준 3D 동작 → 원하는 방향의 가상 카메라로 본 2D 관절 (찍은 방향과 보여 줄 방향을 분리).

결과는 건강 채널 검사기의 motion_clean.json과 같은 모양(image_px 33관절, contacts)이라
2D 캐릭터 렌더러(channels/health/motion/cutout.py)에 그대로 들어간다.
추가로 bone_stretch(뼈가 화면에서 줄어 보이는 비율)를 넣어, 카메라 쪽으로 뻗은 팔이
짧아 보이는 원근 효과를 2D 부위 그림에도 줄 수 있게 한다.

방향(view_yaw): 0 = 정면, 90 = 인물의 왼쪽에서, -90 = 오른쪽에서, 180 = 뒤, 35 = 3/4 앞
"""
from __future__ import annotations

import numpy as np

from .motion3d import Motion3D
from .skeleton import J

VIEWS = {"front": 0.0, "three_quarter": 35.0, "left": 90.0, "right": -90.0, "back": 180.0,
         "three_quarter_right": -35.0}

# 2D 렌더러가 쓰는 뼈 → (시작, 끝) 표준 관절 (cutout.py BONES와 같은 이름)
STRETCH_BONES = {
    "torso": ("pelvis", "neck"),
    "upper_arm_l": ("l_shoulder", "l_elbow"), "forearm_l": ("l_elbow", "l_wrist"),
    "upper_arm_r": ("r_shoulder", "r_elbow"), "forearm_r": ("r_elbow", "r_wrist"),
    "thigh_l": ("l_hip", "l_knee"), "shin_l": ("l_knee", "l_ankle"),
    "thigh_r": ("r_hip", "r_knee"), "shin_r": ("r_knee", "r_ankle"),
}


def facing(mo: Motion3D) -> np.ndarray:
    """인물이 보는 방향(수평 단위벡터, 중앙값): 왼쪽(+X) × 위 → 앞."""
    left = (mo.joint("l_hip") - mo.joint("r_hip")) + (mo.joint("l_shoulder") - mo.joint("r_shoulder"))
    fwd = np.cross(left, np.array([0, 1.0, 0]))
    fwd[:, 1] = 0
    f = np.median(fwd / (np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9), axis=0)
    return f / (np.linalg.norm(f) + 1e-9)


def _to_mp33(P2: np.ndarray, P3: np.ndarray) -> np.ndarray:
    """표준 관절 2D (N,J,2) → MediaPipe 33관절 배열 (N,33,2). 귀는 머리 좌우로 만든다."""
    n = len(P2)
    out = np.zeros((n, 33, 2))
    g = lambda k: P2[:, J[k]]
    m = {0: "nose", 11: "l_shoulder", 12: "r_shoulder", 13: "l_elbow", 14: "r_elbow",
         15: "l_wrist", 16: "r_wrist", 17: "l_hand", 18: "r_hand", 19: "l_hand", 20: "r_hand",
         21: "l_hand", 22: "r_hand", 23: "l_hip", 24: "r_hip", 25: "l_knee", 26: "r_knee",
         27: "l_ankle", 28: "r_ankle", 29: "l_heel", 30: "r_heel", 31: "l_toe", 32: "r_toe"}
    for i, k in m.items():
        out[:, i] = g(k)
    out[:, 7] = P2[:, -2]      # 귀 (아래 project에서 붙여 넣은 가상 관절)
    out[:, 8] = P2[:, -1]
    for i in (1, 2, 3):
        out[:, i] = (out[:, 0] * 2 + out[:, 7]) / 3
    for i in (4, 5, 6):
        out[:, i] = (out[:, 0] * 2 + out[:, 8]) / 3
    out[:, 9] = out[:, 10] = out[:, 0]
    return out


def in_place(mo: Motion3D, smooth_sec: float = 0.5) -> Motion3D:
    """수평 이동을 빼서 제자리 동작으로 (카메라가 따라가는 효과). 위아래 움직임은 그대로."""
    root = mo.joint("pelvis")[:, [0, 2]].copy()
    k = max(1, int(smooth_sec * mo.fps)) | 1
    pad = k // 2
    rp = np.pad(root, [(pad, pad), (0, 0)], mode="edge")
    ker = np.ones(k) / k
    sm = np.stack([np.convolve(rp[:, a], ker, mode="valid") for a in range(2)], 1)
    P = mo.P.copy()
    P[:, :, 0] -= (sm[:, 0] - sm[0, 0])[:, None]
    P[:, :, 2] -= (sm[:, 1] - sm[0, 1])[:, None]
    out = Motion3D(mo.fps, P, dict(mo.contacts), dict(mo.meta))
    out.meta["in_place"] = True
    return out


def ground_line(mo: Motion3D, sigma: float = 4.0) -> np.ndarray:
    """프레임마다 바닥 높이(m): 디딘 발(contacts)의 뒤꿈치·발끝 중 낮은 점. 없는 프레임은 앞뒤 이어 채우고 부드럽게."""
    P, n = mo.P, mo.n
    g = np.full(n, np.nan)
    for s, key in (("l", "l_foot"), ("r", "r_foot")):
        c = np.asarray(mo.contacts.get(key, np.zeros(n)), bool)[:n]
        h = np.minimum(P[:, J[f"{s}_heel"], 1], P[:, J[f"{s}_toe"], 1])
        g = np.where(c, np.fmin(g, h), g)
    if np.isnan(g).all():
        g = np.minimum.reduce([P[:, J[k], 1] for k in ("l_heel", "l_toe", "r_heel", "r_toe")])
    idx = np.arange(n)
    ok = ~np.isnan(g)
    g = np.interp(idx, idx[ok], g[ok])
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    return np.convolve(np.pad(g, r, mode="edge"), k / k.sum(), mode="valid")


def hip_height_ratio(mo: Motion3D) -> np.ndarray:
    """엉덩이(양 고관절 가운데) 높이 ÷ 서 있을 때 높이(넓적다리+정강이 뼈 길이+발목 높이).
    2D 리그는 이 비율로 골반 높이를 정하고 디딘 발을 IK로 바닥에 붙인다 (그림 다리 길이가 달라도 같은 움직임)."""
    P = mo.P
    hip = (P[:, J["l_hip"]] + P[:, J["r_hip"]]) / 2
    g = ground_line(mo)
    legs = [np.linalg.norm(P[:, J[f"{s}_hip"]] - P[:, J[f"{s}_knee"]], axis=1)
            + np.linalg.norm(P[:, J[f"{s}_knee"]] - P[:, J[f"{s}_ankle"]], axis=1) for s in "lr"]
    leg = float(np.median(np.concatenate(legs)))
    ank = []
    for s, key in (("l", "l_foot"), ("r", "r_foot")):
        c = np.asarray(mo.contacts.get(key, np.zeros(mo.n)), bool)[:mo.n]
        if c.any():
            ank.append(P[c, J[f"{s}_ankle"], 1] - g[c])
    ank_h = float(np.median(np.concatenate(ank))) if ank else 0.08
    return (hip[:, 1] - g) / (leg + ank_h)


def project(mo: Motion3D, view_yaw: float = 0.0, view_pitch: float = 5.0, size=(1080, 1920),
            fit: float = 0.8, fov_deg: float = 35.0, follow: bool | None = None) -> dict:
    """follow: 수평 이동을 빼고 제자리로 (None이면 1.5m 넘게 움직일 때 자동)."""
    W, H = size
    travel = np.linalg.norm(np.ptp(mo.joint("pelvis")[:, [0, 2]], axis=0))
    pel_path = mo.joint("pelvis").copy()
    placed = bool(follow or (follow is None and travel > 1.5))
    if placed:
        mo = in_place(mo)
    P = mo.P.copy()
    # 가상 귀: 머리에서 좌우(어깨선 방향)로 7cm
    left = P[:, J["l_shoulder"]] - P[:, J["r_shoulder"]]
    left /= np.linalg.norm(left, axis=1, keepdims=True) + 1e-9
    ears = np.stack([P[:, J["head"]] + left * 0.07, P[:, J["head"]] - left * 0.07], 1)
    P = np.concatenate([P, ears], 1)

    fwd = facing(mo)
    center = np.median(mo.joint("pelvis"), axis=0)
    center[1] = np.percentile(mo.P[:, :, 1], 50)
    yaw, pitch = np.radians(view_yaw), np.radians(view_pitch)
    # 정면 방향을 yaw만큼 위축 기준으로 돌린 쪽에 카메라를 둠
    c, s = np.cos(yaw), np.sin(yaw)
    left_h = np.cross(np.array([0, 1.0, 0]), fwd)          # 인물 왼쪽(수평)
    d = fwd * c + left_h * s                                # 인물에서 카메라 쪽
    d = d * np.cos(pitch) + np.array([0, 1.0, 0]) * np.sin(pitch)
    extent = np.ptp(mo.P.reshape(-1, 3), axis=0).max() + 0.4
    dist = extent / (2 * np.tan(np.radians(fov_deg) / 2)) * 1.25
    cam = center + d * dist
    z = -d                                                   # 카메라가 보는 방향
    x = np.cross(z, np.array([0, 1.0, 0]))
    x /= np.linalg.norm(x)
    y = np.cross(x, z)
    rel = P - cam
    Xc, Yc, Zc = rel @ x, rel @ y, rel @ z                   # Zc > 0 = 앞
    f = (H / 2) / np.tan(np.radians(fov_deg) / 2)
    u = f * Xc / Zc
    v = -f * Yc / Zc
    # 전체 동작이 화면 높이의 fit 안에 들어오게 맞추고 가운데·아래 정렬
    lo_u, hi_u = np.percentile(u, 1), np.percentile(u, 99)
    lo_v, hi_v = np.percentile(v, 0.5), np.percentile(v, 99.5)
    k = min(fit * H / max(hi_v - lo_v, 1e-6), 0.9 * W / max(hi_u - lo_u, 1e-6))
    u = (u - (lo_u + hi_u) / 2) * k + W / 2
    v = (v - hi_v) * k + H * (0.5 + fit / 2)
    P2 = np.stack([u, v], -1)

    # 뼈가 줄어 보이는 비율: 화면 길이 / (실제 길이 × 그 깊이의 배율)
    stretch = {}
    for b, (a, e) in STRETCH_BONES.items():
        L3 = np.linalg.norm(mo.P[:, J[e]] - mo.P[:, J[a]], axis=-1)
        L2 = np.linalg.norm(P2[:, J[e]] - P2[:, J[a]], axis=-1)
        zmid = (Zc[:, J[a]] + Zc[:, J[e]]) / 2
        stretch[b] = np.clip(L2 / (L3 * f * k / zmid + 1e-9), 0.0, 1.2).round(3).tolist()

    # 방향별 그림 고르기용: 프레임마다 인물이 카메라에서 돌아선 각도 (0 = 정면, + = 화면 오른쪽을 봄, ±180 = 뒤)
    lf = (mo.P[:, J["l_hip"]] - mo.P[:, J["r_hip"]]) + (mo.P[:, J["l_shoulder"]] - mo.P[:, J["r_shoulder"]])
    fw = np.cross(lf, np.array([0, 1.0, 0]))
    fw[:, 1] = 0
    facing_deg = np.degrees(np.arctan2(fw @ x, fw @ (-z)))
    # 고개 기울기: 목 → 머리끝을 화면에 비춘 각도 (0 = 똑바로, + = 화면에서 시계 방향)
    hv = P2[:, J["head_top"]] - P2[:, J["neck"]]
    head_angle = np.degrees(np.arctan2(hv[:, 1], hv[:, 0])) + 90.0
    head_angle = (head_angle + 180) % 360 - 180
    # 그리는 순서용 깊이(카메라에서 거리, m): 몸통 = 골반·목·양어깨·양엉덩이 평균
    depth = {b: ((Zc[:, J[a]] + Zc[:, J[e]]) / 2).round(3).tolist() for b, (a, e) in STRETCH_BONES.items()}
    depth["torso"] = Zc[:, [J[k] for k in ("pelvis", "neck", "l_shoulder", "r_shoulder", "l_hip", "r_hip")]].mean(1).round(3).tolist()

    hip_height = hip_height_ratio(mo)
    # 허리 휨 (2D 두 마디 몸통용): 3D에서 앞뒤로 굽힌 각도 = (척추→목)과 (골반→척추)가 몸 앞쪽으로 이루는 각.
    # 동작 전체 중앙값을 빼고(그림의 원래 자세 기준), 옆에서 볼수록 크게 보이게 sin(돌아선 각도)를 곱함
    Pm = mo.P
    lo = Pm[:, J["spine"]] - Pm[:, J["pelvis"]]
    up = Pm[:, J["neck"]] - Pm[:, J["spine"]]
    fwd3 = np.cross(lf, np.array([0, 1.0, 0]))
    fwd3 /= np.linalg.norm(fwd3, axis=1, keepdims=True) + 1e-9
    a_lo = np.degrees(np.arctan2(np.einsum("ij,ij->i", lo, fwd3), lo[:, 1]))
    a_up = np.degrees(np.arctan2(np.einsum("ij,ij->i", up, fwd3), up[:, 1]))
    flex = a_up - a_lo                                   # + = 윗몸이 앞으로 더 숙여짐
    flex = np.clip(flex - np.median(flex), -25, 25)
    bend = flex * np.sin(np.radians(facing_deg))

    contacts = {"왼발": np.asarray(mo.contacts.get("l_foot", np.zeros(mo.n)), int).tolist(),
                "오른발": np.asarray(mo.contacts.get("r_foot", np.zeros(mo.n)), int).tolist()}
    return {"source": mo.meta.get("source", ""), "fps": mo.fps, "width": W, "height": H,
            "frames": mo.n, "view": f"yaw {view_yaw:g}°", "image_px": _to_mp33(P2, P).round(2).tolist(),
            "contacts": contacts, "bone_stretch": stretch, "hip_height": hip_height.round(4).tolist(),
            "trunk_bend": bend.round(1).tolist(),
            "root_shift_m": (((pel_path - pel_path[0]) @ x) if placed else np.zeros(mo.n)).round(4).tolist(),
            "facing_deg": facing_deg.round(1).tolist(), "head_angle": head_angle.round(1).tolist(), "bone_depth": depth,
            "note": "motion_engine.project 결과 (검사기 motion_clean.json과 같은 image_px 형식)"}
