"""운동 장면 그리기: 배경(크림 스튜디오) + 바퀴 없는 나무 의자 + 트레이너 (H001 2차판).

python3 exercise_scene.py sts [초]   → output/_test_sts.mp4 (검수용 시험 영상, 1280x720)
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import trainer_motion as M
import trainer_rig as R

HERE = os.path.dirname(os.path.abspath(__file__))
CREAM, GREEN, INK = (255, 248, 231), (31, 107, 79), (34, 34, 34)
WOOD, WOOD_D, WOOD_L = (176, 122, 74), (128, 84, 48), (205, 156, 106)


def backdrop(w, h, floor_y):
    """벽(위쪽 밝게) + 바닥(나무색 연하게) + 바닥 경계 부드럽게."""
    img = np.broadcast_to(np.array(CREAM, float), (h, w, 3)).copy()
    g = np.clip((np.arange(h) - floor_y) / 60.0, 0, 1)[:, None, None]
    floor = np.array((238, 226, 204), float)
    img = img * (1 - g) + floor * g
    xx = (np.arange(w) - w / 2) / (w / 2)
    vig = 1 - 0.06 * (xx[None, :] ** 2) - 0.05 * (((np.arange(h) / h) - 0.45) ** 2)[:, None]
    img *= vig[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def chair_layer(w, h, seat_y, front_x, floor_y, scale, back=True):
    """옆에서 본 바퀴 없는 나무 의자(팔걸이 없음). 앉는 면 위 = seat_y, 앞 모서리 = front_x."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    depth = 360 * scale
    th = 34 * scale
    leg = 26 * scale
    bx = front_x - depth
    # 뒤 다리 + 등받이 기둥(한 몸), 살짝 뒤로 기울어짐
    top = seat_y - 470 * scale
    d.polygon([(bx + 4 * scale, floor_y), (bx + 4 * scale + leg, floor_y), (bx + leg + 2 * scale, seat_y),
               (bx - 14 * scale + leg, top), (bx - 14 * scale, top), (bx, seat_y)], fill=WOOD_D)
    # 등받이 가로대 두 개
    for k, yy in enumerate((top + 40 * scale, top + 150 * scale)):
        d.rounded_rectangle([bx - 16 * scale, yy, bx + leg + 8 * scale, yy + 70 * scale], 8 * scale, fill=WOOD)
    # 앞 다리
    d.rectangle([front_x - leg - 6 * scale, seat_y, front_x - 6 * scale, floor_y], fill=WOOD_D)
    # 앉는 판
    d.rounded_rectangle([bx - 6 * scale, seat_y, front_x + 6 * scale, seat_y + th], 7 * scale, fill=WOOD)
    d.line([(bx, seat_y + 2 * scale), (front_x, seat_y + 2 * scale)], fill=WOOD_L, width=max(1, int(4 * scale)))
    # 다리 사이 가로대
    d.rectangle([bx + leg, floor_y - 150 * scale, front_x - leg - 6 * scale, floor_y - 132 * scale], fill=WOOD_D)
    return im


def floor_shadow(w, h, cx, floor_y, rx, alpha=70):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([cx - rx, floor_y - rx * 0.09, cx + rx, floor_y + rx * 0.09], fill=(80, 60, 40, alpha))
    return im.filter(ImageFilter.GaussianBlur(rx * 0.08))


class StsScene:
    """의자 앉았다 일어나기 장면. ankle_x 위치와 scale만 주면 의자·바닥을 맞춘다."""

    def __init__(self, w, h, ankle_x, scale, floor_y=None, arms="crossed"):
        self.w, self.h, self.scale, self.arms = w, h, scale, arms
        self.floor_y = floor_y or int(h * 0.9)
        self.ankle = (ankle_x, self.floor_y - (1490 - 1425) * scale)
        seat_y, front_x, _ = M.seat_geometry(self.ankle, scale)
        self.bg = backdrop(w, h, self.floor_y - 40 * scale)
        self.bg.alpha_composite(floor_shadow(w, h, ankle_x - 120 * scale, self.floor_y, 330 * scale))
        self.bg.alpha_composite(chair_layer(w, h, seat_y, front_x, self.floor_y, scale))
        self.tail = M.Ponytail()
        self.last_t = None

    def _canvas(self, t):
        pose = M.sts_pose(t, self.arms)
        dt = 1 / 30 if self.last_t is None else max(1e-3, t - self.last_t)
        self.last_t = t
        head_world = pose["pelvis"] + pose.get("spine", 0) + pose.get("head", 0)
        pose["tail"] = self.tail.step(head_world, dt)
        c = np.zeros((self.h, self.w, 4), np.float32)
        R.draw_side(c, pose, self.ankle, self.scale)
        return c

    def frame(self, t, fps=30, sub=5, shutter=0.5):
        """모션 블러: 셔터 180°(1/60초) 동안 sub장을 찍어 평균(미리 곱한 알파라 그대로 더해도 됨)."""
        acc = None
        for k in range(sub):
            tt = t + shutter / fps * (k / sub - 0.5)
            c = self._canvas(tt)
            acc = c if acc is None else acc + c
        im = self.bg.copy()
        im.alpha_composite(R.to_image(acc / sub))
        return im


def render(path, frames_fn, n, w, h, fps=30):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frames_fn(i / fps).convert("RGB").tobytes())
    p.stdin.close()
    p.wait()


def _chunk(args):
    """한 조각을 따로 렌더(포니테일 용수철은 2초 앞에서부터 미리 돌려 이어지게)."""
    kind, w, h, ankle_x, scale, i0, i1, fps, path = args
    sc = StsScene(w, h, ankle_x, scale)
    for k in range(int(2 * fps)):
        sc._canvas(i0 / fps - 2 + k / fps)
    render(path, lambda t: sc.frame(t + i0 / fps), i1 - i0, w, h, fps)
    return path


def render_parallel(out, w, h, ankle_x, scale, secs, fps=30, workers=4):
    import multiprocessing as mp
    import tempfile
    n = int(secs * fps)
    tmp = tempfile.mkdtemp()
    cuts = [n * k // workers for k in range(workers + 1)]
    jobs = [("sts", w, h, ankle_x, scale, cuts[k], cuts[k + 1], fps, f"{tmp}/p{k}.mp4") for k in range(workers)]
    with mp.Pool(workers) as pool:
        parts = pool.map(_chunk, jobs)
    lst = f"{tmp}/list.txt"
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", out], check=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "sts":
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 10
        out = os.path.join(HERE, "output", "_test_sts.mp4")
        print(render_parallel(out, 1280, 720, 640, 0.42, secs))
