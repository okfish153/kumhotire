"""정면 임시 캐릭터(부위 PNG + rig.json) 만들기 → assets/character/rig/front_placeholder/

트레이너 정면 부위 그림이 나오기 전까지 쓰는 대역이다. 채널 캐릭터 색을 따른다:
짙은 초록 재킷(노란 테두리) · 검정 바지 · 흰 운동화 (밝은 초록은 쓰지 않음, docs/motion_capture.md 3장).
실제 트레이너 그림도 같은 부위로 나누고 rig.json의 pivot·attach만 맞추면 그대로 쓴다.

실행: python3 -m motion.cutout_placeholder
"""
import json
import os

from PIL import Image, ImageDraw

OUTLINE = (40, 30, 30, 255)


def _capsule(w, h, fill, outline=OUTLINE, ow=6, foot=None):
    img = Image.new("RGBA", (w, h + (foot[1] if foot else 0)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = w // 2
    d.rounded_rectangle([ow // 2, ow // 2, w - ow // 2, h - ow // 2], radius=r,
                        fill=fill, outline=outline, width=ow)
    if foot:  # 손/발
        fw, fh, fc = foot
        cx = w // 2
        d.ellipse([cx - fw // 2, h - fh, cx + fw // 2, h + fh - 4],
                  fill=fc, outline=outline, width=ow)
    return img


def make(out_dir, shirt=(0x1F, 0x6B, 0x4F, 255), trim=(0xFF, 0xD4, 0x00, 255),
         pants=(0x22, 0x22, 0x22, 255), skin=(255, 214, 178, 255), shoe=(250, 250, 250, 255)):
    os.makedirs(out_dir, exist_ok=True)
    save = lambda img, n: img.save(os.path.join(out_dir, n))

    # 몸통 160x300, pivot = 골반 중앙(아래)
    torso = Image.new("RGBA", (160, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(torso)
    d.rounded_rectangle([3, 3, 157, 297], radius=50, fill=shirt, outline=OUTLINE, width=6)
    d.rectangle([76, 8, 84, 292], fill=trim)                       # 지퍼 노란 줄
    d.polygon([(52, 4), (80, 34), (108, 4)], fill=trim)            # 세운 칼라 노란 테두리
    d.polygon([(60, 4), (80, 26), (100, 4)], fill=shirt)
    d.rectangle([12, 240, 148, 262], fill=pants)                   # 바지 허리
    save(torso, "torso.png")

    # 머리 220x230, pivot = 목(아래 중앙)
    head = Image.new("RGBA", (220, 230), (0, 0, 0, 0))
    d = ImageDraw.Draw(head)
    d.ellipse([0, 70, 40, 130], fill=skin, outline=OUTLINE, width=6)    # 귀
    d.ellipse([180, 70, 220, 130], fill=skin, outline=OUTLINE, width=6)
    d.ellipse([15, 5, 205, 205], fill=skin, outline=OUTLINE, width=6)
    d.chord([15, 0, 205, 140], 180, 360, fill=(60, 40, 30, 255), outline=OUTLINE, width=6)
    d.ellipse([150, 10, 215, 75], fill=(60, 40, 30, 255), outline=OUTLINE, width=6)  # 묶은 머리
    d.rectangle([95, 200, 125, 230], fill=skin)  # 목
    save(head, "head.png")

    # 눈/입 스프라이트 (표정 상태별)
    def eyes(state):
        img = Image.new("RGBA", (130, 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for cx in (25, 105):
            if state == "open":
                d.ellipse([cx - 13, 4, cx + 13, 36], fill=(30, 20, 20, 255))
                d.ellipse([cx - 5, 9, cx + 3, 17], fill="white")
            elif state == "half":
                d.ellipse([cx - 13, 14, cx + 13, 32], fill=(30, 20, 20, 255))
            else:
                d.arc([cx - 14, 6, cx + 14, 30], 20, 160, fill=(30, 20, 20, 255), width=5)
        return img
    for s in ("open", "half", "closed"):
        save(eyes(s), f"eyes_{s}.png")

    def mouth(state):
        img = Image.new("RGBA", (80, 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        c = (120, 30, 40, 255)
        if state == "closed":
            d.line([22, 30, 58, 30], fill=OUTLINE, width=5)
        elif state == "smile":
            d.arc([12, 5, 68, 40], 20, 160, fill=OUTLINE, width=6)
        elif state == "open":
            d.ellipse([25, 18, 55, 44], fill=c, outline=OUTLINE, width=4)
        else:  # wide
            d.ellipse([18, 6, 62, 56], fill=c, outline=OUTLINE, width=4)
            d.ellipse([28, 34, 52, 52], fill=(240, 110, 120, 255))
        return img
    for s in ("closed", "open", "wide", "smile"):
        save(mouth(s), f"mouth_{s}.png")

    save(_capsule(56, 190, shirt), "upper_arm.png")
    save(_capsule(50, 170, skin, foot=(52, 28, skin)), "forearm.png")
    save(_capsule(70, 230, pants), "thigh.png")
    save(_capsule(64, 220, pants, foot=(80, 26, shoe)), "shin.png")

    def limb(img, parent, attach, bone, z, pivot):
        return {"image": img, "pivot": pivot, "parent": parent, "attach": attach,
                "bone": bone, "rest": 90, "z": z}

    rig = {
        "name": "front_placeholder",
        "design_height": 1000,
        "height_ratio": 0.55,
        "root_anchor": [0.5, 0.655],
        "ground": 0.875,
        "parts": {
            "torso": {"image": "torso.png", "pivot": [80, 280], "parent": None,
                      "bone": "torso", "rest": -90, "z": 5},
            "head": {"image": "head.png", "pivot": [110, 222], "parent": "torso",
                     "attach": [80, 8], "bone": "head", "rest": 0, "z": 10,
                     "face": {
                         "eyes": {"anchor": [110, 120], "open": "eyes_open.png",
                                  "half": "eyes_half.png", "closed": "eyes_closed.png"},
                         "mouth": {"anchor": [110, 168], "closed": "mouth_closed.png",
                                   "open": "mouth_open.png", "wide": "mouth_wide.png",
                                   "smile": "mouth_smile.png"}}},
            # 인물의 왼쪽 = 화면 오른쪽 (정면을 보는 캐릭터)
            "upper_arm_l": limb("upper_arm.png", "torso", [140, 40], "upper_arm_l", 12, [28, 28]),
            "forearm_l": limb("forearm.png", "upper_arm_l", [28, 162], "forearm_l", 13, [25, 25]),
            "upper_arm_r": limb("upper_arm.png", "torso", [20, 40], "upper_arm_r", 12, [28, 28]),
            "forearm_r": limb("forearm.png", "upper_arm_r", [28, 162], "forearm_r", 13, [25, 25]),
            "thigh_l": limb("thigh.png", "torso", [112, 270], "thigh_l", 2, [35, 35]),
            "shin_l": dict(limb("shin.png", "thigh_l", [35, 198], "shin_l", 1, [32, 32]),
                           contact_tip=[32, 244]),
            "thigh_r": limb("thigh.png", "torso", [48, 270], "thigh_r", 2, [35, 35]),
            "shin_r": dict(limb("shin.png", "thigh_r", [35, 198], "shin_r", 1, [32, 32]),
                           contact_tip=[32, 244]),
        },
    }
    path = os.path.join(out_dir, "rig.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rig, f, ensure_ascii=False, indent=2)
    print(f"정면 임시 캐릭터 → {path}")
    return path


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    make(os.path.join(here, "assets", "character", "rig", "front_placeholder"))
