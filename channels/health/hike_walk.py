"""스틱 짚고 오르막 걷기 — 끊김 없이 도는 4.8초 (트레이너 옆모습, 1920x1080 30fps).

움직임: 실제 사람 걷기 측정값(CMU 07_03 → mocap_walk.py → walk_cycle.json)을 트레이너 다리 길이에 맞춰 옮긴다.
  - 발: 뒤꿈치 → 발바닥 → 발볼 순서로 땅을 디디고, 디딘 동안에는 땅에 고정(미끄러짐 0)
  - 무릎·팔꿈치: 역운동학. 스틱 끝도 짚은 동안 땅에 고정, 스틱은 반대쪽 발과 함께 짚는다
  - 머리채·초시계·배낭은 용수철로 늦게 따라온다
실행: python3 hike_walk.py check | sheet out.png | render [out.mp4]
"""
import json, math, os, subprocess, sys
import numpy as np, skia
from scipy.interpolate import CubicSpline
import trainer_skin as R

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "docs/motion_library/mocap/cmu/walk_cycle.json")))
FPS, T, CYC = 30, 1.2, 4                      # 한 주기(두 걸음) 1.2초 × 4 = 4.8초
LOOP = T * CYC
SLOPE = 7.0                                    # 오르막 각도
TAN = math.tan(math.radians(SLOPE))
LEG = R.LEN["thigh"] + R.LEN["shank"]
D = 1.20 * LEG                                 # 한 주기 이동 거리(가로). 평지 실측 1.55배보다 짧게(오르막)
KS = 1.20 / G["stride"]
TO = .655                                      # 발이 땅에서 떨어지는 위상
POLE = 850.0
GY = 1490.0                                    # x=190에서의 땅 높이
SOLE = math.degrees(math.atan2(R.J["BALL"][1] - R.J["HEEL"][1], R.J["BALL"][0] - R.J["HEEL"][0]))


def ground(x):
    return GY - (x - 190.) * TAN


_x = np.arange(G["n"] + 1) / G["n"]
def per(k, harm=None):
    v = np.array(G[k])
    if harm:
        F = np.fft.rfft(v); F[harm + 1:] = 0; v = np.fft.irfft(F, len(v))
    s = CubicSpline(_x, np.r_[v, v[0]], bc_type="periodic")
    return lambda u: float(s(u % 1.0))


g_foot, g_ax, g_ay = per("foot"), per("ank_x"), per("ank_y")
g_hy, g_hx, g_py, g_sy, g_tr = per("hip_y", 4), per("hip_x", 2), per("pel_yaw", 3), per("sho_yaw", 3), per("trunk", 4)
HYM = float(np.mean(G["hip_y"]))
HIP_DROP = 21.0                                # 오르막에서 무릎을 조금 굽힌 만큼


def hip_at(u):
    x = 190 + g_hx(u) * LEG * .7 + 16
    return np.array([x, R.J["H"][1] + HIP_DROP - (g_hy(u) - HYM) * LEG * 1.6 - (x - 190) * TAN])


def _rise(p):
    m, n = 1.25 * max(0, p - 1.0), 14 + .72 * p   # 두 곡선을 모서리 없이 잇는 최솟값
    return (m + n - math.sqrt((m - n) ** 2 + 60)) / 2


def pitch_at(u):
    """발 각도(발바닥이 땅에 붙으면 0, 뒤꿈치 들림 +)."""
    p = g_foot(u)
    u %= 1
    if u < TO:                                 # 딛는 동안의 잔떨림을 없애 바닥에 붙인다
        a = .60 * min(p, 0) * (1 - R.sm((u - .07) / .06)) if u < .13 else 0
        if u > .30:
            a = max(0, _rise(p)) * R.sm((u - .30) / .14)
        return float(a)
    k = 1 - R.sm((u - TO) / .16)                # 떨어진 뒤에는 실측 각도로 부드럽게 넘어감
    return float(_rise(p) * k + (p if p > 0 else .6 * p) * (1 - k))


