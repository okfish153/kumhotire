"""입력 → 표준 3D 동작(Motion3D).

- from_cmu: CMU 모션캡처 ASF/AMC (실측 정답지로도 씀)
- from_mediapipe: MediaPipe 관절(검사기 motion_clean.json 또는 motion_raw.json) + 원본 영상(선택)
    1) 몸 모양: MediaPipe 3D(world, 엉덩이 원점)
    2) 실제 위치: 화면 좌표와 3D 모양이 맞도록 카메라 기준 이동량(T)을 프레임마다 최소제곱으로 구함
    3) 카메라 보정: 영상이 있으면 배경으로 팬·틸트·줌을 추정해 첫 프레임 카메라 기준으로 되돌림
    4) 중력·바닥: 서 있는 프레임의 몸 세로축을 위(+Y)로 세우고 발 높이를 0으로
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import camera as C
from .motion3d import Motion3D, foot_contacts
from .skeleton import J, JOINTS, flex_angles

# ---------------------------------------------------------------- CMU


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
            "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def _euler(vals, order):
    m = np.eye(3)
    for ax, v in zip(order, vals):
        m = _rot(ax, v) @ m
    return m


def _parse_asf(path):
    bones, hier, unit = {}, {}, 0.45
    lines = Path(path).read_text(errors="ignore").splitlines()
    i, sec = 0, None
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith(":"):
            sec = ln.split()[0]
            i += 1
            continue
        p = ln.split()
        if sec == ":units" and p and p[0] == "length":
            unit = float(p[1])
        if sec == ":bonedata" and ln == "begin":
            b = {"dof": []}
            i += 1
            while lines[i].strip() != "end":
                q = lines[i].split()
                if q[0] == "name":
                    b["name"] = q[1]
                elif q[0] == "direction":
                    b["dir"] = np.array(list(map(float, q[1:4])))
                elif q[0] == "length":
                    b["len"] = float(q[1])
                elif q[0] == "axis":
                    b["C"] = _euler(list(map(float, q[1:4])), q[4].lower())
                elif q[0] == "dof":
                    b["dof"] = q[1:]
                i += 1
            bones[b["name"]] = b
        if sec == ":hierarchy" and p and p[0] not in ("begin", "end"):
            hier[p[0]] = p[1:]
        i += 1
    return bones, hier, unit


def _parse_amc(path):
    frames, cur = [], None
    for ln in open(path, errors="ignore"):
        ln = ln.strip()
        if not ln or ln[0] in "#:":
            continue
        p = ln.split()
        if len(p) == 1 and p[0].isdigit():
            cur = {}
            frames.append(cur)
        elif cur is not None:
            cur[p[0]] = list(map(float, p[1:]))
    return frames


def _fk(bones, hier, frame):
    r = frame["root"]
    pos = {"root": np.array(r[0:3])}
    glob = {"root": _euler(r[3:6], "xyz")}

    def walk(parent):
        for ch in hier.get(parent, []):
            b = bones[ch]
            m = np.eye(3)
            for d, v in zip(b["dof"], frame.get(ch, [])):
                m = _rot(d[1], v) @ m
            g = glob[parent] @ (b["C"] @ m @ b["C"].T)
            glob[ch] = g
            pos[ch] = pos[parent] + g @ (b["dir"] * b["len"])
            walk(ch)

    walk("root")
    return pos


def from_cmu(asf: str, amc: str, fps: float = 120.0, start: float = 0.0, end: float | None = None,
             stride: int = 1) -> Motion3D:
    """stride: n프레임마다 하나 (120fps에서 4 → 30fps, 학습 자료 만들 때 빠름)"""
    bones, hier, unit = _parse_asf(asf)
    frames = _parse_amc(amc)
    a = int(start * fps)
    b = len(frames) if end is None else int(end * fps)
    frames = frames[:b][a::stride]
    a, b, fps = 0, len(frames), fps / stride
    scale = (1.0 / unit) * 0.0254          # CMU 길이 단위 → 미터
    P = np.zeros((b - a, len(JOINTS), 3))
    for k, fr in enumerate(frames[a:b]):
        p = {n: v * scale for n, v in _fk(bones, hier, fr).items()}
        pel = p["root"]
        neck = p["lowerneck"]
        m = {
            "pelvis": pel, "spine": p["lowerback"], "chest": p["upperback"], "neck": neck,
            "head": p["upperneck"], "head_top": p["head"],
            "nose": None,   # 아래에서 몸 앞 방향으로 만듦 (CMU에는 얼굴 점이 없음)
            "l_shoulder": p["lclavicle"], "l_elbow": p["lhumerus"], "l_wrist": p["lradius"], "l_hand": p["lhand"],
            "r_shoulder": p["rclavicle"], "r_elbow": p["rhumerus"], "r_wrist": p["rradius"], "r_hand": p["rhand"],
            "l_hip": p["lhipjoint"], "l_knee": p["lfemur"], "l_ankle": p["ltibia"], "l_toe": p["lfoot"],
            "r_hip": p["rhipjoint"], "r_knee": p["rfemur"], "r_ankle": p["rtibia"], "r_toe": p["rfoot"],
        }
        # 뒤꿈치: 발목 바로 아래 (CMU에는 없음). 발 방향 반대로 5cm
        for s in "lr":
            fwd = m[f"{s}_toe"] - m[f"{s}_ankle"]
            fwd[1] = 0
            fwd = fwd / (np.linalg.norm(fwd) + 1e-9)
            m[f"{s}_heel"] = m[f"{s}_ankle"] - fwd * 0.05 + np.array([0, -0.06, 0])
        left = (m["l_hip"] - m["r_hip"]) + (m["l_shoulder"] - m["r_shoulder"])
        up = m["head_top"] - m["neck"]
        fwd = np.cross(left, up)                    # 왼쪽 × 위 = 앞
        fwd /= np.linalg.norm(fwd) + 1e-9
        hc = (m["head"] + m["head_top"]) / 2
        m["nose"] = hc + fwd * 0.1
        for n, v in m.items():
            P[k, J[n]] = v
    P[:, :, 1] -= np.percentile(np.minimum(P[:, J["l_toe"], 1], P[:, J["r_toe"], 1]), 5)
    mo = Motion3D(fps, P, meta={"source": f"CMU {Path(amc).stem}", "window": [start, end],
                                "credit": "The data used in this project was obtained from mocap.cs.cmu.edu. "
                                          "The database was created with funding from NSF EIA-0196217."})
    mo.contacts = foot_contacts(P, fps)
    return mo


# ---------------------------------------------------------------- MediaPipe

MP = dict(nose=0, l_ear=7, r_ear=8, l_sh=11, r_sh=12, l_el=13, r_el=14, l_wr=15, r_wr=16,
          l_pinky=17, r_pinky=18, l_index=19, r_index=20, l_hip=23, r_hip=24, l_kn=25, r_kn=26,
          l_an=27, r_an=28, l_heel=29, r_heel=30, l_toe=31, r_toe=32)


def mp33_to_joints(X: np.ndarray) -> np.ndarray:
    """MediaPipe 33관절 (N,33,D) → 표준 관절 (N,J,D). 몸통 중간·머리 끝은 비율로 만든다."""
    m = lambda k: X[:, MP[k]]
    pel = (m("l_hip") + m("r_hip")) / 2
    neck = (m("l_sh") + m("r_sh")) / 2
    head = (m("l_ear") + m("r_ear")) / 2
    out = np.zeros((X.shape[0], len(JOINTS), X.shape[2]))
    vals = {
        "pelvis": pel, "spine": pel + (neck - pel) * 0.35, "chest": pel + (neck - pel) * 0.75,
        "neck": neck, "head": head, "head_top": head + (head - neck) * 0.55, "nose": m("nose"),
        "l_shoulder": m("l_sh"), "l_elbow": m("l_el"), "l_wrist": m("l_wr"),
        "l_hand": (m("l_index") + m("l_pinky")) / 2,
        "r_shoulder": m("r_sh"), "r_elbow": m("r_el"), "r_wrist": m("r_wr"),
        "r_hand": (m("r_index") + m("r_pinky")) / 2,
        "l_hip": m("l_hip"), "l_knee": m("l_kn"), "l_ankle": m("l_an"), "l_heel": m("l_heel"), "l_toe": m("l_toe"),
        "r_hip": m("r_hip"), "r_knee": m("r_kn"), "r_ankle": m("r_an"), "r_heel": m("r_heel"), "r_toe": m("r_toe"),
    }
    for n, v in vals.items():
        out[:, J[n]] = v
    return out


def _fill_nan(a: np.ndarray) -> np.ndarray:
    """프레임 축으로 NaN을 선형 보간."""
    a = a.copy()
    flat = a.reshape(len(a), -1)
    t = np.arange(len(a))
    for c in range(flat.shape[1]):
        ok = np.isfinite(flat[:, c])
        if ok.any() and not ok.all():
            flat[:, c] = np.interp(t, t[ok], flat[ok, c])
    return flat.reshape(a.shape)


def _smooth(x: np.ndarray, win: int) -> np.ndarray:
    if win <= 1 or len(x) < 3:
        return x
    k = np.hanning(win + 2)[1:-1]
    k /= k.sum()
    pad = win // 2
    xp = np.pad(x, [(pad, pad)] + [(0, 0)] * (x.ndim - 1), mode="edge")
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 0, xp)[:len(x)]


def solve_translation(world: np.ndarray, px: np.ndarray, K: np.ndarray, w=None) -> np.ndarray:
    """카메라 좌표(OpenCV: x 오른쪽, y 아래, z 앞) 3D 모양 world (J,3) + 화면 px (J,2) → 이동량 T (3,)

    u = fx (X+Tx)/(Z+Tz) + cx  →  fx·Tx − (u−cx)·Tz = (u−cx)·Z − fx·X  (y도 같음): 선형 최소제곱
    """
    ok = np.all(np.isfinite(world), 1) & np.all(np.isfinite(px), 1)
    if ok.sum() < 4:
        return np.full(3, np.nan)
    X, Y, Z = world[ok].T
    u = px[ok, 0] - K[0, 2]
    v = px[ok, 1] - K[1, 2]
    f = K[0, 0]
    n = ok.sum()
    A = np.zeros((2 * n, 3))
    b = np.zeros(2 * n)
    A[:n, 0] = f
    A[:n, 2] = -u
    b[:n] = u * Z - f * X
    A[n:, 1] = f
    A[n:, 2] = -v
    b[n:] = v * Z - f * Y
    if w is not None:
        ww = np.concatenate([w[ok], w[ok]])
        A, b = A * ww[:, None], b * ww
    T, *_ = np.linalg.lstsq(A, b, rcond=None)
    return T


def _rot_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1, -1, -1])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


def from_mediapipe(m: dict, video: str | None = None, hfov_deg: float = 66.0,
                   depth_smooth_sec: float = 0.5, camera_track: dict | None = None,
                   refine: bool = False, lifter: str | bool = "auto") -> Motion3D:
    """MediaPipe 결과(dict) → Motion3D.

    lifter: "auto" = 학습 모델(lift/lifter.pt)이 있으면 그걸로 3D 모양을 정함(깊이가 훨씬 정확), False = MediaPipe 3D
    refine: MediaPipe 3D를 뼈 길이로 다듬기 (실험, 벤치마크에서 효과 없음)

    m: 검사기 motion_clean.json (image_px 픽셀, world_m 미터 y아래) 또는 motion_raw.json (image 0~1, world)
    """
    fps, w, h = m["fps"], m["width"], m["height"]
    if "image_px" in m:
        px = np.array([[[np.nan] * 2 if q is None or q[0] is None else q[:2] for q in fr] if fr else
                       [[np.nan] * 2] * 33 for fr in m["image_px"]], dtype=float)
        world = np.array([[[np.nan] * 3 if q is None or q[0] is None else q[:3] for q in fr] if fr else
                          [[np.nan] * 3] * 33 for fr in m["world_m"]], dtype=float)
        vis = np.isfinite(px[..., 0]).astype(float)
    else:
        img = np.array([fr if fr else [[np.nan] * 4] * 33 for fr in m["image"]], dtype=float)
        px = img[..., :2] * [w, h]
        vis = np.nan_to_num(img[..., 3])
        world = np.array([fr if fr else [[np.nan] * 3] * 33 for fr in m["world"]], dtype=float)
    px, world = _fill_nan(px), _fill_nan(world)
    n = len(px)

    K = C.intrinsics(w, h, hfov_deg)
    cam = camera_track
    if cam is None and video:
        cam = C.track_camera(video, px, hfov_deg, max_frames=n)
    fs = np.full(n, K[0, 0])
    if cam is not None:
        m_ = min(n, len(cam["f"]))
        fs[:m_] = cam["f"][:m_]
    use_lift = False
    if lifter:
        from . import lift as LF
        use_lift = LF.available() if lifter == "auto" else True
    if use_lift:                                     # 학습 모델: 2D 시퀀스 → 3D 모양 (표준 25관절)
        px_j, vis_j = mp33_to_joints(px), mp33_to_joints(vis[..., None])[..., 0]
        for k in ("spine", "chest", "head", "head_top", "nose", "l_hand", "r_hand"):  # 정의가 다른 점은 이동량 계산에서 뺌
            vis_j[:, J[k]] = 0
        wj = mp33_to_joints(world)
        torso = float(np.nanmedian(np.linalg.norm(wj[:, J["neck"]] - (wj[:, J["l_hip"]] + wj[:, J["r_hip"]]) / 2, axis=-1)))
        shape, root = LF.lift(px_j, fs, (K[0, 2], K[1, 2]), torso_m=torso if 0.3 < torso < 0.8 else 0.5)
    else:
        px_j, vis_j, shape, root = px, vis, world, None
    T = np.zeros((n, 3))
    for i in range(n if root is None else 0):        # 모델이 엉덩이 깊이를 주면 그대로 씀
        Ki = K.copy()
        Ki[0, 0] = Ki[1, 1] = fs[i]
        T[i] = solve_translation(shape[i], px_j[i], Ki, np.clip(vis_j[i], 0.0 if use_lift else 0.05, 1))
    if root is not None:
        T = root
    T = _fill_nan(T)
    T[:, 2] = _smooth(T[:, 2], max(1, int(depth_smooth_sec * fps)) | 1)  # 깊이는 흔들림이 커서 더 다듬음
    T[:, :2] = _smooth(T[:, :2], 3)
    if root is not None:                             # 화면 위치는 정확하므로 다듬은 깊이로 다시 계산
        T[:, :2] = _smooth(root[:, :2] / root[:, 2:3], 3) * T[:, 2:3]
    Pc = shape + T[:, None, :]                       # 카메라 t 좌표 (OpenCV)
    if refine and not use_lift:                      # 화면 위치 + 뼈 길이로 깊이 다듬기
        from .refine import bone_lengths, refine_depth
        Pc = refine_depth(Pc, px, fs, (K[0, 2], K[1, 2]), vis, bone_lengths(world))
    moving_cam = False
    if cam is not None:
        R = cam["R"][:n]
        Pc = np.einsum("nij,nkj->nki", R, Pc)        # 첫 프레임 카메라 좌표로
        ang = np.array([C.rotation_angles(r) for r in R])
        moving_cam = bool(np.abs(ang).max() > 1.0 or np.ptp(cam["f"][:n]) / cam["f"][0] > 0.02)

    P = Pc if use_lift else mp33_to_joints(Pc)
    P = P * np.array([1, -1, -1])                    # OpenCV → 표준(Y 위, z 카메라 쪽)

    # 중력: 무릎을 편 프레임에서 발목 가운데 → 목 방향을 위로
    flex = flex_angles(P)
    stand = (flex["l_knee"] < 25) & (flex["r_knee"] < 25)
    sel = stand if stand.sum() >= max(3, 0.1 * n) else np.ones(n, bool)
    up = np.median((P[sel, J["neck"]] - (P[sel, J["l_ankle"]] + P[sel, J["r_ankle"]]) / 2), axis=0)
    R_up = _rot_between(up, np.array([0, 1.0, 0]))
    P = P @ R_up.T
    feet = np.minimum.reduce([P[:, J[k], 1] for k in ("l_heel", "r_heel", "l_toe", "r_toe")])
    floor = np.percentile(feet, 5)
    P[:, :, 1] -= floor

    mo = Motion3D(fps, P, meta={
        "source": m.get("source", ""), "from": "mediapipe",
        "camera": {"K": K.round(3).tolist(), "R_up": R_up.round(6).tolist(), "floor": float(floor),
                   "size": [w, h], "hfov_deg": hfov_deg,
                   "tracked": cam is not None, "moving": moving_cam},
        "lifter": "learned" if use_lift else "mediapipe",
    })
    mo.contacts = foot_contacts(P, fps)
    if "contacts" in m and m["contacts"]:   # 검사기의 발 닿음이 있으면 그걸 우선
        c = {k: np.asarray(v, bool) for k, v in m["contacts"].items()}
        names = list(c)
        lk = [k for k in names if k.startswith("왼")]
        rk = [k for k in names if k.startswith("오른")]
        if lk and rk:
            mo.contacts = {"l_foot": np.any([c[k] for k in lk], 0), "r_foot": np.any([c[k] for k in rk], 0)}
    return mo


def load_mediapipe_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
