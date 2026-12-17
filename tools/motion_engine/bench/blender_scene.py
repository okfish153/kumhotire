"""Blender 안에서 실행: BVH → 마네킹 + 배경 + 카메라 → PNG 프레임.

blender -b -P blender_scene.py -- <bvh> <out_dir> <json 설정>
설정: {"yaw": 도(0=정면), "dist": m, "height": m, "fov": 가로 화각, "res": [w,h],
       "pan": 도(좌우 흔들기 폭), "zoom": 배율(끝 프레임 초점거리/처음), "samples": n}
카메라 정답(위치·회전·초점)도 camera.json으로 남긴다.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
bvh, out = argv[0], Path(argv[1])
cfg = json.loads(argv[2]) if len(argv) > 2 else {}
out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
bpy.ops.import_anim.bvh(filepath=bvh, global_scale=0.01, use_fps_scale=False,
                        update_scene_fps=True, update_scene_duration=True, rotate_mode="NATIVE")
arm = [o for o in scn.objects if o.type == "ARMATURE"][0]
if cfg.get("frame_end"):
    scn.frame_end = min(scn.frame_end, scn.frame_start + int(cfg["frame_end"]) - 1)
arm.data.pose_position = "REST"
bpy.context.view_layer.update()


def mat(name, rgb, rough=0.6, tex=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if tex:
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexChecker" if tex == "checker" else "ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 8.0 if tex == "checker" else 40.0
        if tex == "checker":
            t.inputs["Color1"].default_value = (*rgb, 1)
            t.inputs["Color2"].default_value = tuple(c * 0.55 for c in rgb) + (1,)
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = tuple(c * 0.6 for c in rgb) + (1,)
            ramp.color_ramp.elements[1].color = (*rgb, 1)
            nt.links.new(t.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


SKIN, SHIRT, PANTS, SHOE = (mat("skin", (0.80, 0.55, 0.42)), mat("shirt", (0.15, 0.35, 0.65)),
                            mat("pants", (0.12, 0.12, 0.14)), mat("shoe", (0.9, 0.9, 0.9)))
DARK = mat("dark", (0.05, 0.04, 0.04))


def bone_world(name, which):
    b = arm.data.bones[name]
    return arm.matrix_world @ (b.head_local if which == "head" else b.tail_local)


def attach(obj, bone):
    """현재 세계 위치를 유지한 채 뼈에 붙임 (뼈 공간 원점 = 뼈 끝)."""
    b = arm.data.bones[bone]
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    pm = arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    obj.matrix_parent_inverse = pm.inverted()


def capsule(a, b, r, m, bone):
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    if L < 1e-4:
        return
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=L, location=(a + b) / 2)
    c = bpy.context.object
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    for p in (a, b):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=20, ring_count=10)
        s = bpy.context.object
        s.data.materials.append(m)
        bpy.context.view_layer.update()
        attach(s, bone)
    c.data.materials.append(m)
    bpy.context.view_layer.update()
    attach(c, bone)


def sphere(p, r, m, bone, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=24, ring_count=12)
    s = bpy.context.object
    s.scale = scale
    s.data.materials.append(m)
    bpy.context.view_layer.update()
    attach(s, bone)
    return s


H = lambda n: bone_world(n, "head")
T = lambda n: bone_world(n, "tail")
# 팔다리
for side in "lr":
    capsule(H(f"{side}_shoulder"), H(f"{side}_elbow"), 0.05, SHIRT, f"{side}_shoulder")
    capsule(H(f"{side}_elbow"), H(f"{side}_wrist"), 0.04, SKIN, f"{side}_elbow")
    sphere(T(f"{side}_wrist") * 0.5 + H(f"{side}_wrist") * 0.5, 0.045, SKIN, f"{side}_wrist", (1, 1, 1.3))
    capsule(H(f"{side}_hip"), H(f"{side}_knee"), 0.075, PANTS, f"{side}_hip")
    capsule(H(f"{side}_knee"), H(f"{side}_ankle"), 0.055, PANTS, f"{side}_knee")
    capsule(H(f"{side}_ankle"), T(f"{side}_ankle"), 0.045, SHOE, f"{side}_ankle")
    capsule(H("chest"), H(f"{side}_shoulder"), 0.07, SHIRT, "chest")
    capsule(H("pelvis"), H(f"{side}_hip"), 0.09, PANTS, "pelvis")
# 몸통
capsule(H("pelvis"), H("spine"), 0.13, PANTS, "pelvis")
capsule(H("spine"), H("chest"), 0.14, SHIRT, "spine")
capsule(H("chest"), H("chest") * 0.4 + H("neck") * 0.6, 0.13, SHIRT, "chest")
capsule(H("neck"), H("head"), 0.045, SKIN, "neck")
# 머리 + 얼굴 (BVH 쉬는 자세: 인물 앞 = +Z(BVH) → Blender -Y)
hc = H("head") * 0.4 + T("head") * 0.6
left = (H("l_hip") - H("r_hip")).normalized()
fwd = left.cross(Vector((0, 0, 1))).normalized()
up = (T("head") - H("head")).normalized()
sphere(hc, 0.105, SKIN, "head", (1, 1, 1.15))
for s in (-1, 1):
    sphere(hc + fwd * 0.095 + left * 0.035 * s + up * 0.02, 0.014, DARK, "head")   # 눈
    sphere(hc + left * 0.1 * s, 0.025, SKIN, "head")                               # 귀
sphere(hc + fwd * 0.105 - up * 0.01, 0.018, SKIN, "head")                          # 코
sphere(hc - fwd * 0.02 + up * 0.07, 0.1, DARK, "head", (1, 1, 0.6))                # 머리카락
arm.data.pose_position = "POSE"

# 배경: 바닥 체커 + 뒷벽 무늬 (카메라 추적용 특징점)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat("floor", (0.75, 0.7, 0.6), tex="checker"))
for loc, rot in (((0, 8, 5), (math.radians(90), 0, 0)), ((0, -8, 5), (math.radians(90), 0, 0)),
                 ((8, 0, 5), (0, math.radians(90), 0)), ((-8, 0, 5), (0, math.radians(90), 0))):
    bpy.ops.mesh.primitive_plane_add(size=16, location=loc, rotation=rot)
    bpy.context.object.data.materials.append(mat("wall", (0.85, 0.82, 0.75), tex="noise"))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
scn.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 2.2

# 동작 중심 (프레임 처음~끝 골반 평균)
f0, f1 = scn.frame_start, scn.frame_end
cs = []
for f in range(f0, f1 + 1, max(1, (f1 - f0) // 20)):
    scn.frame_set(f)
    cs.append(arm.matrix_world @ arm.pose.bones["pelvis"].head)
center = sum(cs, Vector()) / len(cs)
center.z = 0.9

# 카메라: 처음 프레임 인물 정면(BVH +Z)에서 yaw만큼 돌아간 곳
yaw = math.radians(cfg.get("yaw", 0))
dist, hgt = cfg.get("dist", 4.5), cfg.get("height", 1.1)
scn.frame_set(f0)
hip_l = arm.matrix_world @ arm.pose.bones["l_hip"].head
hip_r = arm.matrix_world @ arm.pose.bones["r_hip"].head
face0 = (hip_l - hip_r).cross(Vector((0, 0, 1)))   # 왼쪽 × 위 = 앞
face0.z = 0
face0.normalize()
side0 = Vector((0, 0, 1)).cross(face0)
dirv = face0 * math.cos(yaw) + side0 * math.sin(yaw)
bpy.ops.object.camera_add(location=center + dirv * dist + Vector((0, 0, hgt - center.z)))
cam = bpy.context.object
scn.camera = cam
cam.data.sensor_fit = "HORIZONTAL"
cam.data.angle = math.radians(cfg.get("fov", 66))
lens0 = cam.data.lens
# 조명: 카메라 쪽 위에서 비춤 (인물 정면이 밝게)
bpy.ops.object.light_add(type="SUN", location=cam.location)
sun = bpy.context.object
sun.data.energy = 3.0
light_dir = (center - cam.location).normalized() + Vector((0.3, 0, -0.8))
sun.rotation_mode = "QUATERNION"
sun.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(light_dir.normalized())
bpy.ops.object.empty_add(location=center)
target = bpy.context.object
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
pan, zoom = cfg.get("pan", 0.0), cfg.get("zoom", 1.0)
n = f1 - f0
for f in range(f0, f1 + 1):
    u = (f - f0) / max(n, 1)
    if pan:   # 좌우로 흔들며 바라보기 (팬)
        target.location = center + side0 * dist * math.tan(math.radians(pan)) * math.sin(2 * math.pi * u)
        target.keyframe_insert("location", frame=f)
    if zoom != 1.0:
        cam.data.lens = lens0 * (1 + (zoom - 1) * u)
        cam.data.keyframe_insert("lens", frame=f)

w, h = cfg.get("res", [960, 540])
r = scn.render
r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
r.image_settings.file_format = "PNG"
r.filepath = str(out / "f_")
engine = cfg.get("engine", "BLENDER_EEVEE")
r.engine = engine
if engine == "CYCLES":
    scn.cycles.device = "CPU"
    scn.cycles.samples = cfg.get("samples", 12)
    scn.cycles.use_denoising = False
    scn.cycles.max_bounces = 2

# 카메라 정답 기록
recs = []
for f in range(f0, f1 + 1):
    scn.frame_set(f)
    M = cam.matrix_world
    recs.append({"frame": f, "matrix_world": [list(row) for row in M], "lens": cam.data.lens,
                 "sensor_width": cam.data.sensor_width})
(out / "camera.json").write_text(json.dumps({"fps": scn.render.fps, "res": [w, h], "frames": recs}))
bpy.ops.render.render(animation=True)