def _plant(u):
    """디딘 발의 발목 자리(골반 평균 위치 기준 화면 좌표)."""
    th = pitch_at(u)
    c = np.array([190 + X0 - D * u, 0.])       # 발바닥이 붙었을 때 발목의 가로 자리
    flat = -SLOPE - SOLE
    # 붙어 있을 때 발볼·뒤꿈치 자리
    def at(j, ang): return R.rot(np.subtract(R.J[j], R.J["A"]), ang)
    ball = c + at("BALL", flat); ball[1] = ground(ball[0])
    piv = "BALL" if th >= 0 else "HEEL"
    pp = ball if piv == "BALL" else ball + (at("HEEL", flat) - at("BALL", flat))
    return pp - at(piv, flat + th)


X0 = .37 * D
LIFT = 40.0                                    # 돌·뿌리를 넘는 오르막 걸음: 발을 조금 더 든다


def ankle_at(u):
    u %= 1
    if u <= TO: return _plant(u)
    e = 1e-3
    s = (u - TO) / (1 - TO); w = 1 - TO
    def raw(v):
        x = 190 + g_ax(v) * LEG * KS + 16
        return np.array([x, ground(x) - 65 - (g_ay(v) - .085) * LEG * .92])
    a0, a1 = _plant(TO), _plant(1e-9) 
    v0, v1 = (a0 - _plant(TO - e)) / e, (_plant(e) - _plant(1e-9)) / e
    r0, r1 = raw(TO), raw(1.0); rv0, rv1 = (raw(TO + e) - raw(TO - e)) / 2 / e, (raw(1 + e) - raw(1 - e)) / 2 / e
    d0, d1, m0, m1 = a0 - r0, a1 - r1, (v0 - rv0) * w, (v1 - rv1) * w
    h = ((2*s**3 - 3*s*s + 1) * d0 + (s**3 - 2*s*s + s) * m0 + (3*s*s - 2*s**3) * d1 + (s**3 - s*s) * m1)
    return raw(u) + h - np.array([0, LIFT * math.sin(math.pi * s) ** 2])


def toe_at(u):
    """앞코 꺾임: 뒤꿈치가 들리는 동안 앞코는 땅에 남고, 발이 뜨면 풀린다."""
    u %= 1
    p = max(0., pitch_at(u))
    if u <= TO: return min(p, 42.)
    return min(max(0., pitch_at(TO)), 42.) * (1 - R.sm((u - TO) / .13))


# ───────── 스틱 ─────────
PST = .55                                      # 짚고 있는 비율
_gx = CubicSpline([0, .15, .35, PST, .70, .82, .93, 1], [262, 230, 158, 58, 40, 122, 240, 262], bc_type="periodic")
TH0 = 7.0


def grip_at(u, sh, base):
    """u: 스틱을 짚은 뒤 위상. sh: 어깨. base: 평균 어깨(가로) → 손잡이 자리, 스틱 각도(끝이 뒤로 +), 짚었는지"""
    u %= 1
    def pl(v):
        gx = base + float(_gx(v))
        tip = base + float(_gx(0)) - POLE * math.sin(math.radians(TH0)) - D * v
        a = math.asin((gx - tip) / POLE)
        return gx, ground(tip) + 0. - POLE * math.cos(a), math.degrees(a)
    if u <= PST:
        x, y, a = pl(u); return np.array([x, y]), a, True
    e = 1e-3; w = 1 - PST; s = (u - PST) / w
    (_, y0, a0), (_, y00, a00), (_, y1, a1), (_, y11, a11) = pl(PST), pl(PST - e), pl(0), pl(e)
    sp = lambda ks, vs, m0, m1: CubicSpline(ks, vs, bc_type=((1, m0), (1, m1)))
    y = float(sp([PST, .74, .88, 1], [y0, y0 - 46, y1 - 34, y1], (y0 - y00)/e, (y11 - y1)/e)(u))
    a = float(sp([PST, .72, .86, .95, 1], [a0, a0 + 9, 17, 3.0, a1], (a0 - a00)/e, (a11 - a1)/e)(u))
    return np.array([base + float(_gx(u)), y]), a, False


