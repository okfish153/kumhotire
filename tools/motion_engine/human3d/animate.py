"""motion3d 움직임을 3D 트레이너(MakeHuman 뼈대)에 옮겨 영상으로 렌더 (Blender 안에서 실행).

방식: 프레임마다 관절 좌표에서 '뼈 방향'을 구해, 쉬는 자세(A자) 뼈를 그 방향으로 돌린다.
  - 엉덩이(뿌리): 골반 좌우선 + 엉덩이→어깨 중심선으로 몸통 방향, 위치는 다리 길이 비율로 맞춤
  - 가슴: 어깨 좌우선 + 몸통선 (척추 다섯 마디에 엉덩이→가슴 회전을 나눠 줌 = 부드럽게 휨)
  - 목·머리: 머리끝·코 방향
  - 팔·다리: 어깨→팔꿈치→손목→손, 엉덩이→무릎→발목→발끝 (부모 회전 위에 최소 회전 = 비틀림 없이)
뼈 길이는 캐릭터 것을 그대로 쓰므로 몸 비율은 바뀌지 않고 각도만 원본과 같아진다.

  blender -b trainer.blend -P animate.py -- <motion.m3d.json> <출력 폴더> --yaw 35 [--size 1080x1920]
         [--follow] [--frames N] [--samples 8] [--report report.json]
출력: 폴더/0001.png … (ffmpeg로 묶음), report.json = 관절 각도 원본 대비 차이
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ap = argparse.ArgumentParser()
ap.add_argument("motion")
ap.add_argument("out")
ap.add_argument("--yaw", type=float, default=35.0)
ap.add_argument("--size", default="1080x1920")
ap.add_argument("--follow", action="store_true", help="카메라가 골반을 따라감")
ap.add_argument("--frames", type=int, default=0)
ap.add_argument("--samples", type=int, default=8)
ap.add_argument("--report", default="")
ap.add_argument("--no-render", action="store_true")
ap.add_argument("--chair", action="store_true", help="첫 프레임 엉덩이 아래 의자")
ap.add_argument("--lens", type=float, default=60.0)
ap.add_argument("--real", action="store_true", help="사실적 재질 (기본은 툰 그림체)")
ap.add_argument("--only", default="", help="이 프레임만 렌더 (예: 1,45,90) — 확인용")
ap.add_argument("--paint", action="store_true", help="2D 그림을 입힌 몸 (paint_prep·paint_bake 결과 blend): 외곽선 없이 그림 색 그대로")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

d = json.loads(Path(a.motion).read_text())
JN = d["joints"]
P = np.array(d["positions"], float)                       # (T, 25, 3) 미터, Y 위, 앞 +Z
P = np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)       # → Blender: Z 위, 앞 -Y
if a.frames:
    P = P[:a.frames]
T = len(P)
j = {n: i for i, n in enumerate(JN)}

# 바닥 맞춤: 원본 바닥이 기울거나 출렁이는 만큼(모션캡처 바닥 오차) 디딘 발 기준으로 빼 준다.
# 디딘 발(contacts)의 뒤꿈치·발끝 중 낮은 점 = 바닥. 디딘 발이 없는 프레임은 앞뒤를 이어 채우고, 부드럽게(σ 4프레임).
def _ground_line():
    con = d.get("contacts") or {}
    g = np.full(T, np.nan)
    for t in range(T):
        hs = []
        for s, key in (("l", "l_foot"), ("r", "r_foot")):
            c = con.get(key)
            if c is not None and t < len(c) and c[t]:
                hs += [P[t, j[f"{s}_heel"], 2], P[t, j[f"{s}_toe"], 2]]
        if hs:
            g[t] = min(hs)
    if np.isnan(g).all():
        return np.zeros(T)
    idx = np.arange(T)
    ok = ~np.isnan(g)
    g = np.interp(idx, idx[ok], g[ok])
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(g, 12, mode="edge"), k, mode="valid")


GROUND = _ground_line()
P[..., 2] -= GROUND[:, None]
print("바닥 보정 범위(cm)", round(float(GROUND.max() - GROUND.min()) * 100, 1))

rig = bpy.data.objects["rig"]
bones = rig.data.bones
REST = {b.name: b.matrix_local.copy() for b in bones}
head = lambda n: REST[n].translation.copy()
body = bpy.data.objects["body"]
Vb = np.array([v.co[:] for v in body.data.vertices])


def V3(x):
    return Vector((float(x[0]), float(x[1]), float(x[2])))


def frame(up, side):
    """위(Z)와 왼쪽(X)으로 회전 행렬 (열 = X, Y, Z)."""
    z = up.normalized()
    x = (side - z * side.dot(z)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


# ── 캐릭터 쉬는 자세 관절 (뼈 머리 위치) ──
R = {
    "l_hip": head("upperleg01.L"), "r_hip": head("upperleg01.R"),
    "l_knee": head("lowerleg01.L"), "r_knee": head("lowerleg01.R"),
    "l_ankle": head("foot.L"), "r_ankle": head("foot.R"),
    "l_toe": head("toe3-1.L"), "r_toe": head("toe3-1.R"),
    "l_shoulder": head("upperarm01.L"), "r_shoulder": head("upperarm01.R"),
    "l_elbow": head("lowerarm01.L"), "r_elbow": head("lowerarm01.R"),
    "l_wrist": head("wrist.L"), "r_wrist": head("wrist.R"),
    "l_hand": head("finger3-1.L"), "r_hand": head("finger3-1.R"),
    "neck": head("neck01"), "head": head("head"),
}
hz = Vb[Vb[:, 2] > R["head"].z]
R["head_top"] = V3(hz[np.argmax(hz[:, 2])])
R["nose"] = V3(hz[np.argmin(hz[:, 1])])
hip_c = lambda Q: (Q["l_hip"] + Q["r_hip"]) / 2
sh_c = lambda Q: (Q["l_shoulder"] + Q["r_shoulder"]) / 2


def frames_of(Q):
    trunk = sh_c(Q) - hip_c(Q)
    F = {"hips": frame(trunk, Q["l_hip"] - Q["r_hip"]),
         "chest": frame(trunk * 0.4 + (Q["neck"] - hip_c(Q)) * 0.6, Q["l_shoulder"] - Q["r_shoulder"])}
    up = Q["head_top"] - Q["neck"]
    fwd = Q["nose"] - Q["head"]
    F["head"] = frame(up, fwd.cross(up))     # 왼쪽 = 앞 × 위 (앞 -Y, 위 +Z → +X)
    return F


FR = frames_of(R)
# 크기 비율: 넓적다리+정강이 '뼈 길이' (클립 전체 중앙값, 고정). 엉덩이~발목 직선 거리는 무릎을 굽히면
# 줄어들어 프레임마다 몸이 커졌다 작아졌다 함(=통통 튐) → 쓰지 않는다
leg_rest = sum((R[f"{s}_hip"] - R[f"{s}_knee"]).length + (R[f"{s}_knee"] - R[f"{s}_ankle"]).length for s in "lr")
_bl = sum(np.linalg.norm(P[:, j[f"{s}_hip"]] - P[:, j[f"{s}_knee"]], axis=1)
          + np.linalg.norm(P[:, j[f"{s}_knee"]] - P[:, j[f"{s}_ankle"]], axis=1) for s in "lr")
SCALE = leg_rest / float(np.median(_bl))

# 뼈 묶음
SPINE = ["spine05", "spine04", "spine03", "spine02", "spine01"]
NECK = ["neck01", "neck02", "neck03"]
LIMBS = []   # (뼈 이름들, 시작 관절, 끝 관절)
for s, S in (("l", "L"), ("r", "R")):
    LIMBS += [((f"clavicle.{S}", f"shoulder01.{S}"), None, None),
              ((f"upperarm01.{S}", f"upperarm02.{S}"), f"{s}_shoulder", f"{s}_elbow"),
              ((f"lowerarm01.{S}", f"lowerarm02.{S}"), f"{s}_elbow", f"{s}_wrist"),
              ((f"wrist.{S}",), f"{s}_wrist", f"{s}_hand"),
              ((f"upperleg01.{S}", f"upperleg02.{S}"), f"{s}_hip", f"{s}_knee"),
              ((f"lowerleg01.{S}", f"lowerleg02.{S}"), f"{s}_knee", f"{s}_ankle"),
              ((f"foot.{S}",), f"{s}_ankle", f"{s}_toe")]
OWN = {}
for names, j0, j1 in LIMBS:
    for n in names:
        OWN[n] = (j0, j1)


HEAD_BIAS = Quaternion()


def solve(Q):
    """관절 위치(캐릭터 비율로 맞춘 것) → 뼈마다 세계 회전 D (쉬는 자세 대비)."""
    F = frames_of(Q)
    D = {k: F[k] @ FR[k].inverted() for k in F}
    qh, qc, qd = (D[k].to_quaternion() for k in ("hips", "chest", "head"))
    # 머리: 가슴 대비 회전에서 클립 전체 평균(관절 정의 차이로 생기는 고정 치우침)을 뺀다
    qd = qc @ (HEAD_BIAS.inverted() @ (qc.inverted() @ qd))
    out = {"root": qh}
    for i, n in enumerate(SPINE):
        out[n] = qh.slerp(qc, (i + 1) / len(SPINE))
    for i, n in enumerate(NECK):
        out[n] = qc.slerp(qd, (i + 1) / (len(NECK) + 1))
    out["head"] = qd
    return out


def limb_delta(parent_q, j0, j1, Q):
    rd = (R[j1] - R[j0]).normalized()
    td = (Q[j1] - Q[j0]).normalized()
    cur = parent_q @ rd
    return cur.rotation_difference(td) @ parent_q


def pose_frame(Pt):
    # 원본 관절을 캐릭터 크기로 (다리 길이 비율), 바닥 높이는 유지
    Q0 = {n: V3(Pt[j[n]]) for n in JN}
    s = SCALE
    Q = {n: v * s for n, v in Q0.items()}
    rot = solve(Q)
    # 팔·다리: 부모(가슴/엉덩이) 회전 위에 방향 맞춤
    for side, S in (("l", "L"), ("r", "R")):
        qc = rot["spine01"]
        # 빗장뼈: 어깨 들썩임 (목→어깨 방향)
        rd = (R[f"{side}_shoulder"] - R["neck"]).normalized()
        td = (Q[f"{side}_shoulder"] - Q["neck"]).normalized()
        cur = qc @ rd
        qcl = cur.rotation_difference(td).slerp(Quaternion(), 0.5) @ qc     # 절반만 (빗장뼈 몫)
        rot[f"clavicle.{S}"] = rot[f"shoulder01.{S}"] = qcl
        qa = limb_delta(qcl, f"{side}_shoulder", f"{side}_elbow", Q)
        rot[f"upperarm01.{S}"] = rot[f"upperarm02.{S}"] = qa
        qf = limb_delta(qa, f"{side}_elbow", f"{side}_wrist", Q)
        rot[f"lowerarm01.{S}"] = rot[f"lowerarm02.{S}"] = qf
        rot[f"wrist.{S}"] = limb_delta(qf, f"{side}_wrist", f"{side}_hand", Q)
        qh = rot["root"]
        qt = limb_delta(qh, f"{side}_hip", f"{side}_knee", Q)
        rot[f"upperleg01.{S}"] = rot[f"upperleg02.{S}"] = qt
        qs = limb_delta(qt, f"{side}_knee", f"{side}_ankle", Q)
        rot[f"lowerleg01.{S}"] = rot[f"lowerleg02.{S}"] = qs
        rot[f"foot.{S}"] = limb_delta(qs, f"{side}_ankle", f"{side}_toe", Q)
    # 뼈 행렬 (아마추어 공간): 회전 없는 뼈는 부모를 따라감
    M = {}
    hip_t = hip_c(Q)
    for b in bones:                     # bones는 부모가 먼저 나옴
        n = b.name
        if b.parent is None:
            q = rot.get(n, Quaternion())
            pr = REST[n].translation
            # 엉덩이 중심이 목표 위치에 오도록 뿌리 위치
            pos = hip_t - (q.to_matrix() @ (hip_c(R) - pr))
            M[n] = Matrix.Translation(pos) @ (q.to_matrix().to_4x4() @ REST[n].to_3x3().to_4x4())
            continue
        pn = b.parent.name
        rel = REST[pn].inverted() @ REST[n]
        follow = M[pn] @ rel
        if n in rot:
            M[n] = Matrix.Translation(follow.translation) @ (rot[n].to_matrix().to_4x4() @ REST[n].to_3x3().to_4x4())
        else:
            M[n] = follow
    return M, Q


def scaled(Pt):
    Q0 = {n: V3(Pt[j[n]]) for n in JN}
    return {n: v * SCALE for n, v in Q0.items()}


acc = np.zeros(4)
ref = None
for t in range(T):
    Fq = frames_of(scaled(P[t]))
    D = {k: (Fq[k] @ FR[k].inverted()).to_quaternion() for k in ("chest", "head")}
    rel = D["chest"].inverted() @ D["head"]
    v = np.array(rel[:])
    if ref is None:
        ref = v
    acc += v if v @ ref >= 0 else -v
HEAD_BIAS = Quaternion(acc / np.linalg.norm(acc))
print("머리 치우침(도)", round(math.degrees(HEAD_BIAS.angle), 1))

# ── 키프레임 ──
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, T
sc.render.fps = int(d.get("fps", 30))
ground = rig.location.z            # 바닥에 내린 만큼 (뼈대 좌표 → 세계)
# 원본 바닥 = z 0. 뼈대 좌표로는 -ground
offset = Vector((0, 0, -ground))
pbs = rig.pose.bones
TRACK = []
for t in range(T):
    M, Q = pose_frame(P[t])
    for b in bones:
        n = b.name
        pb = pbs[n]
        Mt = M[n].copy()
        Mt.translation += offset
        if b.parent is None:
            basis = REST[n].inverted() @ Mt
        else:
            pn = b.parent.name
            Mp = M[pn].copy()
            Mp.translation += offset
            basis = (Mp @ REST[pn].inverted() @ REST[n]).inverted() @ Mt
        pb.matrix_basis = basis
        if n in M and (b.parent is None or n in OWN or n in SPINE or n in NECK or n == "head"):
            pb.keyframe_insert("rotation_quaternion", frame=t + 1)
            pb.keyframe_insert("location", frame=t + 1)
    TRACK.append(Q)
for pb_ in pbs:                                  # 그림체 비율(큰 머리 등): 뼈 크기 유지
    if "keep_scale" in pb_:
        pb_.scale = (pb_["keep_scale"],) * 3
for fc in (rig.animation_data.action.fcurves if rig.animation_data else []):
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"

# ── 충실도 측정: 렌더될 뼈 위치에서 관절 각도를 다시 재서 원본과 비교 ──
def ang(a_, b_, c_):
    u, v = (a_ - b_).normalized(), (c_ - b_).normalized()
    return math.degrees(math.acos(max(-1, min(1, u.dot(v)))))


def measures(Q):
    m = {}
    for s in ("l", "r"):
        m[f"{s}_knee"] = 180 - ang(Q[f"{s}_hip"], Q[f"{s}_knee"], Q[f"{s}_ankle"])
        m[f"{s}_elbow"] = 180 - ang(Q[f"{s}_shoulder"], Q[f"{s}_elbow"], Q[f"{s}_wrist"])
        m[f"{s}_hip"] = 180 - ang(sh_c(Q), Q[f"{s}_hip"], Q[f"{s}_knee"])
        m[f"{s}_shoulder"] = ang(Q[f"{s}_elbow"], Q[f"{s}_shoulder"], Q[f"{s}_hip"])
    tr = sh_c(Q) - hip_c(Q)
    m["trunk_lean"] = math.degrees(math.atan2(math.hypot(tr.x, tr.y), tr.z))
    return m


if a.report:
    deps = bpy.context.evaluated_depsgraph_get()
    err = {}
    for t in range(T):
        sc.frame_set(t + 1)
        pb = rig.pose.bones
        H = lambda n: pb[n].head.copy()
        C = {"l_hip": H("upperleg01.L"), "r_hip": H("upperleg01.R"), "l_knee": H("lowerleg01.L"),
             "r_knee": H("lowerleg01.R"), "l_ankle": H("foot.L"), "r_ankle": H("foot.R"),
             "l_shoulder": H("upperarm01.L"), "r_shoulder": H("upperarm01.R"), "l_elbow": H("lowerarm01.L"),
             "r_elbow": H("lowerarm01.R"), "l_wrist": H("wrist.L"), "r_wrist": H("wrist.R")}
        mt, mc = measures(TRACK[t]), measures(C)
        for k in mt:
            err.setdefault(k, []).append(abs(mt[k] - mc[k]))
    rep = {k: {"평균_도": round(float(np.mean(v)), 2), "최대_도": round(float(np.max(v)), 2)} for k, v in err.items()}
    Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print("충실도", rep)

if a.no_render:
    sys.exit(0)

# ── 렌더 설정: 크림 바탕, 부드러운 빛, 바닥 그림자 ──
W, Hh = (int(x) for x in a.size.split("x"))
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = W, Hh
sc.eevee.taa_render_samples = a.samples
sc.eevee.use_soft_shadows = True
sc.eevee.use_gtao = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
world = sc.world or bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 0.937, 0.84, 1)   # #FFF8E7 근처
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
# 바닥: 그림자만 받는 판 (색은 바탕과 같게)
if "floor" not in bpy.data.objects:
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = "floor"
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.52, 0.48, 0.41, 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    fl.data.materials.append(fm)
for n in ("key", "fill"):
    if n not in bpy.data.objects:
        lt = bpy.data.objects.new(n, bpy.data.lights.new(n, "SUN"))
        sc.collection.objects.link(lt)
bpy.data.objects["key"].data.energy = 2.6
bpy.data.objects["key"].data.angle = math.radians(8)
bpy.data.objects["key"].rotation_euler = (math.radians(40), 0, math.radians(-25))
bpy.data.objects["fill"].data.energy = 1.0
bpy.data.objects["fill"].data.use_shadow = False
bpy.data.objects["fill"].rotation_euler = (math.radians(70), 0, math.radians(150))

cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
if cam.name not in sc.collection.objects:
    sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = a.lens
yaw = math.radians(a.yaw)
dist = 5.2
# 프레임 전체에서 골반의 평균 위치(따라가지 않을 때) 기준
hipw = np.array([[*(hip_c(Q) + offset + Vector((0, 0, ground)))] for Q in TRACK])
if a.chair and "chair" not in bpy.data.objects:
    Q = TRACK[0]
    hc = hip_c(Q)
    Fh = frames_of(Q)["hips"]
    back = -(Fh @ Vector((0, 1, 0)))           # 엉덩이 뒤쪽 (몸 앞 = 로컬 -Y)
    back.z = 0
    back.normalize()
    yaw_c = math.atan2(back.x, -back.y)
    seat_z = max(0.30, hc.z - 0.10)
    cm = bpy.data.materials.new("chair")
    cm.use_nodes = True
    cm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.36, 0.20, 1)
    cm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    parts = []
    cen = Vector((hc.x, hc.y, 0)) + back * 0.06
    def box(loc, dim):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        ob = bpy.context.active_object
        ob.scale = dim
        ob.data.materials.append(cm)
        bv = ob.modifiers.new("b", "BEVEL")
        bv.width = 0.008
        bv.segments = 2
        parts.append(ob)
    box((0, 0, seat_z - 0.02), (0.44, 0.42, 0.04))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((sx * 0.19, sy * 0.18, (seat_z - 0.04) / 2), (0.035, 0.035, seat_z - 0.04))
        box((sx * 0.19, 0.19, seat_z + 0.22), (0.035, 0.03, 0.44))
    box((0, 0.19, seat_z + 0.38), (0.42, 0.025, 0.12))
    chair = bpy.data.objects.new("chair", None)
    sc.collection.objects.link(chair)
    for ob in parts:
        ob.parent = chair
    chair.location = cen
    chair.rotation_euler = (0, 0, yaw_c)

if not a.real:                                  # 툰 셰이딩: 3D 티를 줄인 그림체
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import toon
    toon.apply(sc, width=0.0 if a.paint else 0.0032)
    sc.eevee.use_gtao = False
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
center = hipw.mean(0)
ONLY = {int(x) for x in a.only.split(",") if x}
for t in range(T):
    if ONLY and t + 1 not in ONLY:
        continue
    c = hipw[t] if a.follow else center
    cx, cy = c[0], c[1]
    cam.location = Vector((cx + dist * math.sin(yaw), cy - dist * math.cos(yaw), 0.95))
    cam.rotation_euler = (math.radians(90 - 2.5), 0, yaw)
    sc.frame_set(t + 1)
    sc.render.filepath = str(out / f"{t + 1:04d}.png")
    bpy.ops.render.render(write_still=True)
print("렌더 완료", T, out)
