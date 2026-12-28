"""앞모습 트레이너 리그 (H004 수업판: 다리 옆으로 들기·거실 게걸음).

기준 그림 assets/character/trainer_front_cut.png(412x1459, 바르게 선 앞모습)을 부위로 나눈다.
  - 몸통: 머리·재킷·골반(바지 윗부분)·위팔. 골반 아래 경계는 가운데(가랑이)가 낮고 바깥(엉덩관절)으로 갈수록 올라가는 곡선
  - 다리 둘: 엉덩관절(화면 왼쪽 = 트레이너 오른 다리)에서 발목까지. 엉덩관절을 축으로 돌리고, 발까지 거리에 맞춰 세로로만 늘이고 줄임
  - 발 둘: 바닥에 닿아 있으면 수평, 들리면 다리 각도를 조금 따라감
  - 손 둘(아래팔 끝): 의자 등받이 앞에 올라오도록 따로 그림(손은 새로 그리지 않음, 팔은 기준 그림처럼 자연스럽게 내린 채)
골반은 늘 수평(두 동작의 요점 = "몸이 옆으로 기울지 않게", "엉덩이가 처지지 않게"). 실수 보여 주기에서만 몸통을 기울인다.

python3 trainer_front.py   → output/_front_test.png (서기·다리 들기·벌려 서기)
"""
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "character", "trainer_front_cut.png")

# 기준 그림 좌표(px)
HIP = {"R": (135.0, 760.0), "L": (279.0, 760.0)}        # R = 트레이너 오른쪽 = 화면 왼쪽
ANK = {"R": (140.0, 1372.0), "L": (272.0, 1372.0)}
MID_X = 206.0
LEG_TOP, FOOT_TOP = 728, 1362
HAND_Y0 = 640                                            # 이 아래, 다리 바깥 칸 = 손·아래팔
LEG_X0, LEG_X1 = 58, 354
SOLE_Y = 1452.0                                          # 신발 바닥
HIP_H = SOLE_Y - HIP["R"][1]                             # 엉덩관절 높이(선 자세)
LEG_L = {k: math.dist(HIP[k], ANK[k]) for k in HIP}
REST = {k: math.degrees(math.atan2(ANK[k][0] - HIP[k][0], ANK[k][1] - HIP[k][1])) for k in HIP}
PELVIS_C = (MID_X, 760.0)

_P = None


def _load():
    global _P
    if _P is not None:
        return _P
    im = np.array(Image.open(SRC).convert("RGBA"))
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    a = im[..., 3] > 0
    legzone = (xx >= LEG_X0) & (xx <= LEG_X1)
    # 골반 아래 경계: 가운데 800, 바깥(엉덩관절 바깥 가장자리) 742
    edge = 742 + 58 * np.clip(1 - np.abs(xx - MID_X) / (MID_X - LEG_X0), 0, 1) ** 1.6
    leg = a & legzone & (yy >= LEG_TOP) & (yy < FOOT_TOP + 14)
    foot = a & legzone & (yy >= FOOT_TOP)
    hand = a & ~legzone & (yy >= HAND_Y0)
    body = a & ~(legzone & (yy >= edge))        # 손도 몸통에 남겨 둠(겹쳐 그려 이음매 없게), 의자 앞에 한 번 더 그림
    parts = {}

    def cut(mask, name):
        m = mask.astype(np.uint8)
        ys, xs = np.where(mask)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        p = im[y0:y1, x0:x1].copy()
        p[..., 3] = (p[..., 3] * m[y0:y1, x0:x1])
        parts[name] = (Image.fromarray(p, "RGBA"), (x0, y0))

    cut(body, "body")
    for k, side in (("R", xx < MID_X), ("L", xx >= MID_X)):
        cut(leg & side, "leg" + k)
        cut(foot & side, "foot" + k)
        cut(hand & side, "hand" + k)
    _P = parts
    return parts