# ───────── 전체 자세 ─────────
def body(t):
    u = (t / T) % 1.0
    slow = math.sin(2 * math.pi * t / LOOP)
    hip = hip_at(u)
    tr = g_tr(u) - np.mean(G["trunk"])
    pel = 5.0 + .8 * tr + .7 * math.sin(4 * math.pi * (u - .10))
    spi = 5.5 + .9 * tr + .4 * slow
    return u, hip, pel, spi, slow


def base_pose(t):
    u, hip, pel, spi, slow = body(t)
    q = dict(hip=hip, pelvis=pel, spine=spi, L=POLE)
    neck = R.torso_point("N", hip, pel, spi)
    q["neck"] = neck
    # 고개: 몸 숙임을 되돌려 앞길을 본다. 한 바퀴에 한 번 발밑을 살짝 내려다봄
    look = 5.5 * R.sm(1 - abs(((t / LOOP) % 1) - .55) / .22)
    q["head"] = 1.0 + .25 * (pel + spi - 10.5) + look + .6 * math.sin(4 * math.pi * (u - .18))
    b = min(abs(((t - s) + LOOP / 2) % LOOP - LOOP / 2) for s in (1.02, 3.55))
    q["blink"] = float(1 - R.sm((b - .03) / .07))
    sh0 = R.torso_point("S", *body(0)[1:4])
    base = np.mean([R.torso_point("S", *body(T * k / 12)[1:4])[0] for k in range(12)]) if "b" not in _C else _C["b"]
    _C["b"] = base
    yaw_h, yaw_s = g_py(u) * LEG * 1.0, g_sy(u) * LEG * 1.15
    S = R.torso_point("S", hip, pel, spi)
    for name, uu, sg, dep in (("near", u, 1, 0.), ("far", u + .5, -1, -20.)):
        o = np.array([0, dep])
        d = {}
        A = ankle_at(uu)
        d["ankle"] = A + o; d["pitch"] = pitch_at(uu) - SLOPE - SOLE; d["toe"] = toe_at(uu)
        d["hip"] = hip + np.array([sg * yaw_h, 0]) + o * .5
        d["u"] = uu % 1
        d["sh"] = S + np.array([sg * yaw_s + (0 if sg > 0 else 10), 0 if sg > 0 else -4])
        g, a, on = grip_at(uu + .5 - .015, d["sh"], base)
        o2 = np.array([0, 8. if sg > 0 else -30.])
        d["grip"] = g + o2; d["pole"] = a; d["on"] = on
        d["tip"] = d["grip"] + R.rot((0, POLE), a)
        # 손목은 손잡이 뒤쪽. 스틱이 눕는 만큼 손목이 꺾이되 덜 꺾이게
        d["wrist"] = d["grip"] + R.rot((-50, 10), a * .55 - 4)
        q[name] = d
    ha = pel + spi
    q["pack"] = R.torso_point((132, 372), hip, pel, spi)
    q["head_top"] = neck + R.rot(np.subtract(R.J["T"], R.J["N"]), q["head"])
    return q


_C = {}


