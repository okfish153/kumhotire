"""2D 그림 입히기 1단계 (Blender): 3D 몸을 그림과 같은 자세·비율로 맞추고, 그림을 받을 펼침 지도(UV)를 만든 뒤
그 자세의 겉면을 내보낸다. 2단계(paint_bake.py)가 그림을 겉면에 칠하고, 그 결과 이미지를 이 파일이 만든 재질이 읽는다.

  blender -b trainer.blend -P paint_prep.py -- <출력.blend> <자료 폴더> [--head 1.14]

- 그림 자세: 팔을 내려 몸 옆에 둠(턴어라운드 시트와 같게), 다리는 그대로
- 머리 크기: 그림체 비율(머리가 큼)에 맞게 head 뼈를 키움. 애니메이션에서도 유지되게 pose bone 속성 keep_scale 로 저장
- 칠할 부품마다 UV 'paint'(스마트 펼침) + 재질 = 구운 그림(<자료 폴더>/<부품>.png)을 그대로 보여 주는 발광 재질
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_BLEND, DATA = argv[0], Path(argv[1])
HEAD = float(argv[argv.index("--head") + 1]) if "--head" in argv else 1.14
DATA.mkdir(parents=True, exist_ok=True)

# 그림과 맞지 않는 3D 전용 장식 지우기 (얼굴·눈썹은 그림이 칠함)
for o in list(bpy.data.objects):
    if o.name.startswith(("iris_", "brow")):
        bpy.data.objects.remove(o, do_unlink=True)

ctx_view = None


def apply_mods(ob, keep=("ARMATURE",)):
    """ob 의 수정자를 (keep 빼고) 적용."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        if m.type not in keep:
            bpy.ops.object.modifier_apply(modifier=m.name)


# 곡선 → 메시 (꽁지머리는 그림을 받아야 함)
for name in ("ponytail",):
    o = bpy.data.objects.get(name)
    if o and o.type == "CURVE":
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target="MESH")
# 신발: 다시 그물(remesh)은 UV 를 못 넘기니 먼저 적용
for name in ("shoe_L", "shoe_R"):
    o = bpy.data.objects.get(name)
    if o:
        apply_mods(o, keep=())

# ── 그림을 받을 얼굴: 눈구멍 메우고 코·입술·눈두덩을 부드럽게 (그림 얼굴이 깊은 굴곡에서 늘어나 겹쳐 보이지 않게) ──

for name in ("eyes", "teeth"):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
body = bpy.data.objects["body"]
if body.data.shape_keys is None:
    # 얼굴 앞면을 부드러운 높이면(y = f(x, z))으로: 앞에서 가장 바깥 겉면 → 움푹한 곳(눈구멍·입) 메움 → 흐리게
    rig0 = bpy.data.objects["rig"]
    Mb = np.array(body.matrix_world)
    hz = (rig0.matrix_world @ rig0.data.bones["head"].head_local).z
    co = np.array([v.co[:] for v in body.data.vertices])
    Wc = co @ Mb[:3, :3].T + Mb[:3, 3]
    hy = (rig0.matrix_world @ rig0.data.bones["head"].head_local).y
    g = 0.002
    x0, x1, z0, z1 = -0.085, 0.085, hz - 0.06, hz + 0.16
    nx, nz = int((x1 - x0) / g) + 1, int((z1 - z0) / g) + 1
    sel = (Wc[:, 1] < hy - 0.02) & (Wc[:, 0] > x0) & (Wc[:, 0] < x1) & (Wc[:, 2] > z0) & (Wc[:, 2] < z1)
    ix = np.clip(((Wc[sel, 0] - x0) / g).astype(int), 0, nx - 1)
    iz = np.clip(((Wc[sel, 2] - z0) / g).astype(int), 0, nz - 1)
    F = np.full((nz, nx), np.inf)
    np.minimum.at(F, (iz, ix), Wc[sel, 1])
    for _ in range(60):                                   # 빈 칸 메우기
        bad = ~np.isfinite(F)
        if not bad.any():
            break
        Fp = np.pad(F, 1, constant_values=np.inf)
        nb = np.stack([Fp[:-2, 1:-1], Fp[2:, 1:-1], Fp[1:-1, :-2], Fp[1:-1, 2:]])
        cnt = np.isfinite(nb).sum(0)
        avg = np.where(np.isfinite(nb), nb, 0).sum(0) / np.maximum(cnt, 1)
        F = np.where(bad & (cnt > 0), avg, F)

    def win(A, r, fn):
        Ap = np.pad(A, r, mode="edge")
        st = [Ap[r + dy:r + dy + A.shape[0], r + dx:r + dx + A.shape[1]] for dy in range(-r, r + 1) for dx in range(-r, r + 1)]
        return fn(np.stack(st), 0)
    F = win(win(F, 5, np.min), 5, np.max)                # 열기: 움푹(뒤로 깊은) 곳 지움
    for _ in range(6):                                    # 흐리게 (코·입술 굴곡 낮춤)
        F = win(F, 1, np.mean)
    # 가운데는 높이면으로, 테두리(귀·턱선 쪽)는 원래 모양으로 서서히
    ex = Wc[:, 0] / 0.075
    ez = (Wc[:, 2] - (hz + 0.06)) / 0.11
    wgt = np.clip((1.0 - np.sqrt(ex ** 2 + ez ** 2)) / 0.25, 0, 1) * sel
    fi = F[np.clip(((Wc[:, 2] - z0) / g).astype(int), 0, nz - 1), np.clip(((Wc[:, 0] - x0) / g).astype(int), 0, nx - 1)]
    newy = np.where(wgt > 0, (1 - wgt) * Wc[:, 1] + wgt * fi, Wc[:, 1])
    Wc[:, 1] = np.minimum(newy, Wc[:, 1]) if False else newy
    co = (Wc - Mb[:3, 3]) @ np.linalg.inv(Mb[:3, :3]).T
    for v, c in zip(body.data.vertices, co):
        v.co = c
    body.data.update()
    print("얼굴 앞면 다듬음: 정점", int((wgt > 0).sum()))

