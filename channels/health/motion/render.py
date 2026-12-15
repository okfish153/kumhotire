"""검사 결과 그리기.

- review.mp4      : 검토 영상 (내부용). 원본 위 뼈대, 문제 구간 색, 관절 각도, 아래 시간 막대
- posemap.mp4     : OpenPose 형식 뼈대 영상 (검은 바탕). Wan Animate·ControlNet 같은 포즈 기반 영상 생성의 입력
- character.mp4   : 2D 캐릭터가 같은 동작을 따라 하는 미리보기 (몸 비율이 달라도 관절 각도로 옮김)
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import skeleton as S
from .anatomy import Result

REPO_ROOT = Path(__file__).resolve().parents[3]
FONT = REPO_ROOT / "assets/fonts/Pretendard-SemiBold.ttf"
FONT_BOLD = REPO_ROOT / "assets/fonts/Pretendard-Bold.ttf"

CREAM = (255, 248, 231)
GREEN = (31, 107, 79)
YELLOW = (255, 212, 0)
RED = (230, 0, 18)
INK = (34, 34, 34)
STATUS_COLOR = {0: (60, 200, 120), 1: YELLOW, 2: RED}


def _font(size: int, bold: bool = False):
    try:
        return ImageFont.truetype(str(FONT_BOLD if bold else FONT), size)
    except OSError:
        return ImageFont.load_default()


class Writer:
    """ffmpeg로 H.264 저장 (채널 규칙: high/4.1/faststart)."""

    def __init__(self, path: Path, w: int, h: int, fps: float):
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{w}x{h}", "-r", f"{fps:.4f}", "-i", "-",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
             "-crf", "20", "-movflags", "+faststart", str(path)],
            stdin=subprocess.PIPE)
        self.w, self.h = w, h

    def write(self, rgb: np.ndarray) -> None:
        assert rgb.shape[:2] == (self.h, self.w)
        self.p.stdin.write(np.ascontiguousarray(rgb, dtype=np.uint8).tobytes())

    def close(self) -> None:
        self.p.stdin.close()
        self.p.wait()


def _frames(video: Path | None, n: int, w: int, h: int):
    cap = cv2.VideoCapture(str(video)) if video else None
    for _ in range(n):
        frame = None
        if cap is not None:
            ok, bgr = cap.read()
            if ok:
                frame = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if frame is None:
            frame = np.full((h, w, 3), 40, dtype=np.uint8)
        yield frame
    if cap is not None:
        cap.release()


def _pt(p) -> tuple[int, int] | None:
    return (int(round(p[0])), int(round(p[1]))) if np.all(np.isfinite(p)) else None


def _draw_skeleton(img: np.ndarray, pts: np.ndarray, colors: dict[int, tuple] | None, thick: int,
                   default=(200, 200, 200)) -> None:
    for a, b in S.DRAW_EDGES:
        pa, pb = _pt(pts[a]), _pt(pts[b])
        if pa and pb:
            c = default
            if colors is not None:
                # 두 끝 중 더 나쁜 상태 색
                rank = {RED: 2, YELLOW: 1}
                ca, cb = colors.get(a, default), colors.get(b, default)
                c = ca if rank.get(ca, 0) >= rank.get(cb, 0) else cb
            cv2.line(img, pa, pb, c, thick, cv2.LINE_AA)
    for j in range(11, 33):
        p = _pt(pts[j])
        if p:
            c = colors.get(j, default) if colors else default
            cv2.circle(img, p, max(3, thick), c, -1, cv2.LINE_AA)


def _text_panel(img: np.ndarray, lines: list[tuple[str, tuple]], xy=(24, 20), size=30) -> np.ndarray:
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil, "RGBA")
    f = _font(size)
    lh = int(size * 1.35)
    wmax = max((d.textlength(t, font=f) for t, _ in lines), default=0)
    d.rectangle([xy[0] - 12, xy[1] - 10, xy[0] + wmax + 12, xy[1] + lh * len(lines) + 6], fill=(0, 0, 0, 150))
    for i, (t, c) in enumerate(lines):
        d.text((xy[0], xy[1] + i * lh), t, font=f, fill=c)
    return np.asarray(pil)


def review_video(res: Result, out: Path, video: Path | None = None) -> None:
    n = len(res.img_px)
    W, H = res.width, res.height
    bar_h = max(40, H // 18)
    wr = Writer(out, W, H + bar_h, res.fps)
    thick = max(2, H // 270)
    # 시간 막대 바탕: 문제 구간 색칠
    bar = np.full((bar_h, W, 3), 30, dtype=np.uint8)
    for i in res.issues:
        if i.severity == "info":
            continue
        x0, x1 = int(i.start / n * W), int((i.end + 1) / n * W)
        c = RED if i.severity == "error" else YELLOW
        y0 = 4 if i.severity == "error" else bar_h // 2
        bar[y0:bar_h - 4 if i.severity == "warn" else bar_h // 2, x0:max(x1, x0 + 2)] = c
    key = ["왼무릎 굽힘", "오른무릎 굽힘", "왼엉덩관절 굽힘", "오른엉덩관절 굽힘"]
    for t, frame in enumerate(_frames(video, n, W, H)):
        img = frame.copy()
        _draw_skeleton(img, res.raw_img_px[t], None, max(1, thick // 2), default=(150, 150, 150))
        colors = {j: STATUS_COLOR[int(res.status[t, j])] for j in range(33)}
        _draw_skeleton(img, res.img_px[t], colors, thick)
        for j, c in res.contacts.items():
            if c[t]:
                p = _pt(res.img_px[t, j])
                if p:
                    cv2.circle(img, p, thick * 3, (60, 140, 255), 2, cv2.LINE_AA)
        p = _pt(res.com_px[t])
        if p:
            cv2.drawMarker(img, p, (255, 255, 255), cv2.MARKER_CROSS, thick * 8, thick, cv2.LINE_AA)
            cv2.line(img, p, (p[0], H - 1), (255, 255, 255), 1, cv2.LINE_AA)
        lines = [(f"{t / res.fps:5.2f}초  ·  {res.view}  ·  프레임 {t}", (255, 255, 255))]
        for k in key:
            v = res.angles[k][t]
            if np.isfinite(v):
                lines.append((f"{k} {v:4.0f}°", (230, 230, 230)))
        for i in res.issues:
            if i.start <= t <= i.end and i.severity != "info":
                c = RED if i.severity == "error" else YELLOW
                lines.append((f"{'고침' if i.fixed else '확인'} · {i.target} {i.kind}: {i.detail}"[:60], c))
        img = _text_panel(img, lines[:9], size=max(16, H // 40))
        b = bar.copy()
        x = int(t / n * W)
        b[:, max(0, x - 1):x + 2] = 255
        wr.write(np.vstack([img, b]))
    wr.close()


# OpenPose COCO-18 (포즈 기반 영상 생성 모델들이 쓰는 형식)
_OP_FROM_MP = [0, None, 12, 14, 16, 11, 13, 15, 24, 26, 28, 23, 25, 27, 5, 2, 8, 7]
_OP_LIMBS = [(1, 2), (1, 5), (2, 3), (3, 4), (5, 6), (6, 7), (1, 8), (8, 9), (9, 10), (1, 11), (11, 12),
             (12, 13), (1, 0), (0, 14), (14, 16), (0, 15), (15, 17)]
_OP_COLORS = [(255, 0, 0), (255, 85, 0), (255, 170, 0), (255, 255, 0), (170, 255, 0), (85, 255, 0),
              (0, 255, 0), (0, 255, 85), (0, 255, 170), (0, 255, 255), (0, 170, 255), (0, 85, 255),
              (0, 0, 255), (85, 0, 255), (170, 0, 255), (255, 0, 255), (255, 0, 170), (255, 0, 85)]


def openpose_points(px: np.ndarray) -> np.ndarray:
    out = np.full((18, 2), np.nan)
    for k, m in enumerate(_OP_FROM_MP):
        out[k] = S.mid(px[11], px[12]) if m is None else px[m]
    return out


def posemap_video(res: Result, out: Path, size: tuple[int, int] | None = None) -> None:
    W, H = size or (res.width, res.height)
    sx, sy = W / res.width, H / res.height
    wr = Writer(out, W, H, res.fps)
    st = max(2, H // 180)
    for t in range(len(res.img_px)):
        img = np.zeros((H, W, 3), dtype=np.uint8)
        op = openpose_points(res.img_px[t]) * [sx, sy]
        for i, (a, b) in enumerate(_OP_LIMBS):
            pa, pb = _pt(op[a]), _pt(op[b])
            if pa and pb:
                c = tuple(int(v * 0.6) for v in _OP_COLORS[i])
                cv2.line(img, pa, pb, c, st * 2, cv2.LINE_AA)
        for k in range(18):
            p = _pt(op[k])
            if p:
                cv2.circle(img, p, st * 2, _OP_COLORS[k], -1, cv2.LINE_AA)
        wr.write(img)
    wr.close()


# ---------------- 2D 캐릭터 옮기기 ----------------

# 캐릭터 몸 비율 (머리 높이 = 1). 5.5등신 트레이너. 원본 사람과 비율이 달라도 각도만 옮긴다.
CHAR_PROPORTION = dict(head=1.0, neck=0.25, trunk=1.75, upper_arm=1.05, forearm=0.95, thigh=1.35,
                       shank=1.3, foot=0.62, hip_half=0.38, shoulder_half=0.55)


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return v / n


def retarget_2d(res: Result, char_height_px: float, origin: tuple[float, float]) -> dict:
    """화면 좌표의 뼈 방향을 캐릭터 뼈 길이로 다시 이어 붙인다 (순기구학).

    - 뼈 방향(각도)만 원본에서 가져오고 길이는 캐릭터 것
    - 엉덩이 이동은 원본 키 대비 비율로 옮긴 뒤, 발이 바닥에 닿은 구간은 발이 미끄러지지 않게 몸 전체를 맞춘다
    """
    P = CHAR_PROPORTION
    unit = char_height_px / (P["head"] + P["neck"] + P["trunk"] + P["thigh"] + P["shank"] + 0.15)
    px = res.img_px
    n = len(px)
    scale = char_height_px / res.body_px
    hip_mid = S.mid(px[:, S.L_HIP], px[:, S.R_HIP])
    sh_mid = S.mid(px[:, S.L_SHOULDER], px[:, S.R_SHOULDER])
    start = hip_mid[np.flatnonzero(np.isfinite(hip_mid[:, 0]))[0]]
    root = (hip_mid - start) * scale + np.array(origin)

    def bone(a_pts, b_pts, length):
        return _unit(b_pts - a_pts) * length * unit

    J = {}
    trunk_dir = bone(hip_mid, sh_mid, P["trunk"])
    J["hip_mid"] = root.copy()
    J["sh_mid"] = root + trunk_dir
    head_dir = _unit(px[:, S.NOSE] - sh_mid)
    # 머리는 몸통 방향과 코 방향을 섞어 고개 숙임을 살린다
    head_axis = _unit(0.6 * _unit(trunk_dir) + 0.4 * head_dir)
    J["neck_top"] = J["sh_mid"] + head_axis * P["neck"] * unit
    J["head_c"] = J["neck_top"] + head_axis * P["head"] * 0.5 * unit
    # 좌우 엉덩이·어깨: 원본의 좌우 벌어짐을 캐릭터 폭으로
    for side, hip, sh in (("L", S.L_HIP, S.L_SHOULDER), ("R", S.R_HIP, S.R_SHOULDER)):
        hv = px[:, hip] - hip_mid
        sv = px[:, sh] - sh_mid
        hw = np.linalg.norm(hv, axis=1, keepdims=True) / (np.nanmedian(np.linalg.norm(px[:, S.L_HIP] - px[:, S.R_HIP], axis=1)) / 2 + 1e-9)
        sw = np.linalg.norm(sv, axis=1, keepdims=True) / (np.nanmedian(np.linalg.norm(px[:, S.L_SHOULDER] - px[:, S.R_SHOULDER], axis=1)) / 2 + 1e-9)
        J[f"hip{side}"] = J["hip_mid"] + np.nan_to_num(_unit(hv)) * np.clip(hw, 0, 1.2) * P["hip_half"] * unit
        J[f"sh{side}"] = J["sh_mid"] + np.nan_to_num(_unit(sv)) * np.clip(sw, 0, 1.2) * P["shoulder_half"] * unit
    for side, (sh, el, wr_, hip, kn, an, he, to) in {
        "L": (S.L_SHOULDER, S.L_ELBOW, S.L_WRIST, S.L_HIP, S.L_KNEE, S.L_ANKLE, S.L_HEEL, S.L_TOE),
        "R": (S.R_SHOULDER, S.R_ELBOW, S.R_WRIST, S.R_HIP, S.R_KNEE, S.R_ANKLE, S.R_HEEL, S.R_TOE),
    }.items():
        J[f"el{side}"] = J[f"sh{side}"] + bone(px[:, sh], px[:, el], P["upper_arm"])
        J[f"wr{side}"] = J[f"el{side}"] + bone(px[:, el], px[:, wr_], P["forearm"])
        J[f"kn{side}"] = J[f"hip{side}"] + bone(px[:, hip], px[:, kn], P["thigh"])
        J[f"an{side}"] = J[f"kn{side}"] + bone(px[:, kn], px[:, an], P["shank"])
        foot_dir = _unit(px[:, to] - px[:, he])
        heel_off = _unit(px[:, he] - px[:, an])
        J[f"he{side}"] = J[f"an{side}"] + heel_off * 0.22 * unit
        J[f"to{side}"] = J[f"he{side}"] + foot_dir * P["foot"] * unit

    # 발 고정: 닿아 있는 발 점이 그 구간 처음 자리에 머물도록 몸 전체를 옮긴다
    contact_map = {"heL": S.L_HEEL, "heR": S.R_HEEL, "toL": S.L_TOE, "toR": S.R_TOE}
    offset = np.zeros((n, 2))
    anchors: dict[str, np.ndarray] = {}
    cur = np.zeros(2)
    for t in range(n):
        corr = []
        for k, j in contact_map.items():
            if res.contacts[j][t] and np.all(np.isfinite(J[k][t])):
                if k not in anchors:
                    anchors[k] = J[k][t] + cur
                corr.append(anchors[k] - J[k][t])
            else:
                anchors.pop(k, None)
        if corr:
            cur = np.mean(corr, axis=0)
        offset[t] = cur
    # 부드럽게
    k = max(1, int(res.fps * 0.15))
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    for d in range(2):
        padded = np.pad(offset[:, d], k, mode="edge")
        offset[:, d] = np.convolve(padded, ker, mode="valid")
    for key in J:
        J[key] = J[key] + offset
    # 바닥 높이: 처음 닿은 발 높이
    J["_unit"] = unit
    return J


def _capsule(d: ImageDraw.ImageDraw, a, b, width: float, fill, outline=(20, 40, 32), ow: int = 3):
    """둥근 막대. 윤곽선을 먼저 굵게 그려 같은 색끼리 겹쳐도 팔다리가 구분되게 한다."""
    if a is None or b is None:
        return
    for c, wdt in (((outline, width + 2 * ow) if outline else (None, 0)), (fill, width)):
        if c is None:
            continue
        d.line([a, b], fill=c, width=int(wdt))
        r = wdt / 2
        for p in (a, b):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=c)


def _shade(c, k=0.7):
    return tuple(int(v * k) for v in c)


def character_video(res: Result, out: Path, video: Path | None = None, size=(1920, 1080)) -> None:
    """왼쪽: 원본(또는 뼈대), 오른쪽: 캐릭터가 같은 동작."""
    W, H = size
    half = W // 2
    n = len(res.img_px)
    floor_y = int(H * 0.86)
    char_h = H * 0.62
    # 처음 프레임에서 발이 바닥선에 오도록 엉덩이 시작 높이를 정한다
    J = retarget_2d(res, char_h, (0.0, 0.0))
    unit = J.pop("_unit")
    feet_y = np.nanmax(np.stack([J[k][:, 1] for k in ("heL", "heR", "toL", "toR")]), axis=0)
    shift = np.array([half / 2 - np.nanmedian(J["hip_mid"][:, 0]), floor_y - np.nanpercentile(feet_y, 95)])
    for key in J:
        J[key] = J[key] + shift
    # 멀리 있는 쪽 팔다리를 먼저, 어둡게 (z가 클수록 카메라에서 멂)
    wz = res.world[..., 2]
    far_left = np.nan_to_num(np.nanmean(wz[:, [S.L_HIP, S.L_KNEE, S.L_ANKLE]], axis=1) >
                             np.nanmean(wz[:, [S.R_HIP, S.R_KNEE, S.R_ANKLE]], axis=1), nan=True)
    SKIN = (245, 205, 175)
    HAIR = (70, 45, 30)
    PANTS = (30, 30, 34)
    SHOE = (245, 245, 245)
    JACKET = GREEN
    wr = Writer(out, W, H, res.fps)
    src_scale = min(half / res.width, H / res.height)
    sw_, sh_ = int(res.width * src_scale), int(res.height * src_scale)
    oy = (H - sh_) // 2
    title = _font(max(22, H // 34), bold=True)
    for t, frame in enumerate(_frames(video, n, res.width, res.height)):
        canvas = np.full((H, W, 3), CREAM, dtype=np.uint8)
        left = cv2.resize(frame, (sw_, sh_), interpolation=cv2.INTER_AREA)
        canvas[oy:oy + sh_, (half - sw_) // 2:(half - sw_) // 2 + sw_] = left
        pts = res.img_px[t] * src_scale + [(half - sw_) // 2, oy]
        colors = {j: STATUS_COLOR[int(res.status[t, j])] for j in range(33)}
        _draw_skeleton(canvas, pts, colors, max(2, H // 300))
        pil = Image.fromarray(canvas)
        d = ImageDraw.Draw(pil)
        d.line([(half, floor_y), (W, floor_y)], fill=(200, 185, 160), width=4)
        g = lambda k: (tuple(J[k][t] + [half, 0]) if np.all(np.isfinite(J[k][t])) else None)
        limb_w = unit * 0.36
        order = (("L", True), ("R", False)) if far_left[t] else (("R", True), ("L", False))
        # 먼 쪽 다리·팔
        for side, far in order[:1]:
            k = 0.72
            _capsule(d, g(f"sh{side}"), g(f"el{side}"), limb_w, _shade(JACKET, k))
            _capsule(d, g(f"el{side}"), g(f"wr{side}"), limb_w * 0.85, _shade(JACKET, k))
            _capsule(d, g(f"hip{side}"), g(f"kn{side}"), limb_w * 1.2, _shade(PANTS, 1.6))
            _capsule(d, g(f"kn{side}"), g(f"an{side}"), limb_w, _shade(PANTS, 1.6))
            _capsule(d, g(f"he{side}"), g(f"to{side}"), limb_w * 0.75, _shade(SHOE, 0.8))
        # 목(몸통 뒤) → 몸통 → 머리
        _capsule(d, g("sh_mid"), g("neck_top"), unit * 0.22, SKIN)
        _capsule(d, g("hip_mid"), g("sh_mid"), unit * 0.95, JACKET)
        hc = g("head_c")
        if hc:
            r = unit * 0.5
            d.ellipse([hc[0] - r - 3, hc[1] - r - 3, hc[0] + r + 3, hc[1] + r + 3], fill=(20, 40, 32))
            d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=SKIN)
            d.chord([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], 180, 360, fill=HAIR)
        # 가까운 쪽
        for side, far in order[1:]:
            _capsule(d, g(f"hip{side}"), g(f"kn{side}"), limb_w * 1.2, PANTS)
            _capsule(d, g(f"kn{side}"), g(f"an{side}"), limb_w, PANTS)
            _capsule(d, g(f"he{side}"), g(f"to{side}"), limb_w * 0.75, SHOE)
            _capsule(d, g(f"sh{side}"), g(f"el{side}"), limb_w, _shade(JACKET, 1.18))
            _capsule(d, g(f"el{side}"), g(f"wr{side}"), limb_w * 0.85, _shade(JACKET, 1.18))
            w = g(f"wr{side}")
            if w:
                r = limb_w * 0.45
                d.ellipse([w[0] - r, w[1] - r, w[0] + r, w[1] + r], fill=SKIN)
        d.text((24, 16), "원본 동작 (검사 후 뼈대)", font=title, fill=INK)
        d.text((half + 24, 16), "캐릭터 (몸 비율이 달라도 관절 각도로 옮김)", font=title, fill=INK)
        wr.write(np.asarray(pil))
    wr.close()
