"""motion_clean.json (+ face.json) → 정면 2D 부위 캐릭터 영상 (쇼츠 1080×1920 / 롱폼 1920×1080).

검사기(check_video)가 보정한 관절을 그대로 받아:
  1. 뼈마다 화면 각도를 구해 캐릭터 부위를 그 각도로 돌린다 (뼈 길이는 캐릭터 고유 비율)
  2. 골반 이동은 몸통 길이 단위로 옮기고, 발은 바닥선에 붙인다 (--jump일 때만 뜸)
  3. face.json이 있으면 눈(뜸·반·감음)·입(다묾·벌림·크게·미소) 그림을 바꿔 끼운다

캐릭터는 rig.json으로 정한다 (`cutout_rig.py` 설명, 예시 `assets/character/rig/front_placeholder/`).

사용:
  python3 -m motion.cutout 출력폴더/motion_clean.json output/motion/<이름>/cutout.mp4 \
      [--face 출력폴더/face.json] [--rig rig.json] [--size 1080x1920] [--bg 배경.png]
"""

from __future__ import annotations

import argparse
import json
import numpy as np
import math
import statistics
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw

from . import skeleton as S
from .cutout_rig import Rig

HERE = Path(__file__).resolve().parent
DEFAULT_RIG = HERE.parent / "assets/character/rig/front_placeholder/rig.json"
CREAM = (0xFF, 0xF8, 0xE7)

# 뼈 이름 → (시작, 끝). "_l" = 인물(캐릭터) 왼쪽 = 정면에서 화면 오른쪽
BONES = {
    "torso": ("mid_hip", "mid_shoulder"),
    "head": (S.R_EAR, S.L_EAR),
    "upper_arm_l": (S.L_SHOULDER, S.L_ELBOW), "forearm_l": (S.L_ELBOW, S.L_WRIST),
    "upper_arm_r": (S.R_SHOULDER, S.R_ELBOW), "forearm_r": (S.R_ELBOW, S.R_WRIST),
    "thigh_l": (S.L_HIP, S.L_KNEE), "shin_l": (S.L_KNEE, S.L_ANKLE),
    "thigh_r": (S.R_HIP, S.R_KNEE), "shin_r": (S.R_KNEE, S.R_ANKLE),
    "foot_l": (S.L_HEEL, S.L_TOE), "foot_r": (S.R_HEEL, S.R_TOE),
}
HEAD_TILT_LIMIT = 35.0


def _wrap(a: float) -> float:
    return (a + 180.0) % 360.0 - 180.0


def _pt(p, key):
    if key == "mid_hip":
        a, b = p[S.L_HIP], p[S.R_HIP]
    elif key == "mid_shoulder":
        a, b = p[S.L_SHOULDER], p[S.R_SHOULDER]
    else:
        return p[key]
    if a is None or b is None:
        return None
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _ok(q) -> bool:
    return q is not None and q[0] is not None and q[1] is not None


def face_state(face: dict | None, prev: dict | None = None) -> dict:
    """blendshape → 그림 상태. 얼굴을 못 읽은 프레임은 직전 상태 유지."""
    if not face:
        return prev or {"eyes": "open", "mouth": "closed"}
    blink = (face.get("eyeBlinkLeft", 0) + face.get("eyeBlinkRight", 0)) / 2
    jaw = face.get("jawOpen", 0)
    smile = (face.get("mouthSmileLeft", 0) + face.get("mouthSmileRight", 0)) / 2
    eyes = "closed" if blink > 0.55 else "half" if blink > 0.35 else "open"
    mouth = ("wide" if jaw > 0.45 else "open" if jaw > 0.15
             else "smile" if smile > 0.4 else "closed")
    return {"eyes": eyes, "mouth": mouth}