def _springs():
    """머리채·초시계·배낭: 여러 바퀴 돌려 주기가 맞은 뒤 한 바퀴를 저장."""
    n = 480; dt = LOOP / n
    B = [base_pose(i * dt) for i in range(n)]
    H = np.array([b["head_top"] for b in B]); C = np.array([b["neck"] for b in B]); hd = np.array([b["head"] for b in B])
    d2 = lambda a: (np.roll(a, -1, 0) - 2 * a + np.roll(a, 1, 0)) / dt / dt
    aH, aC = d2(H), d2(C)
    out = {}
    def pend(ax, ay, k, c, l, rest):
        th = v = 0.; rec = np.zeros(n)
        for r in range(6):
            for i in range(n):
                acc = -k * (th - rest[i]) - c * v + (ax[i] + .6 * ay[i]) / l * 57.3
                v += acc * dt; th += v * dt; rec[i] = th
        return rec
    t0 = pend(aH[:, 0], aH[:, 1], 150, 9, 420, .55 * (hd - hd.mean()) + 2)
    out["tail0"] = t0
    out["tail1"] = pend(aH[:, 0], aH[:, 1], 70, 4.0, 190, t0 * 1.0 + 3)
    out["watch"] = pend(aC[:, 0], np.zeros(n), 60, 3.0, 260, np.zeros(n))
    out["pack_a"] = pend(aC[:, 1], np.zeros(n), 260, 14, 1600, np.zeros(n))
    return out


def pose(t):
    if "s" not in _C: _C["s"] = _springs()
    q = base_pose(t); x = (t % LOOP) / LOOP * 480
    for k, v in _C["s"].items():
        q[k] = float(np.interp(x, np.arange(481), np.r_[v, v[0]]))
    q["tail_at"] = q["head_top"]
    return q


# ───────── 산길 ─────────
W, H = 1920, 1080
SC = .54                                       # 트레이너 크기
OX, OY = 905 - 190 * SC, 925 - GY * SC         # 화면에서 x=190의 땅이 (905, 925)
SPD = D * SC * CYC                             # 한 바퀴에 땅이 지나가는 가로 거리(px)


def _paint(c, **k): return skia.Paint(AntiAlias=True, Color=skia.Color(*c), **k)


def ridge(rng, w, y, amp, n, rough=.35):
    """좌우가 이어지는 능선(가로 w마다 반복)."""
    x = np.linspace(0, w, 241); v = np.zeros_like(x)
    for k in range(1, n + 1):
        v += np.sin(2 * np.pi * k * x / w + rng.uniform(0, 6.28)) / k ** (1 + rough)
    v = (v - v.min()) / (v.max() - v.min())
    return [(a, y - amp * b) for a, b in zip(x, v)]


def pine(cv, x, y, h, c, rng):
    cv.drawRect(skia.Rect(x - h*.022, y - h*.2, x + h*.022, y + 8), _paint((96, 78, 62)))
    for i in range(4):
        yt, yb, w = y - h + i*h*.19, y - h + h*(.36 + i*.18), h*(.13 + .055*i)
        k = 1 + .05 * (1.5 - i)
        cc = tuple(int(min(255, v*k)) for v in c)
        cv.drawPath(R.path([(x, yt), (x + w*.3, yt + (yb-yt)*.5, x + w*.6, yb - h*.03, x + w, yb), (x + w*.4, yb + h*.025, x - w*.4, yb + h*.025, x - w, yb), (x - w*.6, yb - h*.03, x - w*.3, yt + (yb-yt)*.5, x, yt)]), _paint(cc))


def _pic(w, fn):
    rec = skia.PictureRecorder(); c = rec.beginRecording(skia.Rect(-300, -400, w + 300, H + 600)); fn(c); return rec.finishRecordingAsPicture()


