"""H001 썸네일 A: 겨울에 집에만 있으면 더 넘어집니다 (1280x720)"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
YEL, BLK, RED, WHT = (255, 212, 0), (17, 17, 17), (230, 0, 18), (255, 255, 255)
HERE = __file__.rsplit('/', 1)[0]
F_HEAD = f"{HERE}/assets/fonts/BlackHanSans-Regular.ttf"
F_SUB = f"{HERE}/../../assets/fonts/Pretendard-ExtraBold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(d, s, f):
    b = d.textbbox((0, 0), s, font=f)
    return b[2] - b[0]


def shadow_text(img, xy, s, f, fill, stroke=0, stroke_fill=None, blur=10, off=(0, 8)):
    """글자 아래 부드러운 그림자 + 본문"""
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).text((xy[0] + off[0], xy[1] + off[1]), s, font=f, fill=150,
                            stroke_width=stroke, stroke_fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.paste((0, 0, 0), (0, 0), sh)
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def person_wobble(d, cx, base, s=1.0, col=BLK):
    """한쪽으로 기우는 사람 그림문자 (캐릭터 정해지기 전 임시)"""
    import math
    lw = int(26 * s)
    hip = (cx, base - 210 * s)
    tilt = math.radians(14)
    neck = (hip[0] + math.sin(tilt) * 150 * s, hip[1] - math.cos(tilt) * 150 * s)
    head_r = 38 * s
    hc = (neck[0] + math.sin(tilt) * 55 * s, neck[1] - math.cos(tilt) * 55 * s)
    d.ellipse([hc[0] - head_r, hc[1] - head_r, hc[0] + head_r, hc[1] + head_r], fill=col)
    d.line([hip, neck], fill=col, width=int(lw * 1.5))
    # 팔: 균형 잡으려 벌림
    d.line([(neck[0], neck[1] + 15 * s), (neck[0] - 120 * s, neck[1] - 40 * s)], fill=col, width=lw)
    d.line([(neck[0], neck[1] + 15 * s), (neck[0] + 115 * s, neck[1] + 45 * s)], fill=col, width=lw)
    # 다리: 일자로 서다 흔들림
    d.line([hip, (cx - 18 * s, base)], fill=col, width=lw)
    d.line([hip, (cx + 70 * s, base - 30 * s)], fill=col, width=lw)
    for p in [(cx - 18 * s, base), (cx + 70 * s, base - 30 * s)]:
        d.ellipse([p[0] - lw / 2, p[1] - lw / 2, p[0] + lw / 2, p[1] + lw / 2], fill=col)
    # 흔들림 선 (빨강)
    for i, r in enumerate([60, 95]):
        x0 = hc[0] + 40 * s
        d.arc([x0 - r * s, hc[1] - r * s, x0 + r * s, hc[1] + r * s], -60, 10, fill=RED, width=int(10 * s))
    return hc


def make(out):
    img = Image.new('RGB', (W, H), YEL)
    d = ImageDraw.Draw(img)

    # 오른쪽 위: 집 아이콘 + 빨간 느낌표 (집 안에서도 넘어진다). 캐릭터 정해지면 바꿈
    hx, hy, hw, hh = 1000, 120, 230, 190
    house = [(hx, hy + 90), (hx + hw / 2, hy), (hx + hw, hy + 90), (hx + hw - 25, hy + 90),
             (hx + hw - 25, hy + hh), (hx + 25, hy + hh), (hx + 25, hy + 90)]
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).polygon([(x + 6, y + 12) for x, y in house], fill=130)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.polygon(house, fill=BLK)
    d.rounded_rectangle([hx + hw / 2 - 30, hy + 115, hx + hw / 2 + 30, hy + hh], radius=10, fill=YEL)
    cx, cy, r = hx + hw - 20, hy + hh - 45, 48
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHT, width=8)
    f_ex = font(F_HEAD, 84)
    ew = text_w(d, "!", f_ex)
    d.text((cx - ew / 2, cy - 49), "!", font=f_ex, fill=WHT)

    # 1줄: 작은 꼬리표
    f_tag = font(F_SUB, 54)
    tag = "겨울철 낙상 주의"
    tw = text_w(d, tag, f_tag)
    d.rounded_rectangle([56, 48, 56 + tw + 56, 48 + 86], radius=43, fill=BLK)
    d.text((56 + 28, 48 + 10), tag, font=f_tag, fill=YEL)

    # 2줄: 집에만 (그냥) 있으면 — '그냥'은 작게 끼워 넣음 (2026-12-17 사용자)
    f2 = font(F_HEAD, 152)
    f_mid = font(F_HEAD, 74)
    d = ImageDraw.Draw(img)
    y2 = 166
    w1 = text_w(d, "집에만", f2)
    shadow_text(img, (52, y2), "집에만", f2, BLK)
    d = ImageDraw.Draw(img)
    b2 = d.textbbox((0, 0), "집에만", font=f2)          # 큰 글자 아래끝
    bm = d.textbbox((0, 0), "그냥", font=f_mid)
    xm = 52 + w1 + 22
    shadow_text(img, (xm, y2 + b2[3] - bm[3]), "그냥", f_mid, RED, blur=6, off=(0, 5))
    d = ImageDraw.Draw(img)
    shadow_text(img, (xm + text_w(d, "그냥", f_mid) + 22, y2), "있으면", f2, BLK)

    # 3줄: [더] 넘어집니다 — '더'만 빨강 박스
    f3 = font(F_HEAD, 200)
    d = ImageDraw.Draw(img)
    y3 = 380
    gb = d.textbbox((0, 0), "더", font=f3)          # 글자 실제 크기
    pad = 24
    gx = 40 + pad - gb[0]
    box = [40, y3 + gb[1] - pad, 40 + (gb[2] - gb[0]) + pad * 2, y3 + gb[3] + pad]
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([box[0] + 6, box[1] + 12, box[2] + 6, box[3] + 12], radius=26, fill=140)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=26, fill=RED)
    d.text((gx, y3), "더", font=f3, fill=WHT)
    shadow_text(img, (box[2] + 30, y3), "넘어집니다", f3, BLK)

    # 오른쪽 아래 구석: 트레이너 작게 (보조, 발은 아래 띠 뒤로)
    tr = Image.open(f"{HERE}/assets/character/trainer_front_cut.png").convert('RGBA')
    th = 315
    tr = tr.resize((int(tr.width * th / tr.height), th), Image.LANCZOS)
    img.paste(tr, (W - tr.width - 22, H - 78 - th + 40), tr)

    # 아래 띠: 출처 (영상 B4에서 그대로 나옴)
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 78, W, H], fill=BLK)
    f_src = font(F_SUB, 36)
    src = "질병관리청 · 미국 질병통제예방센터 자료로 확인"
    d.text(((W - text_w(d, src, f_src)) / 2, H - 66), src, font=f_src, fill=WHT)

    img.save(out)
    return out


if __name__ == '__main__':
    print(make(sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/output/h001_thumb_A.png"))
