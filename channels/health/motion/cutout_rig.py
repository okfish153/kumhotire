"""정면 2D 부위 분리(cut-out) 리그: 캐릭터 PNG 부위들을 뼈 각도대로 회전·배치.

`cutout.py`가 motion_clean.json의 관절에서 뼈 각도를 구해 이 리그로 그린다.
옆모습 트레이너 리그(`trainer_rig.py`, `assets/character/rig/side.json`)와는 별개의
**설정 파일(rig.json) 방식**이라, 캐릭터가 바뀌어도 그림과 rig.json만 바꾸면 된다.

rig.json 구조 (좌표는 각 부위 PNG의 픽셀 기준):
{
  "name": "trainer_front",
  "height_ratio": 0.62,            # 캐릭터 전체 높이 / 캔버스 높이
  "design_height": 1000,           # 부위 PNG를 그린 기준 전체 키(px)
  "root_anchor": [0.5, 0.60],      # 캔버스에서 골반이 놓일 위치(비율)
  "parts": {
    "torso": {"image": "torso.png", "pivot": [80, 290], "parent": null,
              "bone": "torso", "rest": -90, "z": 5},
    "head":  {"image": "head.png", "pivot": [100, 200], "parent": "torso",
              "attach": [80, 15], "bone": "head", "rest": 0, "z": 10,
              "face": {"eyes": {"anchor": [100, 95], "open": "eyes_open.png", ...},
                       "mouth": {"anchor": [100, 150], "closed": "mouth_closed.png", ...}}},
    ...
  }
}
- pivot: 이 부위가 회전하는 점 (부모에 붙는 관절)
- attach: 부모 PNG 안에서 이 부위의 pivot이 붙을 위치
- rest: 부위 PNG가 그려진 방향(pivot→끝)의 화면 각도. 아래로 늘어진 팔 = 90
- contact_tip: (선택) 발바닥 끝점. rig에 "ground"(캔버스 높이 비율)가 있으면
  이 점이 바닥선에 닿도록 캐릭터 전체 높이를 매 프레임 보정 (점프는 lift로 표현)
"""
import json
import math
import os

import numpy as np
from PIL import Image

LIMB_BONES = ("upper_arm", "forearm", "thigh", "shin")


def _rot(vx, vy, deg):
    """y-아래 좌표계에서 시계방향(화면상) deg만큼 회전."""
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return vx * c - vy * s, vx * s + vy * c


def _shade(img, k):
    """밝기만 k배 (알파 유지)."""
    r, g, b, a = img.split()
    f = lambda c: c.point(lambda v: int(v * k))
    return Image.merge("RGBA", (f(r), f(g), f(b), a))