def scenery():
    if "bg" in _C: return _C["bg"]
    rng = np.random.default_rng(11); L = []
    fill = lambda pts, bot: R.path(pts + [(pts[-1][0], bot), (pts[0][0], bot)])
    def add(speed, slope, draw):               # speed: 땅 대비 속도. 폭 = 한 바퀴에 지나간 거리 → 끝과 처음이 맞음
        w = SPD * speed or 2400.
        L.append((w, speed, slope, _pic(w, lambda c: draw(c, w))))
    def mtn(y, amp, n, top, bot):
        def f(c, w):
            c.drawPath(fill(ridge(rng, w, y, amp, n), 1100), skia.Paint(AntiAlias=True, Shader=R._grad((0, y - amp), (0, y + 170), [skia.Color(*top), skia.Color(*bot)])))
        return f
    add(0, 0, mtn(560, 170, 5, (176, 201, 203), (226, 232, 220)))
    add(0, 0, mtn(660, 170, 7, (137, 176, 166), (205, 221, 203)))
    def forest(ybase, hmin, hmax, step, c, gtop, gbot):
        def f(cv, w):
            n = int(w / step); xs = [(i + rng.uniform(-.3, .3)) * w / n for i in range(n)]
            for x in xs:
                h = rng.uniform(hmin, hmax); k = rng.uniform(.92, 1.08); st = rng.bit_generator.state
                y = ybase + rng.uniform(-6, 10)
                for dx in ((-w, 0, w)):
                    if -300 < x + dx < w + 300: pine(cv, x + dx, y + (-(dx) * 0), h, tuple(v*k for v in c), rng)
            cv.drawRect(skia.Rect(-2, ybase, w + 2, ybase + 700), skia.Paint(AntiAlias=True, Shader=R._grad((0, ybase), (0, ybase + 220), [skia.Color(*gtop), skia.Color(*gbot)])))
        return f
    add(.5, 1, forest(772, 120, 215, 84, (103, 151, 128), (150, 186, 144), (170, 200, 150)))
    add(.75, 1, forest(842, 210, 330, 210, (62, 118, 92), (134, 172, 118), (142, 178, 120)))
    def trail(cv, w):
        y = 0
        cv.drawRect(skia.Rect(-2, -26, w + 2, 700), skia.Paint(AntiAlias=True, Shader=R._grad((0, -26), (0, 210), [skia.Color(206, 178, 138), skia.Color(178, 144, 104)])))
        def wrapd(x, f):
            for dx in (-w, 0, w):
                if -200 < x + dx < w + 200: f(x + dx)
        for _ in range(26):                    # 흙길 결
            x, yy, l = rng.uniform(0, w), rng.uniform(-14, 66), rng.uniform(40, 150)
            wrapd(x, lambda X: cv.drawOval(skia.Rect(X - l, yy - 2.5, X + l, yy + 2.5), _paint((166, 132, 94, 70))))
        for _ in range(46):                    # 돌
            x, yy, r = rng.uniform(0, w), rng.uniform(-18, 74), rng.uniform(3, 10)
            def st(X):
                cv.drawOval(skia.Rect(X - r*1.3, yy - r*.2, X + r*1.6, yy + r*.75), _paint((120, 92, 64, 90)))
                cv.drawOval(skia.Rect(X - r*1.3, yy - r*.7, X + r*1.3, yy + r*.5), _paint((186, 176, 160)))
                cv.drawOval(skia.Rect(X - r*.9, yy - r*.6, X + r*.6, yy), _paint((212, 204, 188)))
            wrapd(x, st)
        def tuft(X, Y, s, c):
            for k in range(7):
                a = (k - 3) * .22 + .1; h = s * (1 - abs(k - 3) * .13)
                cv.drawPath(R.path([(X + k*s*.06 - s*.03, Y), (X + a*h*.3, Y - h*.5, X + a*h*.8, Y - h*.8, X + a*h*1.3, Y - h), (X + a*h*.6, Y - h*.5, X + k*s*.06 + s*.05, Y - h*.3, X + k*s*.06 + s*.05, Y)]), _paint(c))
        for _ in range(34):
            x, s = rng.uniform(0, w), rng.uniform(16, 38); c = tuple(int(v * rng.uniform(.9, 1.1)) for v in (112, 156, 92))
            wrapd(x, lambda X: tuft(X, -20, s, c))
        cv.drawRect(skia.Rect(-2, 84, w + 2, 700), skia.Paint(AntiAlias=True, Shader=R._grad((0, 84), (0, 230), [skia.Color(124, 164, 98), skia.Color(84, 128, 76)])))
        for _ in range(70):
            x, s = rng.uniform(0, w), rng.uniform(22, 50); c = tuple(int(v * rng.uniform(.88, 1.1)) for v in (108, 150, 86)); yy = rng.uniform(86, 128)
            wrapd(x, lambda X: tuft(X, yy, s, c))
    add(1.0, 2, trail)
    _C["bg"] = L
    return L


