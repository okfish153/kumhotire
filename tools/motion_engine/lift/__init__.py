"""학습형 2D→3D 들어올리기 (CMU 모션캡처로 직접 학습 → 상업 사용 가능).

MediaPipe 3D는 앞뒤(깊이) 흔들림을 실제의 1/3 정도로만 잡는다(벤치마크 A).
화면 2D는 정확하므로, 2D 시퀀스(앞뒤 약 2초)를 보고 3D를 정하는 모델을 직접 학습했다.
  자료: lift/data.py (CMU 658개, 155분, 시험용 피험자 02·114 제외)
  학습: lift/train.py (무작위 카메라·거울·속도·소음 증강)
  가중치: lift/lifter.pt
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

WEIGHTS = Path(__file__).with_name("lifter.pt")
_NET = {}


def available(path: str | Path | None = None) -> bool:
    try:
        import torch  # noqa: F401
    except ImportError:
        return False
    return Path(path or WEIGHTS).exists()


def _load(path):
    import torch

    from .model import Lifter
    key = str(path)
    if key not in _NET:
        ck = torch.load(path, map_location="cpu", weights_only=True)
        net = Lifter(**{"traj": False, **ck["cfg"]})
        net.load_state_dict({k: v.float() for k, v in ck["state"].items()})
        net.eval()
        _NET[key] = net
    return _NET[key]


def _moving_mean(x, win):
    if len(x) <= win:
        return np.full_like(x, x.mean())
    k = np.ones(win) / win
    xp = np.pad(x, (win // 2, win - 1 - win // 2), mode="edge")
    return np.convolve(xp, k, mode="valid")


def lift(px25: np.ndarray, f: np.ndarray, c, torso_m: float = 0.5, path=None):
    """px25 (N,25,2) 화면 픽셀(표준 관절), f (N,) 초점거리, c (cx,cy)
    → (모양, 엉덩이 위치)
       모양 (N,25,3) 카메라 좌표(OpenCV) 3D, 엉덩이 가운데 = 0, 미터 (몸통 길이 torso_m 기준)
       엉덩이 위치 (N,3) 카메라 좌표 (깊이 머리가 있는 모델일 때, 없으면 None)"""
    import torch

    from ..skeleton import J
    from .model import IN_IDX
    net = _load(path or WEIGHTS)
    rays = (px25 - np.asarray(c, float)) / np.asarray(f, float)[:, None, None]
    hip = (rays[:, J["l_hip"]] + rays[:, J["r_hip"]]) / 2
    sh = (rays[:, J["l_shoulder"]] + rays[:, J["r_shoulder"]]) / 2
    s = _moving_mean(np.linalg.norm(sh - hip, axis=-1), 121)[:, None, None] + 1e-6
    x = ((rays[:, IN_IDX] - hip[:, None]) / s).astype(np.float32)
    with torch.no_grad():
        out = net(torch.from_numpy(x)[None])
    if isinstance(out, tuple):
        y, r = out[0][0].numpy(), out[1][0].numpy()
        Z = r * torso_m / s[:, 0, 0]                     # r = Z·s2d/s3d
        root = np.concatenate([hip * Z[:, None], Z[:, None]], axis=1)
        return y * torso_m, root
    return out[0].numpy() * torso_m, None