def paste_rgba(canvas, img, x, y):
    """음수 좌표/캔버스 밖도 안전하게 알파 합성."""
    x, y = int(round(x)), int(round(y))
    W, H = canvas.size
    w, h = img.size
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(w, W - x), min(h, H - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    if (sx0, sy0, sx1, sy1) != (0, 0, w, h):
        img = img.crop((sx0, sy0, sx1, sy1))
    canvas.alpha_composite(img, (x + sx0, y + sy0))


def _smooth(t):
    """-1 → 0, +1 → 1 사이를 부드럽게 (smoothstep)."""
    t = min(1.0, max(0.0, (t + 1) / 2))
    return t * t * (3 - 2 * t)


def _angdiff(a, b):
    return (a - b + 180) % 360 - 180


def _draw_strips(canvas, src, verts_src, verts_dst):
    """띠(사각형 줄) 메시를 삼각형별 아핀 변환으로 그린다. verts_*: [(행마다 (왼, 오른)점)]."""
    import cv2
    pts = np.array([q for row in verts_dst for q in row], np.float32)
    W, H = canvas.size
    x0, y0 = np.floor(pts.min(0)).astype(int) - 2
    x1, y1 = np.ceil(pts.max(0)).astype(int) + 2
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0:
        return
    buf = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    off = np.array([x0, y0], np.float32)
    for i in range(len(verts_src) - 1):
        a, b = verts_src[i], verts_src[i + 1]
        A, B = verts_dst[i], verts_dst[i + 1]
        for ts, td in (((a[0], a[1], b[0]), (A[0], A[1], B[0])), ((a[1], b[1], b[0]), (A[1], B[1], B[0]))):
            ts = np.float32(ts)
            td = np.float32(td) - off
            a_s = (ts[1, 0] - ts[0, 0]) * (ts[2, 1] - ts[0, 1]) - (ts[1, 1] - ts[0, 1]) * (ts[2, 0] - ts[0, 0])
            a_d = (td[1, 0] - td[0, 0]) * (td[2, 1] - td[0, 1]) - (td[1, 1] - td[0, 1]) * (td[2, 0] - td[0, 0])
            if a_s * a_d <= 0 or abs(a_d) < 0.15 * abs(a_s):   # 관절 안쪽에서 접혀 뒤집힌 띠는 그리지 않음 (가는 줄 방지)
                continue
            bx0, by0 = np.floor(td.min(0)).astype(int) - 1
            bx1, by1 = np.ceil(td.max(0)).astype(int) + 2
            bx0, by0 = max(bx0, 0), max(by0, 0)
            bx1, by1 = min(bx1, buf.shape[1]), min(by1, buf.shape[0])
            if bx1 <= bx0 or by1 <= by0:
                continue
            M = cv2.getAffineTransform(ts, td - np.float32([bx0, by0]))
            patch = cv2.warpAffine(src, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            m = np.zeros((by1 - by0, bx1 - bx0), np.uint8)
            poly = (td - np.float32([bx0, by0])).round().astype(np.int32)
            cv2.fillConvexPoly(m, poly, 1)
            cv2.polylines(m, [poly], True, 1, 2)        # 삼각형 사이 1px 틈 방지
            sel = (m > 0) & (patch[..., 3] > buf[by0:by1, bx0:bx1, 3])
            buf[by0:by1, bx0:bx1][sel] = patch[sel]
    paste_rgba(canvas, Image.fromarray(buf), x0, y0)


def _swap_lr(name):
    if name is None:
        return None
    if name.endswith("_l"):
        return name[:-2] + "_r"
    if name.endswith("_r"):
        return name[:-2] + "_l"
    return name


class Rig:
    def __init__(self, rig_path, canvas_size=(1080, 1920), mirror=False):
        """mirror=True: 좌우 뒤집은 리그 (오른쪽을 보는 그림 → 왼쪽을 보는 캐릭터). 왼쪽·오른쪽 부위 이름도 바뀐다."""
        with open(rig_path, encoding="utf-8") as f:
            self.cfg = json.load(f)
        self.dir = os.path.dirname(os.path.abspath(rig_path))
        self.mirror = mirror
        self.bend = True          # 관절을 피부처럼 휘게 (False = 예전 뻣뻣한 부위 회전)
        self.canvas_size = canvas_size
        W, H = canvas_size
        design_h = self.cfg.get("design_height", 1000)
        self.scale = H * self.cfg.get("height_ratio", 0.6) / design_h
        self.parts = self.cfg["parts"]
        self.order = sorted(self.parts, key=lambda n: self.parts[n].get("z", 0))
        self.images = {}
        for name, p in self.parts.items():
            self.images[name] = self._load(p["image"])
            if p.get("shade"):                       # 먼 쪽 팔다리: 조금 어둡게
                self.images[name] = _shade(self.images[name], p["shade"])
        self.shaded = {n: _shade(img, 0.8) for n, img in self.images.items()}
        if mirror:
            self._mirror()
            self.order = sorted(self.parts, key=lambda n: self.parts[n].get("z", 0))
        self._face_cache = {}
        roots = [n for n, p in self.parts.items() if not p.get("parent")]
        if len(roots) != 1:
            raise ValueError(f"루트 부위는 정확히 하나여야 합니다: {roots}")
        self.root = roots[0]
        # 몸통 길이(px, 스케일 적용) = 루트 pivot → 머리 attach 거리. 루트 이동량 환산용
        head = next((p for p in self.parts.values() if p.get("bone") == "head"), None)
        rp = self.parts[self.root]["pivot"]
        if head:
            self.torso_px = math.dist(rp, head["attach"]) * self.scale
        else:
            self.torso_px = 0.3 * design_h * self.scale

    def _mirror(self):
        sizes = {n: img.size for n, img in self.images.items()}
        new_parts, new_imgs, new_shaded = {}, {}, {}
        for name, p in self.parts.items():
            q = dict(p)
            w = sizes[name][0]
            q["pivot"] = [w - p["pivot"][0], p["pivot"][1]]
            if "contact_tip" in p:
                q["contact_tip"] = [w - p["contact_tip"][0], p["contact_tip"][1]]
            if p.get("parent"):
                pw = sizes[p["parent"]][0]
                q["attach"] = [pw - p["attach"][0], p["attach"][1]]
                q["parent"] = _swap_lr(p["parent"])
            if p.get("bone"):
                q["bone"] = _swap_lr(p["bone"])
            r = p.get("rest", 0)
            q["rest"] = -r if p.get("bone") == "head" else (180 - r + 180) % 360 - 180
            q.pop("face", None)
            nn = _swap_lr(name)
            new_parts[nn] = q
            new_imgs[nn] = self.images[name].transpose(Image.FLIP_LEFT_RIGHT)
            new_shaded[nn] = self.shaded[name].transpose(Image.FLIP_LEFT_RIGHT)
        self.parts, self.images, self.shaded = new_parts, new_imgs, new_shaded

    def _load(self, rel):
        img = Image.open(os.path.join(self.dir, rel)).convert("RGBA")
        return img

    def _scaled(self, img):
        if abs(self.scale - 1) < 1e-3:
            return img
        w, h = img.size
        return img.resize((max(1, round(w * self.scale)), max(1, round(h * self.scale))),
                          Image.LANCZOS)

    def prepare(self):
        """스케일 적용된 부위 이미지 캐시."""
        self.scaled = {n: self._scaled(img) for n, img in self.images.items()}
        self.scaled_dark = {n: self._scaled(img) for n, img in self.shaded.items()}
        self._arr = {}
        # 관절이 휘는 폭: 자식 부위 굵기의 반 (스케일 적용 px)
        self.half_w = {}
        for n, img in self.scaled.items():
            a = np.asarray(img)[..., 3] > 40
            py = int(self.parts[n]["pivot"][1] * self.scale)
            rows = a[max(0, py): max(0, py) + max(4, a.shape[0] // 3)]
            ws = rows.sum(1)
            ws = ws[ws > 0]
            self.half_w[n] = float(np.median(ws)) / 2 if len(ws) else 10.0
        self.children = {n: [c for c, q in self.parts.items() if q.get("parent") == n
                             and str(q.get("bone", "")).startswith(LIMB_BONES)] for n in self.parts}
        return self

    def _np(self, img):
        k = id(img)
        if k not in self._arr:
            self._arr[k] = np.ascontiguousarray(np.asarray(img.convert("RGBA")))
        return self._arr[k]

    def _draw_bent(self, canvas, name, img, world, sy_of):
        """팔다리를 관절 근처에서 부모·자식 쪽으로 부드럽게 휘게 그린다 (뻣뻣한 종이 인형 대신 피부처럼)."""
        p = self.parts[name]
        x, y, rot = world[name]
        sy = sy_of(name)
        sc = self.scale
        w, h = img.size
        pvx, pvy = p["pivot"][0] * sc, p["pivot"][1] * sc
        top, bot = -pvy, h - pvy                               # 부위 안 세로 범위 (pivot 기준)
        par = p.get("parent")
        r_p = self.half_w.get(name, 10) * 1.0
        prot, psy = (world[par][2], sy_of(par)) if par else (rot, sy)
        kids = self.children.get(name) or []
        kid = kids[0] if kids else None
        if kid:
            q = self.parts[kid]["attach"]
            kx, ky = q[0] * sc - pvx, q[1] * sc - pvy
            r_c = self.half_w.get(kid, 10) * 1.0
            crot, csy = world[kid][2], sy_of(kid)
            jkx, jky = _rot(kx, ky * sy, rot)
            jk = (x + jkx, y + jky)
        ys = {top, bot}
        for t in np.linspace(-1, 1, 9):
            ys.add(t * r_p)
            if kid:
                ys.add(ky + t * r_c)
        step = max(8.0, (bot - top) / 6)
        for v in np.arange(top, bot, step):
            ys.add(float(v))
        ys = sorted(v for v in ys if top <= v <= bot)

        def mapf(qx, qy):
            m = 1 - _smooth(qy / r_p)                           # 부모 쪽 무게
            if m > 0:
                d = rot + m * _angdiff(prot, rot)
                s_ = sy + m * (psy - sy)
                vx, vy = _rot(qx, qy * s_, d)
                return (x + vx, y + vy)
            if kid:
                mc = _smooth((qy - ky) / r_c)                   # 자식 쪽 무게
                if mc > 0:
                    d = rot + mc * _angdiff(crot, rot)
                    s_ = sy + mc * (csy - sy)
                    vx, vy = _rot(qx - kx, (qy - ky) * s_, d)
                    return (jk[0] + vx, jk[1] + vy)
            vx, vy = _rot(qx, qy * sy, rot)
            return (x + vx, y + vy)

        vs, vd = [], []
        for v in ys:
            row_s = ((0.0, v + pvy), (float(w), v + pvy))
            vs.append(row_s)
            vd.append((mapf(-pvx, v), mapf(w - pvx, v)))
        _draw_strips(canvas, self._np(img), vs, vd)

    def _part_image(self, name, face):
        p = self.parts[name]
        fcfg = p.get("face")
        if not fcfg or not face:
            return self.scaled[name]
        key = (name, face.get("eyes"), face.get("mouth"))
        if key in self._face_cache:
            return self._face_cache[key]
        base = self.images[name].copy()
        for slot in ("eyes", "mouth"):
            sc = fcfg.get(slot)
            if not sc:
                continue
            state = face.get(slot)
            fname = sc.get(state) or sc.get("open") or sc.get("closed")
            if not fname:
                continue
            spr = self._load(fname)
            ax, ay = sc["anchor"]
            paste_rgba(base, spr, ax - spr.width / 2, ay - spr.height / 2)
        img = self._scaled(base)
        self._face_cache[key] = img
        return img

    def render(self, pose, canvas):
        """pose = {"angles": {bone: deg|None}, "root": (dx, dy), "face": {...}}"""
        W, H = canvas.size
        ax, ay = self.cfg.get("root_anchor", [0.5, 0.6])
        rdx, rdy = pose.get("root", (0, 0))
        rdx = max(-2.0, min(2.0, rdx))
        rdy = max(-1.5, min(1.5, rdy))
        root_xy = (ax * W + rdx * self.torso_px, ay * H + rdy * self.torso_px)

        world = {}  # name -> (pivot_x, pivot_y, rotation_deg)
        stretch = pose.get("stretch") or {}

        def sy_of(name):
            """원근 줄임 비율 (세로로 그린 팔다리·몸통만). 0.3~1.0으로 묶고 0.05 단위로 맞춤(그림 캐시용)."""
            p = self.parts[name]
            if abs(abs(p.get("rest", 0)) - 90) > 1e-6:
                return 1.0
            s_ = stretch.get(p.get("bone"))
            if s_ is None:
                return 1.0
            return round(max(0.3, min(1.0, s_)) * 20) / 20

        def solve(name):
            if name in world:
                return world[name]
            p = self.parts[name]
            ang = pose["angles"].get(p.get("bone")) if p.get("bone") else None
            parent = p.get("parent")
            if parent:
                px, py, prot = solve(parent)
                pp = self.parts[parent]
                vx = (p["attach"][0] - pp["pivot"][0]) * self.scale
                vy = (p["attach"][1] - pp["pivot"][1]) * self.scale * sy_of(parent)
                ox, oy = _rot(vx, vy, prot)
                x, y = px + ox, py + oy
                # 각도 정보가 없으면 부모 회전을 따라감(기본 자세 유지)
                rot = prot if ang is None else ang - p.get("rest", 0)
            else:
                x, y = root_xy
                rot = 0.0 if ang is None else ang - p.get("rest", 0)
            world[name] = (x, y, rot)
            return world[name]

        for name in self.order:
            solve(name)

        # 발 접지: contact_tip이 있는 부위의 가장 낮은 끝점을 바닥선에 맞춤
        ground = self.cfg.get("ground")
        tips = []
        for name, p in self.parts.items():
            if "contact_tip" in p:
                x, y, rot = world[name]
                vx = (p["contact_tip"][0] - p["pivot"][0]) * self.scale
                vy = (p["contact_tip"][1] - p["pivot"][1]) * self.scale * sy_of(name)
                tips.append(y + _rot(vx, vy, rot)[1])
        if ground is not None and tips:
            target = ground * H - pose.get("lift", 0.0) * self.torso_px
            dy = target - max(tips)
            world = {n: (x, y + dy, r) for n, (x, y, r) in world.items()}

        # 그리는 순서: 깊이(bone_depth)가 있으면 팔은 몸통보다 뒤일 때 몸통 아래로, 다리는 가까운 쪽이 위로
        order, behind = self.order, set()
        depth = pose.get("depth") or {}
        if depth and depth.get("torso") is not None:
            zt = depth["torso"]
            zs = {}
            for name in self.parts:
                p = self.parts[name]
                b = p.get("bone")
                base = p.get("z", 0)
                if b in depth and depth[b] is not None and b != "torso":
                    far = depth[b] > zt + 0.04
                    if b.startswith(("upper_arm", "forearm")):
                        base = (-4 if far else 6) + (1 if b.startswith("forearm") else 0)
                        if far:
                            behind.add(name)
                    elif b.startswith(("thigh", "shin")):
                        base = (3 if b.startswith("thigh") else 2) - (1.5 if far else 0)
                    base -= 0.001 * depth[b]          # 같은 무리 안에서는 가까운 것이 위
                zs[name] = base
            order = sorted(self.parts, key=lambda n: zs[n])

        for name in order:
            x, y, rot = world[name]
            img = self._part_image(name, pose.get("face"))
            if name in behind:
                img = self.scaled_dark[name]
            if self.bend and str(self.parts[name].get("bone", "")).startswith(LIMB_BONES):
                self._draw_bent(canvas, name, img, world, sy_of)
                continue
            sy = sy_of(name)
            if sy != 1.0:
                key = (name, id(img), sy)
                if key not in self._face_cache:
                    self._face_cache[key] = img.resize((img.width, max(1, round(img.height * sy))),
                                                       Image.LANCZOS)
                img = self._face_cache[key]
            w, h = img.size
            piv = self.parts[name]["pivot"]
            vx = piv[0] * self.scale - w / 2
            vy = piv[1] * self.scale * sy - h / 2
            rimg = img.rotate(-rot, resample=Image.BICUBIC, expand=True)
            rvx, rvy = _rot(vx, vy, rot)
            px = rimg.width / 2 + rvx
            py = rimg.height / 2 + rvy
            paste_rgba(canvas, rimg, x - px, y - py)
        return world