def draw_bg(cv, t):
    cv.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=R._grad((0, 0), (0, 640), [skia.Color(196, 222, 226), skia.Color(255, 248, 231)])))
    cv.drawCircle(1480, 210, 330, skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(1480, 210), 330, [skia.Color(255, 250, 225, 230), skia.Color(255, 250, 225, 0)])))
    ph = (t % LOOP) / LOOP
    for w, sp, slope, pic in scenery():
        # 비탈 층은 비탈을 따라 흐른다(가로로 dx, 세로로 dx·tan)
        cv.save()
        if slope:
            cv.translate(905, 925 if slope == 2 else 0); cv.concat(skia.Matrix().setSkew(0, -TAN)); cv.translate(-905, 0)
        x = -ph * w if sp else -100.
        while x < W + 200:
            if x + w > -200: cv.save(); cv.clipRect(skia.Rect(x, -2000, x + w + 1, 3000)); cv.translate(x, 0); cv.drawPicture(pic); cv.restore()
            x += w
        cv.restore()


def shadows(cv, q):
    cv.save(); cv.translate(OX, OY); cv.scale(SC, SC)
    blur = lambda s: skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)
    def ell(x, y, rx, ry, a, b):
        cv.save(); cv.translate(float(x), float(y)); cv.rotate(-SLOPE)
        cv.drawOval(skia.Rect(-rx, -ry, rx, ry), skia.Paint(AntiAlias=True, Color=skia.Color(70, 48, 28, int(a)), MaskFilter=blur(b))); cv.restore()
    ell(170, ground(170) - 4, 250, 26, 60, 16)
    for s, o in ((q["far"], -20), (q["near"], 0)):
        x = s["ankle"][0] + 42; h = max(0, ground(s["ankle"][0]) + o - s["ankle"][1] - 65)
        k = math.exp(-h / 55)
        ell(x, ground(x) + o + 3, 96 + h * .15, 13, 125 * k + 18, 6 + h * .08)
        tx = s["tip"]; gy = ground(tx[0]) + (8 if s is q["near"] else -30)
        ell(tx[0], gy, 16, 5, 120 * math.exp(-max(0, gy - tx[1]) / 25), 3)
    cv.restore()


def frame(t, sub=8, shutter=.42):
    """모션 블러: 트레이너와 배경을 셔터 시간 동안 sub장 그려 평균."""
    acc = np.zeros((H, W, 4), np.float32)
    sf = skia.Surface(W, H)
    for k in range(sub):
        tt = t + shutter / FPS * ((k + .5) / sub - .5)
        with sf as cv:
            draw_bg(cv, tt); q = pose(tt); shadows(cv, q)
            cv.save(); cv.translate(OX, OY); cv.scale(SC, SC); R.draw(cv, q); cv.restore()
        acc += sf.toarray(colorType=skia.kRGBA_8888_ColorType)
    return np.clip(acc[..., :3] / sub + .5, 0, 255).astype(np.uint8)


