"""3D 트레이너 만들기 (Blender 안에서 실행).

MakeHuman 기본 인체(CC0)에 체형 자료를 얹어 20대 후반 여성으로 맞추고, 기본 뼈대·뼈 무게를 붙인 뒤
채널 트레이너 의상(짙은 초록 재킷·노란 테두리·검정 바지·흰 운동화·포니테일·헤드셋·초시계)을 입힌다.

  blender -b -P build_trainer.py -- <MakeHuman data 폴더> <저장할 .blend>
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

UNIT = 0.1          # MakeHuman 단위(데시미터) → 미터


def mh_to_bl(p):
    """MakeHuman(Y 위, 앞 +Z) → Blender(Z 위, 앞 -Y), 미터."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * UNIT


def read_obj(path):
    V, VT, F, FT, G = [], [], [], [], []
    g = None
    for line in open(path, encoding="utf-8"):
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("vt "):
            VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith("g "):
            g = line.split()[1]
        elif line.startswith("f "):
            vs, ts = [], []
            for tok in line.split()[1:]:
                a = tok.split("/")
                vs.append(int(a[0]) - 1)
                ts.append(int(a[1]) - 1 if len(a) > 1 and a[1] else -1)
            F.append(vs)
            FT.append(ts)
            G.append(g)
    return np.array(V), np.array(VT), F, FT, G


def apply_target(V, path, w):
    if w == 0:
        return
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        a = line.split()
        V[int(a[0])] += w * np.array([float(a[1]), float(a[2]), float(a[3])])


