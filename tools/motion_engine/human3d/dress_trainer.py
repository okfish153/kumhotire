"""3D 트레이너 옷 입히기 (Blender 안에서 실행).

build_trainer.py가 만든 몸(+뼈대)에:
  - 짙은 초록 세운 칼라 재킷(노란 테두리: 소매 끝·지퍼·주머니 선)
  - 검정 슬림 바지(쫄바지 보조 메시), 흰 운동화(초록 밑창)
  - 짙은 갈색 머리(머리 덮개 + 포니테일), 갈색 눈, 눈썹·입술 색
  - 헤드셋 마이크, 목에 건 초시계, 가슴 배지
를 입힌다. 옷은 몸 표면을 바깥으로 조금 띄운 껍질이라 뼈 무게를 그대로 따라 움직인다.

  blender -b trainer_base.blend -P dress_trainer.py -- <저장할 trainer.blend> <MakeHuman data 폴더>
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0])
MH = Path(argv[1])

GREEN = (0.030, 0.150, 0.075)      # 짙은 초록 #1F6B4F 계열 (선형 색)
YELLOW = (0.95, 0.65, 0.02)
BLACK = (0.012, 0.012, 0.014)
WHITE = (0.85, 0.85, 0.83)
SKIN = (0.80, 0.52, 0.40)
EYE_W = 4.8                     # 그림 눈 판 너비 = 눈알 반지름 × EYE_W
HAIR = (0.045, 0.022, 0.012)


def mat(name, color, rough=0.6, sss=0.0, metal=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.4, 0.15, 0.08)
        b.inputs["Subsurface Scale"].default_value = 0.01
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
    return m


M = {"skin": mat("skin", SKIN, 0.5, sss=0.25), "green": mat("jacket", GREEN, 0.75, sheen=0.3),
     "yellow": mat("trim", YELLOW, 0.5), "black": mat("pants", BLACK, 0.8, sheen=0.2),
     "white": mat("shoe", WHITE, 0.55), "sole": mat("sole", (0.02, 0.12, 0.06), 0.6),
     "hair": mat("hair", HAIR, 0.45), "shirt": mat("shirt", (0.9, 0.9, 0.88), 0.7),
     "metal": mat("metal", (0.8, 0.8, 0.8), 0.25, metal=1.0), "lip": mat("lip", (0.78, 0.33, 0.33), 0.4),
     "brow": mat("brow", (0.06, 0.03, 0.02), 0.7), "dark": mat("dark", (0.02, 0.02, 0.02), 0.4)}

# 눈: MakeHuman 갈색 눈 그림
eye_m = bpy.data.materials.new("eye")
eye_m.use_nodes = True
nt = eye_m.node_tree
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(MH / "eyes/materials/brown_eye.png"))
nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.15
M["eye"] = eye_m

rig = bpy.data.objects["rig"]
body = bpy.data.objects["body"]
for n in ("haircap", "lashes"):                     # 긴 머리 보조 메시는 얼굴을 덮어서 씀 안 함
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n])

# 발바닥을 바닥(z=0)에
zmin = min((body.matrix_world @ v.co).z for v in body.data.vertices)
rig.location.z -= zmin
bpy.context.view_layer.update()


def dominant(ob):
    names = [g.name for g in ob.vertex_groups]
    dom, wmax = [None] * len(ob.data.vertices), [0.0] * len(ob.data.vertices)
    wsum = {}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.weight > wmax[v.index]:
                wmax[v.index] = g.weight
                dom[v.index] = names[g.group]
    return dom


def bone_w(ob, prefixes):
    """정점마다 주어진 뼈 무게의 합."""
    names = [g.name for g in ob.vertex_groups]
    out = np.zeros(len(ob.data.vertices))
    for v in ob.data.vertices:
        for g in v.groups:
            if names[g.group].startswith(prefixes):
                out[v.index] += g.weight
    return out


def shell(src, name, face_sel, offset, material, extra=None):
    """몸 일부 면을 복사해 법선 방향으로 offset만큼 띄운 옷 껍질 (뼈 무게 그대로)."""
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = name
    ob.data.name = name
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    dele = [f for f in bm.faces if not face_sel[f.index]]
    bmesh.ops.delete(bm, geom=dele, context="FACES")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.clear()
    ob.data.materials.append(material)
    if extra:
        for m in extra:
            ob.data.materials.append(m)
    return ob


V = np.array([v.co[:] for v in body.data.vertices])
dom = dominant(body)
polys = body.data.polygons
fc = np.array([p.center[:] for p in polys])
fn = np.array([p.normal[:] for p in polys])


def face_dom(prefixes):
    out = np.zeros(len(polys), bool)
    for p in polys:
        ds = [dom[i] or "" for i in p.vertices]
        out[p.index] = sum(d.startswith(prefixes) for d in ds) >= 2
    return out


hip_z = (rig.matrix_world @ rig.data.bones["pelvis.L"].head_local).z - rig.location.z
wrist_z = (rig.data.bones["wrist.L"].head_local).z
neck_b = rig.data.bones["neck01"].head_local
head_b = rig.data.bones["head"].head_local

# ── 재킷: 몸통·팔 (손목까지), 아래는 엉덩이 높이에서 반듯하게 ──
hem_z = hip_z + 0.012
upper = face_dom(("spine", "clavicle", "shoulder", "upperarm", "lowerarm", "breast", "neck01", "pelvis"))
legs = face_dom(("upperleg", "lowerleg"))
fv_minz = np.array([min(V[i, 2] for i in p.vertices) for p in polys])
torso_part = fc[:, 2] > hem_z - 0.02
neck_cut = fc[:, 2] < neck_b.z + 0.035
arm_ok = np.ones(len(polys), bool)
wl = rig.data.bones["wrist.L"].head_local
wr = rig.data.bones["wrist.R"].head_local
elb_l = rig.data.bones["lowerarm01.L"].head_local
for w, e in ((wl, elb_l), (wr, rig.data.bones["lowerarm01.R"].head_local)):
    u = (w - e).normalized()
    t = (fc - np.array(w[:])) @ np.array(u[:])
    arm_ok &= ~(t > -0.012)                     # 손목 바로 앞에서 소매 끝
v_top = neck_b.z + 0.04
# 기준 그림: 세운 칼라 지퍼 재킷을 목 바로 아래까지 올려 잠금 → 앞트임은 작은 V (흰 티가 살짝)
v_bot = neck_b.z - 0.075
in_v = (fc[:, 1] < 0) & (fn[:, 1] < -0.2) & (fc[:, 2] > v_bot) & \
       (np.abs(fc[:, 0]) < (fc[:, 2] - v_bot) * 0.45 + 0.004)
jacket_sel = upper & ~legs & torso_part & neck_cut & arm_ok & ~in_v & \
    ~face_dom(("wrist", "finger", "metacarpal", "thumb"))
jacket = shell(body, "jacket", jacket_sel, 0.010, M["green"], [M["yellow"], M["shirt"]])

# 흰 티셔츠: V 앞트임 안쪽 가슴·목 아래
tee_sel = face_dom(("spine", "breast", "neck01", "clavicle")) & (fc[:, 2] > v_bot - 0.03) & \
    (fc[:, 2] < neck_b.z + 0.012) & (fc[:, 1] < 0.02)
tee = shell(body, "tee", tee_sel, 0.004, M["shirt"])

# 아랫단 반듯하게: 몸통 쪽 아래 가장자리 정점을 hem_z 높이로
bm = bmesh.new()
bm.from_mesh(jacket.data)
bm.verts.ensure_lookup_table()
for v in bm.verts:
    if v.co.z < hem_z and abs(v.co.x) < 0.25:
        near_wrist = min((v.co - wl).length, (v.co - wr).length) < 0.15
        if not near_wrist:
            v.co.z = hem_z
bm.to_mesh(jacket.data)
bm.free()

# 노란 테두리: 소매 끝 띠, 앞 지퍼·V 가장자리, 주머니 사선
bm = bmesh.new()
bm.from_mesh(jacket.data)
bm.faces.ensure_lookup_table()
bm.normal_update()
for f in bm.faces:
    c = f.calc_center_median()
    for w, e in ((wl, elb_l), (wr, rig.data.bones["lowerarm01.R"].head_local)):
        u = (w - e).normalized()
        t = (c - w).dot(u)
        if -0.030 < t < -0.012 and (c - w).length < 0.12:
            f.material_index = 1
bm.to_mesh(jacket.data)
bm.free()

# 세운 칼라: 재킷 목둘레 가장자리를 위로 4cm 올려 붙임
bm = bmesh.new()
bm.from_mesh(jacket.data)
bm.edges.ensure_lookup_table()
edge = [e for e in bm.edges if e.is_boundary and all(v.co.z > neck_b.z - 0.012 for v in e.verts)
        and all(abs(v.co.x) < 0.09 for v in e.verts)]
if edge:
    ret = bmesh.ops.extrude_edge_only(bm, edges=edge)
    nv = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    cx = sum(v.co.x for v in nv) / len(nv)
    cy = sum(v.co.y for v in nv) / len(nv)
    for v in nv:
        v.co.z += 0.042
        d = Vector((v.co.x - cx, v.co.y - cy, 0))
        v.co.x -= d.x * 0.06
        v.co.y -= d.y * 0.06
bm.to_mesh(jacket.data)
bm.free()
# 앞트임·칼라 가장자리 다듬기: 면 단위로 잘려 톱니 모양인 경계선을 경계 이웃 평균으로 여러 번 (매끈한 곡선)
bm = bmesh.new()
bm.from_mesh(jacket.data)
bm.verts.ensure_lookup_table()
bd = [v for v in bm.verts if v.is_boundary and v.co.y < 0.02 and v.co.z > v_bot - 0.03]
for _ in range(12):
    new_co = {}
    for v in bd:
        nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
        if len(nb) == 2:
            new_co[v] = v.co * 0.4 + (nb[0].co + nb[1].co) * 0.3
    for v, c in new_co.items():
        v.co = c
bm.to_mesh(jacket.data)
bm.free()
sol = jacket.modifiers.new("두께", "SOLIDIFY")
sol.thickness = 0.004
sol.offset = 1.0
jacket.modifiers.move(len(jacket.modifiers) - 1, 0)


def piping_group(radius=0.0028):
    """선(모서리)만 남은 메시 → 둥근 관 (뼈 변형 뒤에 만들어 움직여도 매끈)."""
    ng = bpy.data.node_groups.get("piping")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("piping", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    m2c = N.new("GeometryNodeMeshToCurve")
    sm = N.new("GeometryNodeCurveSplineType")
    sm.spline_type = "CATMULL_ROM"
    rs = N.new("GeometryNodeResampleCurve")
    rs.inputs["Count"].default_value = 24
    try:
        rs.mode = "LENGTH"
        rs.inputs["Length"].default_value = 0.006
    except Exception:
        pass
    circ = N.new("GeometryNodeCurvePrimitiveCircle")
    circ.inputs["Resolution"].default_value = 6
    circ.inputs["Radius"].default_value = radius
    c2m = N.new("GeometryNodeCurveToMesh")
    shade = N.new("GeometryNodeSetShadeSmooth")
    smat = N.new("GeometryNodeSetMaterial")
    smat.inputs["Material"].default_value = M["yellow"]
    L = ng.links
    L.new(gi.outputs[0], m2c.inputs["Mesh"])
    L.new(m2c.outputs[0], sm.inputs["Curve"])
    L.new(sm.outputs[0], rs.inputs["Curve"])
    L.new(rs.outputs[0], c2m.inputs["Curve"])
    L.new(circ.outputs["Curve"], c2m.inputs["Profile Curve"])
    L.new(c2m.outputs[0], shade.inputs["Geometry"])
    L.new(shade.outputs[0], smat.inputs["Geometry"])
    L.new(smat.outputs[0], go.inputs[0])
    return ng


# 노란 테두리(관): 앞 지퍼(가운데 세로줄) + 앞트임·칼라 가장자리. 면을 칠하면 톱니처럼 들쭉날쭉해서 선으로 만든다
pipe = jacket.copy()
pipe.data = jacket.data.copy()
pipe.name = pipe.data.name = "piping"
bpy.context.scene.collection.objects.link(pipe)
for md in list(pipe.modifiers):
    if md.type != "ARMATURE":
        pipe.modifiers.remove(md)
bm = bmesh.new()
bm.from_mesh(pipe.data)
bm.normal_update()
front_faces = [f for f in bm.faces if f.calc_center_median().y < 0 and f.normal.y < -0.2]
geom = list({e for f in front_faces for e in f.edges}) + front_faces
bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0))
bm.normal_update()
keep = set()
for e in bm.edges:
    a_, b_ = e.verts
    mid = (a_.co + b_.co) / 2
    if mid.y > 0:
        continue
    zip_ = abs(a_.co.x) < 1e-4 and abs(b_.co.x) < 1e-4 and hem_z + 0.004 < mid.z < v_bot + 0.002
    edge_ = e.is_boundary and mid.z > v_bot - 0.01
    if zip_ or edge_:
        keep.add(e)
vn = {v: v.normal.copy() for v in bm.verts}
bmesh.ops.delete(bm, geom=list(bm.faces), context="FACES_ONLY")
bmesh.ops.delete(bm, geom=[e for e in bm.edges if e not in keep], context="EDGES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
for v in bm.verts:
    v.co += vn.get(v, Vector((0, -1, 0))) * 0.0045            # 재킷 두께 바깥에
bm.to_mesh(pipe.data)
bm.free()
pipe.data.materials.clear()
pipe.data.materials.append(M["yellow"])
gn = pipe.modifiers.new("piping", "NODES")
gn.node_group = piping_group()

# ── 바지: 쫄바지 보조 메시, 발목까지 ──
tights = bpy.data.objects.get("tights")
ank_z = rig.data.bones["foot.L"].head_local.z
if tights:
    bm = bmesh.new()
    bm.from_mesh(tights.data)
    bm.normal_update()
    dele = [f for f in bm.faces if not (ank_z + 0.03 < f.calc_center_median().z < hem_z + 0.10)]
    bmesh.ops.delete(bm, geom=dele, context="FACES")
    for v in bm.verts:
        v.co += v.normal * 0.004
    bm.to_mesh(tights.data)
    bm.free()
    tights.name = "pants"
    tights.data.materials.clear()
    tights.data.materials.append(M["black"])

# ── 운동화: 발 정점을 감싸는 볼록 껍질(발가락 모양 없이) → 발 뼈에 붙임 ──
MW = body.matrix_world
foot_v = [i for i, d in enumerate(dom) if d and d.startswith(("foot", "toe")) and V[i, 2] < ank_z + 0.02]
shoes_list = []
for side in ("L", "R"):
    pts = [MW @ Vector(V[i]) for i in foot_v if (V[i, 0] > 0) == (side == "L")]
    cen = sum(pts, Vector()) / len(pts)
    zlow = min(p.z for p in pts)
    bm = bmesh.new()
    for p in pts:
        q = cen + (p - cen) * Vector((1.10, 1.06, 1.0))
        q.z = max(q.z, zlow) if q.z > zlow else zlow
        bm.verts.new(q)
    bm.verts.new(cen + Vector((0, 0, 0.012)))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    for v in bm.verts:                       # 밑창 두께만큼 아래로
        if v.co.z < zlow + 0.004:
            v.co.z = zlow - 0.008
    me = bpy.data.meshes.new(f"shoe_{side}")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"shoe_{side}", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(M["white"])
    me.materials.append(M["sole"])
    for poly in me.polygons:
        if poly.center.z < zlow + 0.012:
            poly.material_index = 1
    rm = ob.modifiers.new("remesh", "REMESH")
    rm.mode = "SMOOTH"
    rm.octree_depth = 6
    ss = ob.modifiers.new("smooth", "SMOOTH")
    ss.iterations = 8
    ss.factor = 0.6
    for poly in me.polygons:
        poly.use_smooth = True
    shoes_list.append((ob, f"foot.{side}"))

# ── 머리카락: 머리 윗부분 덮개 ──
head_top = max(V[:, 2])
ear_l = rig.data.bones["head"].head_local
face_front_y = min(V[V[:, 2] > head_b.z + 0.05][:, 1])
hair_sel = np.zeros(len(polys), bool)
hd = face_dom(("head", "neck03", "levator", "oculi", "temporalis", "orbicularis", "eye", "special"))
for p in polys:
    c = fc[p.index]
    if not hd[p.index] and c[2] < head_b.z:
        continue
    #   머리선을 낮추고 관자놀이를 더 덮음 (2026-12-19: 얼굴이 머리카락보다 너무 많이 드러나 보임)
    above_brow = c[2] > head_b.z + 0.088 - 0.45 * abs(c[0])   # 이마는 드러나고 관자놀이 쪽으로 내려오는 머리선                 # 이마 위
    back = c[1] > face_front_y + 0.065                  # 귀 뒤쪽
    side_low = c[2] > head_b.z + 0.025 and c[1] > face_front_y + 0.042
    hair_sel[p.index] = (c[2] > head_b.z - 0.02) and (above_brow or back or side_low) and c[2] > neck_b.z + 0.04
hair = shell(body, "hair", hair_sel, 0.008, M["hair"])
#   머리 숱(볼륨): 머리선 가장자리는 얇게, 정수리·뒤통수로 갈수록 두피에서 더 띄움 (그림처럼 위가 봉긋하게)
hair.data.update()
for v in hair.data.vertices:
    up = min(max((v.co.z - (head_b.z + 0.075)) / 0.07, 0.0), 1.0)
    v.co += v.normal * (0.012 * up)
# 머리선: 면 단위로 고르면 톱니 모양 → 한 번 쪼갠 뒤 다듬어 매끈한 곡선 (뼈 변형 전에)
for kind, nm in (("SUBSURF", "쪼개기"), ("SMOOTH", "다듬기")):
    md = hair.modifiers.new(nm, kind)
    if kind == "SUBSURF":
        md.levels = md.render_levels = 1
    else:
        md.iterations = 25
        md.factor = 0.8
    hair.modifiers.move(len(hair.modifiers) - 1, len([m for m in hair.modifiers if m.type in ("SUBSURF", "SMOOTH")]) - 1)
hs = hair.modifiers.new("두께", "SOLIDIFY")
hs.thickness = 0.008
hair.modifiers.move(len(hair.modifiers) - 1, 0)
sub = hair.modifiers.new("부드럽게", "SUBSURF")
sub.levels = 1
sub.render_levels = 1

# 포니테일: 뒤통수에서 아래로 처진 굵은 곡선
cu = bpy.data.curves.new("ponytail", "CURVE")
cu.dimensions = "3D"
sp = cu.splines.new("BEZIER")
back_y = max(V[V[:, 2] > head_b.z + 0.06][:, 1])
pts = [(0, back_y - 0.005, head_b.z + 0.11), (0, back_y + 0.06, head_b.z + 0.08),
       (0, back_y + 0.08, head_b.z - 0.02), (0, back_y + 0.06, head_b.z - 0.12)]
sp.bezier_points.add(len(pts) - 1)
for bp, p, r in zip(sp.bezier_points, pts, (1.0, 1.0, 0.8, 0.25)):
    bp.co = p
    bp.handle_left_type = bp.handle_right_type = "AUTO"
    bp.radius = r
cu.bevel_depth = 0.032
cu.bevel_resolution = 4
cu.resolution_u = 16
pony = bpy.data.objects.new("ponytail", cu)
bpy.context.scene.collection.objects.link(pony)
pony.data.materials.append(M["hair"])
tie = bpy.data.objects.new("hair_tie", bpy.data.meshes.new("hair_tie"))
bpy.context.scene.collection.objects.link(tie)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.026, radius2=0.026, depth=0.016)
bm.to_mesh(tie.data)
bm.free()
tie.location = (0, back_y + 0.028, head_b.z + 0.105)
tie.rotation_euler = (math.radians(70), 0, 0)
tie.data.materials.append(M["dark"])

# ── 얼굴 색: 피부 기본 + 눈썹·입술 (정점 위치로 영역) ──
body.data.materials.clear()
for k in ("skin", "brow", "lip"):
    body.data.materials.append(M[k])
eyes_obj = bpy.data.objects.get("eyes")
iris_objs = []
if eyes_obj:
    ev = np.array([v.co[:] for v in eyes_obj.data.vertices])
    ecl = ev[ev[:, 0] > 0].mean(0)
    ecr = ev[ev[:, 0] < 0].mean(0)
    eyes_obj.data.materials.clear()
    eyes_obj.data.materials.append(mat("sclera", (0.88, 0.87, 0.85), 0.2))
    iris_objs = []
    for ec, sgn in ((ecl, 1), (ecr, -1)):
        side = ev[(ev[:, 0] > 0) == (sgn > 0)]
        r = np.abs(side[:, 1] - ec[1]).max()
        # 그림체 눈: 홍채를 크게, 반짝임 둘 (기준 그림처럼 또렷하고 순하게)
        for nm, rad, col, dy in (("iris", 0.66, (0.16, 0.075, 0.03), 0.0003), ("pupil", 0.32, (0.02, 0.01, 0.006), 0.0006),
                                 ("glint", 0.14, (1.0, 1.0, 1.0), 0.0009), ("glint2", 0.07, (1.0, 1.0, 1.0), 0.0009)):
            ob = bpy.data.objects.new(nm, bpy.data.meshes.new(nm))
            bpy.context.scene.collection.objects.link(ob)
            bm_ = bmesh.new()
            bmesh.ops.create_circle(bm_, cap_ends=True, segments=24, radius=r * rad)
            bm_.to_mesh(ob.data)
            bm_.free()
            off = {"glint": (r * 0.24, r * 0.26), "glint2": (-r * 0.22, -r * 0.24)}.get(nm, (0, 0))
            ob.location = (ec[0] + off[0], ec[1] - r - dy, ec[2] + off[1])
            ob.rotation_euler = (math.radians(90), 0, 0)
            m_ = mat(nm, col, 0.1)
            if nm.startswith("glint"):
                m_.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
                m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0
            ob.data.materials.append(m_)
            iris_objs.append(ob)
        # 윗눈꺼풀 속눈썹 선: 눈 앞쪽 위 호, 바깥 끝은 살짝 올라감
        cu_ = bpy.data.curves.new("lash", "CURVE")
        cu_.dimensions = "3D"
        sp_ = cu_.splines.new("POLY")
        n_ = 14
        sp_.points.add(n_ - 1)
        for k in range(n_):
            t_ = k / (n_ - 1)
            ang = math.radians(165 - 150 * t_) if sgn > 0 else math.radians(15 + 150 * t_)
            x_ = ec[0] + math.cos(ang) * r * 0.92
            z_ = ec[2] - r * 0.12 + math.sin(ang) * r * 0.62
            out_t = t_ if sgn > 0 else 1 - t_                 # 0 = 코 쪽, 1 = 바깥
            z_ += max(0.0, out_t - 0.8) * r * 0.9
            near_ = V[(np.abs(V[:, 2] - z_) < 0.004) & (np.abs(V[:, 0] - x_) < 0.004)]
            y_ = (near_[:, 1].min() - 0.0012) if len(near_) else ec[1] - r * 1.05   # 눈꺼풀 겉면 바로 앞
            sp_.points[k].co = (x_, y_, z_, 1)
            sp_.points[k].radius = 0.5 + 0.7 * math.sin(math.pi * min(1.0, out_t * 1.1))
        cu_.bevel_depth = r * 0.075
        cu_.bevel_resolution = 2
        lash = bpy.data.objects.new("lash", cu_)
        bpy.context.scene.collection.objects.link(lash)
        lash.data.materials.append(mat("lashline", (0.03, 0.018, 0.012), 0.6))
        iris_objs.append(lash)
    # ── 그림체 눈·볼터치: 그림(anime_eye.py)을 얼굴 겉면에 붙인 얇은 판. 3D 눈꺼풀 구멍보다 크게 그려 2D처럼 큰 눈 ──
    adir = Path(__file__).resolve().parent / "assets"
    face_v = V[(V[:, 1] < 0) & (V[:, 2] > ecl[2] - 0.07) & (V[:, 2] < ecl[2] + 0.05)]

    def decal_mat(name, png):
        em_ = bpy.data.materials.new(name)
        em_.use_nodes = True
        nt_ = em_.node_tree
        for n_ in list(nt_.nodes):
            if n_.type != "OUTPUT_MATERIAL":
                nt_.nodes.remove(n_)
        tx_ = nt_.nodes.new("ShaderNodeTexImage")
        tx_.image = bpy.data.images.load(str(png))
        tx_.interpolation = "Cubic"
        tx_.extension = "CLIP"
        es_ = nt_.nodes.new("ShaderNodeEmission")
        tr_ = nt_.nodes.new("ShaderNodeBsdfTransparent")
        mx_ = nt_.nodes.new("ShaderNodeMixShader")
        nt_.links.new(tx_.outputs["Color"], es_.inputs["Color"])
        nt_.links.new(tx_.outputs["Alpha"], mx_.inputs[0])
        nt_.links.new(tr_.outputs[0], mx_.inputs[1])
        nt_.links.new(es_.outputs[0], mx_.inputs[2])
        nt_.links.new(mx_.outputs[0], nt_.nodes["Material Output"].inputs["Surface"])
        em_.blend_method = "BLEND"
        em_.shadow_method = "NONE"
        em_.show_transparent_back = False
        em_["toon"] = 1                                             # 툰 변환에서 빼기 (그림 색 그대로)
        return em_

    def decal(name, em_, cxm, czm, Wm, Hm, sgn, vc=0.5, ec=None, r=0.0, lift=0.0010, nx=24, nz=18):
        """(cxm, czm) 가운데, 너비 Wm·높이 Hm 판을 얼굴(그리고 눈알) 겉면에 맞춰 붙임. sgn<0 이면 좌우 뒤집기."""
        verts, uvs = [], []
        for j in range(nz + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / nz
                x_ = cxm + (u - 0.5) * Wm * sgn
                z_ = czm + (vc - v) * Hm
                near_ = face_v[(np.abs(face_v[:, 0] - x_) < 0.0035) & (np.abs(face_v[:, 2] - z_) < 0.0035)]
                y_ = near_[:, 1].min() if len(near_) else 1.0
                if ec is not None:
                    dd = r * r - (x_ - ec[0]) ** 2 - (z_ - ec[2]) ** 2
                    if dd > 0:
                        y_ = min(y_, ec[1] - math.sqrt(dd))
                verts.append([x_, y_ if y_ < 0.9 else np.nan, z_])
                uvs.append((u, 1 - v))
        G_ = np.array(verts, float).reshape(nz + 1, nx + 1, 3)
        yy_ = G_[..., 1]
        for _ in range(40):                                         # 빈 곳(구멍) 메우기
            if not np.isnan(yy_).any():
                break
            pad = np.pad(yy_, 1, mode="edge")
            avg = np.nanmean(np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]]), 0)
            yy_ = np.where(np.isnan(yy_), avg, yy_)
        for _ in range(3):                                          # 부드럽게 (겉면 밖으로만)
            pad = np.pad(yy_, 1, mode="edge")
            yy_ = np.minimum(yy_, 0.5 * yy_ + 0.125 * (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]))
        G_[..., 1] = yy_ - lift
        me_ = bpy.data.meshes.new(name)
        faces_ = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]
                  for j in range(nz) for i in range(nx)]
        if sgn < 0:
            faces_ = [f_[::-1] for f_ in faces_]
        me_.from_pydata([tuple(p_) for p_ in G_.reshape(-1, 3)], [], faces_)
        uvl = me_.uv_layers.new(name="UV")
        for poly in me_.polygons:
            for li_, vi_ in zip(poly.loop_indices, poly.vertices):
                uvl.data[li_].uv = uvs[vi_]
        ob_ = bpy.data.objects.new(name, me_)
        bpy.context.scene.collection.objects.link(ob_)
        me_.materials.append(em_)
        return ob_

    if (adir / "eye_anime.png").exists():
        for o_ in iris_objs:                                       # 예전 홍채 원판·속눈썹 선은 그림이 대신함
            bpy.data.objects.remove(o_, do_unlink=True)
        iris_objs = []
        em_eye = decal_mat("eye_decal", adir / "eye_anime.png")
        em_blush = decal_mat("blush_decal", adir / "blush.png") if (adir / "blush.png").exists() else None
        for ec, sgn in ((ecl, 1), (ecr, -1)):
            side = ev[(ev[:, 0] > 0) == (sgn > 0)]
            r = np.abs(side[:, 1] - ec[1]).max()
            Wm = r * EYE_W                                          # 눈알 지름의 약 2배 너비 (2D처럼 큰 눈)
            iris_objs.append(decal("iris_decal", em_eye, ec[0] + sgn * r * 0.12, ec[2] + r * 0.05,
                                   Wm, Wm * 0.75, sgn, vc=0.52, ec=ec, r=r))
            if em_blush is not None:                               # 볼터치: 눈 아래 바깥쪽 뺨
                iris_objs.append(decal("iris_blush", em_blush, ec[0] + sgn * r * 0.55, ec[2] - r * 2.3,
                                       r * 2.6, r * 1.6, sgn, lift=0.0006))
    # 코 둘레는 외곽선을 빼기 (그림체 코는 작은 그늘뿐: 콧구멍 테두리가 진하면 3D 티가 남)
    sel_ = (np.abs(V[:, 0]) < 0.03) & (V[:, 2] < ecl[2] - 0.005) & (V[:, 2] > ecl[2] - 0.07)
    tip = V[np.where(sel_)[0][np.argmin(V[sel_, 1])]]
    d_ = np.sqrt((V[:, 0] - tip[0]) ** 2 + ((V[:, 2] - tip[2]) * 1.3) ** 2 + ((V[:, 1] - tip[1]) * 0.5) ** 2)
    w_ = np.clip((d_ - 0.016) / 0.010, 0, 1)
    vg_ = body.vertex_groups.new(name="outline_w")
    for vi_, wv_ in enumerate(w_):
        vg_.add([vi_], float(wv_), "REPLACE")
else:
    ecl = ecr = None
teeth = bpy.data.objects.get("teeth")
if teeth:
    teeth.data.materials.clear()
    teeth.data.materials.append(M["shirt"])
if ecl is not None:
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    mouth_z = ecl[2] - 0.072
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.y > -0.3:
            continue
        for ec in (ecl, ecr):
            dx, dz = c.x - ec[0], c.z - ec[2]
            if 0.016 < dz < 0.026 - 0.25 * abs(dx) * 0 and abs(dx) < 0.022 and dz < 0.027 - 0.18 * (dx * np.sign(ec[0])) :
                pass
        if abs(c.x) < 0.017 * (1 - ((c.z - mouth_z) / 0.007) ** 2 * 0.6) and abs(c.z - mouth_z) < 0.0065:
            f.material_index = 2
    bm.to_mesh(body.data)
    bm.free()

# 눈썹: 눈 위로 살짝 휜 굵은 곡선 (애니메이션 느낌)
brow_objs = []
if ecl is not None:
    for ec, sx in ((ecl, 1), (ecr, -1)):
        bc = bpy.data.curves.new("brow", "CURVE")
        bc.dimensions = "3D"
        sp_ = bc.splines.new("BEZIER")
        bp_pts = []
        for k, (dx, dz) in enumerate(((-0.018, 0.024), (0.0, 0.031), (0.021, 0.026))):
            x = ec[0] + sx * dx
            z = ec[2] + dz
            y = min(V[(np.abs(V[:, 2] - z) < 0.006) & (np.abs(V[:, 0] - x) < 0.006)][:, 1]) - 0.0015
            bp_pts.append((x, y, z))
        c0 = Vector(bp_pts[1])
        sp_.bezier_points.add(2)
        for bp, pt, r in zip(sp_.bezier_points, bp_pts, (0.8, 1.0, 0.45)):
            bp.co = Vector(pt) - c0                     # 원점 = 눈썹 가운데 (납작하게 줄여도 머리 속으로 안 들어가게)
            bp.handle_left_type = bp.handle_right_type = "AUTO"
            bp.radius = r
        bc.bevel_depth = 0.0026
        bc.bevel_resolution = 2
        ob = bpy.data.objects.new("brow", bc)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = c0
        ob.scale = (1, 0.5, 1)
        ob.data.materials.append(M["brow"])
        brow_objs.append(ob)
brow_l, brow_r = brow_objs

# ── 헤드셋: 왼쪽 귀 덮개 + 입가로 오는 마이크 대 ──
ear_x = max(V[(np.abs(V[:, 2] - (ecl[2] if ecl is not None else head_b.z + 0.06)) < 0.03)][:, 0])
ez = (ecl[2] if ecl is not None else head_b.z + 0.06) - 0.012
pad = bpy.data.objects.new("headset_pad", bpy.data.meshes.new("headset_pad"))
bpy.context.scene.collection.objects.link(pad)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.018, radius2=0.018, depth=0.012)
bm.to_mesh(pad.data)
bm.free()
ear_y = (face_front_y + back_y) / 2 + 0.005
pad.location = (ear_x + 0.004, ear_y, ez)
pad.rotation_euler = (0, math.radians(90), 0)
pad.data.materials.append(M["dark"])
mc = bpy.data.curves.new("mic", "CURVE")
mc.dimensions = "3D"
s2 = mc.splines.new("BEZIER")
mp = [(ear_x + 0.008, ear_y, ez - 0.01), (ear_x - 0.005, face_front_y + 0.03, ez - 0.045),
      (0.03, face_front_y - 0.006, ez - 0.065)]
s2.bezier_points.add(len(mp) - 1)
for bp, p in zip(s2.bezier_points, mp):
    bp.co = p
    bp.handle_left_type = bp.handle_right_type = "AUTO"
mc.bevel_depth = 0.0025
mic = bpy.data.objects.new("mic", mc)
bpy.context.scene.collection.objects.link(mic)
mic.data.materials.append(M["dark"])
tip = bpy.data.objects.new("mic_tip", bpy.data.meshes.new("mic_tip"))
bpy.context.scene.collection.objects.link(tip)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0065)
bm.to_mesh(tip.data)
bm.free()
tip.location = mp[-1]
tip.data.materials.append(M["dark"])

# ── 초시계(목걸이) + 가슴 배지 ──
chest = rig.data.bones["spine02"].head_local
front_y_at = lambda z, x=0.0: min(V[(np.abs(V[:, 2] - z) < 0.012) & (np.abs(V[:, 0] - x) < 0.02)][:, 1])
sw_z = chest.z + 0.02
sw = bpy.data.objects.new("stopwatch", bpy.data.meshes.new("stopwatch"))
bpy.context.scene.collection.objects.link(sw)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.022, radius2=0.022, depth=0.008)
bm.to_mesh(sw.data)
bm.free()
sw.location = (0.0, front_y_at(sw_z) - 0.022, sw_z)
sw.rotation_euler = (math.radians(90), 0, 0)
sw.data.materials.append(M["metal"])
face = bpy.data.objects.new("stopwatch_face", bpy.data.meshes.new("stopwatch_face"))
bpy.context.scene.collection.objects.link(face)
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=28, radius=0.018)
bm.to_mesh(face.data)
bm.free()
face.location = (0.0, sw.location.y - 0.0045, sw_z)
face.rotation_euler = (math.radians(90), 0, 0)
face.data.materials.append(M["shirt"])
lc = bpy.data.curves.new("lanyard", "CURVE")
lc.dimensions = "3D"
for sx in (-1, 1):
    s3 = lc.splines.new("BEZIER")
    lp = [(sx * 0.045, front_y_at(neck_b.z - 0.01, sx * 0.045) - 0.01, neck_b.z - 0.005),
          (sx * 0.03, front_y_at(chest.z + 0.1, sx * 0.03) - 0.016, chest.z + 0.09),
          (0.0, sw.location.y + 0.002, sw_z + 0.022)]
    s3.bezier_points.add(len(lp) - 1)
    for bp, p in zip(s3.bezier_points, lp):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
lc.bevel_depth = 0.0018
lan = bpy.data.objects.new("lanyard", lc)
bpy.context.scene.collection.objects.link(lan)
lan.data.materials.append(M["dark"])
bz = chest.z + 0.085
badge = bpy.data.objects.new("badge", bpy.data.meshes.new("badge"))
bpy.context.scene.collection.objects.link(badge)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.02, radius2=0.02, depth=0.003)
bm.to_mesh(badge.data)
bm.free()
badge.location = (0.075, front_y_at(bz, 0.075) - 0.013, bz)
badge.rotation_euler = (math.radians(90), 0, math.radians(-12))
badge.data.materials.append(M["shirt"])

# 딱딱한 소품은 뼈에 붙인다 (머리 / 가슴)
def parent_bone(ob, bone):
    mw = ob.matrix_world.copy()
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = bone
    ob.matrix_world = mw


for ob, b in ((pony, "head"), (tie, "head"), (pad, "head"), (mic, "head"), (tip, "head"),
              (sw, "spine02"), (face, "spine02"), (lan, "spine02"), (badge, "spine02"),
              (brow_l, "head"), (brow_r, "head")) + tuple((o, "head") for o in iris_objs):
    ob.location.z += rig.location.z          # 몸 좌표(뼈대 기준) → 바닥에 내린 세계 좌표
    bpy.context.view_layer.update()
    parent_bone(ob, b)

for ob, b in shoes_list:
    parent_bone(ob, b)

# 옷 아래 몸은 숨긴다 (살이 옷을 뚫고 나오지 않게)
cov_f = jacket_sel | tee_sel
cov_v = np.ones(len(V), bool)
touched = np.zeros(len(V), bool)
for p in polys:
    for i in p.vertices:
        touched[i] = True
        if not cov_f[p.index]:
            cov_v[i] = False
cov_v &= touched
for i, d in enumerate(dom):
    if d and d.startswith(("upperleg", "lowerleg")) and ank_z + 0.06 < V[i, 2] < hem_z:
        cov_v[i] = True
    if d and d.startswith(("pelvis",)) and V[i, 2] < hem_z - 0.01:
        cov_v[i] = True
cov_v[foot_v] = True
vg = body.vertex_groups.new(name="covered")
vg.add([int(i) for i in np.nonzero(cov_v)[0]], 1.0, "REPLACE")
mk = body.modifiers.new("옷 아래 숨김", "MASK")
mk.vertex_group = "covered"
mk.invert_vertex_group = True
body.modifiers.move(len(body.modifiers) - 1, 0)

# 옷 껍질은 뼈대 모디파이어 그대로 (몸 복사본) — 부모만 뼈대로
for ob in (jacket, tee, hair):
    ob.parent = rig

bpy.context.scene["trainer_ready"] = 1
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
print("옷 입힘 저장", OUT)