def track_from_clean(clean: dict, faces: dict | None = None, allow_jump: bool = False) -> list[dict]:
    """motion_clean.json → 프레임마다 {angles, root, lift, face}.

    angles: 뼈의 화면 각도(도, 0=오른쪽 90=아래). root: 골반 이동(몸통 길이 단위).
    lift: 발이 바닥에서 뜬 높이(몸통 길이 단위). 검사기가 발 닿음으로 본 프레임은 0.
    """
    frames = clean["image_px"]
    torso_lens, hips, lows = [], [], []
    for p in frames:
        if not p:
            continue
        h, s = _pt(p, "mid_hip"), _pt(p, "mid_shoulder")
        if _ok(h) and _ok(s):
            torso_lens.append(math.dist(h, s))
            hips.append(h)
        ys = [p[j][1] for j in (S.L_ANKLE, S.R_ANKLE) if _ok(p[j])]
        if ys:
            lows.append(max(ys))
    torso = statistics.median(torso_lens) if torso_lens else clean["height"] * 0.25
    base = ((statistics.median(x for x, _ in hips), statistics.median(y for _, y in hips))
            if hips else (clean["width"] / 2, clean["height"] / 2))
    lows.sort()
    floor_y = lows[int(len(lows) * 0.8)] if lows else None

    # 검사기의 발 닿음(뒤꿈치·발끝): 한 발이라도 닿아 있으면 뜬 게 아니다 (카메라 흔들림·줌을 점프로 오해하지 않게)
    contacts = list((clean.get("contacts") or {}).values())

    stretch_all = clean.get("bone_stretch") or {}   # motion_engine.project가 넣는 원근 줄임 비율
    facing_all = clean.get("facing_deg")             # project: 인물이 돌아선 각도 → 방향별 그림 고르기
    head_all = clean.get("head_angle")               # project: 3D에서 구한 고개 기울기 (옆모습에도 정확)
    depth_all = clean.get("bone_depth") or {}        # project: 그리는 순서용 깊이
    bend_all = clean.get("trunk_bend")               # project: 허리 휨 (도) → 두 마디 몸통
    hip_all = clean.get("hip_height")                # project: 엉덩이 높이 (서 있을 때 대비) → 디딘 발 IK

    fl = (faces or {}).get("face") or []
    foot_max = {}
    for s_, (hj, tj) in (("l", (S.L_HEEL, S.L_TOE)), ("r", (S.R_HEEL, S.R_TOE))):
        ls = sorted(math.dist(p[hj], p[tj]) for p in frames if p and _ok(p[hj]) and _ok(p[tj]))
        foot_max[s_] = ls[int(len(ls) * 0.95)] if ls else 0.0
    out, last, prev_ang, fstate = [], {b: None for b in BONES}, {}, None
    root, lift = (0.0, 0.0), 0.0
    for i, p in enumerate(frames):
        cur = dict(last)
        if p:
            for b, (s, e) in BONES.items():
                a0, a1 = _pt(p, s), _pt(p, e)
                if not (_ok(a0) and _ok(a1)) or (a0[0] == a1[0] and a0[1] == a1[1]):
                    continue
                a = math.degrees(math.atan2(a1[1] - a0[1], a1[0] - a0[0]))
                if b == "head":
                    # 옆모습처럼 두 귀가 겹쳐 보이면 귀 선은 의미가 없다 → 목에서 코 방향(위 = -90°)으로
                    sh_l, sh_r, nose = p[S.L_SHOULDER], p[S.R_SHOULDER], p[S.NOSE]
                    if all(_ok(q) for q in (sh_l, sh_r, nose)):
                        neck = ((sh_l[0] + sh_r[0]) / 2, (sh_l[1] + sh_r[1]) / 2)
                        ear_span = math.dist(a0, a1)
                        if ear_span < 0.25 * max(math.dist(neck, nose), 1e-6):
                            a = math.degrees(math.atan2(nose[1] - neck[1], nose[0] - neck[0])) + 90.0
                            a = _wrap(a)
                            if abs(a) > 90:      # 코가 목보다 아래로 보이면(숙임) 반대쪽 해석
                                a = _wrap(a + 180)
                if b == "head":
                    a = max(-HEAD_TILT_LIMIT, min(HEAD_TILT_LIMIT, _wrap(a)))
                if b in prev_ang:   # -179 → 181 점프 방지
                    a = prev_ang[b] + _wrap(a - prev_ang[b])
                prev_ang[b] = a
                cur[b] = a
            if head_all is not None and i < len(head_all) and head_all[i] is not None:
                a = max(-HEAD_TILT_LIMIT, min(HEAD_TILT_LIMIT, _wrap(head_all[i])))
                if "head" in prev_ang:
                    a = prev_ang["head"] + _wrap(a - prev_ang["head"])
                prev_ang["head"] = a
                cur["head"] = a
            h = _pt(p, "mid_hip")
            if _ok(h):
                root = ((h[0] - base[0]) / torso, (h[1] - base[1]) / torso)
            ys = [p[j][1] for j in (S.L_ANKLE, S.R_ANKLE) if _ok(p[j])]
            grounded = any(c[i] for c in contacts if i < len(c))
            if not allow_jump or grounded:   # 노인 운동에는 점프가 없어 기본은 항상 바닥에
                lift = 0.0
            elif ys and floor_y is not None:
                lift = max(0.0, (floor_y - max(ys)) / torso)
        last = cur
        fstate = face_state(fl[i] if i < len(fl) else None, fstate)
        st = {b: v[i] for b, v in stretch_all.items() if i < len(v)}
        if p:   # 발이 화면에서 보이는 길이 / 동작 전체 최대 (짧으면 카메라 쪽을 향함)
            for s_, (hj, tj) in (("l", (S.L_HEEL, S.L_TOE)), ("r", (S.R_HEEL, S.R_TOE))):
                if _ok(p[hj]) and _ok(p[tj]) and foot_max[s_] > 0:
                    st[f"foot_{s_}"] = math.dist(p[hj], p[tj]) / foot_max[s_]
        fr = {"t": i / clean["fps"], "angles": cur, "root": root, "lift": lift, "face": fstate, "stretch": st}
        if contacts:   # 디딘 발 (바닥 맞춤 기준). 키 순서 = 왼발, 오른발
            fr["contact"] = {k: bool(c[i]) for k, c in zip(("l", "r"), contacts) if i < len(c)}
        if facing_all is not None and i < len(facing_all):
            fr["facing"] = facing_all[i]
        if bend_all is not None and i < len(bend_all):
            fr["bend"] = bend_all[i]
        if hip_all is not None and i < len(hip_all):
            fr["hip_h"] = hip_all[i]
        if depth_all:
            fr["depth"] = {b: v[i] for b, v in depth_all.items() if i < len(v)}
        out.append(fr)
    # 고개: 몸통 기준 상대 각도에서 동작 전체의 평균을 뺀 값 (그림의 고개 자세가 기준 → 고개가 늘 뒤로 젖혀 보이지 않게)
    rels = [(f["angles"].get("head") - (f["angles"].get("torso") + 90.0)) for f in out
            if f["angles"].get("head") is not None and f["angles"].get("torso") is not None]
    if rels:
        rels_w = [_wrap(r) for r in rels]
        med = statistics.median(rels_w)
        for f in out:
            h, t = f["angles"].get("head"), f["angles"].get("torso")
            if h is not None and t is not None:
                f["angles"]["head_rel"] = max(-25.0, min(25.0, _wrap(h - (t + 90.0)) - med))
    return out


