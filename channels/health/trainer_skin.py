"""트레이너 옆모습 '휘는' 리그 — 「건강을 읽는 시간」.

trainer_rig.py(부위 그림을 관절에서 딱딱하게 돌림)와 달리, 팔·다리·몸통을 한 장의 그물(mesh)로 두고
관절 둘레를 부드럽게 휘게 한다. 무릎·팔꿈치·허리·신발 앞코에 이음매가 없다.
그림은 기준 시트(trainer_sheet_turnaround.png)에서 바로 잘라 쓴다. 새로 그린 것은 스틱을 쥔 손·배낭·눈꺼풀뿐.

준비: pip install skia-python opencv-python-headless ; apt-get install -y libegl1 libgles2
좌표: side_raw(시트에서 770,640 기준) px. 각도: 도, 화면에서 시계 방향이 + (몸통은 앞으로 숙이면 +).
"""
import math, os
import numpy as np, cv2, skia
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "assets", "character", "trainer_sheet_turnaround.png")
BOX = (770, 640, 1110, 2160)
J = dict(H=(190., 830.), K=(195., 1105.), A=(180., 1425.), L=(180., 660.), N=(208., 312.),
         S=(166., 392.), E=(158., 590.), W=(196., 788.), T=(112., 100.), BALL=(262., 1490.), HEEL=(135., 1484.),
         WATCH=(313., 520.))

LEG = [(104, 770), (108, 740), (125, 705), (180, 690), (250, 700), (279, 735), (280, 800), (275, 850), (275, 900), (272, 950),
       (263, 1000), (255, 1050), (248, 1100), (231, 1150), (221, 1200), (213, 1250), (209, 1300), (206, 1345), (211, 1380),
       (218, 1398), (217, 1409), (190, 1414), (150, 1413), (131, 1409), (128, 1350), (124, 1290), (118, 1200), (121, 1165),
       (133, 1125), (147, 1085), (146, 1000), (140, 920), (130, 850), (115, 825), (106, 800)]
SHOE = [(133, 1412), (200, 1408), (215, 1406), (232, 1414), (250, 1426), (267, 1436), (295, 1447), (315, 1457), (323, 1465),
        (322, 1476), (305, 1488), (280, 1494), (225, 1492), (150, 1486), (130, 1480), (126, 1470), (129, 1457), (131, 1435)]
TORSO = [(146, 275), (200, 288), (250, 303), (267, 314), (258, 340), (252, 365), (264, 388), (288, 424), (302, 452), (307, 480),
         (306, 504), (301, 532), (298, 592), (299, 680), (296, 743), (276, 739), (220, 726), (110, 721), (113, 700), (128, 668),
         (128, 620), (121, 540), (116, 460), (115, 400), (119, 378), (127, 352), (137, 330), (146, 318)]
ARM = [(116, 428), (117, 400), (122, 378), (133, 361), (150, 354), (170, 354), (190, 363), (203, 379), (212, 400), (215, 428),
       (202, 500), (193, 588), (193, 612), (201, 660), (214, 708), (220, 742), (217, 752), (221, 785), (198, 792), (172, 794),
       (163, 768), (156, 752), (150, 736), (136, 688), (124, 640), (121, 560), (121, 472)]
LEN = {k: math.dist(J[a], J[b]) for k, a, b in (("thigh", "H", "K"), ("shank", "K", "A"), ("uarm", "S", "E"), ("farm", "E", "W"))}


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rot(v, deg):
    r = np.radians(deg); c, s = np.cos(r), np.sin(r)
    v = np.asarray(v, float)
    return np.stack([v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c], -1)


# ───────── 그림 준비 ─────────
def _mask(shape, poly, blur=0.8):
    k = 8
    m = np.zeros((shape[0], shape[1]), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(poly, float) * k).astype(np.int32)], 255, cv2.LINE_AA, 3)
    return cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32) / 255


