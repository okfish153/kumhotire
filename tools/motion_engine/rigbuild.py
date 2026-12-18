"""캐릭터 기준 그림(여러 방향 시트) → 방향별 2D 부위 분리 리그 자동 생성.

한 장에 정면·3/4·옆·뒤가 나란히 있는 캐릭터 시트에서
  1) 배경(크림 바탕·바닥 그림자)을 지우고 인물마다 잘라내고
  2) MediaPipe로 관절 위치를 찾고(뒤모습은 좌우를 바꿈)
  3) 뼈대에 가까운 픽셀끼리 부위(머리·몸통·위팔·아래팔·넓적다리·정강이)로 나누고
  4) 관절마다 둥근 겹침을 넣어 돌려도 틈이 안 보이게
  5) channels/health/motion/cutout_rig.py 가 읽는 rig.json 으로 쓴다.

python3 -m motion_engine.rigbuild <시트.png> <출력폴더> --views front,three_quarter,side,back
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

# MediaPipe 33점 번호
NOSE, L_EAR, R_EAR = 0, 7, 8
L_SH, R_SH, L_EL, R_EL, L_WR, R_WR = 11, 12, 13, 14, 15, 16
L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN = 23, 24, 25, 26, 27, 28
L_HEEL, R_HEEL, L_TOE, R_TOE = 29, 30, 31, 32
L_IDX, R_IDX = 19, 20
_SWAP = {}
for a, b in [(1, 4), (2, 5), (3, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16), (17, 18), (19, 20),
             (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32)]:
    _SWAP[a], _SWAP[b] = b, a


# ------------------------------------------------------------------ 배경 지우기

def sheet_alpha(rgb: np.ndarray, bg=(251, 243, 222), floor_band: tuple[int, int] | None = None) -> np.ndarray:
    """크림 바탕 + 바닥 그림자 시트 → 전경 마스크(0/1).

    floor_band: (발 띠 시작 y, 끝 y). 흰 운동화는 바탕과 색이 비슷해 이 띠에서만
    GrabCut + 신발 윤곽 볼록 껍질로 따로 찾는다.
    """
    c = rgb.astype(int)
    bgc = np.array(bg)
    diff = np.abs(c - bgc).sum(2)
    sat = c.max(2) - c.min(2)
    bri = c.mean(2)
    H, W = diff.shape
    yy = np.arange(H)[:, None]
    y_floor = floor_band[0] if floor_band else H
    cand = ((diff < 40) & (sat > 16)) | ((sat < 28) & (bri < 238) & (bri > 110) & (yy > y_floor))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8))
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    keep = [i for i in range(1, n) if i in border or st[i, 4] > 30]    # 팔·다리 사이·옷깃 안 틈도 바탕
    fg = (~np.isin(lab, keep)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if floor_band:
        y0, y1 = floor_band
        y0 = max(0, y0 - 70)
        fg[y0:y1] = _feet_mask(np.ascontiguousarray(rgb[y0:y1]), bgc)
        fg[y1:] = 0
    return fg


def _feet_mask(crop: np.ndarray, bgc) -> np.ndarray:
    h, w = crop.shape[:2]
    c = crop.astype(int)
    diff = np.abs(c - bgc).sum(2)
    sat = c.max(2) - c.min(2)
    bri = c.mean(2)
    m = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    m[(diff < 25) & (sat > 20)] = cv2.GC_BGD
    m[bri < 80] = cv2.GC_FGD                                          # 바지·윤곽선
    m[(sat > 40) & (c[..., 1] > c[..., 0] + 15) & (bri < 150)] = cv2.GC_FGD   # 초록 밑창
    m[(sat < 10) & (bri > 246)] = cv2.GC_PR_FGD                        # 흰색
    m[-15:] = cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(crop, cv2.COLOR_RGB2BGR), m, None, bgd, fgd, 8, cv2.GC_INIT_WITH_MASK)
    fg = np.isin(m, [1, 3]).astype(np.uint8)
    band = fg.copy()
    band[:70] = 0
    cl = cv2.morphologyEx(band, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cl)
    out = fg.copy()
    for i in range(1, n):
        if st[i, 4] < 800:
            continue
        pts = np.column_stack(np.where(lab == i))[:, ::-1].astype(np.int32)
        cv2.fillPoly(out, [cv2.convexHull(pts)], 1)
    out[(sat > 18) & (diff < 45)] = 0                                  # 껍질 안 바닥(크림)
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return out


def figures(fg: np.ndarray, count: int) -> list[tuple[int, int, int, int]]:
    """가장 큰 인물 count개의 (x0, y0, x1, y1), 왼쪽부터."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    idx = sorted(range(1, n), key=lambda i: -st[i, 4])[:count]
    boxes = [(st[i, 0], st[i, 1], st[i, 0] + st[i, 2], st[i, 1] + st[i, 3], i) for i in idx]
    boxes.sort()
    return [(int(a), int(b), int(c), int(d)) for a, b, c, d, _ in boxes], lab, [b[4] for b in boxes]


# ------------------------------------------------------------------ 관절 찾기

def detect_joints(rgb: np.ndarray, back: bool = False) -> np.ndarray:
    """MediaPipe 포즈(사진 모드, heavy) → (33, 3) 픽셀 x, y, 보임. back=True면 좌우를 바꾼다
    (MediaPipe는 앞모습으로 가정해 뒤모습의 왼팔을 오른팔이라 부른다)."""
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision

    from .detect import model_path
    opts = vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=str(model_path("heavy"))),
                                        running_mode=vision.RunningMode.IMAGE, num_poses=1)
    h, w = rgb.shape[:2]
    pad = int(0.15 * h)                       # 가장자리에 붙은 인물은 잘 못 찾아서 여백을 둠
    big = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(251, 243, 222))
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(big)))
    if not r.pose_landmarks:
        raise RuntimeError("관절을 찾지 못했습니다")
    J = np.array([[p.x * big.shape[1] - pad, p.y * big.shape[0] - pad, p.visibility] for p in r.pose_landmarks[0]])
    if back:
        J = J[[_SWAP.get(i, i) for i in range(33)]]
    return J


# ------------------------------------------------------------------ 부위 나누기

LIMBS = {  # 부위: (시작 관절, 끝 관절, 끝을 늘리는 쪽 (손·발))
    "upper_arm_l": (L_SH, L_EL), "forearm_l": (L_EL, L_WR),
    "upper_arm_r": (R_SH, R_EL), "forearm_r": (R_EL, R_WR),
    "thigh_l": (L_HIP, L_KN), "shin_l": (L_KN, L_AN),
    "thigh_r": (R_HIP, R_KN), "shin_r": (R_KN, R_AN),
}
PARENT = {"head": "torso", "upper_arm_l": "torso", "upper_arm_r": "torso", "thigh_l": "torso", "thigh_r": "torso",
          "forearm_l": "upper_arm_l", "forearm_r": "upper_arm_r", "shin_l": "thigh_l", "shin_r": "thigh_r"}


def _seg_dist(px, py, a, b):
    """점들 (px, py)에서 선분 a-b까지 거리."""
    ab = b - a
    t = np.clip(((px - a[0]) * ab[0] + (py - a[1]) * ab[1]) / max(ab @ ab, 1e-9), 0, 1)
    return np.hypot(px - (a[0] + t * ab[0]), py - (a[1] + t * ab[1]))


def _outer_radius(fg, a, b, away):
    """뼈 가운데에서 몸 바깥쪽(away 방향)으로 전경이 끝나는 거리 = 팔다리 반지름."""
    m = (a + b) / 2
    d = b - a
    n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
    if n @ away < 0:
        n = -n
    H, W = fg.shape
    rs = []
    for t in (0.35, 0.5, 0.65):
        p0 = a + d * t
        r = 0
        for s in range(1, 200):
            x, y = (p0 + n * s).astype(int)
            if not (0 <= x < W and 0 <= y < H) or not fg[y, x]:
                break
            r = s
        rs.append(r)
    return float(np.median(rs))