def build(mh: Path, out: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V, VT, F, FT, G = read_obj(mh / "3dobjs/base.obj")
    T = mh / "targets/macrodetails"
    # 한국 20대 후반 여성 기준: 동양인 비중 크게, 마른 편(체중 슬라이더 평균→마름 45%), 키 조금 작게(160cm대)
    apply_target(V, T / "universal-female-young-averagemuscle-averageweight.target", 0.55)
    apply_target(V, T / "universal-female-young-averagemuscle-minweight.target", 0.45)
    apply_target(V, T / "asian-female-young.target", 0.95)
    apply_target(V, T / "caucasian-female-young.target", 0.05)
    prop = T / "proportions/female-young-averagemuscle-averageweight-idealproportions.target"
    if prop.exists():
        apply_target(V, prop, 0.5)
    # 애니메이션 느낌: 큰 눈·작은 코 (기준 그림처럼)
    TG = mh / "targets"
    for rel, w in (("eyes/l-eye-scale-incr", 0.9), ("eyes/r-eye-scale-incr", 0.9),
                   ("eyes/l-eye-height2-incr", 0.6), ("eyes/r-eye-height2-incr", 0.6),
                   ("eyes/l-eye-epicanthus-out", 0.5), ("eyes/r-eye-epicanthus-out", 0.5),
                   # 머리: 실제 사람 비율 쪽으로 작고 날씬하게 (2026-12-19 사용자: 얼굴 통이 커서 두꺼워 보임)
                   #   키우는 타깃을 빼면 너비/두께 지수가 0.84~0.89 안 (국가기술표준원 인체치수조사, 한국인 단두형)
                   ("head/head-oval", 0.5),
                   ("forehead/forehead-temple-decr", 0.3),
                   ("head/head-age-decr", 0.5),
                   ("nose/nose-scale-horiz-decr", 0.4), ("nose/nose-scale-vert-decr", 0.3),
                   ("nose/nose-scale-depth-decr", 0.3), ("neck/neck-scale-horiz-decr", 0.3),
                   # 체형: 서양식 굴곡(넓은 골반·굵은 허벅지·큰 가슴)을 줄여 곧고 가는 선으로
                   ("breast/female-young-averagemuscle-averageweight-mincup-averagefirmness", 0.55),
                   ("hip/hip-scale-horiz-decr", 0.45), ("buttocks/buttocks-volume-decr", 0.45),
                   ("armslegs/l-upperleg-fat-decr", 0.6), ("armslegs/r-upperleg-fat-decr", 0.6),
                   ("armslegs/l-upperleg-scale-horiz-decr", 0.3), ("armslegs/r-upperleg-scale-horiz-decr", 0.3),
                   ("armslegs/l-lowerleg-fat-decr", 0.4), ("armslegs/r-lowerleg-fat-decr", 0.4),
                   ("armslegs/l-upperarm-fat-decr", 0.4), ("armslegs/r-upperarm-fat-decr", 0.4),
                   ("torso/torso-scale-horiz-decr", 0.15), ("torso/torso-scale-depth-decr", 0.2),
                   ("stomach/stomach-pregnant-decr", 0.3),
                   # 얼굴: 갸름한 턱(V선), 낮고 작은 코, 얇은 볼, 순한 눈매
                   ("chin/chin-width-decr", 0.35), ("chin/chin-prominent-decr", 0.3), ("chin/chin-height-decr", 0.2),
                   ("cheek/l-cheek-bones-decr", 0.35), ("cheek/r-cheek-bones-decr", 0.35),
                   ("cheek/l-cheek-volume-decr", 0.25), ("cheek/r-cheek-volume-decr", 0.25),
                   ("nose/nose-hump-decr", 0.5), ("nose/nose-point-up", 0.3), ("nose/nose-greek-decr", 0.3),
                   ("nose/nose-trans-backward", 0.25),
                   # 갸름한 V라인·작은 코 (그림체 얼굴)
                   ("head/head-invertedtriangular", 0.4), ("chin/chin-triangle", 0.3),
                   ("chin/chin-bones-decr", 0.3), ("head/head-fat-decr", 0.6),
                   ("nose/nose-flaring-decr", 0.5), ("nose/nose-nostrils-width-decr", 0.5),
                   ("nose/nose-volume-decr", 0.3),
                   ("mouth/mouth-scale-horiz-decr", 0.2), ("mouth/mouth-angles-up", 0.5),
                   ("eyes/l-eye-corner1-up", 0.2), ("eyes/r-eye-corner1-up", 0.2),
                   ("forehead/forehead-scale-vert-decr", 0.2)):
        p = TG / f"{rel}.target"
        if p.exists():
            apply_target(V, p, w)
    skel = json.loads((mh / "rigs/default.mhskel").read_text(encoding="utf-8"))
    joints = {k: V[v].mean(0) for k, v in skel["joints"].items()}

    # ── 몸 메시 (보조 메시는 따로: 바지 = 쫄바지 보조, 눈·속눈썹·치아는 남김) ──
    keep_groups = {"body": "body", "helper-l-eye": "eyes", "helper-r-eye": "eyes",
                   "helper-upper-teeth": "teeth", "helper-lower-teeth": "teeth",
                   "helper-tights": "tights", "helper-hair": "haircap",
                   "helper-l-eyelashes-1": "lashes", "helper-r-eyelashes-1": "lashes"}
    Vb = mh_to_bl(V)
    weights = json.loads((mh / "rigs/default_weights.mhw").read_text(encoding="utf-8"))["weights"]
    objs = {}
    for part in sorted(set(keep_groups.values())):
        fi = [i for i, g in enumerate(G) if keep_groups.get(g) == part]
        used = sorted({v for i in fi for v in F[i]})
        remap = {v: k for k, v in enumerate(used)}
        me = bpy.data.meshes.new(part)
        me.from_pydata([tuple(Vb[v]) for v in used], [], [[remap[v] for v in F[i]] for i in fi])
        uv = me.uv_layers.new(name="UV")
        li = 0
        for i in fi:
            for t in FT[i]:
                uv.data[li].uv = VT[t] if t >= 0 else (0, 0)
                li += 1
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(part, me)
        bpy.context.scene.collection.objects.link(ob)
        usedset = set(used)
        for bone, lst in weights.items():
            vg = None
            for v, w in lst:
                if v in usedset:
                    if vg is None:
                        vg = ob.vertex_groups.new(name=bone)
                    vg.add([remap[v]], w, "REPLACE")
        ob["mh_index"] = json.dumps(used) if part == "body" else ""
        objs[part] = ob

    # ── 뼈대 ──
    arm = bpy.data.armatures.new("rig")
    rig = bpy.data.objects.new("rig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    jb = {k: Vector(mh_to_bl(v)) for k, v in joints.items()}
    for name, b in skel["bones"].items():
        eb = arm.edit_bones.new(name)
        eb.head, eb.tail = jb[b["head"]], jb[b["tail"]]
        if (eb.tail - eb.head).length < 1e-5:
            eb.tail = eb.head + Vector((0, 0, 0.01))
    for name, b in skel["bones"].items():
        if b["parent"]:
            arm.edit_bones[name].parent = arm.edit_bones[b["parent"]]
            arm.edit_bones[name].use_connect = False
        pl = skel["planes"].get(b.get("rotation_plane", ""), None) if isinstance(b.get("rotation_plane"), str) else None
        if pl and all(j in jb for j in pl):
            p1, p2, p3 = (jb[j] for j in pl)
            n = (p2 - p1).cross(p3 - p2)
            if n.length > 1e-8:
                arm.edit_bones[name].align_roll(n.normalized())
    bpy.ops.object.mode_set(mode="OBJECT")
    for ob in objs.values():
        ob.parent = rig
        mod = ob.modifiers.new("arm", "ARMATURE")
        mod.object = rig
    bpy.context.scene["mh_height"] = float(Vb[:, 2].max() - Vb[:, 2].min())
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print("저장", out, "키(m)", bpy.context.scene["mh_height"])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    build(Path(argv[0]), Path(argv[1]))