def _cut(raw):
    """바탕(크림)과 다른 정도 → 알파. 머리카락처럼 가는 것도 부드럽게."""
    bg = np.array([250, 244, 222.])
    d = np.abs(raw - bg).max(2)
    return np.clip((d - 14) / 40, 0, 1)


def _smooth_poly(pts, n=12):
    """꺾인 외곽 점을 부드러운 곡선으로(닫힌 Catmull-Rom, 급한 모서리는 그대로)."""
    P = np.array(pts, float); m = len(P); out = []
    for i in range(m):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        def corner(u, v, w):
            x, y = v - u, w - v
            return (x @ y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-6) < .55
        t0 = (c - b) if corner(a, b, c) else (c - a) / 2
        t1 = (c - b) if corner(b, c, d) else (d - b) / 2
        L = np.linalg.norm(c - b)
        t0 = t0 * min(1, L / (np.linalg.norm(t0) + 1e-6)); t1 = t1 * min(1, L / (np.linalg.norm(t1) + 1e-6))
        for u in np.linspace(0, 1, n, endpoint=False):
            out.append((2*u**3-3*u*u+1)*b + (u**3-2*u*u+u)*t0 + (3*u*u-2*u**3)*c + (u**3-u*u)*t1)
    return out


def _row_fill(rgb, hole, ok):
    """가려졌던 곳을 줄마다 양옆 색으로 이어 채운다."""
    out = rgb.copy()
    for y in range(rgb.shape[0]):
        h = np.where(hole[y])[0]
        g = np.where(ok[y] & ~hole[y])[0]
        if len(h) and len(g):
            for c in range(3):
                out[y, h, c] = np.interp(h, g, rgb[y, g, c])
    return out


def _tex(rgb, a):
    a = np.clip(a, 0, 1)[..., None]
    arr = np.dstack([rgb * a, a * 255]).clip(0, 255).astype(np.uint8)
    arr = np.ascontiguousarray(arr)
    return skia.Image.fromarray(arr, skia.kRGBA_8888_ColorType, skia.AlphaType.kPremul_AlphaType)


def _defringe(rgb, a, px=3):
    """가장자리에 섞인 바탕색을 안쪽 색으로 바꾼다(밝은 테두리 없애기)."""
    ins = cv2.erode((a > .5).astype(np.uint8), np.ones((px * 2 + 1,) * 2, np.uint8))
    _, lab = cv2.distanceTransformWithLabels(1 - ins, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(ins > 0)
    lut = np.zeros(lab.max() + 1, int); lut[lab[ys, xs]] = np.arange(len(ys))
    k = lut[lab]
    return np.where(ins[..., None] > 0, rgb, rgb[ys[k], xs[k]])


class Mesh:
    """그림 + 격자. weight(점들) → 관절별 0~1."""

    def __init__(self, rgb, a, step=9):
        ys, xs = np.where(a > .01)
        x0, x1, y0, y1 = xs.min() - 3, xs.max() + 4, ys.min() - 3, ys.max() + 4
        x0, y0 = max(0, x0), max(0, y0)
        self.o = np.array([x0, y0], float)
        rgb, a = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
        h, w = a.shape
        self.img = _tex(rgb, a)
        nx, ny = max(2, math.ceil(w / step) + 1), max(2, math.ceil(h / step) + 1)
        gx, gy = np.meshgrid(np.linspace(0, w, nx), np.linspace(0, h, ny))
        self.uv = np.stack([gx, gy], -1).reshape(-1, 2)
        self.p = self.uv + self.o
        idx = []
        for j in range(ny - 1):
            for i in range(nx - 1):
                q = j * nx + i
                if a[int(gy[j, i]):int(gy[j+1, i]) + 1, int(gx[j, i]):int(gx[j, i+1]) + 1].max() > 0:
                    idx += [q, q + 1, q + nx, q + 1, q + nx + 1, q + nx]
        self.idx = idx
        self._uv = [skia.Point(*map(float, t)) for t in self.uv]
        self.sh = self.img.makeShader(skia.TileMode.kDecal, skia.TileMode.kDecal, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))

    def draw(self, cv, pts, tint=None):
        v = skia.Vertices(skia.Vertices.VertexMode.kTriangles_VertexMode, [skia.Point(float(x), float(y)) for x, y in pts], self._uv, None, self.idx)
        p = skia.Paint(Shader=self.sh, AntiAlias=True)
        if tint is not None:
            p.setColorFilter(skia.ColorFilters.Matrix([tint[0], 0, 0, 0, 0, 0, tint[1], 0, 0, 0, 0, 0, tint[2], 0, 0, 0, 0, 0, 1, 0]))
        cv.drawVertices(v, p, skia.BlendMode.kDst)