def sample(track: list[dict], t: float) -> dict:
    """출력 fps가 원본과 다를 때 시각 t로 보간."""
    if t <= track[0]["t"]:
        return track[0]
    if t >= track[-1]["t"]:
        return track[-1]
    lo, hi = 0, len(track) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if track[mid]["t"] <= t else (lo, mid)
    a, b = track[lo], track[hi]
    u = (t - a["t"]) / max(b["t"] - a["t"], 1e-9)
    ang = {}
    for k, va in a["angles"].items():
        vb = b["angles"].get(k)
        ang[k] = (vb if va is None else va) if (va is None or vb is None) else va + _wrap(vb - va) * u
    lerp = lambda x, y: x + (y - x) * u
    st = {k: lerp(v, b.get("stretch", {}).get(k, v)) for k, v in a.get("stretch", {}).items()}
    near = a if u < 0.5 else b
    out = {"t": t, "angles": ang, "root": (lerp(a["root"][0], b["root"][0]), lerp(a["root"][1], b["root"][1])),
           "lift": lerp(a["lift"], b["lift"]), "face": near["face"], "stretch": st}
    if "facing" in a:
        out["facing"] = a["facing"] + _wrap(b.get("facing", a["facing"]) - a["facing"]) * u
    if "depth" in near:
        out["depth"] = near["depth"]
    if "contact" in near:
        out["contact"] = near["contact"]
    if "bend" in a and "bend" in b:
        out["bend"] = lerp(a["bend"], b["bend"])
    if "hip_h" in a and "hip_h" in b:
        out["hip_h"] = lerp(a["hip_h"], b["hip_h"])
    return out


