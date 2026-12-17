"""정답(모션캡처) vs 추정(영상) 비교: 엔진이 좋아졌는지 숫자로 본다.

- mpjpe_global_cm : 전체 시퀀스를 한 번(회전·이동·크기) 맞춘 뒤 관절 위치 오차 → 몸 모양 + 이동 경로
- pa_mpjpe_cm     : 프레임마다 맞춘 뒤 오차 → 순수 자세
- root_cm         : 골반 이동 경로 오차 (전체 맞춤 후)
- flex_rmse_deg   : 무릎·팔꿈치·엉덩관절·어깨 굽힘 각도 오차 (맞춤 필요 없음)
- jitter_ratio    : 추정 가속도 크기 / 정답 가속도 크기 (1에 가까울수록 자연스러움, 크면 떨림)
"""
from __future__ import annotations

import numpy as np

from .motion3d import Motion3D
from .skeleton import EVAL_JOINTS, J, flex_angles


def umeyama(src: np.ndarray, dst: np.ndarray, scale: bool = True):
    """dst ≈ s R src + t  (src, dst: (K,3))"""
    mu_s, mu_d = src.mean(0), dst.mean(0)
    a, b = src - mu_s, dst - mu_d
    U, S, Vt = np.linalg.svd(b.T @ a / len(src))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = (S * np.diag(D)).sum() / (a ** 2).sum(1).mean() if scale else 1.0
    t = mu_d - s * R @ mu_s
    return s, R, t


def compare(gt: Motion3D, est: Motion3D) -> dict:
    n = min(gt.n, est.n)
    idx = [J[k] for k in EVAL_JOINTS]
    G, E = gt.P[:n], est.P[:n]
    g, e = G[:, idx].reshape(-1, 3), E[:, idx].reshape(-1, 3)
    ok = np.all(np.isfinite(e), 1) & np.all(np.isfinite(g), 1)
    s, R, t = umeyama(e[ok], g[ok])
    Ea = (s * (R @ E.reshape(-1, 3).T).T + t).reshape(E.shape)
    glob = np.linalg.norm(Ea[:, idx] - G[:, idx], axis=-1)
    pa = []
    for i in range(n):
        si, Ri, ti = umeyama(E[i, idx], G[i, idx])
        pa.append(np.linalg.norm((si * (Ri @ E[i, idx].T).T + ti) - G[i, idx], axis=-1).mean())
    root = np.linalg.norm(Ea[:, J["pelvis"]] - G[:, J["pelvis"]], axis=-1)
    fg, fe = flex_angles(G), flex_angles(E)
    flex = {k: float(np.sqrt(np.nanmean((fe[k] - fg[k]) ** 2))) for k in fg}

    def acc(P):
        a = np.diff(P[:, idx], 2, axis=0) * gt.fps ** 2
        return np.linalg.norm(a, axis=-1).mean()
    per_joint = {k: float(glob[:, i].mean() * 100) for i, k in enumerate(EVAL_JOINTS)}
    return {
        "frames": n,
        "mpjpe_global_cm": float(glob.mean() * 100),
        "pa_mpjpe_cm": float(np.mean(pa) * 100),
        "root_cm": float(root.mean() * 100),
        "scale": float(s),
        "flex_rmse_deg": flex,
        "flex_rmse_mean_deg": float(np.mean(list(flex.values()))),
        "jitter_ratio": float(acc(Ea) / max(acc(G), 1e-9)),
        "per_joint_cm": per_joint,
    }


def table(results: dict[str, dict]) -> str:
    keys = [("mpjpe_global_cm", "전체(cm)"), ("pa_mpjpe_cm", "자세(cm)"), ("root_cm", "경로(cm)"),
            ("flex_rmse_mean_deg", "굽힘(°)"), ("jitter_ratio", "떨림(배)")]
    lines = ["| 경우 | " + " | ".join(h for _, h in keys) + " |", "|---|" + "---|" * len(keys)]
    for name, r in results.items():
        lines.append(f"| {name} | " + " | ".join(f"{r[k]:.2f}" for k, _ in keys) + " |")
    return "\n".join(lines)