_M = {}


def parts():
    if _M:
        return _M
    raw = np.array(Image.open(SHEET).convert("RGB").crop(BOX)).astype(np.float32)
    H, W = raw.shape[:2]
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    cut = _cut(raw)
    arm_m = _mask((H, W), _smooth_poly(ARM))
    hand = cv2.dilate(_mask((H, W), [(160, 780), (225, 780), (250, 840), (250, 880), (236, 925), (195, 925), (168, 870), (165, 800)]), np.ones((9, 9)))
    arm_hole = (cv2.dilate(arm_m, np.ones((13, 13))) > .02) | (hand > .02)
    # 다리: 팔·손 자리를 바지색으로, 윗부분(재킷에 가린 곳)은 아래 바지색을 끌어올림
    dark = raw.max(2) < 75
    leg = _row_fill(raw, arm_hole | ~dark, dark & (cut > .9))
    base = leg[800:830, 215:260].mean((0, 1))
    k = sm((785 - yy) / 30)[..., None]
    leg = leg * (1 - k) + base * k
    # 무릎 뒤쪽 어두운 음영 살짝(검정 바지가 덩어리로 보이지 않게 앞쪽 밝은 결)
    cx = np.interp(yy[:, 0], [700, 830, 1105, 1420], [190, 190, 197, 175])[:, None]
    hw = np.interp(yy[:, 0], [700, 830, 1105, 1420], [90, 82, 52, 44])[:, None]
    u = np.clip((xx - cx) / hw, -1, 1)
    leg = leg * 1.1 + 10 * np.exp(-((u - .35) / .33) ** 2)[..., None] - 5 * np.clip(-u, 0, 1)[..., None]
    la = _mask((H, W), _smooth_poly(LEG))
    _M["leg"] = Mesh(_defringe(leg, la), la)
    # 신발: 바지 밑으로 발목 살을 조금 이어 붙임
    shoe = raw.copy(); sa = _mask((H, W), _smooth_poly(SHOE), .7)
    skin = np.array([205, 150, 122.])
    ank = _mask((H, W), [(152, 1385), (200, 1385), (203, 1420), (180, 1430), (152, 1420)])
    k = (ank * (yy < 1413))[..., None]
    shoe = shoe * (1 - k) + skin * k
    sa = np.maximum(sa, ank)
    _M["foot"] = Mesh(_defringe(shoe, sa, 2), sa, 6)
    # 몸통: 팔이 있던 자리는 앞쪽 색으로 채우고 등 쪽을 어둡게
    t = raw.copy()
    green = (raw[..., 1] > raw[..., 0] + 18) & (raw[..., 1] > raw[..., 2] + 5)
    t = _row_fill(raw, (arm_hole | (cut < .95)) & (yy > 335) & (xx < 235), green & (xx > 205))
    shade = 1 - .42 * sm((190 - xx) / 80) * (yy > 335)
    t = t * shade[..., None]
    rim = (cut < .97)
    t = np.where((rim & (xx > 235))[..., None], cv2.inpaint(np.clip(t, 0, 255).astype(np.uint8), (rim).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32), t)
    _M["torso"] = Mesh(t, _mask((H, W), _smooth_poly(TORSO)) * np.where((xx > 235) & (yy > 300), np.clip(cut * 1.3 - .2, 0, 1), 1))
    # 초시계(목줄 끝에서 흔들림)
    wm = _mask((H, W), [(306, 524), (321, 524), (323, 545), (325, 592), (308, 596), (304, 545)], 1.0) * np.clip(cut * 1.6, 0, 1)
    _M["watch"] = Mesh(raw, wm, 8)
    # 머리: 옷깃·꼬리 제외, 목은 아래로 이어 붙임
    skinm = raw.copy()
    collar = np.interp(xx[0], [146, 200, 250, 268], [275, 288, 303, 316])[None, :]     # 옷깃 윗선
    nk = np.array([206, 146, 116.])
    below = (yy > collar - 5) & (xx > 160) & (xx < 236)
    skinm = np.where(below[..., None], nk, raw)
    ha = cut.copy()
    ha[xx < 104] = 0
    ha[(xx < 116) & (yy > 215)] = 0
    ha[(yy > 262) & (xx < 164)] = 0
    ha[(yy > collar - 5) | (yy > 292)] = 0
    ha[below & (yy < 345)] = 1
    ha[(xx > 330) | ((yy > 230) & (xx > 322))] = 0
    _M["head"] = Mesh(skinm, cv2.GaussianBlur(ha.astype(np.float32), (0, 0), .6), 20)
    ta = cut * ((xx < 122) & (yy < 330) & (yy > 60)) * sm((122 - xx) / 8 + .3)
    ta[(xx > 104) & (yy > 140)] *= sm((112 - xx[(xx > 104) & (yy > 140)]) / 8)
    _M["tail"] = Mesh(raw, ta, 9)
    # 팔(소매까지, 손은 따로)
    _M["arm"] = Mesh(_defringe(raw, arm_m * cut), arm_m, 8)
    return _M