def _place(canvas, piece, pivot, dest, ang, s, sy=1.0):
    """piece(원본 조각, 원본 좌표 offset)를 pivot(원본 좌표) 기준으로 ang도 돌리고 s배(세로는 s*sy) 해 dest(캔버스 좌표)에 놓는다."""
    img, (ox, oy) = piece
    px, py = pivot[0] - ox, pivot[1] - oy
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    # 정방향: q = dest + R(ang) · diag(s, s*sy) · (p - pivot)
    a11, a12, a21, a22 = c * s, -sn * s * sy, sn * s, c * s * sy
    det = a11 * a22 - a12 * a21
    i11, i12, i21, i22 = a22 / det, -a12 / det, -a21 / det, a11 / det
    W_, H_ = canvas.size
    # 조각 네 귀퉁이로 그릴 칸을 줄임
    cs = []
    for (u, v) in ((0, 0), (img.size[0], 0), (0, img.size[1]), img.size):
        du, dv = u - px, v - py
        cs.append((dest[0] + a11 * du + a12 * dv, dest[1] + a21 * du + a22 * dv))
    x0 = max(0, int(min(c_[0] for c_ in cs)) - 2)
    y0 = max(0, int(min(c_[1] for c_ in cs)) - 2)
    x1 = min(W_, int(max(c_[0] for c_ in cs)) + 3)
    y1 = min(H_, int(max(c_[1] for c_ in cs)) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    # 역변환: p = pivot + inv · (q - dest), q = (x0 + X, y0 + Y)
    bx, by = x0 - dest[0], y0 - dest[1]
    coeffs = (i11, i12, px + i11 * bx + i12 * by, i21, i22, py + i21 * bx + i22 * by)
    out = img.transform((x1 - x0, y1 - y0), Image.AFFINE, coeffs, resample=Image.BICUBIC)
    canvas.alpha_composite(out, (x0, y0))


def stand_pose():
    return dict(px=0.0, drop=0.0, tilt=0.0, knee=0.0,
                foot={"R": (ANK["R"][0], 0.0), "L": (ANK["L"][0], 0.0)},   # (발목 x, 바닥에서 든 높이) 원본 px
                lift={"R": None, "L": None})                                 # 다리 들기 각도(도, 바깥이 +)


def solve(pose):
    """자세 → 원본 좌표계에서 엉덩관절·발목 위치와 다리 각도·길이."""
    px, drop = pose["px"], pose["drop"]
    kf = 1 - 0.035 * pose.get("knee", 0.0)                 # 무릎 살짝 굽힘 = 앞에서 보면 다리가 조금 짧아 보임
    hips = {k: (HIP[k][0] + px, HIP[k][1] + drop) for k in HIP}
    out = {}
    for k in ("R", "L"):
        hx, hy = hips[k]
        if pose["lift"][k] is not None:
            phi = pose["lift"][k] * (-1 if k == "R" else 1)
            L = LEG_L[k] * kf
            ax, ay = hx + L * math.sin(math.radians(phi + REST[k])), hy + L * math.cos(math.radians(phi + REST[k]))
        else:
            fx, fl = pose["foot"][k]
            ax, ay = fx, ANK[k][1] - fl
        ang = math.degrees(math.atan2(ax - hx, ay - hy))
        out[k] = dict(H=(hx, hy), A=(ax, ay), ang=ang - REST[k], len=math.dist((hx, hy), (ax, ay)) / LEG_L[k],
                      lifted=pose["lift"][k] is not None or pose["foot"][k][1] > 0.5)
    return out


def hip_drop_for(foot_x):
    """두 발이 바닥에 있을 때 다리 길이를 지키려면 엉덩관절이 얼마나 내려와야 하는지(원본 px)."""
    d = 0.0
    for k in ("R", "L"):
        dx = foot_x[k] - (HIP[k][0])
        L = LEG_L[k]
        d = max(d, L - math.sqrt(max(1.0, L * L - dx * dx)))
    return d


def render(pose, origin, s, size, hands=True, chair_fn=None):
    """pose를 그린 RGBA 캔버스. origin = 원본 (MID_X, SOLE_Y)가 놓일 캔버스 좌표, s = 배율.
    chair_fn(canvas)가 있으면 몸·다리 뒤가 아니라 '몸 앞, 손 뒤'에 의자를 그린다."""
    P = _load()
    cv = Image.new("RGBA", size, (0, 0, 0, 0))
    sol = solve(pose)
    to = lambda p: (origin[0] + (p[0] - MID_X) * s, origin[1] + (p[1] - SOLE_Y) * s)
    for k in ("R", "L"):
        g = sol[k]
        _place(cv, P["leg" + k], HIP[k], to(g["H"]), -g["ang"], s, g["len"])
    for k in ("R", "L"):
        g = sol[k]
        fa = -g["ang"] * (0.8 if g["lifted"] else 0.0)
        _place(cv, P["foot" + k], ANK[k], to(g["A"]), fa, s)
    tilt = pose.get("tilt", 0.0)
    pc = (PELVIS_C[0] + pose["px"], PELVIS_C[1] + pose["drop"])
    _place(cv, P["body"], PELVIS_C, to(pc), tilt, s)
    if chair_fn:
        chair_fn(cv)
    if hands:
        for k in (("R", "L") if hands is True else hands):
            piece = P["hand" + k]
            # 손은 몸통과 같이 움직임(기울기 포함)
            _place(cv, piece, PELVIS_C, to(pc), tilt, s)
    return cv


def joints_screen(pose, origin, s):
    sol = solve(pose)
    to = lambda p: (origin[0] + (p[0] - MID_X) * s, origin[1] + (p[1] - SOLE_Y) * s)
    return {k: dict(H=to(sol[k]["H"]), A=to(sol[k]["A"])) for k in sol}, to((PELVIS_C[0] + pose["px"], PELVIS_C[1] + pose["drop"]))


if __name__ == "__main__":
    out = Image.new("RGBA", (1500, 900), (255, 248, 231, 255))
    p0 = stand_pose()
    p1 = stand_pose(); p1["lift"]["R"] = 28.0; p1["px"] = 6.0
    p2 = stand_pose(); p2["foot"]["L"] = (ANK["L"][0] + 170, 0.0); p2["px"] = 85
    p2["drop"] = hip_drop_for({"R": ANK["R"][0] - 85, "L": ANK["L"][0] + 170 - 85})
    p2["knee"] = 1.0
    for i, p in enumerate((p0, p1, p2)):
        cv = render(p, (250 + i * 500, 860), 0.55, (1500, 900))
        out.alpha_composite(cv)
    out.convert("RGB").save(os.path.join(HERE, "output", "_front_test.png"))
    print("output/_front_test.png")
