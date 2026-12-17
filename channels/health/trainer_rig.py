"""트레이너 캐릭터 2D 관절 틀(리그) — 「건강을 읽는 시간」.

기준 그림(assets/character/trainer_sheet_turnaround.png, 사용자 확정 2026-12-09)을 부위별로 잘라
관절 각도만 주면 그 자세로 그려 준다. 운동 동작 각도는 참고 영상 프레임 분석 결과
(docs/motion_library/mocap/refs/*.json)에서 정한 키포즈를 쓴다. 원본 영상 화면은 쓰지 않는다.

옆모습(side): 의자 앉았다 일어나기. 각도는 모두 '연직선 기준, 앞(오른쪽)으로 +' 도(degree).
  trunk 몸통 기울기 / thigh 허벅지(엉덩이→무릎) / shank 정강이(발목→무릎, 무릎이 앞으로 +) /
  uarm 위팔(어깨→팔꿈치) / farm 아래팔(팔꿈치→손목) / head 고개(숙이면 +)
부품은 assets/character/rig/ 에 한 번 만들어 둔다(python3 trainer_rig.py --build).
"""
import json
import math
import os
from collections import deque

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "assets", "character", "trainer_sheet_turnaround.png")
RIG_DIR = os.path.join(HERE, "assets", "character", "rig")
BG = np.array([250, 244, 222])

# ───────────── 옆모습: 잘라낼 자리와 관절 (side_raw 좌표 = 시트에서 (770,640) 기준) ─────────────
SIDE_BOX = (770, 640, 1110, 2160)
SJ = {"N": (218, 318), "S": (163, 362), "E": (165, 575), "W": (195, 792), "H": (190, 830),
      "K": (190, 1105), "A": (180, 1425), "L": (175, 650), "T": (112, 100)}
# N 목 / S 어깨 / E 팔꿈치 / W 손목 / L 허리(가슴과 골반 사이) / H 엉덩관절 / K 무릎 / A 발목 / T 머리끈(포니테일)
ARM_POLY = [(116, 385), (122, 358), (140, 342), (168, 336), (195, 342), (207, 365), (206, 430), (203, 520),
            (201, 600), (204, 680), (212, 745), (218, 790), (236, 800), (246, 835), (247, 870), (238, 905),
            (222, 922), (200, 922), (183, 912), (173, 880), (168, 835), (163, 792), (158, 770), (148, 735),
            (136, 690), (126, 630), (120, 560), (117, 480)]


def _alpha_from_sheet(box, floor_y=None):
    im = np.array(Image.open(SHEET).convert("RGB").crop(box)).astype(int)
    h, w, _ = im.shape
    diff = np.abs(im - BG).sum(2)
    cand = diff < 38
    if floor_y is not None:                      # 바닥 그림자 지우기
        cand[floor_y:] |= diff[floor_y:] < 70
    bgm = np.zeros((h, w), bool)
    q = deque([(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)])
    while q:
        y, x = q.popleft()
        if 0 <= y < h and 0 <= x < w and cand[y, x] and not bgm[y, x]:
            bgm[y, x] = True
            q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    fg = (~bgm).astype(np.uint8)
    n, lab = cv2.connectedComponents(fg)
    main = 1 + int(np.argmax([(lab == i).sum() for i in range(1, n)]))
    fg = (lab == main).astype(np.float32)
    fg = cv2.GaussianBlur(fg, (3, 3), 0)
    return im.astype(np.uint8), fg


def _poly_mask(shape, poly):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    return m.astype(bool)


def _disc(shape, c, r):
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r


