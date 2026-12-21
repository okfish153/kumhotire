"""H003 썸네일 (1280x720). 규칙: 노랑 바탕·검정 글자·빨강 강조 한 곳, 글자가 꽉 차게, 트레이너는 오른쪽 아래 보조.
A (확정안, 2026-12-19 사용자): (꼬리표) 아파트 계단 / 관리비에 / 포함된 / [운동기구] — 영상 안 확인: 17번
B (A/B 시험용): (꼬리표) 아파트 계단 / 계단 한 칸 = / [스쿼트] 한 번 — 영상 안 확인: 26번
python3 thumb_h003.py → output/h003_thumb_A.png, h003_thumb_B.png
"""
from PIL import Image

from thumb_h001 import W, H, YEL, BLK, HERE, F_HEAD, font, shadow_text
from thumb_h002 import trainer, tag, red_box, band


def make_a(out):
    img = Image.new('RGB', (W, H), YEL)
    trainer(img, 560, right=40, sink=70)
    tag(img, "아파트 계단")
    shadow_text(img, (48, 122), "관리비에", font(F_HEAD, 165), BLK)
    shadow_text(img, (48, 290), "포함된", font(F_HEAD, 165), BLK)
    red_box(img, 40, 466, "운동기구", font(F_HEAD, 140))
    band(img, "계단 한 칸 = 한 발 스쿼트 한 번 · 연구로 확인")
    img.save(out)
    return out


def make_b(out):
    img = Image.new('RGB', (W, H), YEL)
    trainer(img, 560, right=40, sink=70)
    tag(img, "아파트 계단")
    shadow_text(img, (48, 140), "계단 한 칸 =", font(F_HEAD, 150), BLK)
    box = red_box(img, 40, 350, "스쿼트", font(F_HEAD, 170))
    shadow_text(img, (box[2] + 24, 350), "한 번", font(F_HEAD, 150), BLK)
    band(img, "올라갈 땐 계단, 내려올 땐 엘리베이터")
    img.save(out)
    return out


if __name__ == '__main__':
    print(make_a(f"{HERE}/output/h003_thumb_A.png"))
    print(make_b(f"{HERE}/output/h003_thumb_B.png"))
