"""H001 B6 · 일자로 서기 사다리 발 그림 애니메이션 (CDC STEADI 4단계 균형 검사 1~3단계).

Flow가 일자 자세(앞발 뒤꿈치가 뒷발 발끝에 닿음)를 3번 다 못 만들어서
발 자세는 위에서 내려다본 그래픽으로 정확하게 보여 준다.

출력: output/h001_feet_ladder.mp4 (1920x1080, 30fps, 약 21초, 소리 없음)
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "output")
FRAMES = os.path.join(OUT, "_frames_feet")

W, H, FPS = 1920, 1080, 30
CREAM, GREEN, YELLOW, INK, RED = "#FFF8E7", "#1F6B4F", "#FFD400", "#222222", "#E60012"
BHS = os.path.join(HERE, "assets", "fonts", "BlackHanSans-Regular.ttf")
PRE_B = os.path.join(ROOT, "assets", "fonts", "Pretendard-Bold.ttf")
PRE_X = os.path.join(ROOT, "assets", "fonts", "Pretendard-ExtraBold.ttf")

# 신발 크기 (화면 픽셀). 위쪽이 발끝.
FL, FW = 330, 128
SS = 4  # 신발 그림 고해상도 배율

STAGES = [
    ("1칸", "두 발 나란히", "두 발 안쪽을 붙여 나란히"),
    ("2칸", "반 일자", "한 발 안쪽을 다른 발 엄지에 붙이기"),
    ("3칸", "일자로 서기", "앞발 뒤꿈치를 뒷발 발끝에 딱"),
]
SAFETY = "의자 등받이·싱크대를 바로 옆에 두고 하세요 · 어지럽거나 최근 넘어지셨다면 혼자 하지 마세요"
SOURCE = "자료: 미국 질병통제예방센터(CDC) STEADI 4단계 균형 검사"


def shoe_sprite(left: bool) -> Image.Image:
    """위에서 본 흰 운동화 한 짝 (초록 줄). left=True면 왼발."""
    w, h = FW * SS, FL * SS
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = 7 * SS  # 테두리 두께

    def outline(shrink):
        """둥근 운동화: 발끝 쪽이 넓고 뒤꿈치는 둥글게 좁아짐. 안쪽(엄지 쪽)은 조금 평평."""
        pts = []
        a_full, b = w / 2 - shrink, h / 2 - shrink
        for i in range(240):
            t = i / 240 * 2 * math.pi
            c, sn = math.cos(t), math.sin(t)
            y = -b * math.copysign(abs(c) ** (2 / 2.6), c)       # 위(-)가 발끝
            yy = -y / b                                          # 1 발끝 .. -1 뒤꿈치
            width = 1.0 - 0.22 * max(0.0, -yy) ** 1.2 - 0.04 * max(0.0, yy) ** 3
            inner = (sn > 0) if left else (sn < 0)
            k = 0.92 if inner else 1.0
            x = a_full * width * k * math.copysign(abs(sn) ** (2 / 2.6), sn)
            pts.append((w / 2 + x, h / 2 + y))
        return pts

    d.polygon(outline(o * 0.2), fill=INK)
    d.polygon(outline(o * 1.4), fill="#FFFFFF")
    # 초록 줄 (바깥쪽)
    sx = -1 if left else 1
    for k in range(3):
        y0 = h * (0.40 + k * 0.035)
        d.line([(w / 2 + sx * w * 0.08, y0), (w / 2 + sx * w * 0.36, y0 + h * 0.06)], fill=GREEN, width=int(5 * SS))
    # 신발 끈
    for k in range(4):
        y0 = h * (0.20 + k * 0.05)
        d.line([(w / 2 - w * 0.13, y0), (w / 2 + w * 0.13, y0)], fill="#C9C9C9", width=int(3 * SS))
    return im.resize((FW, FL), Image.LANCZOS)


LEFT, RIGHT = shoe_sprite(True), shoe_sprite(False)

# 발 위치: (왼발 중심 x, y), (오른발 중심 x, y). 화면 중심 기준.
GAP = FW * 1.0  # 나란히 섰을 때 중심 간격(안쪽이 거의 닿음)
POSES = [
    ((-GAP / 2, 0), (GAP / 2, 0)),                    # 1칸 나란히
    ((-GAP / 2, FL * 0.25), (GAP / 2, -FL * 0.25)),   # 2칸 반 일자: 오른발 안쪽이 왼발 엄지 옆
    ((0, FL / 2), (0, -FL / 2 + 2)),                  # 3칸 일자: 오른발 뒤꿈치가 왼발 발끝에
]
# 닿는 곳 (노란 동그라미)
CONTACT = [
    [(0, 0)],
    [(0, -FL * 0.22)],
    [(0, 0)],
]

# 시간표 (초)
T = [
    (0.0, 4.0, 0, None),     # 1칸 보여 주기
    (4.0, 5.0, 0, 1),        # 1→2 이동
    (5.0, 8.5, 1, None),     # 2칸
    (8.5, 9.5, 1, 2),        # 2→3 이동
    (9.5, 19.5, 2, None),    # 3칸 + 10초 초시계
    (19.5, 21.5, 2, None),   # 합격 표시
]
DUR = T[-1][1]
CX, CY = 600, 590


def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))


def font(p, s):
    return ImageFont.truetype(p, s)


F_BIG = font(BHS, 96)
F_MID = font(PRE_X, 52)
F_TAG = font(PRE_X, 40)
F_SM = font(PRE_B, 30)
F_TIP = font(PRE_X, 40)
F_TIMER = font(BHS, 150)


def lerp(a, b, k):
    return a + (b - a) * k


def draw_frame(t):
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)

    seg = next(s for s in T if s[0] <= t < s[1]) if t < DUR else T[-1]
    a, b, si, sj = seg
    k = ease((t - a) / (b - a)) if sj is not None else 0.0
    stage = sj if (sj is not None and k > 0.5) else si

    # 왼쪽 위: 사다리 3칸 진행 표시
    for i, (no, name, _) in enumerate(STAGES):
        x0, y0 = 1140, 150 + i * 120
        on = i == stage
        done = i < stage
        d.rounded_rectangle([x0, y0, x0 + 640, y0 + 96], 22,
                            fill=GREEN if on else ("#DDEBE3" if done else "#FFFFFF"),
                            outline=GREEN, width=4)
        d.text((x0 + 30, y0 + 48), no, font=F_TAG, fill=YELLOW if on else GREEN, anchor="lm")
        d.text((x0 + 140, y0 + 48), name, font=F_MID, fill="#FFFFFF" if on else INK, anchor="lm")
        if done:
            d.text((x0 + 600, y0 + 48), "✓", font=F_MID, fill=GREEN, anchor="rm")

    # 제목
    d.text((80, 70), "일자로 서기 사다리", font=F_BIG, fill=INK, anchor="lt")

    # 바닥 테이프 (3칸에서 나타남)
    tape_a = 0.0
    if stage == 2:
        tape_a = 1.0 if sj is None else ease((k - 0.5) * 2)
    if tape_a > 0:
        tape = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tape)
        td.rectangle([CX - 30, CY - FL - 50, CX + 30, CY + FL + 50], fill=(255, 255, 255, int(235 * tape_a)))
        td.rectangle([CX - 30, CY - FL - 50, CX + 30, CY + FL + 50], outline=(200, 190, 170, int(255 * tape_a)), width=3)
        im.paste(tape, (0, 0), tape)

    # 발
    p0 = POSES[si]
    p1 = POSES[sj] if sj is not None else p0
    for idx, spr in ((0, LEFT), (1, RIGHT)):
        x = lerp(p0[idx][0], p1[idx][0], k)
        y = lerp(p0[idx][1], p1[idx][1], k)
        # 옮기는 발은 살짝 들리는 느낌 (그림자 + 확대)
        moving = sj is not None and (p0[idx] != p1[idx])
        lift = math.sin(math.pi * k) if moving else 0.0
        s = 1.0 + 0.06 * lift
        sp = spr.resize((int(FW * s), int(FL * s)), Image.LANCZOS)
        sh = Image.new("RGBA", sp.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, int(40 + 50 * lift)), (0, 0), sp)
        ox = int(CX + x - sp.width / 2)
        oy = int(CY + y - sp.height / 2)
        im.paste(sh, (ox + int(8 + 18 * lift), oy + int(10 + 22 * lift)), sh)
        im.paste(sp, (ox, oy), sp)

    # 닿는 곳 표시 (멈춰 있을 때)
    if sj is None:
        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.2)
        for (x, y) in CONTACT[si]:
            r = 34 + 10 * pulse
            d.ellipse([CX + x - r, CY + y - r, CX + x + r, CY + y + r], outline=RED, width=8)
        # 설명 말풍선
        tip = STAGES[si][2]
        d.rounded_rectangle([1100, 540, 1820, 650], 24, fill=YELLOW)
        d.text((1460, 595), tip, font=F_TIP, fill=INK, anchor="mm")

    # 초시계 (3칸)
    if si == 2 and sj is None:
        st = 9.5
        el = max(0.0, min(10.0, t - st))
        cx, cy, r = 1460, 840, 120
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#FFFFFF", outline=GREEN, width=10)
        d.pieslice([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], -90, -90 + 36 * el, fill="#DDEBE3")
        if t >= 19.5:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN)
            d.text((cx, cy), "10초!", font=font(BHS, 72), fill=YELLOW, anchor="mm")
        else:
            d.text((cx, cy + 6), f"{int(el)}", font=F_TIMER, fill=INK, anchor="mm")
        d.text((cx - r - 30, cy), "버티기", font=F_MID, fill=GREEN, anchor="rm")

    # 아래 안전 띠 + 출처
    d.rectangle([0, H - 96, W, H], fill=INK)
    d.text((W / 2, H - 62), SAFETY, font=F_SM, fill="#FFFFFF", anchor="mm")
    d.text((W / 2, H - 24), SOURCE, font=font(PRE_B, 22), fill="#BBBBBB", anchor="mm")
    return im


def main():
    os.makedirs(FRAMES, exist_ok=True)
    n = int(DUR * FPS)
    only = sys.argv[1:]  # 시간(초)을 주면 그 장면만 PNG로
    if only:
        for s in only:
            draw_frame(float(s)).save(os.path.join(OUT, f"h001_feet_ladder_{s}s.png"))
        return
    for i in range(n):
        draw_frame(i / FPS).save(os.path.join(FRAMES, f"{i:05d}.png"))
    out = os.path.join(OUT, "h001_feet_ladder.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
                    "-movflags", "+faststart", out], check=True)
    for f in os.listdir(FRAMES):
        os.remove(os.path.join(FRAMES, f))
    os.rmdir(FRAMES)
    print(out)


if __name__ == "__main__":
    main()