def _full_width(fg, a, b):
    """뼈를 가로지르는 전경 폭(양쪽 모두 바탕까지). 팔과 몸통 사이 틈이 있는 아래팔에서 정확."""
    d = b - a
    n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
    H, W = fg.shape
    ws = []
    for t in (0.4, 0.5, 0.6):
        p0 = a + d * t
        tot = 0
        for sgn in (1, -1):
            for s in range(1, 200):
                x, y = (p0 + sgn * n * s).astype(int)
                if not (0 <= x < W and 0 <= y < H) or not fg[y, x]:
                    break
                tot += 1
        ws.append(tot)
    return float(np.median(ws))


def _sdf_poly(px, py, poly):
    """다각형까지 부호 거리 (안 = 음수)."""
    cnt = poly.astype(np.float32).reshape(-1, 1, 2)
    out = np.empty(px.shape, np.float32)
    flat_x, flat_y = px.ravel(), py.ravel()
    o = np.array([-cv2.pointPolygonTest(cnt, (float(x), float(y)), True) for x, y in zip(flat_x, flat_y)],
                 np.float32)
    out.ravel()[:] = o
    return out


def build_view(rgb: np.ndarray, fg: np.ndarray, Jm: np.ndarray, view: str, out_dir: Path,
               near: str = "r", ref_rad: dict | None = None) -> dict:
    """인물 하나(잘라낸 rgb·마스크·관절) → 부위 PNG + rig.json.

    view: front | three_quarter | side | back. near: 옆·3/4에서 카메라 쪽 팔다리 ('l'|'r')
    옆모습은 먼 쪽 팔다리가 가려져 있어 가까운 쪽 그림을 양쪽에 쓴다(먼 쪽은 몸 뒤, 조금 어둡게).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    H, W = fg.shape
    P = {k: Jm[k, :2].astype(float) for k in range(33)}
    far = "l" if near == "r" else "r"
    if view == "side":                          # 먼 쪽 관절 = 가까운 쪽과 같게 (가려져 있음)
        for (a, b) in [(L_SH, R_SH), (L_EL, R_EL), (L_WR, R_WR), (L_HIP, R_HIP), (L_KN, R_KN), (L_AN, R_AN),
                       (L_HEEL, R_HEEL), (L_TOE, R_TOE), (L_IDX, R_IDX)]:
            src, dst = (a, b) if near == "l" else (b, a)
            P[dst] = P[src].copy()
    sh_mid = (P[L_SH] + P[R_SH]) / 2
    hip_mid = (P[L_HIP] + P[R_HIP]) / 2
    ear_mid = (P[L_EAR] + P[R_EAR]) / 2
    ys, xs = np.where(fg > 0)
    top, sole = ys.min(), ys.max()
    neck = sh_mid + (ear_mid - sh_mid) * 0.42           # 턱 아래 (머리/몸통 경계)
    yy, xx = np.mgrid[:H, :W].astype(np.float32)

    # 팔다리 캡슐: 손·발까지 늘림
    seg, rad = {}, {}
    body_c = (sh_mid + hip_mid) / 2
    for name, (a, b) in LIMBS.items():
        pa, pb = P[a].copy(), P[b].copy()
        seg[name] = (pa, pb)                               # 손은 아래에서 살색만 따로 붙임
        away = ((pa + pb) / 2 - body_c)
        if view == "side" or np.linalg.norm(away) < 1e-6:
            away = np.array([1.0, 0.0])
        if view == "side" and ref_rad:              # 옆은 팔이 몸통 위에 겹쳐 굵기를 못 잼 → 정면 굵기
            rad[name] = ref_rad[name]
        else:
            rad[name] = max(8.0, _outer_radius(fg, P[a], P[b], away) * 1.1)
    for s in "lr":                                       # 팔 굵기는 좌우 같게 (한쪽이 몸에 붙어 재기 어려울 때)
        for limb in ("upper_arm", "forearm", "thigh", "shin"):
            r_ = max(rad[f"{limb}_l"], rad[f"{limb}_r"])
            rad[f"{limb}_l"] = rad[f"{limb}_r"] = min(r_, 0.30 * np.linalg.norm(sh_mid - hip_mid))
    sdf = {}
    for name, (pa, pb) in seg.items():
        sdf[name] = _seg_dist(xx, yy, pa, pb) - rad[name]
    # 손: 손바닥·손가락은 손목보다 넓어서 손 중심 둘레 원도 아래팔에
    for s, (wr, ix) in {"l": (L_WR, L_IDX), "r": (R_WR, R_IDX)}.items():
        tip = P[wr] + (P[ix] - P[wr]) * 1.7
        dh = _seg_dist(xx, yy, P[wr], tip) - rad[f"forearm_{s}"] * 1.7
        c_ = rgb.astype(int)
        skin = (c_[..., 0] >= c_[..., 1]) & (c_[..., 1] >= c_[..., 2] - 4) & (c_[..., 0] - c_[..., 2] > 14) & (c_.mean(2) > 35)
        dh = np.where(skin, dh, 1e6)                       # 손 둘레 원은 살색만 (바지·재킷은 안 가져감)
        sdf[f"forearm_{s}"] = np.minimum(sdf[f"forearm_{s}"], dh)
    # 발: 발목 아래는 발끝·뒤꿈치 쪽 정강이에
    dfoot_of = {}
    for s, (an, he, to) in {"l": (L_AN, L_HEEL, L_TOE), "r": (R_AN, R_HEEL, R_TOE)}.items():
        dfoot = np.minimum(_seg_dist(xx, yy, P[he], P[to]), _seg_dist(xx, yy, P[an], P[to])) - rad[f"shin_{s}"] * 1.1
        sdf[f"shin_{s}"] = np.minimum(sdf[f"shin_{s}"], dfoot)
        dfoot_of[s] = (dfoot, P[an][1])
    # 몸통: 어깨(팔 반지름만큼 안쪽)·엉덩이 다각형
    def inward(p, q, r):
        v = q - p
        return p + v / (np.linalg.norm(v) + 1e-9) * r
    if view == "side":
        w_ = rad["thigh_" + near] * 1.6
        poly = np.array([neck + [-w_, 0], neck + [w_, 0], hip_mid + [w_, 0], hip_mid + [-w_, 0]])
    else:
        poly = np.array([inward(P[L_SH], P[R_SH], rad["upper_arm_l"] * 0.8), inward(P[R_SH], P[L_SH], rad["upper_arm_r"] * 0.8),
                         P[R_HIP], P[L_HIP]])
        poly = np.vstack([neck[None], poly[[1]], poly[[2]], poly[[3]], poly[[0]]])
    step = 4                                             # 다각형 거리는 성기게 재서 늘림 (빠르게)
    small = _sdf_poly(xx[::step, ::step], yy[::step, ::step], poly)
    sdf["torso"] = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR) * 1.0
    names = list(sdf)
    stack = np.stack([sdf[n] for n in names])
    # 옆모습: 팔은 몸통 위에 겹쳐 있으니 팔 캡슐 안이면 팔이 이김
    label = np.argmin(stack, 0)
    c_ = rgb.astype(int)
    hair = (c_.mean(2) < 115) & (c_[..., 0] - c_[..., 2] > 12)          # 짙은 갈색 머리카락
    hair_reach = (yy < sh_mid[1]) & hair
    n_, lab_ = cv2.connectedComponents(((fg > 0) & ((yy < neck[1]) | hair_reach)).astype(np.uint8))
    top_lab = set(np.unique(lab_[(yy < neck[1] - 5) & (fg > 0)])) - {0}
    head_m = (fg > 0) & ((yy < neck[1]) | (np.isin(lab_, list(top_lab)) & hair_reach))   # 포니테일 끝까지 머리
    masks = {n: (fg > 0) & (label == i) & ~head_m for i, n in enumerate(names)}
    masks["head"] = head_m
    paint_over = {}                                      # 부위 안에 두되 색은 자기 둘레 색으로 칠할 픽셀
    if view != "side":                                   # 위팔에 걸린 흰 배지·셔츠는 몸통 것 (팔을 움직이면 배지가 둘이 되던 문제)
        whiteish = (c_.mean(2) > 175) & ((c_.max(2) - c_.min(2)) < 40)
        for s_ in "lr":
            paint_over[f"upper_arm_{s_}"] = masks[f"upper_arm_{s_}"] & whiteish
            masks["torso"] |= paint_over[f"upper_arm_{s_}"]
    if view == "side":
        # 옆: 팔 = 팔 캡슐 안, 엉덩이 선 아래 = 다리(무릎 위 넓적다리/아래 정강이), 나머지 = 몸통
        arm_u = (sdf[f"upper_arm_{near}"] < 0)
        arm_f = (sdf[f"forearm_{near}"] < 0)
        hip_y = hip_mid[1]
        legs = (fg > 0) & (yy > hip_y) & ~arm_u & ~arm_f
        kn = P[L_KN if near == "l" else R_KN]
        d_th = _seg_dist(xx, yy, P[L_HIP if near == "l" else R_HIP], kn)
        d_sh = _seg_dist(xx, yy, kn, P[L_AN if near == "l" else R_AN])
        d_sh = np.minimum(d_sh, _seg_dist(xx, yy, P[L_HEEL if near == "l" else R_HEEL], P[L_TOE if near == "l" else R_TOE]))
        for limb in ("upper_arm", "forearm", "thigh", "shin"):
            for s_ in "lr":
                masks[f"{limb}_{s_}"] = np.zeros_like(head_m)
        masks[f"forearm_{near}"] = (fg > 0) & arm_f & ~head_m
        masks[f"upper_arm_{near}"] = (fg > 0) & arm_u & ~arm_f & ~head_m
        masks[f"thigh_{near}"] = legs & (d_th <= d_sh)
        masks[f"shin_{near}"] = legs & (d_th > d_sh)
        masks["torso"] = (fg > 0) & ~head_m & ~arm_u & ~arm_f & ~legs
        for limb in ("upper_arm", "forearm", "thigh", "shin"):   # 먼 쪽 = 가까운 쪽 그림
            masks[f"{limb}_{far}"] = masks[f"{limb}_{near}"]

    # 발목 아래는 자기 발 캡슐 안만 (옆·3/4에서 겹친 반대쪽 신발 조각이 따라다니지 않게)
    for s_ in "lr":
        src_s = near if view == "side" else s_
        dfo, ay = dfoot_of[src_s]
        masks[f"shin_{s_}"] &= ~((yy > ay) & (dfo > 0))
        # 발목 아래는 다리에서 이어지는 덩어리만: 가는 다리로 붙은 반대쪽 신발 쐐기를 끊는다
        m = masks[f"shin_{s_}"]
        below = (m & (yy > ay)).astype(np.uint8)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        core = cv2.morphologyEx(below, cv2.MORPH_OPEN, k)
        n_, lab = cv2.connectedComponents(core)
        if n_ > 2:
            ys_, xs_ = np.nonzero(m & (yy <= ay))
            keep = np.zeros_like(core, bool)
            if len(ys_):
                top = lab[int(ay) + 1: int(ay) + 25]
                ids = set(np.unique(top[top > 0]).tolist())
                if not ids:  # 발목 줄에 닿는 것이 없으면 가장 큰 덩어리
                    ids = {int(np.argmax(np.bincount(lab[lab > 0])))}
                keep = np.isin(lab, list(ids))
            keep = cv2.dilate(keep.astype(np.uint8), k) > 0
            masks[f"shin_{s_}"] = (m & (yy <= ay)) | (below.astype(bool) & keep)

    # 관절 겹침: 자식 부위에 관절 둘레 원을 더해 돌릴 때 틈이 안 생기게
    joint_of = {"upper_arm_l": L_SH, "upper_arm_r": R_SH, "forearm_l": L_EL, "forearm_r": R_EL,
                "thigh_l": L_HIP, "thigh_r": R_HIP, "shin_l": L_KN, "shin_r": R_KN}
    for name, j in joint_of.items():
        r = rad[name] * 1.05
        disc = (xx - P[j][0]) ** 2 + (yy - P[j][1]) ** 2 <= r * r
        add = disc & (fg > 0) & ~masks["head"]
        if name.startswith(("thigh", "shin")):           # 다리 관절 원에 걸린 팔·손은 다리 색으로 칠함 (옆모습 손이 허벅지에 붙던 문제)
            arm_px = add & (masks["upper_arm_l"] | masks["upper_arm_r"] | masks["forearm_l"] | masks["forearm_r"])
            paint_over[name] = paint_over.get(name, np.zeros_like(add)) | arm_px
        masks[name] = masks[name] | add
    # 몸통: 팔이 덮고 있던 자리를 주변 색으로 채움 (팔을 들어도 구멍이 안 보이게)
    t_m = masks["torso"].astype(np.uint8)
    core_t = cv2.morphologyEx(t_m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    n_t, lab_t, st_t, _ = cv2.connectedComponentsWithStats(core_t)
    if n_t > 1:                                          # 팔 사이 가는 조각은 빼고 몸통 본체만으로 껍질을 잰다
        big_t = st_t[1:, cv2.CC_STAT_AREA].max()       # (옆모습은 팔이 몸통을 앞뒤로 갈라 놓으니 큰 덩어리는 다)
        core_t = np.isin(lab_t, [i for i in range(1, n_t) if st_t[i, cv2.CC_STAT_AREA] >= 0.15 * big_t])
    hull = cv2.convexHull(np.column_stack(np.where(core_t))[:, ::-1].astype(np.int32))
    full = np.zeros_like(t_m)
    cv2.fillPoly(full, [hull], 1)
    if view != "side":                                   # 겨드랑이 → 엉덩이 바깥 선 밖은 몸통이 아님 (팔 모양 날개 방지)
        hip_y_ = max(P[L_HIP][1], P[R_HIP][1])
        side_l = P[L_HIP] + (P[L_HIP] - P[R_HIP]) / (np.linalg.norm(P[L_HIP] - P[R_HIP]) + 1e-9) * rad["thigh_l"] * 0.9
        side_r = P[R_HIP] + (P[R_HIP] - P[L_HIP]) / (np.linalg.norm(P[L_HIP] - P[R_HIP]) + 1e-9) * rad["thigh_r"] * 0.9
        clip = np.array([P[L_SH], neck + [0, -50], P[R_SH], side_r, side_r + [0, rad["thigh_r"]],
                         side_l + [0, rad["thigh_l"]], side_l]).astype(np.int32)
        cm = np.zeros_like(t_m)
        cv2.fillPoly(cm, [cv2.convexHull(clip)], 1)
        full &= cm
        for j_, nm in ((L_SH, "upper_arm_l"), (R_SH, "upper_arm_r")):     # 어깨 둥근 곳까지 (3/4 먼 어깨 틈 방지)
            cv2.circle(full, (int(P[j_][0]), int(P[j_][1])), int(rad[nm] * 1.2), 1, -1)
        cv2.fillPoly(full, [np.array([neck, P[L_SH], P[R_SH]]).astype(np.int32)], 1)
    full &= (yy >= neck[1] - 2).astype(np.uint8)
    full &= (yy <= max(P[L_HIP][1], P[R_HIP][1]) + rad["thigh_l"]).astype(np.uint8) | t_m
    hole = (full > 0) & (t_m == 0) & (fg > 0) & ~masks["head"]   # 팔이 덮던 자리만 (바탕은 채우지 않음)
    repaint = np.zeros_like(hole)
    if view != "side":                                   # 위팔 자리에 걸친 흰 배지·흰 번짐은 재킷 색으로 (팔이 움직이면 늘어나 보임)
        cw = rgb.astype(int)
        wh = (cw.mean(2) > 150) & ((cw.max(2) - cw.min(2)) < 45)
        near_arm = (sdf["upper_arm_l"] < 0.3 * rad["upper_arm_l"]) | (sdf["upper_arm_r"] < 0.3 * rad["upper_arm_r"])
        inside_arm = (sdf["upper_arm_l"] < 0) | (sdf["upper_arm_r"] < 0)
        n_w, lab_w = cv2.connectedComponents((wh & (t_m > 0)).astype(np.uint8))
        pick = np.zeros_like(hole)
        for i in range(1, n_w):                          # 대부분 팔 자리 안에 있는 흰 덩어리만 (초시계는 그대로)
            cm_ = lab_w == i
            if cm_.sum() > 30 and (cm_ & inside_arm).sum() > 0.5 * cm_.sum():
                pick |= cm_
        repaint = cv2.dilate((pick & near_arm).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        repaint &= (t_m > 0)
        hole = hole | repaint
    # 바탕(크림)색이 번지지 않게: 몸통 픽셀 색만으로 채운 뒤 부드럽게
    t_in = (cv2.erode(t_m, np.ones((5, 5), np.uint8)) > 0) & ~repaint
    cc_ = rgb.astype(int)
    t_in &= ~(((cc_.mean(2) > 175) & ((cc_.max(2) - cc_.min(2)) < 40)) | ((cc_[..., 0] - cc_[..., 2]) > 40))  # 흰 배지·살색으로 채우지 않음
    base = _fill_from(np.ascontiguousarray(rgb), t_in)
    soft = cv2.GaussianBlur(base, (0, 0), 6)
    torso_rgb = np.where(hole[..., None], soft, rgb).astype(np.uint8)
    masks["torso"] = (t_m > 0) | hole
    if view != "side":                                   # 어깨 둥근 부분도 몸통에 (팔을 내려도 어깨가 파이지 않게, 팔 아래에 그려짐)
        for j_, nm in ((L_SH, "upper_arm_l"), (R_SH, "upper_arm_r")):
            r_ = rad[nm] * 1.1
            masks["torso"] |= (fg > 0) & ((xx - P[j_][0]) ** 2 + (yy - P[j_][1]) ** 2 <= r_ * r_) & ~masks["head"]
    # 목·옷깃: 몸통이 머리 아래로 조금 더 올라가 있게 (고개를 기울여도 틈이 안 보임, 머리가 위에 그려짐)
    band = 0.55 * float(np.linalg.norm(neck - ear_mid))
    xs_t = np.where(masks["torso"][int(neck[1]) + 3])[0]
    if len(xs_t):
        under = (fg > 0) & (yy >= neck[1] - band) & (yy < neck[1] + 3) & (xx >= xs_t.min()) & (xx <= xs_t.max())
        under &= ~(hair if view != "front" else np.zeros_like(hair))
        masks["torso"] = masks["torso"] | under

    # 팔다리: 자기 자리(캡슐) 안인데 다른 부위가 덮고 있던 픽셀(예: 옆모습 허벅지 위 손)도 자기 것으로 → 색은 아래에서 채움
    fill_src = {}
    region = {}
    for name in LIMBS:
        if view == "side":
            region[name] = masks[name].copy()
            if name.startswith(("thigh", "shin")):
                legs_all = (fg > 0) & (yy > hip_mid[1])
                kn_ = P[L_KN if name.endswith("_l") else R_KN]
                d_t = _seg_dist(xx, yy, P[L_HIP if name.endswith("_l") else R_HIP], kn_)
                d_s = _seg_dist(xx, yy, kn_, P[L_AN if name.endswith("_l") else R_AN])
                region[name] = legs_all & ((d_t <= d_s) if name.startswith("thigh") else (d_t > d_s))
                if name.startswith("shin"):
                    dfo, ay = dfoot_of[near]
                    region[name] &= ~((yy > ay) & (dfo > 0))
        else:
            region[name] = (fg > 0) & (sdf[name] < -2)
        if name.startswith("shin"):                      # 발목 아래는 채우지 않음 (반대쪽 신발이 끼어듦)
            region[name] &= ~(yy > dfoot_of[near if view == "side" else name[-1]][1])
        hole_ = region[name] & ~masks[name] & ~masks["head"]
        if hole_.any():
            fill_src[name] = masks[name].copy()
            masks[name] = masks[name] | hole_

    # 각 부위 저장: 뼈가 화면 아래(+90°)를 향하게 돌려 둔다 (원근 줄임이 세로로 맞게)
    bone_ends = {"torso": (hip_mid, neck), "head": (neck, ear_mid)}
    bone_ends.update({n: (P[a], P[b]) for n, (a, b) in LIMBS.items()})
    rest_target = {"torso": -90.0, "head": None}
    parts = {}
    sheet_px = {}
    for name in list(masks):                             # 떨어진 작은 조각 버림 (손 옆 가는 줄, 무릎 옆 점)
        n_c, lab_c, st_c, _ = cv2.connectedComponentsWithStats(masks[name].astype(np.uint8))
        if n_c > 2:
            big = st_c[1:, cv2.CC_STAT_AREA].max()
            keep_ids = [i for i in range(1, n_c) if st_c[i, cv2.CC_STAT_AREA] >= 0.03 * big]
            masks[name] = np.isin(lab_c, keep_ids)
            if name in fill_src:
                fill_src[name] &= masks[name]
    for name, m in masks.items():
        src = torso_rgb if name == "torso" else rgb
        own = fill_src.get(name, m)
        if name == "torso":
            own = m
        if name in paint_over:
            own = own & ~paint_over[name]
        inner = cv2.erode(own.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0   # 가장자리 4px은 바탕·이웃 색이 섞여 있음
        filled = _fill_from(np.ascontiguousarray(src), inner if inner.sum() > 50 else own)
        out_in = ~(inner if inner.sum() > 50 else own)
        soft = cv2.GaussianBlur(filled, (0, 0), 2.5)               # 채운 자리의 줄무늬를 부드럽게
        src = np.where(out_in[..., None], soft, filled).astype(np.uint8)
        # 다른 부위와 닿는 쪽은 3px 겹치게 넓히고(돌릴 때 틈 방지), 바탕과 닿는 쪽만 1px 깎는다(바탕색 테두리 방지)
        fg_in = cv2.erode((fg > 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        m_e = (cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & fg_in
        if name == "head":
            m_e &= ~((yy > neck[1] + 2))                        # 머리는 아래로 넓히지 않음
        alpha = cv2.GaussianBlur(m_e.astype(np.float32), (3, 3), 0)
        a, b = bone_ends[name]
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        tgt = rest_target.get(name, 90.0)
        rot = 0.0 if tgt is None else tgt - ang        # 화면 시계방향 회전량
        img = np.dstack([src, (alpha * 255).astype(np.uint8)])
        vis = ((t_m > 0) & ~repaint) if name == "torso" else own
        a_mesh = alpha
        if name.startswith(("upper_arm", "forearm")):   # 메시용 팔: 팔 둘레만, 바지(무채색 검정)·가슴 안쪽은 뺌
            cc = rgb.astype(int)
            pants = ((cc.max(2) - cc.min(2)) < 22) & (cc.mean(2) < 75)
            keep = (sdf[name] < 0.15 * rad[name]) & ~pants
            if name.startswith("upper_arm"):             # 어깨 관절보다 한참 위(어깨 덮개 윗부분)는 몸통 몫: 팔이 돌 때 들려 보이지 않게
                ja, jb = LIMBS[name]
                u_ = (P[jb] - P[ja]) / (np.linalg.norm(P[jb] - P[ja]) + 1e-9)
                keep &= ((xx - P[ja][0]) * u_[0] + (yy - P[ja][1]) * u_[1]) > -0.45 * rad[name]
            if view != "side":
                keep &= ~(sdf["torso"] < -0.5 * rad[name])
            keep = cv2.morphologyEx(keep.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            n_k, lab_k, st_k, _ = cv2.connectedComponentsWithStats(keep)
            if n_k > 1:
                keep = lab_k == 1 + int(np.argmax(st_k[1:, cv2.CC_STAT_AREA]))
            a_mesh = alpha * cv2.GaussianBlur(keep.astype(np.float32), (3, 3), 0)
            m = m & keep
        sheet_px[name] = (src, a_mesh, m, vis & (a_mesh > 0.5))                 # 이어진 메시 리그용 (돌리기 전, 시트 좌표)
        img, pivot, M = _rotate_about(img, a, rot)
        if name == "head":
            pivot_tip = None
        parts[name] = {"img": img, "pivot": pivot, "M": M, "rot": rot}

    def to_part(name, p):
        M = parts[name]["M"]
        q = M @ np.array([p[0], p[1], 1.0])
        return [round(float(q[0]), 1), round(float(q[1]), 1)]

    attach_pt = {"head": neck, "upper_arm_l": P[L_SH], "upper_arm_r": P[R_SH], "thigh_l": P[L_HIP], "thigh_r": P[R_HIP],
                 "forearm_l": P[L_EL], "forearm_r": P[R_EL], "shin_l": P[L_KN], "shin_r": P[R_KN]}
    z = _z_order(view, near)
    rig_parts = {}
    for name, d in parts.items():
        fname = f"{name}.png"
        img = d["img"]
        ys_, xs_ = np.where(img[..., 3] > 4)
        y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        Image.fromarray(img[y0:y1, x0:x1]).save(out_dir / fname)
        off = np.array([x0, y0], float)
        d["off"] = off
        rp = {"image": fname, "pivot": [round(d["pivot"][0] - x0, 1), round(d["pivot"][1] - y0, 1)],
              "parent": PARENT.get(name), "bone": name, "rest": -90 if name == "torso" else (0 if name == "head" else 90),
              "z": z[name]}
        rig_parts[name] = rp
    for name, rp in rig_parts.items():
        par = rp["parent"]
        if par:
            q = to_part(par, attach_pt[name])
            rp["attach"] = [round(q[0] - parts[par]["off"][0], 1), round(q[1] - parts[par]["off"][1], 1)]
    for s in "lr":                                        # 발바닥 끝 = 정강이 그림에서 가장 낮은 점(서 있는 기준)
        n = f"shin_{s}"
        m = masks[n]
        ys_, xs_ = np.where(m)
        k = np.argmax(ys_)
        q = to_part(n, (xs_[k], ys_[k]))
        rig_parts[n]["contact_tip"] = [round(q[0] - parts[n]["off"][0], 1), round(q[1] - parts[n]["off"][1], 1)]
    height = float(sole - top)
    rig = {"name": f"trainer_{view}", "view": view, "near": near,
           "design_height": round(height), "height_ratio": 0.62, "root_anchor": [0.5, 0.62], "ground": 0.875,
           "parts": rig_parts}
    (out_dir / "rig.json").write_text(json.dumps(rig, ensure_ascii=False, indent=1), encoding="utf-8")
    rig["_rad"] = {k: v / height for k, v in rad.items()}
    if view == "front":                                   # 옆모습용 팔 굵기 = 아래팔 실제 폭(틈이 있어 잴 수 있음)
        fw = min(_full_width(fg, P[L_EL], P[L_WR]), _full_width(fg, P[R_EL], P[R_WR]))
        for s_ in "lr":
            rig["_rad"][f"forearm_{s_}"] = fw / 2 * 1.08 / height
            rig["_rad"][f"upper_arm_{s_}"] = fw / 2 * 1.25 / height
    _write_mesh(out_dir, view, near, sheet_px, rgb, P, sh_mid, hip_mid, neck, ear_mid, top, sole, rad)
    dbg = _debug(rgb, masks, P, poly)
    Image.fromarray(dbg).save(out_dir / "_parts_debug.png")
    return rig


def _write_mesh(out_dir, view, near, sheet_px, rgb0, P, sh_mid, hip_mid, neck, ear_mid, top, sole, rad):
    """이어진 메시 리그(mesh.json): 몸 전체(몸통·머리·다리)를 한 장, 팔은 한 장씩.
    부위 경계에서 갈라지지 않게 렌더러가 한 장 위의 삼각형 그물을 뼈 무게대로 부드럽게 휜다."""
    far = "l" if near == "r" else "r"
    H, W = rgb0.shape[:2]

    def compose(names):
        rgbf = np.zeros((H, W, 3), np.float32)
        a_ = np.zeros((H, W), np.float32)
        lab = np.full((H, W), 255, np.uint8)
        vis_all = np.zeros((H, W), bool)
        for k, n in enumerate(names):
            src, al, m, vis = sheet_px[n]
            rgbf = src.astype(np.float32) * al[..., None] + rgbf * (1 - al[..., None])
            a_ = al + a_ * (1 - al)
            lab[m] = k
            vis_all |= vis
        # 원래 그림에 그대로 보이던 픽셀은 원래 색 (부위 경계에 채움 색 줄이 생기지 않게)
        vis_all = cv2.erode(vis_all.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        rgbf = np.where(vis_all[..., None], rgb0.astype(np.float32) * np.maximum(a_, 1e-3)[..., None], rgbf)
        out = np.dstack([np.clip(rgbf / np.maximum(a_, 1e-3)[..., None], 0, 255), a_ * 255]).astype(np.uint8)
        return out, lab

    if view == "side":
        legs = [f"shin_{near}", f"thigh_{near}"]
    else:
        legs = ["shin_l", "shin_r", "thigh_l", "thigh_r"]
    body_names = legs + ["torso", "head"]
    layers = []
    img, lab = compose(body_names)
    arm_occ = np.zeros((H, W), bool)
    for n in ("upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r"):
        if n in sheet_px:
            arm_occ |= sheet_px[n][1] > 0.3
    vis_body = np.zeros((H, W), bool)
    for n in body_names:
        vis_body |= sheet_px[n][3]
    img, lab = _clean_body(img, lab, vis_body, arm_occ, P, rad, neck, hip_mid, view, near)
    Image.fromarray(img).save(out_dir / "mesh_body.png")
    Image.fromarray(lab).save(out_dir / "mesh_body_lab.png")
    layers.append({"name": "body", "image": "mesh_body.png", "labels": "mesh_body_lab.png", "bones": body_names})
    arm_sides = [near] if view == "side" else ["l", "r"]
    for s_ in arm_sides:
        names = [f"upper_arm_{s_}", f"forearm_{s_}"]
        img, lab = compose(names)
        img, lab = _thicken_arm(img, lab, P, s_, float(sole - top))
        Image.fromarray(img).save(out_dir / f"mesh_arm_{s_}.png")
        Image.fromarray(lab).save(out_dir / f"mesh_arm_{s_}_lab.png")
        layers.append({"name": f"arm_{s_}", "image": f"mesh_arm_{s_}.png", "labels": f"mesh_arm_{s_}_lab.png", "bones": names})
    if view == "side":                                   # 먼 쪽 팔다리 = 가까운 쪽 그림을 먼 쪽 뼈로 (조금 어둡게)
        img, lab = compose(legs)
        Image.fromarray(img).save(out_dir / "mesh_leg_near.png")
        Image.fromarray(lab).save(out_dir / "mesh_leg_near_lab.png")
        layers.append({"name": "leg_far", "image": "mesh_leg_near.png", "labels": "mesh_leg_near_lab.png",
                       "bones": [f"shin_{far}", f"thigh_{far}"], "shade": 0.74})
        layers.append({"name": "arm_far", "image": f"mesh_arm_{near}.png", "labels": f"mesh_arm_{near}_lab.png",
                       "bones": [f"upper_arm_{far}", f"forearm_{far}"], "shade": 0.74})
    f2 = lambda v: [round(float(v[0]), 1), round(float(v[1]), 1)]
    J = {"pelvis": f2(hip_mid), "chest": f2(sh_mid), "neck": f2(neck), "head": f2(ear_mid)}
    for s_, (sh, el, wr, hp, kn, an, toe, heel) in {"l": (L_SH, L_EL, L_WR, L_HIP, L_KN, L_AN, L_TOE, L_HEEL),
                                                      "r": (R_SH, R_EL, R_WR, R_HIP, R_KN, R_AN, R_TOE, R_HEEL)}.items():
        J.update({f"shoulder_{s_}": f2(P[sh]), f"elbow_{s_}": f2(P[el]), f"wrist_{s_}": f2(P[wr]),
                  f"hip_{s_}": f2(P[hp]), f"knee_{s_}": f2(P[kn]), f"ankle_{s_}": f2(P[an]),
                  f"toe_{s_}": f2(P[toe]), f"heel_{s_}": f2(P[heel])})
    cfg = {"view": view, "near": near, "size": [W, H], "design_height": round(float(sole - top)),
           "top": int(top), "sole": int(sole), "height_ratio": 0.62, "root_anchor": [0.5, 0.62], "ground": 0.875,
           "joint_radius": {k: round(float(v), 1) for k, v in rad.items()}, "joints": J, "layers": layers}
    (out_dir / "mesh.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


def _clean_body(img, lab, vis, arm_occ, P, rad, neck, hip_mid, view="front", near="r"):
    """몸 한 장의 바깥 윤곽을 다시 그림: 팔에 가려졌던 줄은 보이던 윤곽을 이어 매끄러운 곡선으로.
    (겨드랑이~엉덩이 옆선이 직선으로 잘리거나, 손 자리 바지 가장자리가 들쭉날쭉하던 문제)"""
    H, W = img.shape[:2]
    a = img[..., 3] > 127
    occ = cv2.dilate(arm_occ.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    sh = sorted([(P[L_SH][0], L_SH, "upper_arm_l"), (P[R_SH][0], R_SH, "upper_arm_r")])
    y_top = int(max(P[L_SH][1], P[R_SH][1]) + 0.9 * max(rad["upper_arm_l"], rad["upper_arm_r"]))
    ank_y = int(min(P[L_AN][1], P[R_AN][1]) - 10)
    crotch_y = int(hip_mid[1] + 1.35 * max(rad["thigh_l"], rad["thigh_r"]))   # 가랑이 시작 (밑단 바로 아래 흰 틈 방지)
    ys = np.arange(y_top, ank_y)
    xl = np.full(len(ys), np.nan)
    xr = np.full(len(ys), np.nan)
    okl = np.zeros(len(ys), bool)
    okr = np.zeros(len(ys), bool)
    for i, y in enumerate(ys):
        xs = np.where(a[y])[0]
        if len(xs) < 3:
            continue
        l, r = xs.min(), xs.max()
        xl[i], xr[i] = l, r
        okl[i] = vis[y, l:l + 3].all() and not occ[y, max(0, l - 6):l + 4].any()
        okr[i] = vis[y, r - 2:r + 1].all() and not occ[y, r - 3:min(W, r + 7)].any()
    # 겨드랑이 기준점 (어깨에서 안쪽으로)
    anchor_l = sh[0][0] + 0.12 * rad[sh[0][2]] if view != "side" else np.nan
    anchor_r = sh[1][0] - 0.12 * rad[sh[1][2]] if view != "side" else np.nan

    def solve(x, ok, anchor):
        yy_, xx_ = list(ys[ok]), list(x[ok])
        if not np.isnan(anchor):
            yy_ = [y_top] + yy_
            xx_ = [anchor] + xx_
        if len(yy_) < 2:
            return x
        fit = np.interp(ys, yy_, xx_)
        k = np.exp(-0.5 * (np.arange(-15, 16) / 6.0) ** 2)
        k /= k.sum()
        sm = np.convolve(np.pad(fit, 15, mode="edge"), k, mode="valid")
        return np.where(ok, x, sm)

    nl = solve(xl, okl, anchor_l)
    nr = solve(xr, okr, anchor_r)
    new_a = a.copy()
    for i, y in enumerate(ys):
        if np.isnan(nl[i]) or np.isnan(nr[i]):
            continue
        L, R = int(round(nl[i])), int(round(nr[i]))
        row = new_a[y]
        if y < crotch_y:                                  # 몸통: 옆선 사이를 다 채움
            row[L:R + 1] = True
        else:                                             # 다리: 바깥쪽만 이어 붙임 (가랑이 틈은 그대로)
            xs = np.where(a[y])[0]
            if len(xs):
                row[L:xs.min() + 1] = True
                row[xs.max():R + 1] = True
        cut = np.ones(W, bool)
        cut[L:R + 1] = False
        row[cut & ~vis[y]] = False                        # 윤곽 밖 + 원래 그림에 없던 것 = 버림
        # 손·팔에 가려졌던 줄은 보이던 그림이라도 매끈한 윤곽 밖 삐죽한 조각을 버림 (손 자리 바지 턱)
        if not okl[i]:
            row[:max(0, L - 1)] = False
        if not okr[i]:
            row[R + 2:] = False
    # 어깨: 어깨 관절 둘레 원호 → 겨드랑이 기준점까지 부드럽게 들어오는 선 (각진 'T'자 날개 방지)
    if view != "side":
        for k_, (_, j_, nm) in enumerate(sh):
            sgn = -1 if k_ == 0 else 1                   # 화면 왼쪽 어깨는 바깥 = -x
            cx, cy = P[j_]
            far_sh = view == "three_quarter" and j_ == (L_SH if near == "r" else R_SH)
            r_ = (0.6 if far_sh else 0.8) * rad[nm]           # 3/4 먼 어깨는 줄어 보임
            if far_sh:
                cx = cx - (-1 if k_ == 0 else 1) * 0.3 * rad[nm]
            anc = anchor_l if k_ == 0 else anchor_r
            for y in range(max(0, int(cy - 1.5 * rad[nm])), y_top):
                if y < cy - r_:
                    lim = cx
                elif y < cy:
                    lim = cx + sgn * math.sqrt(max(0.0, r_ * r_ - (y - cy) ** 2))
                else:
                    u = (y - cy) / max(1.0, y_top - cy)
                    u = u * u * (3 - 2 * u)
                    lim = (cx + sgn * r_) * (1 - u) + anc * u
                row = new_a[y]
                L_ = int(round(lim))
                fill_in = y >= cy - r_                    # 원 위쪽 줄은 깎기만
                if sgn < 0:
                    row[:max(0, L_)] = False
                    if fill_in:
                        row[max(0, L_):int(cx) + 1] = True
                else:
                    row[L_ + 1:] = False
                    if fill_in:
                        row[int(cx):L_ + 1] = True
    if view != "side":                                   # 목 → 어깨 꼭대기 사이 비는 곳 채움
        for _, j_, nm in sh:
            cx, cy = P[j_]
            # 목 → 어깨는 비스듬히 내려오는 선 (네모난 어깨 뽕 방지)
            tri = np.array([[neck[0], neck[1] + 4], [neck[0] + 0.35 * (cx - neck[0]), neck[1] + 0.25 * (cy - 0.6 * rad[nm] - neck[1]) + 4],
                            [cx, cy - 0.6 * rad[nm]], [cx, cy], [neck[0], cy]]).astype(np.int32)
            m_ = np.zeros((H, W), np.uint8)
            cv2.fillPoly(m_, [tri], 1)
            new_a |= m_ > 0
    # 다리 안 작은 구멍(손 자국) 메우기
    legs_band = np.zeros_like(new_a)
    legs_band[crotch_y:ank_y] = True
    closed = cv2.morphologyEx(new_a.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
    new_a = np.where(legs_band, closed, new_a)
    added = new_a & ~a
    if added.any() or True:
        rgb = img[..., :3].copy()
        c_ = rgb.astype(int)
        whiteish = (c_.mean(2) > 150) & ((c_.max(2) - c_.min(2)) < 50)      # 초시계·배지·끈 색으로 채우지 않음
        skin = (c_[..., 0] - c_[..., 2]) > 40
        src = vis & a & ~whiteish & ~skin
        # 몸통 줄은 재킷 초록에서만 채움 (그늘·머리카락·끈·옷깃 안쪽 색 번짐 방지). 다리 줄은 그대로(바지 검정)
        jacket = (c_[..., 1] > c_[..., 0] + 12) & (c_[..., 1] > c_[..., 2] - 4) & (c_.mean(2) > 45) & (c_.mean(2) < 150)
        dark = (c_.mean(2) < 70) & ~jacket
        # 재킷 밑단 높이: 몸통 가운데 열들에서 보이는 재킷의 가장 아래 줄(중앙값)
        rr_ = max(rad["thigh_l"], rad["thigh_r"])
        x0_ = int(min(P[L_HIP][0], P[R_HIP][0]) - 0.5 * rr_)
        x1_ = int(max(P[L_HIP][0], P[R_HIP][0]) + 0.5 * rr_) + 1
        hems = []
        xs_a = np.where(a[min(H - 1, crotch_y)])[0]
        if len(xs_a):
            x0_, x1_ = min(x0_, xs_a.min()), max(x1_, xs_a.max() + 1)
        for x in range(max(0, x0_), min(W, x1_)):
            col = np.where(jacket[:crotch_y + 40, x] & vis[:crotch_y + 40, x])[0]
            # 진짜 밑단 = 재킷 바로 아래가 보이는 바지 검정인 곳 (팔에 가려 끊긴 곳은 빼기)
            if len(col) and col.max() + 4 < H and dark[col.max() + 4, x] and vis[col.max() + 4, x]:
                hems.append(col.max())
        hem_y = int(np.median(hems)) if hems else crotch_y
        rows = np.zeros_like(src)
        rows[:hem_y + 1] = True
        repl = new_a & ~vis                              # 팔에 가려졌던 자리는 모두 다시 칠함
        # 팔 경계 바로 옆(팔·손 색이 번진 테두리)도 다시 칠함. 초시계 등 흰 소품 덩어리는 지킴
        rim = (cv2.dilate(arm_occ.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0) & new_a
        keep = np.zeros_like(rim)
        n_, cc_, st_, _ = cv2.connectedComponentsWithStats((whiteish & vis & a).astype(np.uint8), 8)
        for k_ in range(1, n_):
            comp = cc_ == k_
            if st_[k_, cv2.CC_STAT_AREA] > 0.25 * rad["upper_arm_l"] ** 2:
                core = comp & (c_.mean(2) > 185)              # 밝은 알맹이(초시계 판)만, 번진 회색 테두리는 버림
                if core.sum() > 0.1 * rad["upper_arm_l"] ** 2:
                    hull = cv2.convexHull(np.argwhere(core)[:, ::-1].astype(np.int32))
                    m2 = np.zeros(core.shape, np.uint8)
                    cv2.fillConvexPoly(m2, hull, 1)
                    keep |= cv2.dilate(m2, np.ones((7, 7), np.uint8)) > 0
        repl |= rim & ~keep
        dist = cv2.distanceTransform(new_a.astype(np.uint8), cv2.DIST_L2, 3)
        shade = np.clip(0.82 + 0.18 * dist / 6.0, 0.82, 1.0)[..., None]
        out_rgb = rgb.astype(np.float32)
        # 밑단 위 = 재킷 초록에서, 밑단 아래 = 바지 검정에서 채우고 크게 흐려 줄무늬 없이 (손 자리 초록 덩어리 방지)
        for cls_rows, cls_src in ((rows, src & jacket), (~rows, src & dark)):
            m_ = repl & cls_rows
            if not m_.any():
                continue
            sr = cls_src if cls_src.sum() > 100 else (src if src.sum() > 100 else a)
            inner = cv2.distanceTransform(a.astype(np.uint8), cv2.DIST_L2, 3) > 8    # 윤곽 그늘색은 빼고
            sr_in = sr & inner
            filled = _fill_rows(rgb, sr_in if sr_in.sum() > 100 else sr, m_)
            soft = cv2.GaussianBlur(filled, (0, 0), sigmaX=4, sigmaY=12)     # 줄마다 색이 달라 생기는 가로 줄무늬 없애기
            out_rgb[m_] = (soft * shade)[m_]
        rgb = np.clip(out_rgb, 0, 255).astype(np.uint8)
        img = img.copy()
        img[..., :3] = rgb
        # 라벨: 가장 가까운 라벨
        has = lab != 255
        _, near_ = cv2.distanceTransformWithLabels((~has).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        yy0, xx0 = np.where(has)
        idm = np.zeros(near_.max() + 1, np.int64)
        idm[near_[yy0, xx0]] = np.arange(len(yy0))
        nn = idm[near_]
        lab = lab.copy()
        need = added | (new_a & ~has)                   # 새로 생긴 자리 + 윤곽 안인데 라벨이 빈 자리(메시에서 빠져 틈이 생김)
        if need.any():
            lab[need] = lab[yy0[nn[need]], xx0[nn[need]]]
    alpha = cv2.GaussianBlur(new_a.astype(np.float32), (3, 3), 0)
    img = img.copy()
    img[..., 3] = (alpha * 255).astype(np.uint8)
    lab = np.where(new_a | (lab != 255) & (alpha > 0.1), lab, 255).astype(np.uint8)
    return img, lab


# 팔 굵기 기준 (몸 높이 대비): 어깨 쪽 / 팔꿈치 / 손목. 옆모습 그림의 실제 굵기에 맞춤
ARM_W = (0.056, 0.050, 0.036)


def _thicken_arm(img, lab, P, s_, dh):
    """정면·3/4 그림은 팔 안쪽이 몸에 가려 보이는 만큼만 잘려 가늘다 → 방향마다 같은 굵기 기준으로 소매를 채워 넓힘."""
    H, W = img.shape[:2]
    sh, el, wr = (np.array(P[j], float) for j in ((L_SH, L_EL, L_WR) if s_ == "l" else (R_SH, R_EL, R_WR)))
    w_sh, w_el, w_wr = (f * dh for f in ARM_W)
    a = img[..., 3] > 127
    tgt = np.zeros((H, W), np.uint8)
    segs = ((sh, el, w_sh, w_el, 0), (el, wr, w_el, w_wr, 1))
    for p0, p1, wa, wb, _ in segs:
        d = p1 - p0
        L = np.linalg.norm(d)
        if L < 1:
            continue
        u = d / L
        n = np.array([-u[1], u[0]])
        p1e = p1 - u * (0.012 * dh if _ == 1 else 0)       # 손목 끝은 손 바로 앞까지
        poly = np.array([p0 + n * wa / 2, p1e + n * wb / 2, p1e - n * wb / 2, p0 - n * wa / 2]).astype(np.int32)
        cv2.fillConvexPoly(tgt, poly, 1)
    cv2.circle(tgt, tuple(int(v) for v in el), int(w_el / 2), 1, -1)
    cv2.circle(tgt, tuple(int(v) for v in sh), int(w_sh / 2), 1, -1)   # 팔 윗끝 둥글게 (어깨 위로 솟는 건 아래에서 자름)
    # 팔 범위(굵기 기준 +15%) 밖 조각은 버림: 3/4 먼 팔에 붙어 온 몸통 조각(지퍼·초시계 끈) 등. 손목 너머 손은 남김
    keep = cv2.dilate(tgt, np.ones((int(0.15 * w_sh) * 2 + 1,) * 2, np.uint8)) > 0
    d_f = wr - el
    yy0, xx0 = np.mgrid[0:H, 0:W]
    beyond = ((xx0 - wr[0]) * d_f[0] + (yy0 - wr[1]) * d_f[1]) > -0.012 * dh * np.linalg.norm(d_f)
    keep |= beyond
    # 어깨 관절보다 위(팔 방향 반대쪽)로 솟은 덮개는 버림 → 뒷모습·정면에서 어깨 뽕처럼 각져 보이던 것
    d_u = (el - sh) / max(1.0, np.linalg.norm(el - sh))
    keep &= ((xx0 - sh[0]) * d_u[0] + (yy0 - sh[1]) * d_u[1]) > -0.25 * w_sh
    a = a & keep
    img = img.copy()
    img[..., 3] = np.where(keep, img[..., 3], 0)
    lab = np.where(keep, lab, 255).astype(np.uint8)
    # 반투명 가장자리(희끗한 테두리선)도 다시 칠할 자리로
    solid = img[..., 3] > 235
    add = (tgt > 0) & ~solid & ~beyond
    # 소매 안 남의 색(지퍼 노란 선·초시계·끈)도 다시 칠함. 손목 노란 띠(손목 앞 0.05 몸높이 안)는 남김
    c0 = img[..., :3].astype(int)
    yel0 = (c0[..., 0] > 100) & (c0[..., 1] > 80) & (c0[..., 0] - c0[..., 2] > 45)
    wht0 = (c0.mean(2) > 120) & ((c0.max(2) - c0.min(2)) < 40)
    drk0 = c0.mean(2) < 28
    cuff = ((xx0 - wr[0]) * d_f[0] + (yy0 - wr[1]) * d_f[1]) > -0.07 * dh * np.linalg.norm(d_f)
    foreign = solid & ~beyond & (tgt > 0) & ((yel0 & ~cuff) | wht0 | drk0)
    foreign = cv2.dilate(foreign.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    add |= foreign & (tgt > 0) & ~beyond
    solid &= ~add
    if not add.any():
        return img, lab
    c_ = img[..., :3].astype(int)
    skin = (c_[..., 0] - c_[..., 2]) > 40
    yellow = (c_[..., 0] > 150) & (c_[..., 1] > 120) & (c_[..., 2] < 90)
    src = (cv2.erode(solid.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~skin & ~yellow & (lab != 255)
    if src.sum() < 50:
        return img, lab
    filled = _fill_from(np.ascontiguousarray(img[..., :3]), src).astype(np.float32)
    filled = cv2.GaussianBlur(filled, (0, 0), 3)
    # 손목 띠 자리는 띠 색(노랑 포함)을 같은 줄에서 이어 칠함 → 굵어진 소매에도 노란 띠가 끝까지
    cz = cuff & ~beyond
    src_c = solid & cz & ~skin
    if src_c.sum() > 30:
        fc_ = _fill_rows(img[..., :3], src_c, add & cz)
        filled = np.where((add & cz)[..., None], fc_, filled)
    # 원통 그늘: 뼈 축에서 멀수록 조금 어둡게
    yy, xx = np.mgrid[0:H, 0:W]
    best = np.full((H, W), np.inf)
    rel = np.zeros((H, W))
    seg_id = np.zeros((H, W), np.uint8)
    for p0, p1, wa, wb, k in segs:
        d = p1 - p0
        L2 = max(1.0, float(d @ d))
        t = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / L2, 0, 1)
        dist = np.hypot(xx - (p0[0] + t * d[0]), yy - (p0[1] + t * d[1]))
        hw = (wa + (wb - wa) * t) / 2
        m = dist < best
        best = np.where(m, dist, best)
        rel = np.where(m, dist / np.maximum(hw, 1), rel)
        seg_id = np.where(m, k, seg_id)
    shade = np.clip(1.0 - 0.22 * rel ** 2, 0.75, 1.0)[..., None]
    out = img.copy()
    out[..., :3] = np.where(add[..., None], np.clip(filled * shade, 0, 255), img[..., :3]).astype(np.uint8)
    new_a = a | add
    alpha = cv2.GaussianBlur(new_a.astype(np.float32), (3, 3), 0)
    out[..., 3] = np.where(add, (alpha * 255).astype(np.uint8), img[..., 3])
    lab = lab.copy()
    lab[add] = seg_id[add]
    return out, lab


def _fill_rows(rgb, own, need):
    """need 자리 색을 같은 줄 양옆 own 픽셀 색으로 선형 보간 (그늘이 이어지게). 줄에 own이 없으면 가장 가까운 색."""
    out = _fill_from(np.ascontiguousarray(rgb), own).astype(np.float32)
    soft_src = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 2)
    xs_all = np.arange(rgb.shape[1])
    for y in np.where(need.any(1))[0]:
        xs = np.where(own[y])[0]
        if len(xs) < 2:
            continue
        nx = np.where(need[y])[0]
        for c in range(3):
            out[y, nx, c] = np.interp(nx, xs, soft_src[y, xs, c])
    return out


def _fill_from(rgb, own):
    """own 밖의 모든 픽셀 색을 가장 가까운 own 픽셀 색으로 (가려졌던 자리·가장자리 색 번짐 없애기)."""
    if own.sum() == 0:
        return rgb
    d, lab = cv2.distanceTransformWithLabels((~own).astype(np.uint8), cv2.DIST_L2, 5,
                                             labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(own)
    idx = np.zeros(lab.max() + 1, np.int64)
    # 라벨 번호 → own 픽셀 좌표 (라벨은 own 픽셀마다 하나)
    lab_own = lab[ys, xs]
    idx[lab_own] = np.arange(len(ys))
    k = idx[lab]
    out = rgb[ys[k], xs[k]]
    out[own] = rgb[own]
    return out


def _rotate_about(img, p, deg):
    """img를 점 p 둘레로 화면 시계방향 deg 회전 (잘림 없게 캔버스 확장). → (새 그림, 새 p, 원래→새 좌표 행렬)"""
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((float(p[0]), float(p[1])), -deg, 1.0)
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float) @ M.T
    x0, y0 = np.floor(corners.min(0)).astype(int)
    x1, y1 = np.ceil(corners.max(0)).astype(int)
    M[:, 2] -= [x0, y0]
    out = cv2.warpAffine(img, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    q = M @ np.array([p[0], p[1], 1.0])
    return out, (float(q[0]), float(q[1])), M


def _z_order(view, near):
    far = "l" if near == "r" else "r"
    z = {"torso": 5, "head": 10}
    if view in ("front", "back"):
        for s in "lr":
            z.update({f"thigh_{s}": 3, f"shin_{s}": 2, f"upper_arm_{s}": 6, f"forearm_{s}": 7})
    else:
        z.update({f"thigh_{far}": 1, f"shin_{far}": 0, f"upper_arm_{far}": -2, f"forearm_{far}": -1,
                  f"thigh_{near}": 3, f"shin_{near}": 2, f"upper_arm_{near}": 6, f"forearm_{near}": 7})
    return z


def _debug(rgb, masks, P, poly):
    cols = {"head": (230, 80, 80), "torso": (80, 160, 80), "upper_arm_l": (80, 80, 230), "forearm_l": (80, 200, 230),
            "upper_arm_r": (200, 80, 230), "forearm_r": (230, 160, 230), "thigh_l": (230, 200, 60),
            "shin_l": (160, 120, 40), "thigh_r": (60, 200, 200), "shin_r": (40, 120, 160)}
    out = (rgb * 0.35).astype(np.uint8)
    for n in ["torso", "thigh_l", "thigh_r", "shin_l", "shin_r", "upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "head"]:
        m = masks[n]
        out[m] = (out[m] * 0.4 + np.array(cols[n]) * 0.6).astype(np.uint8)
    cv2.polylines(out, [poly.astype(np.int32)], True, (255, 255, 255), 2)
    for k in (L_SH, R_SH, L_EL, R_EL, L_WR, R_WR, L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN):
        cv2.circle(out, tuple(P[k].astype(int)), 6, (255, 255, 255), -1)
    return out


# 방향별: 인물의 왼쪽이 화면 오른쪽에 있어야 하는가 (앞모습 계열 True, 뒤모습 False). 옆은 겹쳐서 상관없음
LEFT_ON_IMAGE_RIGHT = {"front": True, "three_quarter": True, "back": False, "side": None}


def build_sheet(sheet: str, out_root: str, views=("front", "three_quarter", "side", "back"),
                floor_band=(2030, 2170), near: str = "r") -> dict:
    rgb = np.asarray(Image.open(sheet).convert("RGB"))
    fg = sheet_alpha(rgb, floor_band=floor_band)
    boxes, lab, ids = figures(fg, len(views))
    out = {}
    for view, (x0, y0, x1, y1), i in zip(views, boxes, ids):
        pad = 40
        X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
        m = (lab[Y0:Y1, X0:X1] == i).astype(np.uint8)
        crop = rgb[Y0:Y1, X0:X1].copy()
        bgfill = crop.copy()
        bgfill[m == 0] = (251, 243, 222)
        J = detect_joints(bgfill)
        rule = LEFT_ON_IMAGE_RIGHT.get(view)
        if rule is not None and ((J[L_SH, 0] > J[R_SH, 0]) != rule):
            J = J[[_SWAP.get(k, k) for k in range(33)]]
        ref = None
        if "front" in out:
            h_ = float(np.ptp(np.where(m)[0]))
            ref = {k: v * h_ for k, v in out["front"]["_rad"].items()}
        rig = build_view(crop, m, J, view, Path(out_root) / view, near=near, ref_rad=ref)
        out[view] = rig
        print(f"{view}: 키 {rig['design_height']}px, 부위 {len(rig['parts'])}개 → {Path(out_root) / view}")
    views_json = {"views": {v: f"{v}/rig.json" for v in out},
                  "facing": {"front": 0, "three_quarter": 40, "side": 90, "back": 180},
                  "note": "facing = 인물이 카메라에서 돌아선 각도(오른쪽으로 돈 쪽 +). 반대쪽은 좌우 뒤집어 씀"}
    (Path(out_root) / "views.json").write_text(json.dumps(views_json, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--views", default="front,three_quarter,side,back")
    ap.add_argument("--floor", default="2030,2170")
    a = ap.parse_args()
    build_sheet(a.sheet, a.out, tuple(a.views.split(",")), tuple(int(v) for v in a.floor.split(",")))


if __name__ == "__main__":
    main()