class RigSet:
    """방향별 리그 묶음(views.json): 프레임마다 인물이 돌아선 각도로 정면·3/4·옆·뒤 그림을 고르고,
    반대쪽을 보면 좌우를 뒤집어 쓴다. 경계에서 그림이 깜빡이지 않게 8° 여유(히스테리시스)를 둔다."""

    def __init__(self, views_json: Path, size):
        cfg = json.loads(Path(views_json).read_text(encoding="utf-8"))
        base = Path(views_json).parent
        self.facing = cfg["facing"]                 # 그림의 방향 각도 (오른쪽을 보는 쪽 +)
        self.rigs = {}
        ref = None                                   # 색 기준: 정면 몸 그림의 피부·재킷·검정 가운데 색
        fdir = (base / cfg["views"]["front"]).parent if "front" in cfg["views"] else None
        if fdir is not None and (fdir / "mesh_body.png").exists():
            from .mesh_rig import class_medians
            ref = class_medians(np.array(Image.open(fdir / "mesh_body.png").convert("RGBA")))
        for v, rel in cfg["views"].items():
            vdir = (base / rel).parent
            if (vdir / "mesh.json").exists():          # 이어진 메시 리그가 있으면 그것 (관절에서 갈라지지 않음)
                from .mesh_rig import MeshRig
                mk = lambda m, vd=vdir, r=(ref if v != "front" else None): MeshRig(vd, size, mirror=m, color_ref=r)
            else:
                mk = lambda m, p=str(base / rel): Rig(p, size, mirror=m).prepare()
            self.rigs[(v, False)] = mk(False)
            if 0 < abs(self.facing[v]) < 180:
                self.rigs[(v, True)] = mk(True)
        self.cur = None
        self.prev = None          # 방향이 바뀔 때 앞 그림에서 천천히 넘어가기 (뚝 끊기지 않게)
        self.fade = 0
        self.FADE_N = 2
        self.MORPH_N = 3          # 방향 바뀜 앞뒤 3프레임씩 (30fps 에서 0.2초) 모핑
        self.morphs = {}
        self.sched = None

    def choose(self, facing: float | None):
        if facing is None:
            return self.rigs[("front", False)]
        f = _wrap(facing)
        cands = []
        for (v, m) in self.rigs:
            a = -self.facing[v] if m else self.facing[v]
            cands.append((abs(_wrap(f - a)), (v, m)))
        cands.sort()
        best = cands[0][1]
        if self.cur is not None and self.cur != best:
            a_cur = -self.facing[self.cur[0]] if self.cur[1] else self.facing[self.cur[0]]
            if abs(_wrap(f - a_cur)) < cands[0][0] + 8:
                best = self.cur
        self.cur = best
        return self.rigs[best]

    def plan(self, poses: list[dict], window: int = 8) -> list:
        """미리 프레임별 그림을 정한다. 각도로 정한 전환 시점 앞뒤 window 프레임 안에서
        두 그림의 실루엣이 가장 많이 겹치는 순간(대개 두 다리가 지나치는 순간)으로 옮겨
        바꾼다 → 겹쳐 보이는 '유령'이 거의 없다."""
        self.cur = None
        raw = []
        for p in poses:
            self.choose(p.get("facing"))
            raw.append(self.cur)
        self.cur = None
        sched = list(raw)
        sw = [i for i in range(1, len(raw)) if raw[i] != raw[i - 1]]

        def sil(key, pose):
            c = Image.new("RGBA", self.rigs[key].canvas_size if hasattr(self.rigs[key], "canvas_size") else (1080, 1920), (0, 0, 0, 0))
            self.rigs[key].render(pose, c)
            return np.asarray(c.reduce(4))[..., 3] > 128

        for n, s in enumerate(sw):
            a, b = raw[s - 1], raw[s]
            lo = max(1, s - window, (sw[n - 1] + 2) if n else 1)
            hi = min(len(raw) - 1, s + window, (sw[n + 1] - 2) if n + 1 < len(sw) else len(raw) - 1)
            best, best_sc = s, -1.0
            for j in range(lo, hi + 1):
                ma, mb = sil(a, poses[j]), sil(b, poses[j])
                iou = (ma & mb).sum() / max(1, (ma | mb).sum())
                sc = iou - 0.004 * abs(j - s)
                if sc > best_sc:
                    best, best_sc = j, sc
            for j in range(lo, hi + 1):
                sched[j] = a if j < best else b
        self.sched = sched
        # 바뀌는 순간 앞뒤 MORPH_N 프레임은 두 그림을 윤곽 맞춰 서서히 변형 (motion/morph.py)
        self.morphs = {}
        M = self.MORPH_N
        sw2 = [i for i in range(1, len(sched)) if sched[i] != sched[i - 1]]
        for n, s in enumerate(sw2):
            lo = max(0, s - M, (sw2[n - 1] + sw2[n]) // 2 if n else 0)
            hi = min(len(sched), s + M, (sw2[n] + sw2[n + 1]) // 2 if n + 1 < len(sw2) else len(sched))
            for j in range(lo, hi):
                k = (j - lo + 0.5) / (hi - lo)
                self.morphs[j] = (sched[s - 1], sched[s], k * k * (3 - 2 * k))
        self.frame = 0
        return sched

    def render(self, pose, canvas):
        mo = self.morphs.get(getattr(self, "frame", -1)) if getattr(self, "sched", None) is not None else None
        if mo is not None:                          # 윤곽 맞춘 모핑으로 그림 바꾸기
            from .morph import morph
            a_key, b_key, k = mo
            la = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            lb = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            self.rigs[a_key].render(pose, la)
            self.rigs[b_key].render(pose, lb)
            mixed = morph(np.asarray(la), np.asarray(lb), k)
            canvas.alpha_composite(Image.fromarray(mixed)) if canvas.mode == "RGBA" else canvas.paste(
                Image.fromarray(mixed[..., :3]), (0, 0), Image.fromarray(mixed[..., 3]))
            self.cur = self.sched[self.frame]
            self.frame += 1
            self.prev, self.fade = None, 0
            return None
        before = self.cur
        sched = getattr(self, "sched", None)
        if sched is not None and self.frame < len(sched):
            self.cur = sched[self.frame]
            self.frame += 1
            rig = self.rigs[self.cur]
        else:
            rig = self.choose(pose.get("facing"))
        if before is not None and self.cur != before:
            self.prev, self.fade = before, self.FADE_N
        if self.fade > 0 and self.prev is not None:
            base = canvas.copy()
            old = base.copy()
            self.rigs[self.prev].render(pose, old)
            rig.render(pose, canvas)
            k = 1 - self.fade / (self.FADE_N + 1)      # 새 그림 비중 0 → 1
            k = k * k * (3 - 2 * k)
            canvas.paste(Image.blend(old, canvas, k))
            self.fade -= 1
            return None
        return rig.render(pose, canvas)


def _chair_layer(rigset: "RigSet", pose0: dict, size):
    """첫 프레임(앉은 자세)의 엉덩이 아래 나무 의자 그림 (RGBA)과 미터당 픽셀."""
    from .props import draw_chair
    r = rigset.choose(pose0.get("facing"))
    rigset.cur = None
    if not hasattr(r, "_transforms"):
        return None, 1.0
    A, t = r._transforms(pose0)
    hip = 0.5 * ((A["torso"] @ r.J["hip_l"] + t["torso"]) + (A["torso"] @ r.J["hip_r"] + t["torso"]))
    hip_rest = (r.cfg["sole"] - 0.5 * (r.J["hip_l"][1] + r.J["hip_r"][1])) * r.scale
    ppm = hip_rest / 0.86                               # 서 있을 때 엉덩이 높이 ≈ 0.86m
    gy = r.cfg.get("ground", 0.875) * size[1]
    seat_h = max(0.3, (gy - (hip[1] + 0.10 * ppm)) / ppm)   # 고관절 아래 10cm = 엉덩이 바닥
    return draw_chair(size, hip, gy, ppm, float(pose0.get("facing") or 0.0), seat_h=seat_h), ppm


def background(spec: str | None, size: tuple[int, int]) -> Image.Image:
    W, H = size
    if spec and Path(spec).exists():
        bg = Image.open(spec).convert("RGB")
        s = max(W / bg.width, H / bg.height)
        bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.LANCZOS)
        x, y = (bg.width - W) // 2, (bg.height - H) // 2
        return bg.crop((x, y, x + W, y + H)).convert("RGBA")
    bg = Image.new("RGBA", size, CREAM + (255,))   # 채널 바탕 크림
    d = ImageDraw.Draw(bg)
    d.line([(0, int(H * 0.875)), (W, int(H * 0.875))], fill=(200, 186, 160), width=max(2, H // 400))
    return bg


def render(clean_path: Path, out: Path, face_path: Path | None = None, rig_path: Path = DEFAULT_RIG,
           size=(1080, 1920), fps: int = 30, bg: str | None = None, crf: int = 18,
           allow_jump: bool = False, chair: bool | None = None) -> Path:
    clean = json.loads(Path(clean_path).read_text(encoding="utf-8"))
    faces = json.loads(Path(face_path).read_text(encoding="utf-8")) if face_path else None
    track = track_from_clean(clean, faces, allow_jump)
    if not track:
        raise SystemExit("동작 프레임이 없습니다")
    if not Path(rig_path).exists() and Path(rig_path) == DEFAULT_RIG:
        from .cutout_placeholder import make
        make(DEFAULT_RIG.parent)
    rig_path = Path(rig_path)
    if rig_path.is_dir():
        rig_path = rig_path / ("views.json" if (rig_path / "views.json").exists() else "rig.json")
    rig = RigSet(rig_path, size) if rig_path.name == "views.json" else Rig(str(rig_path), size).prepare()
    base = background(bg, size)
    if chair is None:                                   # 앉은 자세로 시작하면 의자를 자동으로
        h0 = track[0].get("hip_h") if track else None
        chair = h0 is not None and h0 < 0.7
    chair_img, chair_dx = None, None
    if chair and isinstance(rig, RigSet):
        chair_img, ppm = _chair_layer(rig, track[0], size)
        shift = clean.get("root_shift_m")              # 인물을 화면 가운데에 둔 만큼 의자를 반대로 (걸어 나가면 의자가 뒤로 멀어짐)
        if chair_img is not None and shift:
            chair_dx = [-(v - shift[0]) * ppm for v in shift]
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = size
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = max(1, round(len(track) / clean["fps"] * fps))
    if isinstance(rig, RigSet):
        rig.plan([sample(track, i / fps) for i in range(n)])
    t0 = time.time()
    for i in range(n):
        canvas = base.copy()
        if chair_img is not None:
            k = min(len(chair_dx) - 1, round(i / fps * clean["fps"])) if chair_dx else 0
            dx = int(round(chair_dx[k])) if chair_dx else 0
            canvas.paste(chair_img, (dx, 0), chair_img)
        rig.render(sample(track, i / fps), canvas)
        proc.stdin.write(canvas.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg 인코딩 실패")
    print(f"{n}프레임 ({n / fps:.1f}초) {time.time() - t0:.1f}초 걸림 → {out}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="motion_clean.json → 정면 2D 캐릭터 영상")
    ap.add_argument("clean", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--face", type=Path, help="motion.face 결과 face.json")
    ap.add_argument("--rig", type=Path, default=DEFAULT_RIG, help="rig.json 또는 방향별 묶음 views.json(폴더도 됨)")
    ap.add_argument("--size", default="1080x1920", help="쇼츠 1080x1920 / 롱폼 1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--bg", help="배경 그림 (없으면 채널 크림 바탕)")
    ap.add_argument("--jump", action="store_true", help="발이 뜨는 동작 표현 (기본: 항상 바닥에 붙임)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    render(a.clean, a.out, a.face, a.rig, (w, h), a.fps, a.bg, allow_jump=a.jump)


if __name__ == "__main__":
    main()
