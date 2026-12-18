"""그림체 눈 텍스처 만들기 (3D 얼굴에 붙이는 눈 그림, 배경 투명 PNG).

2D 기준 그림처럼: 큰 갈색 눈동자·반짝임 둘·굵은 윗속눈썹(바깥 끝 살짝 올라감)·쌍꺼풀 선·아래 눈꺼풀 선.
바깥 눈꼬리가 오른쪽인 눈(화면 오른쪽 눈) 한 장. 반대쪽 눈은 좌우 뒤집어 씀.

  python3 anime_eye.py <눈.png> [볼터치.png]
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1024, 768
SS = 2                                   # 매끈하게: 두 배로 그려 줄임


def bez(p0, p1, p2, n=80):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 2) * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + (t ** 2) * np.array(p2)


def S(pts):
    return [(float(x) * SS, float(y) * SS) for x, y in pts]


def layer():
    return Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))


def make(out: str):
    inner, outer = (205, 445), (845, 335)
    up = bez(inner, (420, 95), outer)
    lo = bez(outer, (540, 640), inner)
    opening = np.vstack([up, lo])
    mask = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(mask).polygon(S(opening), fill=255)

    base = layer()
    d = ImageDraw.Draw(base)
    d.polygon(S(opening), fill=(248, 245, 242, 255))                       # 흰자

    # 눈동자: 위는 진하고 아래로 밝아지는 갈색, 테두리 진하게
    iris = layer()
    cx, cy, rx, ry = 520, 395, 182, 222
    yy, xx = np.mgrid[0:H * SS, 0:W * SS] / SS
    e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    t = np.clip((yy - (cy - ry)) / (2 * ry), 0, 1)
    top, bot = np.array([70, 36, 18]), np.array([178, 112, 58])
    col = top[None, None] * (1 - t[..., None]) + bot[None, None] * t[..., None]
    ring = np.clip((e - 0.78) / 0.22, 0, 1)[..., None]
    col = col * (1 - ring) + np.array([45, 22, 12]) * ring
    pe = ((xx - cx) / 58) ** 2 + ((yy - (cy + 4)) / 76) ** 2              # 동공
    glow = np.clip(1 - np.abs(e - 0.5) / 0.18, 0, 1)[..., None] * np.clip((yy - cy) / 90.0, 0, 1)[..., None] * 0.45   # 아래쪽 밝은 테
    col = col * (1 - glow) + np.array([215, 150, 80]) * glow
    col = np.where((pe < 1)[..., None], np.array([28, 14, 8]), col)
    a = (e < 1).astype(np.uint8) * 255
    iris = Image.fromarray(np.dstack([col.astype(np.uint8), a]).astype(np.uint8), "RGBA")
    base.alpha_composite(iris)

    # 윗눈꺼풀 그늘 (흰자·눈동자 위쪽)
    sh = layer()
    ImageDraw.Draw(sh).line(S(up), fill=(60, 30, 25, 110), width=70 * SS)
    sh = sh.filter(ImageFilter.GaussianBlur(14 * SS))
    base.alpha_composite(sh)

    # 반짝임 둘
    hl = layer()
    hd = ImageDraw.Draw(hl)
    hd.ellipse(S([(555, 250), (650, 345)]), fill=(255, 255, 255, 255))
    hd.ellipse(S([(445, 470), (488, 513)]), fill=(255, 255, 255, 235))
    base.alpha_composite(hl)

    # 눈 안쪽만 남김
    arr = np.array(base)
    arr[..., 3] = (arr[..., 3].astype(np.float32) * (np.array(mask) / 255.0)).astype(np.uint8)
    base = Image.fromarray(arr, "RGBA")

    # 선들: 쌍꺼풀(옅게) → 아래 눈꺼풀(옅게, 바깥 쪽) → 굵은 윗속눈썹
    ln = layer()
    ld = ImageDraw.Draw(ln)
    crease = bez((300, 290), (450, 45), (815, 255))
    ld.line(S(crease), fill=(150, 88, 70, 170), width=7 * SS, joint="curve")
    lo_out = lo[:52]
    ld.line(S(lo_out), fill=(125, 72, 58, 190), width=7 * SS, joint="curve")
    n = len(up)
    for i in range(n - 1):                                                    # 안쪽 가늘고 바깥으로 굵게
        w = 8 + 24 * min(1.0, (i / n) * 1.4)
        ld.line(S([up[i], up[i + 1]]), fill=(38, 20, 14, 255), width=int(w * SS))
    for k, (dx, dy) in enumerate(((60, -48), (48, -20))):                    # 바깥 눈꼬리 속눈썹 두 가닥
        p0 = up[-6 - k * 4]
        ld.line(S([p0, (p0[0] + dx, p0[1] + dy)]), fill=(38, 20, 14, 255), width=int((10 - k * 2) * SS))
    ld.ellipse(S([(inner[0] - 6, inner[1] - 6), (inner[0] + 6, inner[1] + 6)]), fill=(150, 80, 70, 200))
    base.alpha_composite(ln)
    base = base.resize((W, H), Image.LANCZOS)
    base.save(out)
    print("눈 그림", out)


def make_blush(out: str, size=256):
    """볼터치: 가운데가 옅은 분홍, 가장자리로 사라지는 타원 (배경 투명)."""
    y, x = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    d = np.sqrt(x ** 2 + (y * 1.25) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.6 * 0.42
    img = np.zeros((size, size, 4), np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = 236, 120, 118
    img[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(out)


if __name__ == "__main__":
    make(sys.argv[1])
    if len(sys.argv) > 2:
        make_blush(sys.argv[2])