# ───────── 자세 → 점 ─────────
def ik(root, tip, l1, l2, bend):
    """두 마디 역운동학. bend=+1: 가운데 관절이 '뿌리→끝' 방향의 왼쪽(화면). 반환 (중간점, 각1, 각2) 각도는 아래로 향한 마디 기준."""
    d = np.subtract(tip, root); D = float(np.hypot(*d)); D2 = min(max(D, abs(l1 - l2) + 1), l1 + l2 - .5)
    a = math.acos(np.clip((l1*l1 + D2*D2 - l2*l2) / (2*l1*D2), -1, 1))
    base = math.atan2(d[1], d[0]) - bend * a
    m = np.add(root, (l1 * math.cos(base), l1 * math.sin(base)))
    return m, base, math.atan2(tip[1] - m[1], tip[0] - m[0]), D / (l1 + l2)


def _rest(a, b):
    return math.atan2(J[b][1] - J[a][1], J[b][0] - J[a][0])


def chain(p, j1, j2, r1, r2, w2, at):
    """p: 쉬는 자리 점. j2 둘레를 (r2-r1)·w2 만큼 휘고, j1 둘레로 r1 돌려 at에 놓는다."""
    q = np.asarray(j2) + rot(p - np.asarray(j2), (r2 - r1) * w2)
    return np.asarray(at) + rot(q - np.asarray(j1), r1)


def leg_pts(m, hip, ankle, pelvis):
    K, a1, a2, ext = ik(hip, ankle, LEN["thigh"], LEN["shank"], 1)
    r1 = math.degrees(a1 - _rest("H", "K")); r2 = math.degrees(a2 - _rest("K", "A"))
    p = m.p
    w2 = sm((p[:, 1] - (J["K"][1] - 62)) / 124)
    # 엉덩이 윗부분은 골반을 따라가고 아래로 갈수록 허벅지를 따라감
    wh = sm((p[:, 1] - 735) / 150)
    q = np.asarray(J["K"]) + rot(p - np.asarray(J["K"]), (r2 - r1) * w2)
    out = np.asarray(hip) + rot(q - np.asarray(J["H"]), pelvis + (r1 - pelvis) * wh)
    return out, K, (r2 - r1), ext


