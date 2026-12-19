"""이어진 메시 리그: 캐릭터 한 장을 삼각형 그물로 덮고 뼈 무게대로 부드럽게 휜다 (Spine·Live2D식 가중 메시).

부위를 따로 잘라 돌리는 cutout_rig와 달리 몸통·엉덩이·다리·머리가 **한 장**이라
관절에서 갈라지거나 엉덩이가 떨어져 보이지 않는다. 팔은 몸통 위에 겹치므로 따로 한 장씩.

mesh.json (tools/motion_engine/rigbuild.py가 만듦):
  joints  : 시트 좌표의 관절 (pelvis·chest·neck·head·shoulder_l·…·toe_r)
  layers  : [{"image", "labels", "bones", "shade"}]  labels = 픽셀마다 bones 안의 번호(255 = 없음)

그리는 순서는 삼각형마다 3D 깊이(bone_depth)로 정한다 (먼 다리 → 몸 → 가까운 다리, 팔은 몸통보다 뒤면 뒤).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
import skia
from PIL import Image

BONES = ["torso", "chest", "head", "thigh_l", "shin_l", "thigh_r", "shin_r",
         "upper_arm_l", "forearm_l", "upper_arm_r", "forearm_r", "foot_l", "foot_r"]
BI = {b: i for i, b in enumerate(BONES)}
# 뼈: (시작 관절, 끝 관절, 부모 뼈, 부모에 붙는 관절)
BONE_DEF = {
    "torso": ("pelvis", "chest", None, None),          # 아랫몸통(골반~허리), 방향은 골반→가슴
    "chest": ("waist", "chest", "torso", "waist"),      # 윗몸통(허리~가슴): 허리에서 휨
    "head": ("neck", "head", "chest", "neck"),
    "thigh_l": ("hip_l", "knee_l", "torso", "hip_l"), "shin_l": ("knee_l", "ankle_l", "thigh_l", "knee_l"),
    "thigh_r": ("hip_r", "knee_r", "torso", "hip_r"), "shin_r": ("knee_r", "ankle_r", "thigh_r", "knee_r"),
    "upper_arm_l": ("shoulder_l", "elbow_l", "chest", "shoulder_l"),
    "forearm_l": ("elbow_l", "wrist_l", "upper_arm_l", "elbow_l"),
    "upper_arm_r": ("shoulder_r", "elbow_r", "chest", "shoulder_r"),
    "forearm_r": ("elbow_r", "wrist_r", "upper_arm_r", "elbow_r"),
    # 발: 방향은 뒤꿈치→발끝(발바닥 선), 도는 중심은 발목
    "foot_l": ("heel_l", "toe_l", "shin_l", "ankle_l"), "foot_r": ("heel_r", "toe_r", "shin_r", "ankle_r"),
}
ORDER = ["torso", "chest", "head", "thigh_l", "thigh_r", "upper_arm_l", "upper_arm_r",
         "shin_l", "shin_r", "forearm_l", "forearm_r", "foot_l", "foot_r"]
# 픽셀 라벨(뼈)마다 함께 따라갈 수 있는 뼈와 그 몫 (1 = 경계에서 반반)
NEIGHBORS = {
    "torso": {"chest": 1.0, "thigh_l": 0.55, "thigh_r": 0.55},
    "chest": {"torso": 1.0, "head": 0.35},
    "head": {"chest": 1.0},
    "thigh_l": {"torso": 1.0, "shin_l": 1.0}, "thigh_r": {"torso": 1.0, "shin_r": 1.0},
    "shin_l": {"thigh_l": 1.0, "foot_l": 1.0}, "shin_r": {"thigh_r": 1.0, "foot_r": 1.0},
    "foot_l": {"shin_l": 1.0}, "foot_r": {"shin_r": 1.0},
    "upper_arm_l": {"forearm_l": 1.0}, "upper_arm_r": {"forearm_r": 1.0},
    "forearm_l": {"upper_arm_l": 1.0}, "forearm_r": {"upper_arm_r": 1.0},
}
SIDE = lambda b: b[-1] if b.endswith(("_l", "_r")) else None


def _swap(name: str) -> str:
    if name.endswith("_l"):
        return name[:-2] + "_r"
    if name.endswith("_r"):
        return name[:-2] + "_l"
    return name


def _smooth(t):
    t = np.clip((t + 1) / 2, 0, 1)
    return t * t * (3 - 2 * t)


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def _wrap_rad(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def class_masks(im: np.ndarray):
    """RGBA uint8 → (피부, 초록 재킷, 검정 머리·바지) 마스크."""
    a = im[..., 3] > 128
    c = im[..., :3].astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    lum = c @ np.array([0.3, 0.59, 0.11], np.float32)
    return (a & (r > 0.5) & (r > g) & (g > b) & (r - b > 0.12),
            a & (g - r > 0.05) & (g > b),
            a & (lum < 0.22))


def class_medians(im: np.ndarray):
    return [np.median(im[m][:, :3].astype(np.float32), 0) if m.sum() > 200 else None for m in class_masks(im)]


class MeshRig:
    def __init__(self, view_dir, canvas_size=(1080, 1920), mirror=False, grid=8, color_ref=None):
        view_dir = Path(view_dir)
        cfg = json.loads((view_dir / "mesh.json").read_text(encoding="utf-8"))
        self.cfg = cfg
        W0, H0 = cfg["size"]
        self.W0, self.H0 = W0, H0
        Wc, Hc = canvas_size
        self.canvas_size = canvas_size
        self.scale = Hc * cfg.get("height_ratio", 0.62) / cfg["design_height"]
        self.mirror = mirror
        J = {k: np.array(v, float) for k, v in cfg["joints"].items()}
        rad = dict(cfg.get("joint_radius", {}))
        if mirror:
            J = {_swap(k): np.array([W0 - v[0], v[1]]) for k, v in J.items()}
            rad = {_swap(k): v for k, v in rad.items()}
        J["waist"] = J["pelvis"] + 0.45 * (J["chest"] - J["pelvis"])
        self.J = J
        self.rad = rad
        # 쉬는 자세(시트) 뼈 각도
        self.rest = {}
        for b, (a, e, _, _) in BONE_DEF.items():
            v = J[e] - J[a]
            self.rest[b] = math.degrees(math.atan2(v[1], v[0]))
        hv = J["head"] - J["neck"]
        self.head_rest_tilt = _wrap(math.degrees(math.atan2(hv[1], hv[0])) + 90)
        self.torso_px = float(np.linalg.norm(J["neck"] - J["pelvis"])) * self.scale

        own_ref = None
        if color_ref is not None and (view_dir / "mesh_body.png").exists():
            own_ref = class_medians(np.array(Image.open(view_dir / "mesh_body.png").convert("RGBA")))
        # 층 이미지 → 한 장의 아틀라스(세로로 쌓음)
        imgs, labs, keys = [], [], {}
        for L in cfg["layers"]:
            if L["image"] not in keys:
                im = np.array(Image.open(view_dir / L["image"]).convert("RGBA"))
                lb = np.array(Image.open(view_dir / L["labels"]))
                if mirror:
                    im, lb = im[:, ::-1].copy(), lb[:, ::-1].copy()
                if color_ref is not None:               # 방향마다 피부·재킷·검정 색을 기준(정면) 그림에 맞춤 → 돌 때 색이 툭 바뀌지 않게
                    #   옮길 양은 이 방향 몸 그림 한 장에서 재고 팔 그림에도 똑같이 (팔만 따로 재면 팔이 어두워짐)
                    own = own_ref if own_ref is not None else class_medians(im)
                    out = im[..., :3].astype(np.float32)
                    for m, mo, mr in zip(class_masks(im), own, color_ref):
                        if mo is None or mr is None:
                            continue
                        soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
                        out = out + soft * (mr - mo)[None, None, :]
                    im[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
                # 투명한 픽셀의 색을 이웃 그림 색으로 (선형 보간 때 흰 테두리·줄이 비치지 않게)
                a = im[..., 3:4].astype(np.float32) / 255
                pm = cv2.GaussianBlur(im[..., :3].astype(np.float32) * a, (0, 0), 4)
                pa = cv2.GaussianBlur(a, (0, 0), 4)[..., None]
                fillc = pm / np.maximum(pa, 1e-4)
                im[..., :3] = np.where(a < 0.6, np.clip(fillc, 0, 255), im[..., :3]).astype(np.uint8)
                keys[L["image"]] = len(imgs)
                imgs.append(im)
                labs.append(lb)
        atlas = np.concatenate(imgs, 0)
        self.atlas = skia.Image.fromarray(np.ascontiguousarray(atlas), colorType=skia.kRGBA_8888_ColorType,
                                          alphaType=skia.kUnpremul_AlphaType)
        self.paint = skia.Paint(Shader=self.atlas.makeShader(skia.SamplingOptions(skia.FilterMode.kLinear)),
                                AntiAlias=True)

        V, UV, Wt, T, SH, ARM, SOLE = [], [], [], [], [], [], []
        off = 0
        for L in cfg["layers"]:
            k = keys[L["image"]]
            img, lab = imgs[k], labs[k]
            bones = [(_swap(b) if mirror else b) for b in L["bones"]]
            lab, bones = self._split_feet(lab, bones)
            lab, bones = self._split_chest(lab, bones)
            v, uv, w, t, sole = self._build_layer(img, lab, bones, k * H0, grid)
            V.append(v); UV.append(uv); Wt.append(w); T.append(t + off)
            SH.append(np.full(len(v), float(L.get("shade", 1.0))))
            ARM.append(np.full(len(v), L["name"].startswith("arm")))
            SOLE.append(sole)
            off += len(v)
        self.V = np.concatenate(V).astype(np.float64)
        self.UV = np.concatenate(UV)
        self.Wt = np.concatenate(Wt)
        self.T = np.concatenate(T).astype(np.int64)
        self.is_arm = np.concatenate(ARM)
        self.sole_side = np.concatenate(SOLE)
        self.sole = self.sole_side != ""
        shade = np.concatenate(SH)
        self.colors = [skia.Color4f(float(s), float(s), float(s), 1.0).toColor() for s in shade]
        self.has_shade = bool((shade < 1).any())
        self.texs = [skia.Point(float(x), float(y)) for x, y in self.UV]
        self.root = "torso"

    def _split_chest(self, lab, bones):
        """몸통 라벨 중 허리 위 = 윗몸통(chest). 무게는 _build_layer에서 허리 둘레로 넓게 섞음."""
        if "torso" not in bones:
            return lab, bones
        lab = lab.copy()
        bones = list(bones)
        i = bones.index("torso")
        H, W = lab.shape
        yy, xx = np.mgrid[0:H, 0:W]
        pv, ch = self.J["pelvis"], self.J["chest"]
        u = ch - pv
        t = ((xx - pv[0]) * u[0] + (yy - pv[1]) * u[1]) / (float(u @ u) + 1e-9)
        m = (lab == i) & (t > 0.45)
        if m.sum() > 30:
            bones.append("chest")
            lab[m] = len(bones) - 1
        return lab, bones

    def _split_feet(self, lab, bones):
        """정강이 라벨 중 발목 아래(정강이 방향으로 발목을 지난 부분) = 발. 발목에서 꺾이게."""
        lab = lab.copy()
        bones = list(bones)
        H, W = lab.shape
        yy, xx = np.mgrid[0:H, 0:W]
        for i, b in enumerate(list(bones)):
            if not b.startswith("shin"):
                continue
            s_ = b[-1]
            kn, an = self.J[f"knee_{s_}"], self.J[f"ankle_{s_}"]
            u = an - kn
            L2 = float(u @ u) + 1e-9
            t = ((xx - kn[0]) * u[0] + (yy - kn[1]) * u[1]) / L2
            m = (lab == i) & (t > 1.0)
            if m.sum() < 30:
                continue
            bones.append(f"foot_{s_}")
            lab[m] = len(bones) - 1
        return lab, bones

    # ── 그물 만들기 ─────────────────────────────────────────
    def _build_layer(self, img, lab, bones, v_off, g):
        H, W = lab.shape
        alpha = img[..., 3]
        xs = np.arange(0, W + g, g, dtype=float)
        ys = np.arange(0, H + g, g, dtype=float)
        xs[-1] = min(xs[-1], W - 1)
        ys[-1] = min(ys[-1], H - 1)
        nx, ny = len(xs), len(ys)
        # 칸 안에 그림이 조금이라도 있으면 그 칸을 쓴다
        occ = cv2.dilate((alpha > 6).astype(np.uint8), np.ones((g + 3, g + 3), np.uint8))
        gx, gy = np.meshgrid(xs, ys)
        P = np.stack([gx.ravel(), gy.ravel()], 1)
        # 점마다 라벨 = 가장 가까운 라벨 픽셀
        has = lab != 255
        _, near = cv2.distanceTransformWithLabels((~has).astype(np.uint8), cv2.DIST_L2, 5,
                                                  labelType=cv2.DIST_LABEL_PIXEL)
        yy_, xx_ = np.where(has)
        idmap = np.zeros(near.max() + 1, np.int64)
        idmap[near[yy_, xx_]] = np.arange(len(yy_))
        pi = np.clip(P.round().astype(int), 0, [W - 1, H - 1])
        nid = idmap[near[pi[:, 1], pi[:, 0]]]
        vlab = lab[yy_[nid], xx_[nid]]
        vbone = np.array([bones[i] for i in vlab])
        # 무게: 라벨 지도를 관절 굵기만큼 흐려서 이웃 뼈 몫을 정함
        blur = {}
        for i, b in enumerate(bones):
            sig = max(6.0, 0.55 * self.rad.get(b, 30.0))
            blur[b] = cv2.GaussianBlur((lab == i).astype(np.float32), (0, 0), sig)
        Wt = np.zeros((len(P), len(BONES)))
        bx = {b: blur[b][pi[:, 1], pi[:, 0]] for b in bones}
        for j in range(len(P)):
            b = vbone[j]
            Wt[j, BI[b]] = max(bx[b][j], 1e-3)
            for nb, k in NEIGHBORS.get(b, {}).items():
                if nb in bx:
                    Wt[j, BI[nb]] = k * bx[nb][j]
        # 팔 층: 어깨 위쪽은 몸통을 따라감 (어깨가 몸에서 떨어지지 않게)
        for s in "lr":
            ua = f"upper_arm_{s}"
            if ua in bones:
                a, e = self.J[f"shoulder_{s}"], self.J[f"elbow_{s}"]
                u = (e - a) / (np.linalg.norm(e - a) + 1e-9)
                t = (P - a) @ u
                r = max(10.0, self.rad.get(ua, 30.0))
                wt = 1 - _smooth(t / r)
                sel = np.isin(vbone, [ua])
                Wt[sel, BI["chest"]] = wt[sel] * Wt[sel, BI[ua]] * 1.0
        # 허리: 아랫몸통·윗몸통 무게를 허리 둘레(몸통 길이의 ±25%)로 부드럽게 나눔 → 막대처럼 꺾이지 않고 휨
        if "chest" in bones:
            pv, ch = self.J["pelvis"], self.J["chest"]
            u = ch - pv
            tt = ((P - pv) @ u) / (float(u @ u) + 1e-9)
            wc = _smooth((tt - 0.45) / 0.25)
            tot = Wt[:, BI["torso"]] + Wt[:, BI["chest"]]
            Wt[:, BI["chest"]] = tot * wc
            Wt[:, BI["torso"]] = tot * (1 - wc)
        Wt /= Wt.sum(1, keepdims=True)
        # 삼각형 (칸마다 둘), 그림 없는 칸·서로 다른 다리를 잇는 칸은 버림
        tris = []
        for j in range(ny - 1):
            for i in range(nx - 1):
                cx, cy = int((xs[i] + xs[i + 1]) / 2), int((ys[j] + ys[j + 1]) / 2)
                if not occ[min(cy, H - 1), min(cx, W - 1)]:
                    continue
                a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
                sides = {SIDE(vbone[q]) for q in (a, b, c, d)} - {None}
                lim = {vbone[q] for q in (a, b, c, d)}
                if len(sides) > 1 and not (lim & {"torso", "chest"}):
                    continue
                tris += [(a, b, c), (b, d, c)]
        tris = np.array(tris, np.int64).reshape(-1, 3)
        used = np.unique(tris)
        remap = -np.ones(len(P), np.int64)
        remap[used] = np.arange(len(used))
        P2, W2 = P[used], Wt[used]
        uv = P2 + [0, v_off]
        # 발바닥 점: 발(없으면 정강이) 라벨 중 아래쪽 끝
        vb2 = vbone[used]
        sole = np.zeros(len(used), bool)
        has_foot = {b[-1] for b in set(vb2) if b.startswith("foot")}
        for b in set(vb2):
            if b.startswith("foot") or (b.startswith("shin") and b[-1] not in has_foot):
                m = vb2 == b
                ymax = P2[m, 1].max()
                sole |= m & (P2[:, 1] > ymax - 2.5 * g)
        side = np.array([SIDE(b) or "" for b in vb2])
        sole = np.where(sole, side, "")
        return P2, uv, W2, remap[tris], sole

    # ── 자세 → 뼈 변환 ─────────────────────────────────────
    def _deltas(self, pose):
        """뼈마다 쉬는 자세 대비 화면 회전(도)과 원근 줄임 비율."""
        angs = pose.get("angles") or {}
        st = pose.get("stretch") or {}
        delta, scl = {}, {}
        for b in ORDER:
            a, e, par, att = BONE_DEF[b]
            ang = angs.get(b)
            if b == "head":
                rel = angs.get("head_rel")
                if rel is not None:                      # 몸통을 따라가고 고개 움직임만 더함
                    d = delta["chest"] + rel
                else:
                    d = (ang - self.head_rest_tilt) if ang is not None else delta["chest"]
            elif b == "chest":                           # 허리 휨: 윗몸통 +반, 아랫몸통 -반 (골반→어깨 방향은 그대로)
                d = delta["torso"] + float(pose.get("bend") or 0.0)
            else:
                d = (ang - self.rest[b]) if ang is not None else (delta[par] if par else 0.0)
                if b.startswith("foot") and ang is not None:
                    # 발이 카메라 쪽을 향해 짧게 보이면 각도를 믿기 어렵다 → 정강이를 따라감
                    vis = st.get(b)
                    w = 1.0 if vis is None else float(np.clip((vis - 0.45) / 0.3, 0, 1))
                    d = delta[par] + w * _wrap(d - delta[par])
            if b == "torso" and pose.get("bend"):
                d -= 0.5 * float(pose["bend"])
            delta[b] = d
            sv = st.get(b)
            scl[b] = 1.0 if (sv is None or b == "head" or b.startswith("foot")) else max(0.35, min(1.0, float(sv)))
        return delta, scl

    def _build(self, root_w, delta, scl):
        A, t = {}, {}
        for b in ORDER:
            a, e, par, att = BONE_DEF[b]
            r = math.radians(delta[b])
            R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
            v = self.J[e] - self.J[a]
            u = v / (np.linalg.norm(v) + 1e-9)
            S = np.eye(2) + (scl[b] - 1) * np.outer(u, u)       # 뼈 방향으로만 줄임 (원근)
            M = self.scale * R @ S
            start_w = root_w if par is None else A[par] @ self.J[att] + t[par]
            A[b] = M
            t[b] = start_w - M @ self.J[att if att else a]      # 부모에 붙는 관절이 도는 중심
        return A, t

    def _transforms(self, pose):
        Wc, Hc = self.canvas_size
        ax, ay = self.cfg.get("root_anchor", [0.5, 0.62])
        rdx, rdy = pose.get("root", (0, 0))
        rdx = max(-2.0, min(2.0, rdx))
        rdy = max(-1.5, min(1.5, rdy))
        root_w = np.array([ax * Wc + rdx * self.torso_px, ay * Hc + rdy * self.torso_px])
        delta, scl = self._deltas(pose)
        self.ik_done = False
        hh = pose.get("hip_h")
        ground = self.cfg.get("ground")
        if hh is None or ground is None:
            return self._build(root_w, delta, scl)
        self.last_shift = 0.0
        # ── 골반 높이는 원본 3D 그대로(서 있을 때 엉덩이 높이 대비), 디딘 발은 2관절 IK로 바닥에 ──
        gy = ground * Hc - pose.get("lift", 0.0) * self.torso_px
        hip_rest = self.cfg["sole"] - 0.5 * (self.J["hip_l"][1] + self.J["hip_r"][1])
        root_w[1] = gy - float(hh) * hip_rest * self.scale - (0.5 * (self.J["hip_l"][1] + self.J["hip_r"][1]) - self.J["pelvis"][1]) * self.scale
        A, t = self._build(root_w, delta, scl)
        con = pose.get("contact") or {}
        for s_ in "lr":
            if not con.get(s_):
                continue
            th, sh = f"thigh_{s_}", f"shin_{s_}"
            Hp = A["torso"] @ self.J[f"hip_{s_}"] + t["torso"]
            Kp = A[th] @ self.J[f"knee_{s_}"] + t[th]
            Ap = A[sh] @ self.J[f"ankle_{s_}"] + t[sh]
            ank_h = (self.cfg["sole"] - self.J[f"ankle_{s_}"][1]) * self.scale
            # 발이 기울어 있으면 발목 높이도 그만큼 (발 회전 반영): 발바닥 가장 낮은 점이 바닥에 닿게
            fA = A[f"foot_{s_}"] @ self.J[f"ankle_{s_}"] + t[f"foot_{s_}"]
            lows = [A[f"foot_{s_}"] @ self.J[k] + t[f"foot_{s_}"] for k in (f"heel_{s_}", f"toe_{s_}")]
            drop = max(q[1] for q in lows) - fA[1]
            ank_h = max(ank_h * 0.6, drop + 0.25 * ank_h) if drop > 0 else ank_h
            T_ = np.array([Ap[0], gy - ank_h])
            L1, L2 = np.linalg.norm(Kp - Hp), np.linalg.norm(Ap - Kp)
            D = T_ - Hp
            dist = float(np.linalg.norm(D))
            dist_c = min(max(dist, abs(L1 - L2) + 1e-3), L1 + L2 - 1e-3)
            cosk = (L1 * L1 + dist_c * dist_c - L2 * L2) / (2 * L1 * dist_c)
            k_ang = math.acos(max(-1.0, min(1.0, cosk)))
            base = math.atan2(D[1], D[0])
            # 무릎 굽는 쪽은 원래(FK) 무릎과 같은 쪽
            side = np.sign((Ap - Hp)[0] * (Kp - Hp)[1] - (Ap - Hp)[1] * (Kp - Hp)[0]) or 1.0
            th_ang = base + side * k_ang
            K2 = Hp + L1 * np.array([math.cos(th_ang), math.sin(th_ang)])
            sh_ang = math.atan2(T_[1] - K2[1], T_[0] - K2[0])
            cur_th = math.atan2(*(Kp - Hp)[::-1])
            cur_sh = math.atan2(*(Ap - Kp)[::-1])
            delta[th] += math.degrees(_wrap_rad(th_ang - cur_th))
            delta[sh] += math.degrees(_wrap_rad(sh_ang - cur_sh))
            self.ik_done = True
        if self.ik_done:
            A, t = self._build(root_w, delta, scl)
        return A, t

    def render(self, pose, canvas, alpha_out=False):
        A, t = self._transforms(pose)
        Am = np.stack([A[b] for b in BONES])            # (B,2,2)
        tm = np.stack([t[b] for b in BONES])            # (B,2)
        # 선형 블렌드 스키닝
        Vb = np.einsum("bij,nj->nbi", Am, self.V) + tm[None]
        Vw = np.einsum("nb,nbi->ni", self.Wt, Vb)
        # 발 접지
        ground = self.cfg.get("ground")
        if ground is not None and self.sole.any() and pose.get("hip_h") is None:
            torso_px = self.torso_px
            target = ground * self.canvas_size[1] - pose.get("lift", 0.0) * torso_px
            con = pose.get("contact") or {}
            sel = self.sole
            on = [k for k in ("l", "r") if con.get(k)]
            if on:
                m = np.isin(self.sole_side, on)
                if m.any():
                    sel = m
            self.last_shift = target - Vw[sel, 1].max()
            Vw[:, 1] += self.last_shift
        # 그리는 순서: 삼각형 깊이 (멀수록 먼저)
        depth = pose.get("depth") or {}
        if depth and depth.get("torso") is not None:
            zt = depth["torso"]
            dget = lambda b: depth.get(b) if depth.get(b) is not None else (
                depth.get("shin" + b[4:]) if b.startswith("foot") and depth.get("shin" + b[4:]) is not None else zt)
            dv = np.array([dget(b) for b in BONES], float)
            dv = zt + (dv - zt)                          # 몸 기준 상대 깊이
            vd = self.Wt @ dv
            vd = np.where(self.is_arm, vd - 0.05, zt + 0.6 * (vd - zt))
            # 먼 쪽 팔: 어깨 쪽 끝(몸통 무게가 섞인 곳)은 몸 뒤로 → 어깨 덮개가 몸 앞으로 들려 보이지 않음
            wt_t = self.Wt[:, BI["torso"]]
            for s_ in "lr":
                du = depth.get(f"upper_arm_{s_}")
                if du is not None and du > zt + 0.02:
                    ws = self.Wt[:, BI[f"upper_arm_{s_}"]] + self.Wt[:, BI[f"forearm_{s_}"]]
                    sel = self.is_arm & (ws > 0.05)
                    vd = np.where(sel, vd + np.clip(wt_t * 2.5, 0, 1) * 0.2, vd)
            td = vd[self.T].mean(1)
            order = np.argsort(-td, kind="stable")
            tris = self.T[order]
        else:
            tris = self.T
        pts = [skia.Point(float(x), float(y)) for x, y in Vw]
        idx = tris.ravel().tolist()
        verts = skia.Vertices(skia.Vertices.kTriangles_VertexMode, pts, self.texs,
                              self.colors if self.has_shade else None, idx)
        arr = np.array(canvas)                           # RGBA
        surf = skia.Surface(arr)
        with surf as c:
            c.drawVertices(verts, self.paint, skia.BlendMode.kModulate)
        canvas.paste(Image.fromarray(arr), (0, 0))
        return Vw