SKIP = ("piping", "mic_tip")     # 마이크는 3D 그대로 (그림 마이크는 paint_bake 가 얼굴에서 뺌)
paint = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in SKIP and len(o.data.polygons) > 0
         and not o.name.startswith(("floor", "ground"))]
TEX = {"body": 2048, "jacket": 2048, "pants": 2048, "hair": 2048, "ponytail": 1024, "shoe_L": 1024, "shoe_R": 1024,
       "tee": 1024}

# 두께(SOLIDIFY)가 맨 앞이면 먼저 적용: 안쪽 겹이 바깥 겹과 같은 펼침 자리를 쓰면 가려진 안쪽 색이 바깥을 덮음
for o in paint:
    if o.modifiers and o.modifiers[0].type == "SOLIDIFY":
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)

# ── 펼침 지도 'paint' ──
for o in paint:
    uv = o.data.uv_layers.get("paint") or o.data.uv_layers.new(name="paint")
    o.data.uv_layers.active = uv
    uv.active_render = True
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

# ── 그림 자세 ──
rig = bpy.data.objects["rig"]
pbs = rig.pose.bones


def aim(bname, tip_name, target_dir):
    """bname 뼈를 돌려 (bname 머리 → tip_name 머리) 방향을 target_dir(세계) 로."""
    bpy.context.view_layer.update()
    pb = pbs[bname]
    h = rig.matrix_world @ pb.head
    t = rig.matrix_world @ pbs[tip_name].head
    R = (t - h).normalized().rotation_difference(Vector(target_dir).normalized())
    Mw = rig.matrix_world @ pb.matrix
    Mw = Matrix.Translation(h) @ R.to_matrix().to_4x4() @ Matrix.Translation(-h) @ Mw
    pb.matrix = rig.matrix_world.inverted() @ Mw
    bpy.context.view_layer.update()


# 그림(앞·옆)에서 잰 방향: 위팔은 살짝 벌리고 조금 뒤로, 아래팔은 조금 앞으로 (x 바깥, y 뒤, z 위)
for s, sx in (("L", 1), ("R", -1)):
    aim(f"upperarm01.{s}", f"lowerarm01.{s}", (sx * 0.15, 0.10, -1.0))
    aim(f"lowerarm01.{s}", f"wrist.{s}", (sx * 0.16, -0.15, -1.0))
    aim(f"wrist.{s}", f"finger3-1.{s}", (sx * 0.10, -0.05, -1.0))
    aim(f"upperleg01.{s}", f"lowerleg01.{s}", (sx * -0.01, 0.04, -1.0))     # 다리는 거의 곧게 (그림은 발을 덜 벌림)
    aim(f"lowerleg01.{s}", f"foot.{s}", (sx * -0.01, 0.03, -1.0))
