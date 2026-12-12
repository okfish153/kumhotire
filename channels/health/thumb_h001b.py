"""H001 썸네일 B (도전형, A/B 시험용): 일자로 서기 / 10초 / 버티세요? (1280x720)
영상 안 확인: B5 54번 (CDC STEADI 일자로 서기 10초)"""
import sys
from PIL import Image, ImageDraw
from thumb_h001 import W, H, YEL, BLK, RED, WHT, HERE, F_HEAD, F_SUB, font, text_w, shadow_text


def make(out):
    img = Image.new('RGB', (W, H), YEL)
    d = ImageDraw.Draw(img)
    # 오른쪽 구석: 트레이너 (보조)
    tr = Image.open(f"{HERE}/assets/character/trainer_front_cut.png").convert('RGBA')
    # 오려 낸 그림의 다리 사이·발밑에 남은 크림색 바탕을 지운다
    import numpy as np
    a = np.array(tr)
    r, g, b = (a[..., i].astype(int) for i in range(3))
    cream = (r > 232) & (g > 225) & (b > 195) & (b < 235) & (r - b > 14)
    a[cream, 3] = 0
    tr = Image.fromarray(a)
    th = 640
    tr = tr.resize((int(tr.width * th / tr.height), th), Image.LANCZOS)
    img.paste(tr, (W - tr.width - 40, H - 78 - th + 75), tr)
    d = ImageDraw.Draw(img)
    # 1줄
    shadow_text(img, (56, 40), "일자로 서기", font(F_HEAD, 150), BLK)
    # 2줄: 10초 빨간 상자
    f2 = font(F_HEAD, 250)
    d = ImageDraw.Draw(img)
    s = "10초"
    gb = d.textbbox((0, 0), s, font=f2)
    pad, y2 = 26, 215
    box = [44, y2 + gb[1] - pad, 44 + (gb[2] - gb[0]) + pad * 2, y2 + gb[3] + pad]
    d.rounded_rectangle(box, radius=30, fill=RED)
    d.text((44 + pad - gb[0], y2), s, font=f2, fill=WHT)
    # 3줄
    shadow_text(img, (56, 470), "버티세요?", font(F_HEAD, 140), BLK)
    # 아래 띠
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 78, W, H], fill=BLK)
    f_src = font(F_SUB, 36)
    src = "미국 질병통제예방센터 균형 검사 기준"
    d.text(((W - text_w(d, src, f_src)) / 2, H - 66), src, font=f_src, fill=WHT)
    img.save(out)
    return out


if __name__ == '__main__':
    print(make(sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/output/h001_thumb_B.png"))