def foot_pts(m, ankle, pitch, toe):
    """pitch: 뒤꿈치 들림(+). toe: 앞코가 발볼에서 위로 꺾인 각."""
    p = m.p
    w = sm((p[:, 0] - 236) / 46)
    q = np.asarray(J["BALL"]) + rot(p - np.asarray(J["BALL"]), -toe * w)
    return np.asarray(ankle) + rot(q - np.asarray(J["A"]), pitch)


def torso_pts(m, hip, pelvis, spine):
    w = sm((720 - m.p[:, 1]) / 230)
    return chain(m.p, J["H"], J["L"], pelvis, pelvis + spine, w, hip)


def torso_point(name, hip, pelvis, spine):
    p = np.array([J[name] if isinstance(name, str) else name], float)
    w = sm((720 - p[:, 1]) / 230)
    return chain(p, J["H"], J["L"], pelvis, pelvis + spine, w, hip)[0]


def rigid(m, joint, at, ang):
    return np.asarray(at) + rot(m.p - np.asarray(J[joint]), ang)


def tail_pts(m, at, a_root, a_tip):
    d = np.hypot(m.p[:, 0] - J["T"][0], m.p[:, 1] - J["T"][1])
    w = sm(d / 215)
    return np.asarray(at) + rot(m.p - np.asarray(J["T"]), a_root + (a_tip - a_root) * w)


def arm_pts(m, sh, wrist):
    E, a1, a2, ext = ik(sh, wrist, LEN["uarm"], LEN["farm"], -1)
    r1 = math.degrees(a1 - _rest("S", "E")); r2 = math.degrees(a2 - _rest("E", "W"))
    w = sm((m.p[:, 1] - (J["E"][1] - 48)) / 96)
    return chain(m.p, J["S"], J["E"], r1, r2, w, sh), E, math.degrees(a2), ext


# ───────── 새로 그린 소품 ─────────
def _col(c, k=1.0, a=255):
    return skia.Color(*[int(max(0, min(255, v * k))) for v in c], a)


def _grad(p0, p1, cols, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], cols, pos)


def path(pts, close=True):
    q = skia.Path(); q.moveTo(*pts[0])
    for p in pts[1:]:
        q.lineTo(*p) if len(p) == 2 else q.cubicTo(*p)
    if close: q.close()
    return q


SKIN = (232, 178, 150)


def draw_pole(cv, grip, ang, L, k=1.0):
    """스틱. 원점 = 손이 쥔 곳, 아래로 L. ang: 아래 끝이 뒤로 가면 +(시계 방향)."""
    cv.save(); cv.translate(*map(float, grip)); cv.rotate(float(ang))
    def tube(w, y0, y1, c):
        cv.drawRect(skia.Rect(-w/2, y0, w/2, y1), skia.Paint(AntiAlias=True, Shader=_grad((-w/2, 0), (w/2, 0), [_col(c, .6*k), _col(c, 1.25*k), _col(c, .7*k)])))
    tube(10, 40, L*.52, (214, 160, 40)); tube(8, L*.5, L - 26, (70, 76, 80)); tube(5, L - 28, L, (150, 152, 155))
    tube(12, L*.5 - 12, L*.5 + 12, (40, 42, 44))
    cv.drawRoundRect(skia.Rect(-21, L - 42, 21, L - 35), 4, 4, skia.Paint(AntiAlias=True, Color=_col((45, 47, 50), k)))
    cv.drawRoundRect(skia.Rect(-9, -44, 9, 52), 8, 8, skia.Paint(AntiAlias=True, Shader=_grad((-9, 0), (9, 0), [_col((38, 40, 42), k), _col((92, 95, 98), k), _col((40, 42, 44), k)])))
    cv.drawRoundRect(skia.Rect(-12, -50, 13, -35), 7, 7, skia.Paint(AntiAlias=True, Color=_col((50, 52, 55), k)))
    cv.restore()