def _save(name, rgb, a, pivot):
    os.makedirs(RIG_DIR, exist_ok=True)
    ys, xs = np.where(a > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([rgb[y0:y1, x0:x1], (np.clip(a[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)])
    Image.fromarray(rgba).save(os.path.join(RIG_DIR, name + ".png"))
    return {"file": name + ".png", "pivot": [pivot[0] - int(x0), pivot[1] - int(y0)]}


def build_side():
    rgb, a = _alpha_from_sheet(SIDE_BOX, floor_y=1430)
    shape = a.shape
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    J = SJ
    arm = _poly_mask(shape, ARM_POLY) & (a > 0.02)
    # 팔 밑 몸통 메우기: 바탕(크림색)이 섞이지 않게 몸 안쪽 색으로만 채운다
    solid = cv2.erode((a > 0.97).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    hole = (cv2.dilate(arm.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) | ~solid
    body_rgb = cv2.inpaint(rgb, hole.astype(np.uint8), 15, cv2.INPAINT_TELEA)
    # 머리 / 포니테일(따로 흔들림)
    tail = (xx < 122) & (yy < 330)
    head = (yy < J["N"][1] + 8) & ~arm & ~tail
    # 가슴(목 아래 ~ 허리) / 골반(허리 ~ 엉덩이 아래)
    chest = ~tail & (yy >= J["N"][1] - 26) & ((yy < J["L"][1]) | _disc(shape, J["L"], 40) & (yy < J["L"][1] + 30))
    chest_a = a * chest * np.clip((J["L"][1] + 30 - yy) / 14.0, 0, 1)
    pelvis = (yy >= J["L"][1] - 30) & ((yy < J["H"][1]) | _disc(shape, (J["H"][0] - 10, J["H"][1] - 45), 92))
    jacket = pelvis & (yy < 752)
    # 다리: 허벅지 위끝은 앞쪽만 둥글게(엉덩이 살은 골반 부품이 맡음)
    leg = (yy >= 700) & (xx > 95)
    hip_cap = (_disc(shape, J["H"], 78) & (xx >= J["H"][0] - 25)) | _disc(shape, (J["H"][0] - 5, J["H"][1] + 8), 52)
    thigh = leg & ((((yy >= J["H"][1]) & (yy < J["K"][1])) | hip_cap | _disc(shape, J["K"], 58)) & (yy >= J["H"][1] - 78))
    # 손가락 끝이 다리 앞선 밖으로 나온 자리는 다리에서 뺀다(줄마다 손 없는 다리 앞선 위치를 이어 씀)
    front = np.full(shape[0], -1)
    for y in range(700, shape[0]):
        xs = np.where((a[y] > 0.5) & ~arm[y])[0]
        if len(xs):
            front[y] = xs.max()
    for y in range(780, 940):
        if front[y] >= 0:
            ref = max(front[775], front[945]) if front[775] > 0 and front[945] > 0 else front[y]
            thigh[y, max(front[y], int(ref)) + 1:] = False
    shank = leg & (yy >= J["K"][1] - 10) & ((yy < J["A"][1] - 8) | _disc(shape, J["A"], 40))
    foot = leg & (yy >= J["A"][1] - 30) & (xx > 110)
    uarm = arm & ((yy < J["E"][1]) | _disc(shape, J["E"], 30))
    farm = arm & (yy >= J["E"][1] - 22) & ((yy < 793) | _disc(shape, J["W"], 22))
    hand = arm & (yy >= 786)
    feather = lambda m, y1, w: a * m * np.clip((y1 - yy) / w, 0, 1)
    parts = {
        "tail": _save("side_tail", rgb, a * tail, J["T"]),
        "head": _save("side_head", rgb, a * head, J["N"]),
        "chest": _save("side_chest", body_rgb, chest_a, J["L"]),
        "pelvis": _save("side_pelvis", body_rgb, a * pelvis, J["H"]),
        "jacket": _save("side_jacket", body_rgb, feather(jacket, 752, 6.0), J["H"]),
        "thigh": _save("side_thigh", body_rgb, a * thigh, J["H"]),
        "shank": _save("side_shank", body_rgb, a * shank, J["K"]),
        "foot": _save("side_foot", body_rgb, a * foot, J["A"]),
        "uarm": _save("side_uarm", rgb, a * uarm, J["S"]),
        "farm": _save("side_farm", rgb, a * farm, J["E"]),
        "hand": _save("side_hand", rgb, a * hand, J["W"]),
    }
    rest = {
        "trunk": _ang(J["H"], J["N"], up=True), "head": 0.0, "spine": 0.0,
        "thigh": _ang(J["H"], J["K"]), "shank": _ang(J["A"], J["K"], up=True), "foot": 0.0,
        "uarm": _ang(J["S"], J["E"]), "farm": _ang(J["E"], J["W"]), "tail": 0.0,
        "hand": _ang(J["W"], (215, 915)),
    }
    meta = {"joints": J, "parts": parts, "rest": rest}
    json.dump(meta, open(os.path.join(RIG_DIR, "side.json"), "w"), indent=1)
    return meta


def _ang(p, q, up=False):
    """p→q 방향의 연직 기준 각도(앞 = +x 쪽이 +). up=True면 위쪽 연직 기준."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    if up:
        return math.degrees(math.atan2(dx, -dy))
    return math.degrees(math.atan2(dx, dy))


# ───────────── 그리기 ─────────────
_CACHE = {}


def _load(view):
    if view not in _CACHE:
        meta = json.load(open(os.path.join(RIG_DIR, f"{view}.json")))
        imgs = {}
        for k, p in meta["parts"].items():
            im = np.array(Image.open(os.path.join(RIG_DIR, p["file"])).convert("RGBA")).astype(np.float32) / 255
            im[..., :3] *= im[..., 3:4]                      # 미리 곱한 알파
            imgs[k] = (im, p["pivot"])
        if "uarm" in imgs:
            # 팔짱용 '팔꿈치 끝' 부품: 위팔 그림의 팔꿈치 쪽 둥근 소매 끝만 남김(아래팔이 몸 안쪽으로 들어가는 끝을 둥글게)
            im, pv = imgs["uarm"]
            J_ = meta["joints"]
            ey = J_["E"][1] - J_["S"][1] + pv[1]          # 부품 안 좌표로
            cap = im.copy()
            yy = np.arange(cap.shape[0])[:, None]
            fade = np.clip((yy - (ey - 62)) / 22.0, 0, 1).astype(np.float32)
            cap *= fade[..., None]
            imgs["cap"] = (cap, (J_["E"][0] - J_["S"][0] + pv[0], ey))
            # 팔짱용 소매만 남긴 아래팔(손목 살색이 안 보이게 손목 앞 30px에서 사라짐)
            im2, pv2 = imgs["farm"]
            wy = J_["W"][1] - J_["E"][1] + pv2[1]
            wx = J_["W"][0] - J_["E"][0] + pv2[0]
            yy2, xx2 = np.mgrid[0:im2.shape[0], 0:im2.shape[1]]
            # 끝을 둥글게: 손목 70px 위를 중심으로 한 반원 안쪽만 남김(소매 끝단 노란 줄·살색 제외)
            # 팔짱에서는 아래팔이 화면 안쪽으로 들어가 앞쪽 일부만 보임 → 늘이거나 누르지 않고 길이만 잘라 둥근 끝
            L_ = float(np.hypot(wx - pv2[0], wy - pv2[1]))
            cy, rr = pv2[1] + 0.10 * L_, 42.0
            cx = pv2[0] + (wx - pv2[0]) * 0.10
            dist = np.where(yy2 < cy, -99.0, np.hypot(xx2 - cx, (yy2 - cy) * 1.25) - rr)
            keep = np.clip(-dist / 6.0, 0, 1).astype(np.float32)
            imgs["sleeve"] = (im2 * keep[..., None], pv2)
        _CACHE[view] = (meta, imgs)
    return _CACHE[view]


def _vec(angle, length, up=False):
    r = math.radians(angle)
    return (math.sin(r) * length, -math.cos(r) * length) if up else (math.sin(r) * length, math.cos(r) * length)


def _blit(canvas, part, pivot, at, rot_deg, scale, tint=None, squash=1.0):
    """squash: 뼈 방향(부품의 세로) 길이 비율. 몸 앞을 가로지르는 아래팔처럼 줄어 보이는 부위에 쓴다."""
    im, pv = part
    r = math.radians(rot_deg)
    c, s_ = math.cos(r) * scale, math.sin(r) * scale
    # 부품 좌표 → (세로 squash) → 시계 방향 회전 → 화면
    A = np.array([[c, -s_ * squash], [s_, c * squash]])
    t = np.array(at) - A @ np.array(pv, float)
    M = np.hstack([A, t[:, None]])
    H, W = canvas.shape[:2]
    out = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if tint is not None:
        out[..., :3] *= tint
    a = out[..., 3:4]
    canvas[..., :3] = out[..., :3] + canvas[..., :3] * (1 - a)
    canvas[..., 3:4] = a + canvas[..., 3:4] * (1 - a)


def _rot(v, deg):
    r = math.radians(deg)
    return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))


def side_points(pose, ankle, scale):
    """관절 화면 좌표. ankle = 발목 화면 위치(발은 바닥에 고정 = 닫힌 사슬).
    pose: pelvis(골반·허리 아래 기울기) spine(가슴이 골반보다 더 숙인 양) head thigh shank uarm farm"""
    meta, _ = _load("side")
    J, rest = meta["joints"], meta["rest"]
    L = lambda a, b: math.dist(J[a], J[b]) * scale
    rel = lambda a, b: ((J[b][0] - J[a][0]) * scale, (J[b][1] - J[a][1]) * scale)
    ax, ay = ankle
    k = np.add((ax, ay), _vec(pose["shank"], L("A", "K"), up=True))
    h = np.subtract(k, _vec(pose["thigh"], L("H", "K")))
    dp = pose["pelvis"] - rest["trunk"]
    dc = dp + pose.get("spine", 0.0)
    l = np.add(h, _rot(rel("H", "L"), dp))
    s_ = np.add(l, _rot(rel("L", "S"), dc))
    n = np.add(l, _rot(rel("L", "N"), dc))
    dh = dc + pose.get("head", 0.0)
    t = np.add(n, _rot(rel("N", "T"), dh))
    arm = pose.get("near", {"uarm": pose.get("uarm", 0.0), "farm": pose.get("farm", 0.0)})
    e = np.add(s_, _vec(arm["uarm"], L("S", "E")))
    w = np.add(e, _vec(arm["farm"], L("E", "W") * arm.get("farm_len", 1.0)))
    return {"A": (ax, ay), "K": tuple(k), "H": tuple(h), "L": tuple(l), "S": tuple(s_), "N": tuple(n),
            "T": tuple(t), "E": tuple(e), "W": tuple(w), "_dp": dp, "_dc": dc, "_dh": dh}


def _arm(canvas, P, rest, meta, S, arm, scale, tint=None, layers=("uarm", "farm", "hand")):
    """arm: dict(uarm, farm, farm_len, hand). 손은 손목에서 따로 돈다(손이 뒤집히지 않게)."""
    J = meta["joints"]
    E = np.add(S, _vec(arm["uarm"], math.dist(J["S"], J["E"]) * scale))
    W = np.add(E, _vec(arm["farm"], math.dist(J["E"], J["W"]) * scale * arm.get("farm_len", 1.0)))
    if "uarm" in layers and "farm" in layers:
        # 팔꿈치를 둥글게(2026-12-17 사용자: "팔이 꺾일 때 팔꿈치를 곡선으로"): 위팔·아래팔을 한 층에 그리고
        # 팔꿈치 자리에 소매 색 둥근 마디를 넣은 뒤, 안쪽 접힌 틈은 메우고 바깥 모서리는 깎는다
        lay = np.zeros_like(canvas)
        _blit(lay, P["uarm"], None, S, -(arm["uarm"] - rest["uarm"]), scale, tint)
        _blit(lay, P["farm"], None, E, -(arm["farm"] - rest["farm"]), scale, tint, squash=arm.get("farm_len", 1.0))
        _elbow_round(lay, E, scale, arm["farm"] - arm["uarm"])
        a = lay[..., 3:4]
        canvas[..., :3] = lay[..., :3] + canvas[..., :3] * (1 - a)
        canvas[..., 3:4] = a + canvas[..., 3:4] * (1 - a)
    elif "uarm" in layers:
        _blit(canvas, P["uarm"], None, S, -(arm["uarm"] - rest["uarm"]), scale, tint)
    elif "farm" in layers:
        _blit(canvas, P["farm"], None, E, -(arm["farm"] - rest["farm"]), scale, tint, squash=arm.get("farm_len", 1.0))
    if "hand" in layers and arm.get("hand_vis", 1.0) > 0:
        _blit(canvas, P["hand"], None, W, -(arm.get("hand", arm["farm"]) - rest["hand"]), scale * arm.get("hand_scale", 1.0), tint)
    return E, W


def _elbow_round(lay, E, scale, bend):
    """팔꿈치: 굽은 정도(bend, 도)에 따라 둥근 마디(소매 색)를 깔고 _smooth_joint로 이음매를 매끄럽게."""
    if abs(bend) < 12:
        return
    h, w = lay.shape[:2]
    r = 40 * scale                                   # 소매 폭의 절반(기준 그림 82px)
    x0, x1 = max(0, int(E[0] - 3 * r)), min(w, int(E[0] + 3 * r))
    y0, y1 = max(0, int(E[1] - 3 * r)), min(h, int(E[1] + 3 * r))
    if x1 <= x0 or y1 <= y0:
        return
    sub = lay[y0:y1, x0:x1]
    a = sub[..., 3]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    disc = np.clip((r - np.hypot(xx - E[0], yy - E[1])) / max(1.0, 1.5 * scale) + 0.5, 0, 1).astype(np.float32)
    # 마디 색 = 팔꿈치 둘레 소매 색의 평균(가장자리 어두운 선은 빼려고 알파 높은 곳만)
    m = (a > 0.9) & (np.hypot(xx - E[0], yy - E[1]) < 1.6 * r)
    if m.sum() < 5:
        return
    col = (sub[..., :3][m] / np.maximum(a[m][:, None], 1e-3)).mean(0)
    add = np.clip(disc - a, 0, 1)
    sub[..., :3] += col[None, None, :] * add[..., None]
    sub[..., 3] = a + add
    k = min(1.0, abs(bend) / 60.0)
    _smooth_joint(lay, E, scale, rad=70, ksz=40 + 40 * k)


def _smooth_joint(hip, H, scale, rad=150, ksz=34):
    """골반·허벅지 이음매: 오목하게 팬 곳을 메우고(닫기) 테두리를 부드럽게 — 엉덩이가 한 덩어리로 보이게."""
    h, w = hip.shape[:2]
    r = int((rad + 80) * scale)
    x0, x1 = max(0, int(H[0]) - r), min(w, int(H[0]) + r)
    y0, y1 = max(0, int(H[1]) - r), min(h, int(H[1]) + r)
    if x1 <= x0 or y1 <= y0:
        return
    sub = hip[y0:y1, x0:x1]
    a = sub[..., 3]
    k = max(3, int(ksz * scale) | 1)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    closed = cv2.morphologyEx((a > 0.5).astype(np.uint8), cv2.MORPH_CLOSE, ker).astype(np.float32)
    # 엉덩관절 근처만 메움
    yy, xx = np.mgrid[y0:y1, x0:x1]
    near = ((xx - H[0]) ** 2 + (yy - H[1]) ** 2) < (rad * scale) ** 2
    add = np.clip(closed - a, 0, 1) * near
    sig = max(1.0, 9 * scale)
    col = cv2.GaussianBlur(sub[..., :3], (0, 0), sig) / np.maximum(cv2.GaussianBlur(a, (0, 0), sig)[..., None], 1e-3)
    new_a = np.maximum(a, cv2.GaussianBlur(add, (0, 0), max(0.6, 1.2 * scale)) * near)
    fill = new_a - a
    sub[..., :3] += col * fill[..., None]
    sub[..., 3] = new_a
    # 뾰족한 가시 없애기(열기): 줄어든 만큼 알파·색을 같이 줄인다
    ko = max(3, int(ksz * 0.45 * scale) | 1)
    opened = cv2.morphologyEx((new_a > 0.5).astype(np.uint8), cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ko, ko))).astype(np.float32)
    opened = cv2.GaussianBlur(opened, (0, 0), max(0.6, 1.0 * scale))
    cut = np.where(near, np.minimum(1.0, opened / np.maximum(new_a, 1e-3)), 1.0)
    cut = np.where(new_a > 0.5, np.maximum(cut, 0.0), 1.0)
    sub *= cut[..., None]


def _over_with_shadow(canvas, layer, scale, strength=0.42):
    """팔이 몸과 같은 초록이라 묻히지 않게: 팔 아래 몸에 부드러운 그림자(접촉 그림자)를 깔고 팔을 얹는다."""
    a = layer[..., 3]
    sh = cv2.GaussianBlur(a, (0, 0), max(1.0, 7 * scale))
    M = np.float32([[1, 0, -3 * scale], [0, 1, 5 * scale]])
    sh = cv2.warpAffine(sh, M, (a.shape[1], a.shape[0]))
    dark = 1 - strength * sh * (1 - a)
    canvas[..., :3] *= dark[..., None]
    al = layer[..., 3:4]
    canvas[..., :3] = layer[..., :3] + canvas[..., :3] * (1 - al)
    canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)


def draw_side(canvas, pose, ankle, scale):
    """canvas: float32 HxWx4 (미리 곱한 알파).
    pose["near"], pose["far"] = 팔 자세 dict(uarm, farm, farm_len, hand, hand_vis). far는 건너편 팔(조금 어둡게).
    팔짱(crossed): 건너편 위팔은 몸 뒤, 건너편 아래팔·손은 가슴 앞(손이 이쪽 어깨 위), 이쪽 손은 몸 건너편이라 가려짐."""
    meta, P = _load("side")
    rest, J = meta["rest"], meta["joints"]
    p = side_points(pose, ankle, scale)
    br = pose.get("breath", 0.0)
    dark = np.array([0.64, 0.64, 0.68], np.float32)
    near = pose.get("near", {"uarm": pose.get("uarm", rest["uarm"]), "farm": pose.get("farm", rest["farm"])})
    far = pose.get("far", near)
    crossed = pose.get("arms") == "crossed"
    fs = np.add(p["S"], (-6 * scale, -2 * scale))
    if not crossed and pose.get("far_vis", True):
        _arm(canvas, P, rest, meta, fs, far, scale, dark)
    _blit(canvas, P["foot"], None, p["A"], pose.get("foot", 0.0), scale)
    legs = np.zeros_like(canvas)
    _blit(legs, P["shank"], None, p["K"], pose["shank"] - rest["shank"], scale)
    _blit(legs, P["pelvis"], None, p["H"], p["_dp"], scale)
    _blit(legs, P["thigh"], None, p["H"], -(pose["thigh"] - rest["thigh"]), scale)
    _smooth_joint(legs, p["H"], scale, 150, 34)
    _smooth_joint(legs, p["K"], scale, 70, 22)
    chest = np.zeros_like(canvas)
    _blit(chest, P["chest"], None, p["L"], p["_dc"], scale, squash=1.0 + 0.008 * br)
    jacket = np.zeros_like(canvas)
    _blit(jacket, P["jacket"], None, p["H"], p["_dp"], scale)
    # 재킷 밑단이 몸 밖으로 네모나게 튀어나오지 않게: 다리·가슴 실루엣 안쪽(조금 여유)으로 자른다
    body = np.maximum(legs[..., 3], chest[..., 3])
    k = max(3, int(10 * scale) | 1)
    keep = cv2.GaussianBlur(cv2.dilate(body, np.ones((k, k), np.uint8)), (0, 0), max(0.8, 2 * scale))
    jacket *= np.clip(keep, 0, 1)[..., None]
    for layer in (legs, jacket, chest):
        a = layer[..., 3:4]
        canvas[..., :3] = layer[..., :3] + canvas[..., :3] * (1 - a)
        canvas[..., 3:4] = a + canvas[..., 3:4] * (1 - a)
    _blit(canvas, P["tail"], None, p["T"], p["_dh"] + pose.get("tail", 0.0), scale)
    _blit(canvas, P["head"], None, p["N"], p["_dh"], scale)
    if crossed:
        # 이쪽 위팔은 앞으로 내리고, 아래팔은 몸을 가로질러 짧게(끝면만) 보이며, 건너편 손이 이쪽 위팔을 감싼다
        # 옆에서 본 팔짱: 아래팔은 몸 건너편(화면 안쪽)으로 들어가 거의 안 보인다 → 위팔과 둥근 팔꿈치만
        # 팔꿈치는 몸 옆, 아래팔은 가슴 앞으로 가로질러 수평 → 옆에서는 가슴 앞까지 짧은 소매 막대 + 둥근 끝
        arm = np.zeros_like(canvas)
        E, W = _arm(arm, P, rest, meta, p["S"], near, scale, None, ("uarm",))
        _blit(arm, P["sleeve"], None, E, -(near["farm"] - rest["farm"]), scale)
        _over_with_shadow(canvas, arm, scale)

    else:
        if pose.get("stub"):
            # 한 손 짚기: 건너편 팔은 가슴 앞에 얹고(위팔은 몸 뒤라 안 보임) 아래팔 끝만 가슴 앞에 보인다
            st = pose["stub"]
            stub = np.zeros_like(canvas)
            Es = np.add(p["S"], _vec(st["uarm"], math.dist(J["S"], J["E"]) * scale))
            _blit(stub, P["sleeve"], None, Es, -(st["farm"] - rest["farm"]), scale)
            _over_with_shadow(canvas, stub, scale)
        _arm(canvas, P, rest, meta, p["S"], near, scale)
    return p


def to_image(canvas):
    a = np.clip(canvas[..., 3:4], 1e-6, 1)
    rgb = np.clip(canvas[..., :3] / a, 0, 1)
    return Image.fromarray((np.dstack([rgb, canvas[..., 3:4]]) * 255).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    import sys
    if "--build" in sys.argv:
        m = build_side()
        print(json.dumps(m["rest"], indent=1))
