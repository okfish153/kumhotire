"""H002 썸네일 (1280x720). 규칙: 노랑 바탕·검정 글자·빨강 강조 한 곳, 글자가 꽉 차게, 트레이너는 오른쪽 아래 보조.
A (대본 확정안): (작게) 60세 넘으면 / 만 보? / 안 채워도 / [됩니다]  — 영상 안 확인: 3번·49번
B (A/B 시험용): (작게) 60세 넘으면 / 만 보 말고 / [6천~8천 보] — 영상 안 확인: 38번·49번
python3 thumb_h002.py → output/h002_thumb_A.png, h002_thumb_B.png
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from thumb_h001 import W, H, YEL, BLK, RED, WHT, HERE, F_HEAD, F_SUB, font, text_w, shadow_text


def trainer(img, th, right=22, sink=40):
    tr = Image.open(f"{HERE}/assets/character/trainer_front_cut.png").convert('RGBA')
    a = np.array(tr)
    r, g, b = (a[..., i].astype(int) for i in range(3))
    a[(r > 232) & (g > 225) & (b > 195) & (b < 235) & (r - b > 14), 3] = 0
    tr = Image.fromarray(a)
    tr = tr.resize((int(tr.width * th / tr.height), th), Image.LANCZOS)
    img.paste(tr, (W - tr.width - right, H - 78 - th + sink), tr)


def tag(img, s, y=40):
    d = ImageDraw.Draw(img)
    f = font(F_SUB, 52)
    tw = text_w(d, s, f)
    d.rounded_rectangle([52, y, 52 + tw + 56, y + 84], radius=42, fill=BLK)
    d.text((52 + 28, y + 9), s, font=f, fill=YEL)


def red_box(img, x, y, s, f):
    d = ImageDraw.Draw(img)
    gb = d.textbbox((0, 0), s, font=f)
    pad = 22
    box = [x, y + gb[1] - pad, x + (gb[2] - gb[0]) + pad * 2, y + gb[3] + pad]
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([box[0] + 6, box[1] + 12, box[2] + 6, box[3] + 12], radius=26, fill=140)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=26, fill=RED)
    d.text((x + pad - gb[0], y), s, font=f, fill=WHT)
    return box


def band(img, s):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 78, W, H], fill=BLK)
    f = font(F_SUB, 36)
    d.text(((W - text_w(d, s, f)) / 2, H - 66), s, font=f, fill=WHT)


def make_a(out):
    img = Image.new('RGB', (W, H), YEL)
    trainer(img, 560, right=40, sink=70)
    tag(img, "60세 넘으면")
    shadow_text(img, (48, 122), "만 보?", font(F_HEAD, 165), BLK)
    shadow_text(img, (48, 290), "안 채워도", font(F_HEAD, 165), BLK)
    red_box(img, 40, 466, "됩니다", font(F_HEAD, 140))
    band(img, "랜싯 퍼블릭 헬스 등 걸음 수 연구 세 편으로 확인")
    img.save(out)
    return out


def make_b(out):
    img = Image.new('RGB', (W, H), YEL)
    trainer(img, 560, right=40, sink=70)
    tag(img, "60세 넘으면")
    shadow_text(img, (50, 140), "만 보 말고", font(F_HEAD, 160), BLK)
    red_box(img, 40, 350, "6천~8천 보", font(F_HEAD, 170))
    band(img, "걸음 수 연구 15개 집단 · 4만 7천여 명 분석")
    img.save(out)
    return out


if __name__ == '__main__':
    print(make_a(f"{HERE}/output/h002_thumb_A.png"))
    print(make_b(f"{HERE}/output/h002_thumb_B.png"))
