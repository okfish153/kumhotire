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
from scipy.ndimage import binary_fill_holes, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from motion_engine.rigbuild import figures, sheet_alpha  # noqa: E402

VIEWS = [("front", 0, False), ("three_quarter", 40, False), ("three_quarter", -40, True),
         ("side", 90, False), ("side", -90, True), ("back", 180, False)]
PAIRS = ["shoulder", "elbow", "wrist", "hip", "knee", "ankle"]
POW = 6.0                       # 정면일수록 무게 (클수록 한 방향 그림을 또렷이)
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
    hx = proj((J3["eye_l"] + J3["eye_r"]) / 2)[0]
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

    def to_img(P):
        q = sim(proj(P))
        return q + warp(q.reshape(-1, 2)).reshape(q.shape)
    return to_img, s_, res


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
    _, ind = distance_transform_edt(~m, return_indices=True)
    return img[ind[0], ind[1]]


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
        to_img, s_, res = fit_view(name, right, jd, mj, J3, prep["joints"], H, W)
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
        inside = distance_transform_edt(m)
        VD.append(dict(name=name, phi=phi, to_img=to_img, vdir=vdir, zbuf=zbuf, flow=flow, img=ext, lab=labd,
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
        hc = ec + np.array([0, 0.085, 0])
        Dh = (P - hc) * np.array([1, 1, 0.35])
        Dh /= np.linalg.norm(Dh, axis=1, keepdims=True) + 1e-9
        Nsel = np.where(is_head[:, None], Dh, N)
        cs, ws, cols = [], [], []
        for v in VD:
            q = v["to_img"](P)
            xi, yi = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
            inb = (xi >= 0) & (yi >= 0) & (xi < v["W"]) & (yi < v["H"])
            xi_, yi_ = np.clip(xi, 0, v["W"] - 1), np.clip(yi, 0, v["H"] - 1)
            d = P @ v["vdir"]
            vis = inb & (d <= v["zbuf"][yi_, xi_] + EPS)
            f = v["flow"][yi_, xi_]
            qx, qy = q[:, 0] + f[:, 0], q[:, 1] + f[:, 1]
            edge = np.clip(v["inside"][np.clip(np.round(qy).astype(int), 0, v["H"] - 1),
                                       np.clip(np.round(qx).astype(int), 0, v["W"] - 1)] / 5.0, 0.05, 1.0)
            c_ = np.abs(Nsel @ v["vdir"]) * vis
            L_ = LABEL.get(on, 0)
            if L_:                                        # 부위 맞춤: 피부색은 피부에만, 초록은 재킷에만, 검정은 머리·바지에만
                ls = v["lab"][np.clip(np.round(qy).astype(int), 0, v["H"] - 1), np.clip(np.round(qx).astype(int), 0, v["W"] - 1)]
                c_ = c_ * ((ls == 0) | (ls == L_))
            if v["name"] == "three_quarter":              # 머리엔 3/4 그림을 안 씀 (앞 그림과 눈·코 자리가 달라 겹침)
                c_ = np.where(is_head, 0.0, c_)
            cs.append(c_)        # 양면 (두께 준 옷·머리는 면 방향이 뒤집혀 있음; 가려짐은 깊이로 거름)
            ws.append(edge)
            cols.append(np.stack([map_coordinates(v["img"][..., c], [qy, qx], order=1, mode="nearest")
                                  for c in range(3)], -1))
        cs = np.array(cs)
        cmax = cs.max(0)
        wv = (cs / (cmax + 1e-9)) ** powv * np.array(ws) * (cs > 0.02)   # 가장 정면인 그림 기준 상대 무게
        wsum = wv.sum(0)
        acc = (wv[..., None] * np.array(cols)).sum(0)
        seen = wsum > 1e-3
        col = np.zeros((len(P), 3))
        col[seen] = acc[seen] / wsum[seen, None]
        if (~seen).any() and seen.any():               # 안 보인 곳: 3D 로 가장 가까운 칠한 점
            _, idx = cKDTree(P[seen]).query(P[~seen], k=4)
            col[~seen] = col[seen][idx].mean(1)
        elif not seen.any():
            col[:] = o["tcol"].mean(0)
        tex = np.zeros((S, S, 3), np.float32)
        tex[cov] = col
        _, ind = distance_transform_edt(~cov, return_indices=True)  # 섬 바깥 여백도 채움 (이음새 방지)
        tex = tex[ind[0], ind[1]]
        Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(data / f"{on}.png")
        print(f"칠함 {on}: {S}px, 보인 곳 {seen.mean() * 100:.0f}%", flush=True)


if __name__ == "__main__":
    main()
