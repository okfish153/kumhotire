"""툰(셀) 셰이딩 — 3D 티를 줄여 그림처럼 보이게 (Blender EEVEE 안에서 실행).

* 재질: 빛을 받는 정도를 2~3단으로 끊어 칠함 (밝은 면 = 원래 색 그대로, 그늘 = 조금 어둡고 따뜻하게).
  밝은 면이 브랜드 색과 똑같이 나오도록 빛 계산 결과를 색에 곱하지 않고 단계만 가져온다.
* 외곽선: 뒤집은 껍데기(inverted hull) — 몸보다 조금 큰 껍데기를 뒷면만 진한 갈색으로 그림.

  import toon; toon.apply(scene)
"""
from __future__ import annotations

import bpy

NO_OUTLINE = ("eyes", "iris", "pupil", "glint", "brow", "lash", "teeth", "sclera", "lip")


def _base_color(b):
    sock = b.inputs["Base Color"]
    if sock.is_linked:
        return sock.links[0].from_socket, None
    return None, tuple(sock.default_value)


def toon_material(m, lo=0.0, hi=1.0, shadow=0.66, mid=0.83, warm=(1.0, 0.9, 0.88)):
    if not m or not m.use_nodes or m.get("toon"):
        return
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if b is None or out is None:
        return
    link_col, col = _base_color(b)
    emis = b.inputs.get("Emission Strength")
    glow = emis is not None and emis.default_value > 0.5          # 눈 반짝임 같은 발광 재질은 그대로 밝게
    metal = b.inputs["Metallic"].default_value > 0.5
    N = nt.nodes
    dif = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB")
    bw = N.new("ShaderNodeRGBToBW")
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    el = ramp.color_ramp.elements
    sh = tuple(shadow * w for w in warm)
    # 두 단(밝은 면 / 따뜻한 그늘) + 경계에 아주 얇은 중간색 → 애니메이션 그림체
    el[0].position, el[0].color = 0.0, (*sh, 1)
    el[1].position, el[1].color = 0.24, (*sh, 1)
    e2 = el.new(0.31)
    e2.color = (mid, mid, mid * 0.98, 1)
    e3 = el.new(0.38)
    e3.color = (1, 1, 1, 1)
    if metal:                                                       # 쇠붙이는 반짝임 한 단 더
        e5 = el.new(0.8)
        e5.color = (1, 1, 1, 1)
        e6 = el.new(0.84)
        e6.color = (1.3, 1.3, 1.3, 1)
    mul = N.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    em = N.new("ShaderNodeEmission")
    nt.links.new(dif.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], bw.inputs["Color"])
    mr = N.new("ShaderNodeMapRange")                  # 빛 세기 → 0(그늘)~1(정면 빛)로 맞춤 (조명 세기와 무관하게)
    mr.inputs["From Min"].default_value = lo
    mr.inputs["From Max"].default_value = hi
    nt.links.new(bw.outputs["Val"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    if link_col is not None:
        nt.links.new(link_col, mul.inputs[6])
    else:
        mul.inputs[6].default_value = col
        dif.inputs["Color"].default_value = (1, 1, 1, 1)
    nt.links.new(ramp.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    if glow:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        em.inputs["Color"].default_value = (1, 1, 1, 1)
        nt.links.remove(em.inputs["Color"].links[0])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["toon"] = 1


def outline_material(color=(0.09, 0.05, 0.035)):
    m = bpy.data.materials.get("toon_outline")
    if m:
        return m
    m = bpy.data.materials.new("toon_outline")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    m.use_backface_culling = True
    return m


def apply(scene=None, width=0.0032):
    scene = scene or bpy.context.scene
    amb = 0.0
    w = scene.world
    if w and w.use_nodes and "Background" in w.node_tree.nodes and "toon_amb" not in w.node_tree.nodes:
        # 바탕은 카메라에 보이는 색 그대로, 몸을 비추는 주변광만 약하게 → 그늘 단계가 생김
        wt = w.node_tree
        bg = wt.nodes["Background"]
        out = next(n for n in wt.nodes if n.type == "OUTPUT_WORLD")
        dim = wt.nodes.new("ShaderNodeBackground")
        dim.name = "toon_amb"
        dim.inputs[0].default_value = (1, 1, 1, 1)
        dim.inputs[1].default_value = 0.35
        lp = wt.nodes.new("ShaderNodeLightPath")
        mix = wt.nodes.new("ShaderNodeMixShader")
        wt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        wt.links.new(dim.outputs[0], mix.inputs[1])
        wt.links.new(bg.outputs[0], mix.inputs[2])
        wt.links.new(mix.outputs[0], out.inputs["Surface"])
        amb = 0.35
    suns = sorted((o.data.energy for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), reverse=True)
    key = ((suns[0] + 0.5 * sum(suns[1:])) if suns else 1.0) / 3.14159   # 해 세기 E → 흰 면 밝기 E/π (실측)
    for m in bpy.data.materials:
        if m.name != "toon_outline":
            # 피부는 정말 등진 면만 그늘 (그림체 얼굴은 코·눈 밑 그늘이 거의 없음)
            k_ = 0.45 if m.name in ("skin", "lip") else 1.0
            if m.name.startswith("floor"):                 # 바닥: 바탕과 같은 크림색, 드리운 그림자만 진하게
                b_ = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b_ is not None and not b_.inputs["Base Color"].is_linked:
                    b_.inputs["Base Color"].default_value = (0.94, 0.86, 0.72, 1)
                k_ = 0.25
            if m.name in ("skin", "lip"):                 # 그림체 피부: 그늘을 옅게 (얼굴이 칙칙해지지 않게)
                toon_material(m, lo=amb, hi=amb + key * k_, shadow=0.80, mid=0.90)
            else:
                toon_material(m, lo=amb, hi=amb + key * k_)
    if width <= 0:                                  # 외곽선 없음 (그림 입힌 몸)
        return
    olm = outline_material()
    for ob in scene.objects:
        if ob.type != "MESH" or any(k in ob.name.lower() for k in NO_OUTLINE):
            continue
        if ob.name.lower().startswith(("floor", "ground")) or "toon_ol" in ob.modifiers:
            continue
        mats = ob.data.materials
        if olm.name not in [m.name for m in mats if m]:
            mats.append(olm)
        idx = [m.name if m else "" for m in mats].index(olm.name)
        mod = ob.modifiers.new("toon_ol", "SOLIDIFY")
        mod.thickness = width * (0.6 if "hair" in ob.name.lower() else 1.0)
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = idx
        mod.material_offset_rim = idx
        if "outline_w" in ob.vertex_groups:            # 정점 무게로 외곽선 굵기 조절 (0 = 선 없음)
            mod.vertex_group = "outline_w"
            mod.thickness_vertex_group = 0.0
    # 툰은 그림자 경계가 딱 떨어져야 그림 같음
    try:
        scene.eevee.use_soft_shadows = False
        scene.eevee.shadow_cube_size = "2048"
        scene.eevee.shadow_cascade_size = "2048"
    except AttributeError:
        pass
