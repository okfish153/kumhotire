"""2D 장면 소품: 앉았다 일어서기용 나무 의자.

캐릭터가 돌아선 각도(facing)에 맞춰 상자 몇 개로 만든 의자를 비스듬히 비춰 그린다
(정면·3/4·옆 어느 각도든 같은 의자). 채널 그림처럼 면마다 단색 + 짙은 테두리.
크기는 미터로 정하고 캐릭터의 서 있을 때 엉덩이 높이로 화면 픽셀에 맞춘다 (3D 장면의 의자와 같은 치수).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

WOOD = np.array([205, 150, 95], float)
LINE = (92, 58, 32, 255)


def _box(cx, cy, cz, sx, sy, sz):
    """가운데(cx, cy, cz)·크기 → 꼭짓점 8개 (x = 인물 왼쪽, y = 위, z = 앞)."""
    out = []
    for dx in (-0.5, 0.5):
        for dy in (-0.5, 0.5):
            for dz in (-0.5, 0.5):
                out.append((cx + dx * sx, cy + dy * sy, cz + dz * sz))
    return np.array(out)


FACES = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
         ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]


def chair_parts(seat_h=0.45):
    """의자 상자들 (미터). 앉는 판 가운데가 원점(수평), 등받이는 뒤(-z)."""
    w, d, t, leg = 0.44, 0.42, 0.04, 0.035
    parts = [_box(0, seat_h - t / 2, 0, w, t, d)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            parts.append(_box(sx * (w / 2 - leg), (seat_h - t) / 2, sz * (d / 2 - leg), leg, seat_h - t, leg))
        parts.append(_box(sx * (w / 2 - leg), seat_h + 0.22, -(d / 2 - leg / 2), leg, 0.44, leg))   # 등받이 기둥
    parts.append(_box(0, seat_h + 0.36, -(d / 2 - leg / 2), w - 0.02, 0.13, 0.025))                 # 등받이 판
    return parts


def draw_chair(size, seat_px, ground_y, px_per_m, facing_deg, seat_h=0.45, back_off=0.06, pitch=0.14):
    """seat_px: 앉은 엉덩이(양 고관절 가운데)의 화면 위치. facing_deg: 0 = 정면, + = 화면 오른쪽을 봄.
    의자 판 가운데는 엉덩이보다 back_off(m) 뒤. 반환: RGBA 그림 (캐릭터보다 먼저 깐다)."""
    f = math.radians(facing_deg)
    cf, sf = math.cos(f), math.sin(f)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    polys = []
    light = np.array([-0.35, 0.8, 0.5])
    light /= np.linalg.norm(light)
    for box in chair_parts(seat_h):
        b = box.copy()
        b[:, 2] -= back_off
        X = b[:, 0] * cf + b[:, 2] * sf                 # 화면 가로
        D = -b[:, 0] * sf + b[:, 2] * cf                # 카메라 쪽 깊이(+ = 가까움)
        sx = seat_px[0] + X * px_per_m
        sy = ground_y - b[:, 1] * px_per_m + D * px_per_m * pitch     # 위에서 조금 내려다봄
        for idx, n in FACES:
            nx, ny, nz = n
            n_s = np.array([nx * cf + nz * sf, ny, -nx * sf + nz * cf])   # (화면 가로, 위, 카메라 쪽)
            view = n_s[2] * math.cos(pitch) + n_s[1] * math.sin(pitch)
            if view <= 0.02:
                continue
            shade = 0.62 + 0.38 * max(0.0, float(n_s @ light))
            col = tuple(int(c) for c in np.clip(WOOD * shade, 0, 255)) + (255,)
            pts = [(float(sx[i]), float(sy[i])) for i in idx]
            polys.append((float(D[list(idx)].mean()), pts, col))
    for _, pts, col in sorted(polys, key=lambda p: p[0]):
        dr.polygon(pts, fill=col)
        dr.line(pts + [pts[0]], fill=LINE, width=3, joint="curve")
    return img