# ───────── 확인 ─────────
def check():
    n = 144; ok = True
    Q = [pose(i * LOOP / n) for i in range(n)]
    M = R.parts()
    knee = {k: [] for k in ("near", "far")}; slip = 0; tipslip = 0; ext = 0; aext = 0; pen = 9e9; toe_cl = 9e9; tip_cl = 9e9
    wrist_j = []
    for i, q in enumerate(Q):
        p = Q[i - 1]
        for k in ("near", "far"):
            _, K, b, e = R.leg_pts(M["leg"], q[k]["hip"], q[k]["ankle"], q["pelvis"]); knee[k].append(b); ext = max(ext, e)
            ae = R.arm_pts(M["arm"], q[k]["sh"], q[k]["wrist"])[3]; aext = max(aext, ae)
            dep = 0 if k == "near" else -20
            sole = lambda z, j: z[k]["ankle"] + R.rot(np.subtract(R.J[j], R.J["A"]), z[k]["pitch"])
            u = q[k]["u"]; du = D / n * CYC
            if q[k]["u"] > p[k]["u"] and u < TO:
                j = "BALL" if u > .14 else "HEEL"
                slip = max(slip, abs(sole(q, j)[0] - sole(p, j)[0] + du))
            for j in ("BALL", "HEEL"):
                s = sole(q, j); c = ground(s[0]) + dep - s[1]; pen = min(pen, c)
                if u > TO + .04 and u < .97: toe_cl = min(toe_cl, c)
            gy = ground(q[k]["tip"][0]) + (8 if k == "near" else -30)
            if q[k]["on"] and p[k]["on"]: tipslip = max(tipslip, abs(q[k]["tip"][0] - p[k]["tip"][0] + du))
            else: tip_cl = min(tip_cl, gy - q[k]["tip"][1])
    kn = np.array(knee["near"][:36])
    jump = max(np.abs(np.diff(np.r_[v, v[0]])).max() for v in knee.values())
    print("무릎 굽힘(위상 0~1, 10칸):", np.round(kn[::4]).astype(int), "프레임당 최대 변화", round(float(jump), 1))
    for name, v, good in (("디딘 발 미끄러짐 px", slip, slip < 1), ("스틱 끝 미끄러짐 px", tipslip, tipslip < 1), ("다리 뻗음 비율(1=완전히 폄)", ext, ext < 1),
                          ("팔 뻗음 비율", aext, aext < 1), ("발이 땅에 박힘 px(0에 가까울수록)", pen, pen > -3), ("뜬 발 땅과 간격 px", toe_cl, toe_cl > -1), ("뜬 스틱 간격 px", tip_cl, tip_cl > -2)):
        ok &= bool(good); print("  통과" if good else "  실패", name, round(float(v), 3))
    a, b = pose(0), pose(LOOP); print("  처음과 끝 차이", max(float(np.abs(np.subtract(a[k], b[k])).max()) for k in ("hip", "neck", "tail1", "head")))
    return ok


def _part(a):
    i0, i1, path = a
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return path


def render(out, loops=3):
    import multiprocessing as mp, tempfile
    n = round(LOOP * FPS); d = tempfile.mkdtemp(); w = os.cpu_count() or 4
    with mp.get_context("spawn").Pool(w) as pool:
        ps = pool.map(_part, [(n*k//w, n*(k+1)//w, f"{d}/{k}.mp4") for k in range(w)])
    open(f"{d}/l.txt", "w").write("".join(f"file '{p}'\n" for p in ps) * loops)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/l.txt", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    from PIL import Image
    c = sys.argv[1]
    if c == "check": sys.exit(0 if check() else 1)
    if c == "frame": Image.fromarray(frame(float(sys.argv[3]), 1)).save(sys.argv[2])
    if c == "sheet":
        o = Image.new("RGB", (1920, 1240))
        for i in range(12):
            im = Image.fromarray(frame(i * T / 12, 1)).crop((560, 130, 1240, 1010)).resize((479, 620))
            im = im.resize((320, 414)); o.paste(im, (i % 6 * 320, i // 6 * 414))
        o.crop((0, 0, 1920, 828)).save(sys.argv[2])
    if c == "render": render(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "output/hike_walk_loop.mp4"))