def draw_fist(cv, grip, ang, wrist, k=1.0):
    """스틱을 쥔 손. 스틱 각도에 맞춰 손등과 손가락 마디를 그린다."""
    wx, wy = rot(np.subtract(wrist, grip), -ang)
    cv.save(); cv.translate(*map(float, grip)); cv.rotate(float(ang))
    sh = _grad((-40, -34), (12, 40), [_col(SKIN, 1.07*k), _col(SKIN, 1.0*k), _col((205, 142, 114), k)], [0, .5, 1])
    P = skia.Paint(AntiAlias=True, Shader=sh)
    # 손목 → 손등
    cv.drawLine(float(wx), float(wy), -26, 2, skia.Paint(AntiAlias=True, Color=_col(SKIN, .97*k), StrokeWidth=37, StrokeCap=skia.Paint.kRound_Cap, Style=skia.Paint.kStroke_Style))
    cv.drawPath(path([(-44, -14), (-40, -30, -20, -35, -4, -33), (10, -32, 14, -24, 13, -10), (14, 10, 14, 24, 8, 33), (-6, 40, -26, 34, -36, 24), (-46, 14, -48, 0, -44, -14)]), P)
    # 손가락 네 개(스틱을 앞에서 감쌈)
    for i, (y, l) in enumerate(((-24, 25), (-7.5, 27), (9, 26), (24.5, 22))):
        r = skia.Rect(-7, y - 8.6, -7 + l, y + 8.6)
        cv.drawRoundRect(r, 8.4, 8.4, skia.Paint(AntiAlias=True, Shader=_grad((0, y - 9), (0, y + 9), [_col(SKIN, 1.1*k), _col(SKIN, .99*k), _col((196, 130, 104), k)], [0, .55, 1])))
    pl = skia.Paint(AntiAlias=True, Color=_col((170, 104, 82), k, 120), StrokeWidth=1.8, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap)
    for y in (-15.7, .8, 16.8):
        cv.drawLine(-8, y, 16, y, pl)
    # 엄지(위로 감김)
    cv.drawPath(path([(-22, -30), (-14, -44, 6, -44, 14, -36), (18, -30, 10, -26, 2, -27), (-8, -26, -16, -24, -22, -30)]), skia.Paint(AntiAlias=True, Color=_col(SKIN, 1.05*k)))
    # 손목 끈
    cv.restore()


def draw_pack(cv, at, ang):
    """작은 배낭(등 뒤). 원점 = 등 위쪽 어깨끈 자리(쉬는 자리 130,372)."""
    cv.save(); cv.translate(*map(float, at)); cv.rotate(float(ang))
    b = (196, 120, 52)
    body = path([(4, 0), (-30, -14, -84, -4, -102, 40), (-120, 100, -124, 200, -112, 268), (-104, 306, -40, 312, 2, 300), (16, 296, 20, 270, 16, 230), (6, 150, 6, 60, 4, 0)])
    cv.drawPath(body, skia.Paint(AntiAlias=True, Shader=_grad((-118, 40), (14, 60), [_col(b, .78), _col(b, 1.12), _col(b, .7)], [0, .45, 1])))
    ln = skia.Paint(AntiAlias=True, Color=_col(b, .55), StrokeWidth=3, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap)
    cv.drawPath(path([(8, 62), (-40, 76, -84, 74, -110, 62)], False), ln)
    pk = path([(-34, 160), (-60, 154, -98, 156, -118, 168), (-126, 210, -122, 250, -110, 272), (-86, 284, -56, 286, -36, 280), (-26, 250, -26, 200, -34, 160)])
    cv.drawPath(pk, skia.Paint(AntiAlias=True, Shader=_grad((-122, 0), (-28, 0), [_col(b, .72), _col(b, 1.2), _col(b, .95)], [0, .5, 1])))
    cv.drawPath(pk, ln)
    cv.drawPath(path([(-10, -6), (-22, -36, -48, -34, -50, -4)], False), skia.Paint(AntiAlias=True, Color=_col((52, 54, 56)), StrokeWidth=8, Style=skia.Paint.kStroke_Style))
    cv.restore()


