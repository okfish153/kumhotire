"""두 방향 그림 사이를 서서히 바꾸는 모핑 (3D 입히기 작업에서 가져온 윤곽·부위 맞춤).

정면 → 3/4 처럼 그림이 바뀔 때 그냥 겹쳐 섞으면 두 사람이 겹쳐 보이고 '뚝' 끊긴다.
두 그림의 윤곽(실루엣)과 부위 경계(피부·초록 재킷·검은 머리/바지)를 거리장으로 만들어 광학 흐름으로 짝을 찾고,
앞 그림은 뒤 그림 쪽으로, 뒤 그림은 앞 그림 쪽으로 조금씩 밀면서 섞는다 → 몸이 하나로 돌아가는 것처럼 보인다.
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

_DIS = None


def _classes(rgb: np.ndarray, a: np.ndarray):
    c = rgb.astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    lum = c @ np.array([0.3, 0.59, 0.11], np.float32)
    return [a & (g - r > 0.05) & (g > b),                              # 초록 재킷
            a & (r > 0.5) & (r > g) & (g > b) & (r - b > 0.12),       # 피부
            a & (lum < 0.22)]                                          # 머리카락·바지


def _sdf(m: np.ndarray, cap: float) -> np.ndarray:
    if not m.any():
        return np.full(m.shape, -cap, np.float32)
    return np.clip(distance_transform_edt(m) - distance_transform_edt(~m), -cap, cap).astype(np.float32)


def _guide(rgba: np.ndarray) -> np.ndarray:
    a = rgba[..., 3] > 128
    g = _sdf(a, 40)
    for m in _classes(rgba[..., :3], a):
        g += 0.9 * _sdf(m, 20)
    return np.clip(g * 1.4 + 128, 0, 255).astype(np.uint8)


def _warp(img: np.ndarray, flow: np.ndarray, t: float) -> np.ndarray:
    h, w = flow.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(img, xx - t * flow[..., 0], yy - t * flow[..., 1], cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def morph(old: np.ndarray, new: np.ndarray, k: float, scale: float = 0.5) -> np.ndarray:
    """old, new: 같은 크기 RGBA uint8 (투명 바탕). k: 0 = old, 1 = new. 결과 RGBA uint8."""
    global _DIS
    if _DIS is None:
        _DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    H, W = old.shape[:2]
    # 사람 둘레만 잘라 계산 (빠르게)
    m = (old[..., 3] > 0) | (new[..., 3] > 0)
    if not m.any():
        return new
    ys, xs = np.where(m)
    pad = 60
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
    o, n = old[y0:y1, x0:x1], new[y0:y1, x0:x1]
    sz = (max(16, int((x1 - x0) * scale)), max(16, int((y1 - y0) * scale)))
    go, gn = _guide(cv2.resize(o, sz, interpolation=cv2.INTER_AREA)), _guide(cv2.resize(n, sz, interpolation=cv2.INTER_AREA))
    f_on = _DIS.calc(go, gn, None)
    f_no = _DIS.calc(gn, go, None)
    f_on = cv2.GaussianBlur(f_on, (0, 0), 3)
    f_no = cv2.GaussianBlur(f_no, (0, 0), 3)
    big = (x1 - x0, y1 - y0)
    f_on = cv2.resize(f_on, big) / scale
    f_no = cv2.resize(f_no, big) / scale
    # 미리 곱한 알파로 밀고 섞음 (테두리 번짐 방지)
    def pm(x):
        x = x.astype(np.float32)
        x[..., :3] *= x[..., 3:4] / 255
        return x
    wo = _warp(pm(o), f_on, k)
    wn = _warp(pm(n), f_no, 1 - k)
    mix = wo * (1 - k) + wn * k
    a = mix[..., 3:4]
    mix[..., :3] = np.where(a > 0, mix[..., :3] * 255 / np.maximum(a, 1e-3), 0)
    #   윤곽은 또렷하게: 섞인 투명도를 가운데(0.5) 기준으로 다시 세움 → 반투명 '유령' 테두리 없이 한 사람 윤곽이 바뀜
    t = np.clip((a / 255 - 0.3) / 0.4, 0, 1)
    mix[..., 3:4] = t * t * (3 - 2 * t) * 255
    out = np.zeros_like(old)
    out[y0:y1, x0:x1] = np.clip(mix, 0, 255).astype(np.uint8)
    return out
