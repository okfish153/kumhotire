"""깊이 다듬기: 화면 위치(정확)를 지키면서 뼈 길이를 일정하게 → 앞뒤(깊이) 오차를 줄인다.

MediaPipe 3D(world)는 앞뒤 깊이가 가장 부정확하다(벤치마크: 좌우·위아래 3~4cm, 깊이 12cm).
화면 2D 점은 훨씬 정확하므로, 각 관절을 '카메라에서 그 점으로 가는 광선' 위에 두고
광선 위 어디인지(깊이)를 뼈 길이(영상 전체에서 한 번 정한 값)와 MediaPipe 깊이(약한 기준)로 정한다.

프레임마다 작은 가우스-뉴턴(numpy만): 변수 = 33점 × 3 (카메라 좌표, OpenCV: x 오른쪽 y 아래 z 앞)
  잔차 ① 화면 재투영 (미터 단위로 환산)  ② 뼈 길이  ③ MediaPipe 위치 기준(깊이는 약하게)  ④ 이전 프레임과 연속
"""
from __future__ import annotations

import numpy as np

# MediaPipe 33점 뼈 (길이를 일정하게 지킬 것). (a, b, 좌우 짝 번호 or None)
BONES = [
    (11, 13), (13, 15), (12, 14), (14, 16),          # 위팔·아래팔
    (23, 25), (25, 27), (24, 26), (26, 28),          # 넓적다리·정강이
    (27, 29), (29, 31), (27, 31), (28, 30), (30, 32), (28, 32),  # 발
    (11, 12), (23, 24), (11, 23), (12, 24),          # 몸통
    (15, 17), (15, 19), (16, 18), (16, 20),          # 손
    (7, 8), (0, 7), (0, 8),                          # 머리
]
_MIRROR = {11: 12, 13: 14, 15: 16, 17: 18, 19: 20, 23: 24, 25: 26, 27: 28, 29: 30, 31: 32, 7: 8}
_MIRROR.update({v: k for k, v in list(_MIRROR.items())})


def bone_lengths(world: np.ndarray, symmetric: bool = True) -> np.ndarray:
    """영상 전체 MediaPipe 3D에서 뼈 길이 (중앙값, 좌우 평균)."""
    L = np.array([np.nanmedian(np.linalg.norm(world[:, a] - world[:, b], axis=-1)) for a, b in BONES])
    if symmetric:
        key = {tuple(sorted(e)): i for i, e in enumerate(BONES)}
        L2 = L.copy()
        for i, (a, b) in enumerate(BONES):
            m = tuple(sorted((_MIRROR.get(a, a), _MIRROR.get(b, b))))
            j = key.get(m)
            if j is not None and j != i:
                L2[i] = (L[i] + L[j]) / 2
        L = L2
    return L


def refine_depth(Pc: np.ndarray, px: np.ndarray, f: np.ndarray, c: tuple[float, float],
                 vis: np.ndarray | None = None, L: np.ndarray | None = None,
                 w_reproj: float = 4.0, w_bone: float = 6.0, w_prior_xy: float = 0.3,
                 w_prior_z: float = 0.08, w_time: float = 0.5, iters: int = 6) -> np.ndarray:
    """Pc (N,33,3) 카메라 좌표 3D, px (N,33,2) 화면, f (N,) 초점거리(px), c 화면 중심 → 다듬은 (N,33,3)."""
    N, K, _ = Pc.shape
    if vis is None:
        vis = np.ones((N, K))
    if L is None:
        L = bone_lengths(Pc)
    A = np.array([a for a, _ in BONES])
    B = np.array([b for _, b in BONES])
    nb = len(BONES)
    cx, cy = c
    out = np.empty_like(Pc)
    prev = None
    sw = np.sqrt([w_prior_xy, w_prior_xy, w_prior_z])
    for t in range(N):
        X0 = Pc[t]
        if not np.all(np.isfinite(X0)):
            out[t] = X0
            continue
        X = X0.copy() if prev is None else 0.5 * (X0 + prev)
        uv = (px[t] - [cx, cy]) / f[t]                       # 정규화 광선 방향
        okp = np.all(np.isfinite(uv), 1)
        wr = np.sqrt(w_reproj * np.clip(np.nan_to_num(vis[t]), 0.05, 1.0) * okp)
        uv = np.nan_to_num(uv)
        lam = 1e-3
        for _ in range(iters):
            Z = np.maximum(X[:, 2], 0.2)
            Zr = Z.copy()                                     # 미터 환산 기준(상수 취급)
            # ① 재투영: (X/Z − u)·Zr, (Y/Z − v)·Zr
            r1x = (X[:, 0] / Z - uv[:, 0]) * Zr * wr
            r1y = (X[:, 1] / Z - uv[:, 1]) * Zr * wr
            # ② 뼈
            d = X[A] - X[B]
            ln = np.linalg.norm(d, axis=1) + 1e-9
            r2 = (ln - L) * np.sqrt(w_bone)
            # ③ 기준
            r3 = ((X - X0) * sw).ravel()
            res = [r1x, r1y, r2, r3]
            if prev is not None:
                res.append(((X - prev) * np.sqrt(w_time)).ravel())
            r = np.concatenate(res)
            # 야코비안
            n = K * 3
            rows = []
            J1x = np.zeros((K, n)); J1y = np.zeros((K, n))
            k = np.arange(K)
            s = Zr / Z * wr
            J1x[k, 3 * k] = s
            J1x[k, 3 * k + 2] = -X[:, 0] / Z * s
            J1y[k, 3 * k + 1] = s
            J1y[k, 3 * k + 2] = -X[:, 1] / Z * s
            J2 = np.zeros((nb, n))
            g = d / ln[:, None] * np.sqrt(w_bone)
            for ax in range(3):
                J2[np.arange(nb), 3 * A + ax] += g[:, ax]
                J2[np.arange(nb), 3 * B + ax] -= g[:, ax]
            J3 = np.diag(np.tile(sw, K))
            rows = [J1x, J1y, J2, J3]
            if prev is not None:
                rows.append(np.eye(n) * np.sqrt(w_time))
            Jm = np.vstack(rows)
            H = Jm.T @ Jm
            gr = Jm.T @ r
            step = np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-9), -gr)
            X = X + step.reshape(K, 3)
            if np.abs(step).max() < 1e-5:
                break
        out[t] = X
        prev = X
    return out