pbs["head"].scale = (HEAD, HEAD, HEAD)
pbs["head"]["keep_scale"] = HEAD
bpy.context.view_layer.update()

# ── 그 자세의 겉면 내보내기 ──
dg = bpy.context.evaluated_depsgraph_get()


def base_color(m):
    if m is None:
        return (0.5, 0.5, 0.5)
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                return tuple(n.inputs["Base Color"].default_value[:3])
    return tuple(m.diffuse_color[:3])


info = {}
for o in paint:
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    me.calc_loop_triangles()
    if "paint" not in me.uv_layers:
        oe.to_mesh_clear()
        continue
    Mw = np.array(o.matrix_world)
    co = np.array([v.co[:] for v in me.vertices])
    no = np.array([v.normal[:] for v in me.vertices])
    P = co @ Mw[:3, :3].T + Mw[:3, 3]
    N = no @ np.linalg.inv(Mw[:3, :3])
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    uvd = me.uv_layers["paint"].data
    tv = np.array([t.vertices[:] for t in me.loop_triangles])
    tl = np.array([t.loops[:] for t in me.loop_triangles])
    UV = np.array([d.uv[:] for d in uvd])
    tm = np.array([t.material_index for t in me.loop_triangles])
    cols = np.array([base_color(m) for m in o.data.materials] or [(0.5, 0.5, 0.5)])
    np.savez_compressed(DATA / f"{o.name}.npz", P=P, N=N, tv=tv, tuv=UV[tl], tcol=cols[np.clip(tm, 0, len(cols) - 1)])
    info[o.name] = {"tris": int(len(tv)), "tex": TEX.get(o.name, 512)}
    oe.to_mesh_clear()

# 그림 관절과 맞출 3D 관절 (그림 쪽 이름 → 3D 위치)
W = lambda n: list(rig.matrix_world @ pbs[n].head)
J = {}
for s, S in (("l", "L"), ("r", "R")):
    J.update({f"shoulder_{s}": W(f"upperarm01.{S}"), f"elbow_{s}": W(f"lowerarm01.{S}"), f"wrist_{s}": W(f"wrist.{S}"),
              f"hip_{s}": W(f"upperleg01.{S}"), f"knee_{s}": W(f"lowerleg01.{S}"), f"ankle_{s}": W(f"foot.{S}"),
              f"toe_{s}": W(f"toe3-1.{S}"), f"eye_{s}": W(f"eye.{S}")})
J["chest"] = list((Vector(J["shoulder_l"]) + Vector(J["shoulder_r"])) / 2)
J["pelvis"] = list((Vector(J["hip_l"]) + Vector(J["hip_r"])) / 2)
allP = np.vstack([np.load(DATA / f"{n}.npz")["P"] for n in info])
J["top_z"] = float(allP[:, 2].max())
J["sole_z"] = float(allP[:, 2].min())
(DATA / "prep.json").write_text(json.dumps({"objects": info, "joints": J, "head_scale": HEAD}, indent=1))

# ── 재질: 구운 그림을 그대로 (발광), 툰 변환 건너뜀 ──
for o in paint:
    if o.name not in info:
        continue
    m = bpy.data.materials.new(f"paint_{o.name}")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "paint"
    tx = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str((DATA / f"{o.name}.png").resolve()), check_existing=True) \
        if (DATA / f"{o.name}.png").exists() else bpy.data.images.new(f"{o.name}.png", 8, 8)
    if not (DATA / f"{o.name}.png").exists():
        img.filepath = str((DATA / f"{o.name}.png").resolve())
        img.source = "FILE"
    tx.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(uvn.outputs[0], tx.inputs[0])
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    #   그림에 투명(알파)이 있으면 잘라냄 (머리카락 껍질의 피부 자리)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tx.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    m.blend_method = "CLIP"
    m.shadow_method = "CLIP"
    m["toon"] = 1
    for i in range(len(o.material_slots)):
        o.material_slots[i].material = m
    if not o.material_slots:
        o.data.materials.append(m)

# 자세는 쉬는 자세로 돌려 저장 (애니메이션이 덮어씀). 머리 크기는 keep_scale 로 남김
for pb in pbs:
    pb.matrix_basis = Matrix()
pbs["head"].scale = (HEAD, HEAD, HEAD)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("준비 끝", OUT_BLEND, {k: v["tris"] for k, v in info.items()})