def draw_strap(cv, hip, pelvis, spine):
    pts = [(140, 338), (176, 330), (214, 372), (226, 430), (228, 500), (206, 556), (150, 600)]
    q = [torso_point(p, hip, pelvis, spine) for p in pts]
    f = lambda i: tuple(map(float, q[i]))
    pp = path([f(0), f(1) + f(2) + f(3), f(4) + f(5) + f(6)], False)
    for w, c in ((22, (58, 52, 46)), (15, (92, 80, 66))):
        cv.drawPath(pp, skia.Paint(AntiAlias=True, Color=_col(c), StrokeWidth=w, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap))


def draw_lid(cv, at, ang, k):
    """눈 깜빡임. k 0(뜸)~1(감음)."""
    if k <= .02: return
    cv.save(); cv.translate(*map(float, at)); cv.rotate(float(ang)); cv.translate(-J["N"][0], -J["N"][1])
    top, bot = 161, 192
    y = top + (bot - top) * k
    cv.drawPath(path([(253, 176), (260, 160, 274, 157, 282, 162), (283, 166, 283, y - 6, 281, y), (272, y + 2, 262, y - 4, 253, 176)]), skia.Paint(AntiAlias=True, Color=skia.Color(238, 186, 158)))
    cv.drawPath(path([(254, 176), (262, y - 4, 272, y + 2, 282, y)], False), skia.Paint(AntiAlias=True, Color=skia.Color(52, 34, 28), StrokeWidth=4, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap))
    cv.restore()


FAR = (.66, .67, .74)


def draw(cv, q):
    """q: hike_walk.pose()가 준 자세. 그리는 순서 = 먼 것부터."""
    M = parts()
    hip, pel, spi = q["hip"], q["pelvis"], q["spine"]
    f, n = q["far"], q["near"]
    # 건너편 팔·스틱
    draw_pole(cv, f["grip"], f["pole"], q["L"], .72)
    pts, *_ = arm_pts(M["arm"], f["sh"], f["wrist"])
    draw_fist(cv, f["grip"], f["pole"], f["wrist"], .76)
    M["arm"].draw(cv, pts, FAR)
    for s, tint in ((f, FAR), (n, None)):
        if s is n:
            draw_pack(cv, q["pack"], pel + spi + q["pack_a"])
        M["foot"].draw(cv, foot_pts(M["foot"], s["ankle"], s["pitch"], s["toe"]), (.8, .81, .85) if tint else None)
        M["leg"].draw(cv, leg_pts(M["leg"], s["hip"], s["ankle"], pel)[0], tint)
    M["tail"].draw(cv, tail_pts(M["tail"], q["tail_at"], q["tail0"], q["tail1"]))
    M["head"].draw(cv, rigid(M["head"], "N", q["neck"], q["head"]))
    draw_lid(cv, q["neck"], q["head"], q["blink"])
    M["torso"].draw(cv, torso_pts(M["torso"], hip, pel, spi))
    M["watch"].draw(cv, rigid(M["watch"], "WATCH", torso_point("WATCH", hip, pel, spi), q["watch"]))
    draw_strap(cv, hip, pel, spi)
    draw_pole(cv, n["grip"], n["pole"], q["L"])
    draw_fist(cv, n["grip"], n["pole"], n["wrist"])
    pts, *_ = arm_pts(M["arm"], n["sh"], n["wrist"])
    M["arm"].draw(cv, pts)
