"""표준 3D 동작 → BVH (Blender·Unity·Maya 등 3D 캐릭터 리타게팅의 공통 형식).

관절 위치만 있는 데이터에서 관절 회전을 만든다:
  - 몸통·골반·머리: 좌우 축(엉덩이·어깨 선, 코 방향)과 위 축으로 온전한 방향을 정함
  - 팔다리: 뼈 방향 + 팔꿈치·무릎이 굽는 면(경첩 축)으로 비틀림까지 정함.
    다 펴져서 굽는 면이 없을 때는 부모 방향에서 이어받아 비틀림이 튀지 않게 함
쉬는 자세는 T자 (팔 옆으로, 다리 아래로), 인물은 +Z를 봄, 왼쪽 = +X.
read_bvh로 다시 읽어 관절 위치가 복원되는지 시험한다 (test_engine.py).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .motion3d import Motion3D
from .skeleton import J

# BVH에 넣는 관절과 부모, 끝점(End Site)
TREE = [  # (관절, 부모, 끝점 관절 이름 또는 None)
    ("pelvis", None, None), ("spine", "pelvis", None), ("chest", "spine", None),
    ("neck", "chest", None), ("head", "neck", "head_top"),
    ("l_shoulder", "chest", None), ("l_elbow", "l_shoulder", None), ("l_wrist", "l_elbow", "l_hand"),
    ("r_shoulder", "chest", None), ("r_elbow", "r_shoulder", None), ("r_wrist", "r_elbow", "r_hand"),
    ("l_hip", "pelvis", None), ("l_knee", "l_hip", None), ("l_ankle", "l_knee", "l_toe"),
    ("r_hip", "pelvis", None), ("r_knee", "r_hip", None), ("r_ankle", "r_knee", "r_toe"),
]
PARENT = {j: p for j, p, _ in TREE}
CHILDREN = {}
for j, p, _ in TREE:
    if p:
        CHILDREN.setdefault(p, []).append(j)
# 회전이 '향하는' 자식 (이 관절의 회전이 이 뼈의 방향을 정함)
AIM = {"pelvis": "spine", "spine": "chest", "chest": "neck", "neck": "head", "head": "head_top",
       "l_shoulder": "l_elbow", "l_elbow": "l_wrist", "l_wrist": "l_hand",
       "r_shoulder": "r_elbow", "r_elbow": "r_wrist", "r_wrist": "r_hand",
       "l_hip": "l_knee", "l_knee": "l_ankle", "l_ankle": "l_toe",
       "r_hip": "r_knee", "r_knee": "r_ankle", "r_ankle": "r_toe"}
LIMB = {  # 팔다리 사슬: (위 관절, 가운데, 끝) → 경첩 축의 쉬는 방향
    "l_arm": (("l_shoulder", "l_elbow", "l_wrist"), np.array([0, -1.0, 0])),
    "r_arm": (("r_shoulder", "r_elbow", "r_wrist"), np.array([0, 1.0, 0])),
    "l_leg": (("l_hip", "l_knee", "l_ankle"), np.array([1.0, 0, 0])),
    "r_leg": (("r_hip", "r_knee", "r_ankle"), np.array([1.0, 0, 0])),
}
REST_DIR = {"spine": [0, 1, 0], "chest": [0, 1, 0], "neck": [0, 1, 0], "head": [0, 1, 0],
            "head_top": [0, 1, 0],
            "l_elbow": [1, 0, 0], "l_wrist": [1, 0, 0], "l_hand": [1, 0, 0],
            "r_elbow": [-1, 0, 0], "r_wrist": [-1, 0, 0], "r_hand": [-1, 0, 0],
            "l_knee": [0, -1, 0], "l_ankle": [0, -1, 0], "l_toe": [0, -0.35, 1],
            "r_knee": [0, -1, 0], "r_ankle": [0, -1, 0], "r_toe": [0, -0.35, 1]}


def _n(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def _frame(y, x_hint):
    """y축 방향과 x축 힌트 → 회전행렬(열 = x, y, z). 몸통용."""
    y = _n(y)
    x = _n(x_hint - y * np.sum(x_hint * y, -1, keepdims=True))
    z = np.cross(x, y)
    return np.stack([x, y, z], -1)


def _aim_frame(d, n):
    """뼈 방향 d와 경첩 축 n → 회전행렬(열 = d, n', d×n'). 팔다리용."""
    d = _n(d)
    n = _n(n - d * np.sum(n * d, -1, keepdims=True))
    return np.stack([d, n, np.cross(d, n)], -1)


def global_rotations(P: np.ndarray) -> dict:
    """(N,J,3) → {관절: (N,3,3) 세계 회전}. 쉬는 자세(T자)에서는 모두 단위행렬."""
    g = lambda k: P[:, J[k]]
    R = {}
    hip_x = g("l_hip") - g("r_hip")
    sh_x = g("l_shoulder") - g("r_shoulder")
    R["pelvis"] = _frame(g("spine") - g("pelvis"), hip_x)
    R["spine"] = _frame(g("chest") - g("spine"), (hip_x + sh_x) / 2)
    R["chest"] = _frame(g("neck") - g("chest"), sh_x)
    R["neck"] = _frame(g("head") - g("neck"), sh_x)
    fwd = g("nose") - g("head")
    up = g("head_top") - g("head")
    x_head = np.cross(up, fwd)              # 위 × 앞 = 왼쪽(+X)
    R["head"] = _frame(up, x_head)
    for (a, b, c), n0 in LIMB.values():
        u, v = g(b) - g(a), g(c) - g(b)
        n = np.cross(u, v)
        bent = np.linalg.norm(n, axis=-1) > 1e-3 * np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9
        parent_R = R["chest"] if a.endswith("shoulder") else R["pelvis"]
        fallback = np.einsum("nij,j->ni", parent_R, n0)
        n_use = np.where(bent[:, None], n, fallback)
        # 굽는 방향이 쉬는 축과 반대로 튀지 않게: 직전 프레임과 같은 쪽으로
        for i in range(1, len(n_use)):
            if np.dot(n_use[i], n_use[i - 1]) < 0 and not bent[i]:
                n_use[i] = -n_use[i]
        d0a, d0b = np.array(REST_DIR[b], float), np.array(REST_DIR[c], float)
        Fa_rest = _aim_frame(d0a[None], n0[None])[0]
        Fb_rest = _aim_frame(d0b[None], n0[None])[0]
        R[a] = _aim_frame(u, n_use) @ Fa_rest.T
        R[b] = _aim_frame(v, n_use) @ Fb_rest.T
        # 손목·발목: 손끝·발끝 방향, 비틀림은 아래팔·정강이를 따름
        end = AIM[c]
        d0e = np.array(REST_DIR[end], float)
        Fe_rest = _aim_frame(d0e[None], n0[None])[0]
        R[c] = _aim_frame(g(end) - g(c), n_use) @ Fe_rest.T
    return R


def rest_offsets(mo: Motion3D) -> dict:
    """쉬는 자세 오프셋 (부모 기준, 미터). 길이는 데이터 중앙값, 방향은 T자.
    골반→엉덩이, 가슴→어깨는 실제 몸 모양(부모 좌표계 중앙값)을 씀."""
    P = mo.P
    Rg = global_rotations(P)
    off = {}
    L = lambda a, b: float(np.nanmedian(np.linalg.norm(P[:, J[a]] - P[:, J[b]], axis=-1)))
    for j, p, end in TREE:
        if p is None:
            continue
        if j in REST_DIR:
            off[j] = np.array(REST_DIR[j], float) / np.linalg.norm(REST_DIR[j]) * L(j, p)
        else:   # 엉덩이·어깨: 부모 좌표계에서의 중앙값 벡터
            local = np.einsum("nji,nj->ni", Rg[p], P[:, J[j]] - P[:, J[p]])
            off[j] = np.nanmedian(local, axis=0)
        if end:
            off[end] = np.array(REST_DIR[end], float) / np.linalg.norm(REST_DIR[end]) * L(end, j)
    return off


def _euler_zxy(R):
    """R = Rz(a)·Rx(b)·Ry(c) → (a, b, c) 도. BVH 채널 순서 Zrotation Xrotation Yrotation."""
    b = np.arcsin(np.clip(R[..., 2, 1], -1, 1))
    a = np.arctan2(-R[..., 0, 1], R[..., 1, 1])
    c = np.arctan2(-R[..., 2, 0], R[..., 2, 2])
    return np.degrees(np.stack([a, b, c], -1))


def _R_zxy(a, b, c):
    a, b, c = np.radians([a, b, c])
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    Ry = np.array([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]])
    return Rz @ Rx @ Ry


def write_bvh(mo: Motion3D, path: str | Path, scale: float = 100.0) -> Path:
    """scale: 미터 → BVH 단위 (기본 cm, Blender 가져오기 배율 0.01)."""
    P = mo.P
    Rg = global_rotations(P)
    off = rest_offsets(mo)
    lines = ["HIERARCHY"]
    order = []

    def emit(j, depth):
        ind = "  " * depth
        if PARENT[j] is None:
            lines.append(f"ROOT {j}")
            lines.append(ind + "{")
            lines.append(ind + "  OFFSET 0.0 0.0 0.0")
            lines.append(ind + "  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation")
        else:
            o = off[j] * scale
            lines.append(ind + f"JOINT {j}")
            lines.append(ind + "{")
            lines.append(ind + f"  OFFSET {o[0]:.4f} {o[1]:.4f} {o[2]:.4f}")
            lines.append(ind + "  CHANNELS 3 Zrotation Xrotation Yrotation")
        order.append(j)
        for ch in CHILDREN.get(j, []):
            emit(ch, depth + 1)
        end = next((e for jj, _, e in TREE if jj == j), None)
        if end:
            o = off[end] * scale
            lines.append(ind + "  End Site")
            lines.append(ind + "  {")
            lines.append(ind + f"    OFFSET {o[0]:.4f} {o[1]:.4f} {o[2]:.4f}")
            lines.append(ind + "  }")
        lines.append(ind + "}")

    emit("pelvis", 0)
    lines += ["MOTION", f"Frames: {mo.n}", f"Frame Time: {1.0 / mo.fps:.6f}"]
    local = {}
    for j in order:
        p = PARENT[j]
        local[j] = Rg[j] if p is None else np.einsum("nji,njk->nik", Rg[p], Rg[j])
    eul = {j: _euler_zxy(local[j]) for j in order}
    root = P[:, J["pelvis"]] * scale
    for i in range(mo.n):
        vals = list(root[i])
        for j in order:
            vals += list(eul[j][i])
        lines.append(" ".join(f"{v:.4f}" for v in vals))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def read_bvh(path: str | Path, scale: float = 100.0) -> tuple[dict, float]:
    """BVH → ({관절·끝점 이름: (N,3) 세계 위치 미터}, fps). 시험용 간단 해석기 (이 모듈이 쓴 형식)."""
    toks = Path(path).read_text().split()
    i = 0
    joints, stack, offsets, channels, parents = [], [], {}, {}, {}
    while toks[i] != "MOTION":
        t = toks[i]
        if t in ("ROOT", "JOINT"):
            name = toks[i + 1]
            parents[name] = stack[-1] if stack else None
            joints.append(name)
            stack.append(name)
            i += 2
        elif t == "End":
            name = f"{stack[-1]}__end"
            parents[name] = stack[-1]
            stack.append(name)
            i += 2
        elif t == "OFFSET":
            offsets[stack[-1]] = np.array(list(map(float, toks[i + 1:i + 4]))) / scale
            i += 4
        elif t == "CHANNELS":
            k = int(toks[i + 1])
            channels[stack[-1]] = toks[i + 2:i + 2 + k]
            i += 2 + k
        elif t == "}":
            stack.pop()
            i += 1
        else:
            i += 1
    n = int(toks[i + 2])
    ft = float(toks[i + 5])
    data = np.array(list(map(float, toks[i + 6:])), dtype=float).reshape(n, -1)
    out = {k: np.zeros((n, 3)) for k in offsets}
    for f in range(n):
        c = 0
        G, pos = {}, {}
        for name in joints:
            ch = channels[name]
            v = data[f, c:c + len(ch)]
            c += len(ch)
            if len(ch) == 6:
                p0, rot = v[:3] / scale, v[3:]
            else:
                p0, rot = None, v
            Rl = _R_zxy(*rot)
            par = parents[name]
            if par is None:
                G[name], pos[name] = Rl, p0
            else:
                G[name] = G[par] @ Rl
                pos[name] = pos[par] + G[par] @ offsets[name]
            out[name][f] = pos[name]
        for name in offsets:
            if name.endswith("__end"):
                par = parents[name]
                out[name][f] = pos[par] + G[par] @ offsets[name]
    return out, 1.0 / ft
