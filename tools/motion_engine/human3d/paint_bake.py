"""2D 그림 입히기 2단계: 턴어라운드 시트의 그림을 3D 겉면(펼침 지도)에 칠한다.

  python3 paint_bake.py <시트.png> <리그 폴더(trainer_views)> <자료 폴더(paint_prep 결과)> [--debug 폴더]

방향마다(앞 0°, 3/4 ±40°, 옆 ±90°, 뒤 180°; 반대쪽은 그림을 좌우로 뒤집어 씀):
 1. 3D 관절을 그 방향에서 본 위치 ↔ 그림의 관절 위치로 맞춤 (닮은꼴 + 부드러운 휨 TPS)
 2. 3D 를 그 그림 위에 평면색으로 그려 본 뒤, 그림과의 어긋남을 광학 흐름으로 촘촘히 보정 (윤곽까지 맞춤)
 3. 겉면의 점마다: 그 방향에서 보이면(가려지지 않음) 그림 색을 읽고, 정면으로 볼수록 무게를 크게
아무 방향에서도 안 보인 곳(겨드랑이 안쪽 등)은 3D 로 가장 가까운 칠한 점의 색으로 메운다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import label as ndi_label, binary_fill_holes, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from motion_engine.rigbuild import figures, sheet_alpha  # noqa: E402

VIEWS = [("front", 0, False), ("three_quarter", 40, False), ("three_quarter", -40, True),
         ("side", 90, False), ("side", -90, True), ("back", 180, False)]
PAIRS = ["shoulder", "elbow", "wrist", "hip", "knee", "ankle"]
POW = 6.0                       # 정면일수록 무게 (클수록 한 방향 그림을 또렷이)
HEAD_SPAN = {"front": 57.0, "side": 37.0, "back": 55.0}   # 머리: 그림마다 맡는 각도(정면에서 벌어진 정도)
EAR_BACK = 0.085                # 눈 → 귀 가운데: 뒤로 (m, 눈 사이 반폭 0.036m 머리 기준)
KH = 1.0                        # 머리 크기 배율 = 눈 반폭 / 0.036 (main 에서 정함; 아래 머리 길이 상수에 곱함)
POW_HEAD = 16.0                 # 머리: 가장 정면인 그림 위주 (이음매는 부드럽게)
EPS = 0.006                     # 가려짐 판정 여유 (m)


def raster(xy, attr, H, W, depth=None):
    """삼각형들을 그려 픽셀마다 attr 보간. depth 가 있으면 가까운 것만 (z 버퍼)."""
    K = attr.shape[2]
    out = np.zeros((H, W, K), np.float32)
    cov = np.zeros((H, W), bool)
    zb = np.full((H, W), np.inf, np.float32) if depth is not None else None
    x0s = np.floor(xy[:, :, 0].min(1)).astype(int)
    x1s = np.ceil(xy[:, :, 0].max(1)).astype(int)
    y0s = np.floor(xy[:, :, 1].min(1)).astype(int)
    y1s = np.ceil(xy[:, :, 1].max(1)).astype(int)
    ok = (x1s >= 0) & (y1s >= 0) & (x0s < W) & (y0s < H)
    for i in np.where(ok)[0]:
        x0, x1, y0, y1 = max(x0s[i], 0), min(x1s[i], W - 1), max(y0s[i], 0), min(y1s[i], H - 1)
        if x1 < x0 or y1 < y0:
            continue
        (ax, ay), (bx, by), (cx, cy) = xy[i]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not m.any():
            continue
        if depth is not None:
            z = w0 * depth[i, 0] + w1 * depth[i, 1] + w2 * depth[i, 2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z < sub
            if not m.any():
                continue
            sub[m] = z[m]
        a = attr[i]
        val = w0[..., None] * a[0] + w1[..., None] * a[1] + w2[..., None] * a[2]
        o = out[y0:y1 + 1, x0:x1 + 1]
        o[m] = val[m]
        cov[y0:y1 + 1, x0:x1 + 1] |= m
    return out, cov, zb


LABEL = {"body": 1, "jacket": 2, "hair": 3, "ponytail": 3, "hair_tie": 3, "pants": 3, "headset_pad": 3}


def classify(crop, m):
    """그림 부위: 1 피부, 2 초록 재킷, 3 검은 머리·바지."""
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    lab = np.zeros(m.shape, np.uint8)
    lab[m & (g - r > 0.05) & (g > b)] = 2
    lab[m & (r > 0.5) & (r > g) & (g > b) & (r - b > 0.12) & (lab == 0)] = 1
    lab[m & (lum < 0.22) & (lab == 0)] = 3
    k = np.ones((5, 5), np.uint8)
    out = np.zeros_like(lab)
    for c in (2, 3, 1):                                   # 잔티 지우기. 피부는 눈·눈썹·입 구멍까지 메움 (3D 피부엔 구멍이 없음)
        mm = cv2.morphologyEx((lab == c).astype(np.uint8), cv2.MORPH_OPEN, k) > 0
        if c == 1:
            mm = binary_fill_holes(cv2.morphologyEx(mm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0)
        out[mm] = c
    return out


def view_axes(phi):
    r = np.radians(phi)
    right = np.array([np.cos(r), -np.sin(r), 0.0])
    vdir = np.cross([0, 0, 1.0], right)           # 카메라가 보는 방향
    return right, vdir


def fit_view(name, right, jd, mj, J3, jraw, H, W):
    """3D 점 → 이 방향 그림 좌표 함수. 닮은꼴(배율·이동) + 관절 어긋남을 메우는 부드러운 휨."""
    proj = lambda P: np.stack([P @ right, P[..., 2]], -1)
    src, dst = [], []
    for p in PAIRS:
        for s in ("l", "r"):
            q3 = (J3[f"{p}_l"] + J3[f"{p}_r"]) / 2 if name == "side" else J3[f"{p}_{s}"]   # 옆: 왼·오른 겹침
            src.append(proj(q3))
            dst.append(jd[f"{p}_{s}"])
    # 머리: 그림의 'head' 는 두 귀 가운데. 3D 도 귀 가운데(눈 가운데에서 뒤로·조금 아래)와 짝지음
    #   (예전엔 3D 눈 ↔ 그림 귀로 짝지어 옆모습 머리가 8cm 앞으로 밀렸음)
    #   머리 꼭대기: 3D 눈 위 ↔ 그림 귀 위 (이렇게 해야 머리 윤곽이 그림과 맞음 — 그림체 귀는 3D 보다 앞에 붙어 있음)
    hx = proj((J3["eye_l"] + J3["eye_r"]) / 2)[0]
    ear3 = (J3["eye_l"] + J3["eye_r"]) / 2 + np.array([0, EAR_BACK, -0.02]) * KH
    pe = proj(ear3)
    src += [np.array([hx, jraw["top_z"]]), np.array([proj(J3["pelvis"])[0], jraw["sole_z"]])]
    dst += [np.array([jd["head"][0], mj["top"]]), np.array([jd["pelvis"][0], mj["sole"]])]
    src, dst = np.array(src), np.array(dst)
    A = np.zeros((2 * len(src), 3))
    A[0::2, 0], A[0::2, 1] = src[:, 0], 1
    A[1::2, 0], A[1::2, 2] = -src[:, 1], 1
    (s_, tx, ty), *_ = np.linalg.lstsq(A, dst.reshape(-1), rcond=None)
    sim = lambda ab: np.stack([s_ * ab[..., 0] + tx, -s_ * ab[..., 1] + ty], -1)
    res = dst - sim(src)
    # 휨은 가우스 무게로 이웃 관절 어긋남을 고르게 퍼뜨림 (배율은 바꾸지 않음 → 찌그러짐 없음)
    c = sim(src)
    sig = 0.12 * (mj["sole"] - mj["top"])

    def warp(q):
        d2 = ((q[:, None, :] - c[None]) ** 2).sum(-1)
        w = np.exp(-d2 / (2 * sig * sig))
        return (w @ res) / (w.sum(1, keepdims=True) + 0.3)

    # 옆모습: 귀 둘레만 따로 그림 귀에 맞춤 (그림 귀가 3D 귀보다 앞 → 안 맞추면 귀·헤드셋·옆머리가 뺨에 그려짐)
    ce, re_ = None, None
    if name == "side":
        ce = sim(pe)
        re_ = jd["head"] - (ce + warp(ce[None])[0])
        se = 0.11 * (mj["sole"] - mj["top"]) / 6.5          # 머리 높이의 약 1/9

    def to_img(P):
        q = sim(proj(P))
        q2 = q.reshape(-1, 2)
        out = q2 + warp(q2)
        if ce is not None:
            out = out + re_ * np.exp(-((q2 - ce) ** 2).sum(1, keepdims=True) / (2 * se * se))
        return out.reshape(q.shape)
    if ce is not None:
        print(f"  귀 맞춤 {name}: {re_.round(1)}px")
    # 머리만 따로: 그림 머리(귀 → 꼭대기 높이)를 3D 머리 크기에 맞춰 줄이거나 키움, 귀 자리를 기준점으로.
    #   (3D 머리를 실제 사람 비율로 작게 했으므로, 몸 관절로만 맞추면 그림 얼굴이 커서 입·턱이 목으로 내려감)
    E3 = sim(pe)
    T3 = sim(np.array([pe[0], jraw["top_z"]]))
    kh = (jd["head"][1] - mj["top"]) / max(E3[1] - T3[1], 1.0)

    def to_head(P):
        q = sim(proj(P))
        return jd["head"] + kh * (q - E3)
    print(f"  머리 배율 {name}: 그림 머리 = 3D 머리 × {kh:.2f}")
    return to_img, to_head, s_, res


def load_views(sheet, rigdir):
    rgb = np.asarray(Image.open(sheet).convert("RGB"))
    fg = sheet_alpha(rgb, floor_band=(2030, 2170))
    boxes, lab, ids = figures(fg, 4)
    names = ["front", "three_quarter", "side", "back"]
    out = {}
    for name, (x0, y0, x1, y1), i in zip(names, boxes, ids):
        pad = 40
        X0, Y0 = max(0, x0 - pad), max(0, y0 - pad)
        X1, Y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
        m = lab[Y0:Y1, X0:X1] == i
        crop = rgb[Y0:Y1, X0:X1].astype(np.float32) / 255
        mj = json.loads((Path(rigdir) / name / "mesh.json").read_text())
        assert tuple(mj["size"]) == (crop.shape[1], crop.shape[0]), (name, mj["size"], crop.shape)
        out[name] = (crop, m, mj)
    return out


def extend(img, m):
    """그림 바깥을 가장 가까운 그림 색으로 채움 (윤곽이 조금 어긋나도 바탕색을 읽지 않게)."""
    core = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0     # 테두리 3px(바탕과 섞인 옅은 색)은 버림
    _, ind = distance_transform_edt(~core, return_indices=True)
    return img[ind[0], ind[1]]


def make_features(crop, labd, mj):
    """정면 그림에서 눈·눈썹·코·입만 오린 투명 그림(RGBA)과 두 눈동자 자리(그림 좌표).
    피부색과 다른 곳만 남기고(색 차이 → 투명도), 자리는 두 눈동자에서 잰 상자 안으로 한정."""
    H, W = labd.shape
    lum = crop @ np.array([0.3, 0.59, 0.11])
    hx, hy = mj["joints"]["head"]
    yy, xx = np.mgrid[0:H, 0:W]
    #   눈동자: 얼굴 피부 영역(구멍 메운 것) 안, 귀 높이 위의 아주 어두운 '동그란' 덩어리 (눈썹·속눈썹 선은 납작, 헤드셋 띠는 길쭉해서 빠짐)
    dark = (labd == 1) & (lum < 0.07) & (yy < hy) & (yy > mj["top"])
    lab_, n_ = ndi_label(dark)
    cand = []
    for i in range(1, n_ + 1):
        sel = lab_ == i
        w_ = np.ptp(xx[sel]) + 1
        h_ = np.ptp(yy[sel]) + 1
        if h_ >= 6 and 0.6 * h_ <= w_ <= 1.6 * h_ and sel.sum() >= 30:
            cand.append((sel.sum(), xx[sel].mean(), yy[sel].mean()))
    el, er = [np.array(max((c for c in cand if (c[1] < hx) == lf), key=lambda c: c[0])[1:]) for lf in (True, False)]
    d = np.linalg.norm(er - el)
    mid = (el + er) / 2
    #   상자 (눈 사이 거리 d 기준): (가운데, 반폭, 위, 아래, 진하기) 눈, 눈썹, 코(옅게: 모양은 3D 코), 입
    boxes = [(el, 0.45, -0.28, 0.25, 1.0), (er, 0.45, -0.28, 0.25, 1.0),
             (el, 0.50, -0.60, -0.28, 1.0), (er, 0.50, -0.60, -0.28, 1.0),
             (mid, 0.25, 0.36, 0.68, 0.7), (mid, 0.58, 0.70, 1.14, 1.0)]
    box = np.zeros((H, W))
    gain = np.zeros((H, W))
    for c, hw, y0, y1, g in boxes:
        bx = np.clip((hw * d - np.abs(xx - c[0])) / 6.0, 0, 1)
        by = np.clip((yy - (c[1] + y0 * d)) / 6.0, 0, 1) * np.clip(((c[1] + y1 * d) - yy) / 6.0, 0, 1)
        gain = np.maximum(gain, bx * by * g)
        box = np.maximum(box, bx * by)
    #   그림 피부 기준색: 상자 밖 얼굴 피부의 가운데 값
    ref = (labd == 1) & (box == 0) & (lum > 0.55) & (yy > el[1] - d) & (yy < mid[1] + 1.2 * d)
    tone_d = np.median(crop[ref], 0)
    #   그 자리의 피부색: 상자 안을 둘레 피부로 메워 추정 (그림엔 빛·그늘이 있어 한 가지 피부색과 비교하면 상자째 남음)
    hole = cv2.dilate((box > 0).astype(np.uint8), np.ones((5, 5), np.uint8))
    local = cv2.inpaint((np.clip(crop, 0, 1) * 255).astype(np.uint8), hole, 7, cv2.INPAINT_TELEA).astype(np.float32) / 255
    local = cv2.GaussianBlur(local, (0, 0), 4)
    #   빛·그늘은 밝기만 바꾸고 색조는 거의 그대로 → 색조가 다른 곳(흰자·입술·이)과 둘레보다 확 어두운 곳(선·눈썹·눈동자)만
    chroma = lambda c: c / (c.sum(-1, keepdims=True) + 1e-6)
    cd = np.linalg.norm(chroma(crop) - chroma(local), axis=-1)
    dk = 1 - lum / (local @ np.array([0.3, 0.59, 0.11]) + 1e-6)
    a = np.maximum(np.clip((cd - 0.03) / 0.04, 0, 1), np.clip((dk - 0.18) / 0.2, 0, 1)) * gain
    crop = np.clip(crop - local + tone_d, 0, 1)          # 그림의 빛·그늘을 빼고 고른 피부 기준 색으로
    #   그림 마이크(입 오른쪽 아래 검은 덩어리)는 뺌 (3D 마이크가 있음)
    sat = crop.max(-1) - crop.min(-1)
    a = np.where(((lum < 0.2) | ((sat < 0.12) & (lum < 0.6))) & (yy > mid[1] + 0.9 * d) & (xx > mid[0] + 0.15 * d), 0, a)
    a = np.where((yy > mid[1] + 1.0 * d) & (xx > mid[0] + 0.3 * d), 0, a)   # 마이크 끝 동그라미 자리
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.8)
    print(f"  이목구비: 눈동자 {el.round(1)} {er.round(1)}, 눈 사이 {d:.1f}px, 그림 피부 {np.round(tone_d * 255).astype(int)}", flush=True)
    return np.concatenate([crop, a[..., None]], -1).astype(np.float32), el, er, tone_d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("rigdir")
    ap.add_argument("data")
    ap.add_argument("--debug", default="")
    a = ap.parse_args()
    data = Path(a.data)
    prep = json.loads((data / "prep.json").read_text())
    J3 = {k: np.array(v) for k, v in prep["joints"].items() if isinstance(v, list)}
    global KH
    KH = abs(J3["eye_l"][0] - J3["eye_r"][0]) / 2 / 0.036
    print(f"머리 크기 배율 {KH:.2f}", flush=True)
    objs = {n: dict(np.load(data / f"{n}.npz")) for n in prep["objects"]}
    allP = np.vstack([o["P"] for o in objs.values()])
    views = load_views(a.sheet, a.rigdir)
    dbg = Path(a.debug) if a.debug else None
    if dbg:
        dbg.mkdir(parents=True, exist_ok=True)

    # ── 방향마다 3D → 그림 좌표 맞추기 ──
    VD = []
    for name, phi, mirror in VIEWS:
        crop, m, mj = views[name]
        H, W = m.shape
        jd = {k: np.array(v, float) for k, v in mj["joints"].items()}
        if mirror:
            crop, m = crop[:, ::-1].copy(), m[:, ::-1].copy()
            jd = {(k[:-1] + ("r" if k.endswith("l") else "l")) if k[-2:] in ("_l", "_r") else k:
                  np.array([W - 1 - v[0], v[1]]) for k, v in jd.items()}
        right, vdir = view_axes(phi)
        to_img, to_head, s_, res = fit_view(name, right, jd, mj, J3, prep["joints"], H, W)
        # 3D 를 그림 위에 평면색으로 + 깊이 버퍼
        flat = np.ones((H, W, 3), np.float32) * np.array([251, 243, 222]) / 255
        lab3 = np.zeros((H, W), np.uint8)
        zbuf = np.full((H, W), np.inf, np.float32)
        cov_all = np.zeros((H, W), bool)
        for on, o in objs.items():
            q = to_img(o["P"])
            d = o["P"] @ vdir
            tri = q[o["tv"]]
            col = np.repeat(o["tcol"][:, None, :], 3, 1).astype(np.float32)
            img, cov, zb = raster(tri, col, H, W, depth=d[o["tv"]])
            closer = cov & (zb < zbuf)
            flat[closer] = img[closer]
            lab3[closer] = LABEL.get(on, 0)
            zbuf = np.where(closer, zb, zbuf)
            cov_all |= cov
        if dbg:                                          # 높이마다 폭 비교 (그림 / 3D)
            top, sole = mj["top"], mj["sole"]
            rows = {f: int(top + f * (sole - top)) for f in (0.08, 0.13, 0.2, 0.3, 0.38, 0.45, 0.55, 0.7, 0.85)}
            wid = lambda mm, y: (lambda xs: (xs.max() - xs.min()) if len(xs) else 0)(np.where(mm[y])[0])
            print("  폭(그림/3D)", " ".join(f"{f}:{wid(m, y)}/{wid(cov_all, y)}" for f, y in rows.items()))
        # 광학 흐름: 3D 평면 그림 → 그림 (윤곽·부위 경계 맞춤)
        #   윤곽만 따름: 테두리까지 거리(안 +, 밖 −) 그림끼리 맞춤 → 얼굴 같은 고른 면 안은 매끈하게 따라옴
        bgc = np.array([251, 243, 222]) / 255
        dimg = np.where(m[..., None], crop, bgc).astype(np.float32)
        #   + 부위 경계(피부·초록 재킷·검은 머리/바지)도 함께: 머리선·얼굴 테두리·재킷 밑단이 제자리에 오게
        sdf = lambda mm, c: np.clip(distance_transform_edt(mm) - distance_transform_edt(~mm), -c, c)
        labd = classify(crop, m)

        def guide(sil, lab):
            g = sdf(sil, 40) * 1.0
            for k in (1, 2, 3):
                if (lab == k).any():
                    g = g + sdf(lab == k, 20) * 0.9
            return np.clip(g * 1.4 + 128, 0, 255).astype(np.uint8)
        g1, g2 = guide(cov_all, lab3), guide(m, labd)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        flow = dis.calc(g1, g2, None)
        flow = cv2.GaussianBlur(flow, (0, 0), 6)
        #   머리는 흐름 보정을 끔: 3D 머리 윤곽에 맞추려 그림 얼굴을 늘이면 눈·입이 벌어짐 (관절 맞춤만으로 얼굴 비율 그대로)
        neck_y = jd["neck"][1] + 0.25 * (jd["chest"][1] - jd["neck"][1])
        yy_ = np.arange(H, dtype=np.float32)[:, None]
        flow *= np.clip((yy_ - neck_y) / 40.0, 0, 1)[..., None]
        ext = extend(crop, m)
        if name == "front":
            FEAT = make_features(crop, labd, mj)
        inside = distance_transform_edt(m)
        VD.append(dict(name=name, phi=phi, to_img=to_img, to_head=to_head, vdir=vdir, zbuf=zbuf, flow=flow, img=ext, lab=labd,
                       in_skin=distance_transform_edt(labd == 1),
                       inside=inside, H=H, W=W))
        if dbg:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            warped = cv2.remap((dimg * 255).astype(np.uint8), xx + flow[..., 0], yy + flow[..., 1], cv2.INTER_LINEAR)
            ov0 = (0.5 * flat + 0.5 * dimg) * 255
            ov1 = 0.5 * flat * 255 + 0.5 * warped
            Image.fromarray(np.hstack([ov0, ov1]).astype(np.uint8)).save(dbg / f"align_{name}_{phi}.png")
            Image.fromarray(np.hstack([flat * 255, dimg * 255]).astype(np.uint8)).save(dbg / f"flat_{name}_{phi}.png")
        print(f"{name} {phi:+d}°: 닮은꼴 배율 {s_:.0f}px/m, 관절 어긋남 평균 {np.linalg.norm(res, axis=1).mean():.1f}px, "
              f"흐름 평균 {np.linalg.norm(flow[cov_all], axis=1).mean():.1f}px", flush=True)

    # ── 부품마다 칠하기 ──
    for on, o in objs.items():
        S = prep["objects"][on]["tex"]
        uvp = np.stack([o["tuv"][..., 0] * S, (1 - o["tuv"][..., 1]) * S], -1)
        attr = np.concatenate([o["P"][o["tv"]], o["N"][o["tv"]]], -1).astype(np.float32)
        img, cov, _ = raster(uvp, attr, S, S)
        P = img[cov][:, :3].astype(np.float64)
        N = img[cov][:, 3:]
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        # 머리는 거의 한 방향 그림만 (여러 그림을 섞으면 눈·입이 겹쳐 보임)
        zneck = J3["shoulder_l"][2] + 0.55 * (J3["eye_l"][2] - J3["shoulder_l"][2])
        is_head = P[:, 2] > zneck
        powv = np.where(is_head, POW_HEAD, POW)
        #   머리는 면 방향 대신 '머리 가운데에서 본 방향'으로 그림을 고름 (코·볼 굴곡에 따라 그림이 바뀌지 않게)
        ec = (J3["eye_l"] + J3["eye_r"]) / 2
        hc = ec + np.array([0, EAR_BACK, 0]) * KH
        Dh = (P - hc) * np.array([1, 1, 0.35])
        Dh /= np.linalg.norm(Dh, axis=1, keepdims=True) + 1e-9
        Nsel = np.where(is_head[:, None], Dh, N)
        az_ = np.degrees(np.arccos(np.clip(-Dh[:, 1], -1, 1)))       # 머리 가운데에서 본 정면과의 각도
        cs, ws, cols, angs, sks = [], [], [], [], []
        for v in VD:
            q = v["to_img"](P)
            xi, yi = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
            inb = (xi >= 0) & (yi >= 0) & (xi < v["W"]) & (yi < v["H"])
            xi_, yi_ = np.clip(xi, 0, v["W"] - 1), np.clip(yi, 0, v["H"] - 1)
            d = P @ v["vdir"]
            vis = inb & (d <= v["zbuf"][yi_, xi_] + EPS)
            f = v["flow"][yi_, xi_]
            qx, qy = q[:, 0] + f[:, 0], q[:, 1] + f[:, 1]
            qh = v["to_head"](P)                          # 머리는 머리 배율 맞춘 자리에서 색을 가져옴 (목에서 3cm 에 걸쳐 바뀜)
            hw = np.clip((P[:, 2] - zneck) / (0.03 * KH), 0, 1)
            qx, qy = qx * (1 - hw) + qh[:, 0] * hw, qy * (1 - hw) + qh[:, 1] * hw
            edge = np.clip(v["inside"][np.clip(np.round(qy).astype(int), 0, v["H"] - 1),
                                       np.clip(np.round(qx).astype(int), 0, v["W"] - 1)] / 8.0 - 0.25, 0.0, 1.0)
            # ↑ 그림 바깥·테두리 2px 안은 무게 0 (3D 귀·턱이 그림보다 튀어나온 곳에 옅은 테두리 색이 묻지 않게 → 다른 방향 그림이나 가까운 피부색으로)
            col_ = np.stack([map_coordinates(v["img"][..., c], [qy, qx], order=1, mode="nearest") for c in range(3)], -1)
            c_ = np.abs(Nsel @ v["vdir"]) * vis
            L_ = LABEL.get(on, 0)
            if L_:                                        # 부위 맞춤: 피부색은 피부에만, 초록은 재킷에만, 검정은 머리·바지에만
                ls = v["lab"][np.clip(np.round(qy).astype(int), 0, v["H"] - 1), np.clip(np.round(qx).astype(int), 0, v["W"] - 1)]
                ok = (ls == 0) | (ls == L_) | is_head        # 머리는 그림 색 그대로
                sks.append(ls == 1)
                if on == "body":
                    #   얼굴 옆 피부(정면에서 45° 바깥, 눈썹 아래)엔 어두운 색(구레나룻·헤드셋 띠·머리 테두리)을 안 받음:
                    #   그림체는 귀가 앞에 있고 얼굴이 좁아 3D 에선 뺨·관자놀이에 얼룩이 됨 → 둘레 피부색으로 고르게 메움
                    lum_ = col_ @ np.array([0.3, 0.59, 0.11])
                    side_face = is_head & (az_ > 45) & (az_ < 140) & (P[:, 2] < ec[2] + 0.07 * KH)   # 머리선(3D 머리카락)까지
                    #   그림 마이크(입꼬리 옆 동그라미·줄)도 빼고 3D 마이크를 씀 (어느 방향에서도 이어져 보이게)
                    mic_zone = is_head & (az_ > 24) & (az_ < 140) & (P[:, 2] < ec[2] - 0.04 * KH) & (P[:, 0] > 0)   # 마이크는 왼쪽(+x)에만
                    ok = ok & ~(side_face & (lum_ < 0.42)) & ~(mic_zone & (lum_ < 0.45))
                    #   얼굴 옆에선 그림 피부 테두리 가까이(10px 안)는 덜 믿음: 얼굴 윤곽선이 뺨에 가는 줄로 남지 않게
                    dsk = v["in_skin"][np.clip(np.round(qy).astype(int), 0, v["H"] - 1), np.clip(np.round(qx).astype(int), 0, v["W"] - 1)]
                    c_ = c_ * np.where(is_head & (az_ > 35) & (P[:, 2] < ec[2] + 0.03 * KH) & (dsk > 0),
                                       np.clip(dsk / 10.0 - 0.2, 0, 1), 1.0)
                c_ = c_ * ok
            if v["name"] == "three_quarter":              # 머리엔 3/4 그림을 안 씀 (앞 그림과 눈·코 자리가 달라 겹침)
                c_ = np.where(is_head, 0.0, c_)
            cs.append(c_)
            #   머리: 정해진 각도 구간으로 나눔 (앞 그림 ±57°, 옆 57~127°, 뒤 그 너머, 경계 ±6° 섞기)
            th = np.degrees(np.arccos(np.clip(-(Dh @ v["vdir"]), -1, 1)))
            angs.append(np.clip((HEAD_SPAN.get(v["name"], 0) - th) / 30.0 + 0.5, 0, 1) * (c_ > 0))   # 경계 30° 에 걸쳐 섞음 (그림마다 피부 톤이 조금 달라 이음매가 줄로 보이지 않게)        # 양면 (두께 준 옷·머리는 면 방향이 뒤집혀 있음; 가려짐은 깊이로 거름)
            ws.append(edge)
            cols.append(col_)
        cs = np.array(cs)
        cmax = cs.max(0)
        wv = (cs / (cmax + 1e-9)) ** powv * np.array(ws) * (cs > 0.02)   # 가장 정면인 그림 기준 상대 무게
        wh = np.array(angs) * np.array(ws)
        use_ang = is_head & (wh.sum(0) > 1e-3)
        wv = np.where(use_ang[None], wh, wv)
        wsum = wv.sum(0)
        acc = (wv[..., None] * np.array(cols)).sum(0)
        seen = wsum > 1e-3
        col = np.zeros((len(P), 3))
        col[seen] = acc[seen] / wsum[seen, None]
        alpha = None
        if on == "hair" and sks:
            #   머리카락 껍질은 3D 두피 전체를 덮어 뺨·관자놀이까지 내려옴 → 그림에서 피부인 곳은 투명 (아래 몸 피부가 보이게)
            skf = (wv * np.array(sks)).sum(0) / (wsum + 1e-9)
            skf[~seen] = np.nan
            if (~seen).any():
                _, idx = cKDTree(P[seen]).query(P[~seen], k=1)
                skf[~seen] = skf[seen][idx]
            #   옆·뒤(정면에서 50° 바깥)는 그림 대신 3D 기준 머리선: 귀 윗선 위와 귀 뒤는 머리카락, 귀 앞 아래만 피부
            #   (그림체 귀가 앞쪽이라 그림 판정을 따르면 옆머리가 귀 위에서 잘려 보임)
            ear_r = np.hypot(P[:, 1] - hc[1], P[:, 2] - (ec[2] - 0.019 * KH))       # 귀 둘레(옆에서 본 거리)는 비움
            geo = (((P[:, 2] < ec[2] + 0.012 * KH) & (P[:, 1] < hc[1] - 0.004 * KH)) | (ear_r < 0.032 * KH)).astype(np.float64)
            gm = np.clip((az_ - 45) / 10.0, 0, 1)
            draw_skin = skf.copy()
            skf = skf * (1 - gm) + geo * gm
            _, nb = cKDTree(P).query(P, k=16)              # 경계를 둥글게 (톱니·얼룩 방지)
            for _ in range(6):
                skf = skf[nb].mean(1)
            alpha = (skf < 0.5).astype(np.float64)
            #   새로 머리카락이 된 곳(그림에선 피부)은 머리카락 색으로
            hair_tone = np.median(col[seen & (draw_skin < 0.1)], 0)
            fix = (alpha > 0.5) & (draw_skin > 0.3)
            col[fix] = hair_tone
        if on == "body":
            #   머리 옆(정면에서 35° 바깥)은 그림 대신 고른 피부색: 옆 그림의 옆얼굴 윤곽(코·입선)이
            #   3D 뺨에 겹친 줄로 남고, 그림 얼굴이 3D 보다 좁아 앞 그림 테두리가 번짐 → 피부색 + 3D 음영으로 둥글게.
            lum = col @ np.array([0.3, 0.59, 0.11])
            skin = seen & is_head & (az_ < 30) & (col[:, 0] > 0.5) & (col[:, 0] > col[:, 1]) & (col[:, 1] > col[:, 2]) \
                & (col[:, 0] - col[:, 2] > 0.12) & (lum > 0.55)
            tone = np.median(col[skin], 0) if skin.sum() > 50 else col[seen & is_head].mean(0)
            #   머리 위쪽도 옆면은 피부색: 머리카락이 있는 곳은 머리카락 껍질이 덮고, 투명한 곳(그림의 피부)만 이 색이 보임.
            #   귀도 피부색 (그림의 귀는 헤드셋이 겹쳐 어두운 얼룩이 됨 → 3D 귀 모양과 음영, 3D 헤드셋으로)
            #   (2026-12-19) 앞얼굴도 고른 피부색, 눈·눈썹·코·입은 아래에서 정면 그림 오린 것을 따로 붙임
            #   (그림 네 장이 서로 딱 맞지 않아 얼굴을 그림째 입히면 어느 각도에선가 겹침·이음매가 생김)
            t = (az_ < 150).astype(np.float64)
            #   목 옆도 같은 색 (머리/목 경계에서 턱 밑에 가로줄이 생기지 않게), 옷깃 쪽으로 4cm 에 걸쳐 그림 색으로 돌아감
            neck_w = np.clip((P[:, 2] - (zneck - 0.04 * KH)) / (0.04 * KH), 0, 1)
            t = np.where(is_head, t, t * neck_w)
            col = col * (1 - t[:, None]) + tone * t[:, None]
            seen = seen | (t > 0.5)
            #   이목구비 붙이기: 그림 두 눈동자 ↔ 3D 두 눈 (배율 = 눈 사이 거리), 앞에서 똑바로 비춤 → 어느 각도에서도 한 벌
            rgba, el, er, tone_d = FEAT
            sF = np.linalg.norm(er - el) / abs(J3["eye_l"][0] - J3["eye_r"][0])
            cF = (el + er) / 2
            fx = cF[0] + sF * (P[:, 0] - (J3["eye_l"][0] + J3["eye_r"][0]) / 2)
            fy = cF[1] - sF * (P[:, 2] - ec[2])
            front = (is_head & (az_ < 75) & (P[:, 1] < hc[1])).astype(np.float64)
            fa = np.stack([map_coordinates(rgba[..., c], [fy, fx], order=1, mode="constant", cval=0.0)
                           for c in range(4)], -1)
            fa[:, 3] *= front
            #   그림 피부와 3D 피부색 차이만큼 옮겨 가장자리가 튀지 않게
            frgb = np.clip(fa[:, :3] + (tone - tone_d), 0, 1)
            col = col * (1 - fa[:, 3:4]) + frgb * fa[:, 3:4]
            #   볼 홍조: 눈 아래 바깥쪽에 옅은 분홍 (그림처럼)
            for sx in (1, -1):
                bc = np.array([sx * abs(J3["eye_l"][0]) * 1.15, 0, ec[2] - 0.028 * KH])
                r2 = ((P[:, 0] - bc[0]) / (0.016 * KH)) ** 2 + ((P[:, 2] - bc[2]) / (0.010 * KH)) ** 2
                ba = 0.28 * np.exp(-r2) * front
                col = col * (1 - ba[:, None]) + np.array([0.94, 0.52, 0.52]) * ba[:, None]
            print(f"  이목구비 붙임: 배율 {sF:.0f}px/m, 붙은 점 {(fa[:, 3] > 0.5).sum()}", flush=True)
            print(f"  얼굴 옆 피부색 {np.round(tone * 255).astype(int)}", flush=True)
        if (~seen).any() and seen.any():               # 안 보인 곳: 가장 가까운 칠한 점에서 시작해 이웃끼리 고르게 퍼뜨림 (얼룩 방지)
            _, idx = cKDTree(P[seen]).query(P[~seen], k=1)
            col[~seen] = col[seen][idx]
            un = np.where(~seen)[0]
            if len(un) < 400000:
                _, nb = cKDTree(P).query(P[un], k=9)
                for _ in range(40):
                    col[un] = col[nb].mean(1)
        elif not seen.any():
            col[:] = o["tcol"].mean(0)
        if alpha is not None:
            col = np.concatenate([col, alpha[:, None]], 1)
            print(f"  머리카락 투명 {100 * (1 - alpha.mean()):.0f}%", flush=True)
        tex = np.zeros((S, S, col.shape[1]), np.float32)
        tex[cov] = col
        _, ind = distance_transform_edt(~cov, return_indices=True)  # 섬 바깥 여백도 채움 (이음새 방지)
        tex = tex[ind[0], ind[1]]
        Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(data / f"{on}.png")
        print(f"칠함 {on}: {S}px, 보인 곳 {seen.mean() * 100:.0f}%", flush=True)


if __name__ == "__main__":
    main()
