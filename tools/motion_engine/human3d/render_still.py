"""3D 트레이너 정지 사진 (정면·3/4·옆·뒤) — 모습 확인용.

  blender -b <trainer.blend> -P render_still.py -- <출력 png> [엔진 EEVEE|WORKBENCH] [--real]
  기본은 툰(그림체) 셰이딩. --real이면 사실적 재질 그대로.
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
real = "--real" in argv
argv = [a for a in argv if a != "--real"]
out = argv[0]
engine = argv[1] if len(argv) > 1 else "BLENDER_EEVEE"
sc = bpy.context.scene
sc.render.engine = engine
sc.render.resolution_x, sc.render.resolution_y = 600, 1000
sc.render.film_transparent = False
if engine == "BLENDER_EEVEE":
    sc.eevee.taa_render_samples = 16
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
sc.view_settings.view_transform = "Standard"       # 브랜드 색 그대로 (AgX는 색이 빠짐)
sc.view_settings.look = "None"
world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 0.94, 0.82, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9

if "cam" not in bpy.data.objects:
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sun = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy = 1.2
    fill.data.angle = math.radians(30)
    fill.rotation_euler = (math.radians(65), 0, math.radians(140))
    sc.collection.objects.link(fill)
if not real:
    import os as _os
    sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import toon
    toon.apply(sc)   # 조명을 만든 뒤에 (빛 세기로 그늘 단계를 맞춤)
cam = bpy.data.objects["cam"]
sc.camera = cam
cam.data.lens = 85
import numpy as _np
H = max((ob.matrix_world @ Vector(c)).z for ob in sc.objects if ob.type == "MESH" and ob.name == "body" for c in ob.bound_box) if "body" in bpy.data.objects else 1.65
tiles = []
import os
base, ext = os.path.splitext(out)
for name, yaw, d, z in (("front", 0, 6.0, H * 0.55), ("tq", 35, 6.0, H * 0.55), ("side", 90, 6.0, H * 0.55),
                        ("back", 180, 6.0, H * 0.55), ("face", 20, 1.3, H * 0.93)):
    a = math.radians(yaw)
    # yaw 0 = 정면(-Y 쪽에서), 90 = 인물 왼쪽(+X)에서
    cam.location = Vector((d * math.sin(a), -d * math.cos(a), z))
    cam.rotation_euler = (math.radians(90), 0, a)
    sc.render.filepath = f"{base}_{name}{ext}"
    bpy.ops.render.render(write_still=True)
    tiles.append(sc.render.filepath)
print("완료", tiles)
