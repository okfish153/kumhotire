"""H004 썸네일 (1280x720). 규칙: 노랑 바탕·검정 글자·빨강 강조 한 곳, 글자가 꽉 차게, 트레이너는 오른쪽 아래 보조 + 산길 그림.
A (대본 안): (꼬리표) 산에서 꼭 듣는 말 / "거의 다 / 왔어요" / [진짜 이유] — 영상 안 확인: 1번(0:00), 5번(0:18), 6번(0:21)
B (A/B 시험용): (꼬리표) 등산하다 넘어진 사고 / 4건 중 / 3건은 / [내려올 때] — 영상 안 확인: 29번(3:05), 근거 K1
python3 thumb_h004.py → output/h004_thumb_A.png, output/h004_thumb_B.png  (먼저 pip install opencv-python-headless)
"""
from PIL import Image, ImageDraw

from h004_hiking import hiker, JACKET_A, JACKET_B
from thumb_h001 import W, H, YEL, BLK, HERE, F_HEAD, font, shadow_text
from thumb_h002 import trainer, tag, red_box, band

HILL, HILL_D, TRAIL = (246, 188, 0), (226, 164, 0), (255, 236, 150)


def trail(img):
    """오른쪽 위 산길: 내려오는 사람(왼쪽 보기)과 올라가는 사람."""
    d = ImageDraw.Draw(img)
    d.polygon([(640, H), (900, 390), (1120, 215), (W, 300), (W, H)], fill=HILL)
    d.polygon([(560, H), (860, 470), (1060, 360), (W, 470), (W, H)], fill=HILL_D)
    d.line([(760, 530), (1120, 222)], fill=TRAIL, width=20)
    hiker(d, 1085, 254, 0.86, JACKET_A, facing=-1, step=0.2, pole=True)
    hiker(d, 850, 455, 0.8, JACKET_B, facing=1, step=0.2, sweat=True)


def make_a(out):
    img = Image.new('RGB', (W, H), YEL)
    trail(img)
    trainer(img, 470, right=30, sink=70)
    tag(img, "산에서 꼭 듣는 말", y=22)
    shadow_text(img, (36, 116), '"거의 다', font(F_HEAD, 190), BLK)
    shadow_text(img, (48, 292), '왔어요"', font(F_HEAD, 190), BLK)
    red_box(img, 40, 482, "진짜 이유", font(F_HEAD, 136))
    band(img, "그 말, 거짓말이 아닐 수도 있습니다")
    img.save(out)
    return out


def make_b(out):
    img = Image.new('RGB', (W, H), YEL)
    trail(img)
    trainer(img, 470, right=30, sink=70)
    tag(img, "등산하다 넘어진 사고", y=22)
    shadow_text(img, (48, 116), "4건 중", font(F_HEAD, 190), BLK)
    shadow_text(img, (48, 292), "3건은", font(F_HEAD, 190), BLK)
    red_box(img, 40, 482, "내려올 때", font(F_HEAD, 136))
    band(img, "오스트리아 알프스 9년 사고 기록 · 다친 등산객 5,665명")
    img.save(out)
    return out


if __name__ == '__main__':
    print(make_a(f"{HERE}/output/h004_thumb_A.png"))
    print(make_b(f"{HERE}/output/h004_thumb_B.png"))
