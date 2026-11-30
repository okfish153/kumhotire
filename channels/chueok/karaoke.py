"""단어 강조 자막 그리기 (「추억을 읽는 시간」 전용)

아래 큰 자막에서 지금 읽는 단어만 머스터드색으로 살짝 커지고, 읽은 단어는 크림색, 아직 안 읽은 단어는 흐린 크림색.
단어 시각은 word_timing.py가 만든 words.json을 쓴다.

쓰는 법 (영상 코드 안에서):
    import karaoke as K
    words = K.load_words("channels/chueok/assets/voice/m001")     # {"line_01": [(단어, 시작, 끝), ...]}
    img = K.caption(words["line_03"], t - line_start)              # RGBA 그림 (t: 영상 시각)
    paste(canvas, img, 540, 1650)                                   # video.paste
"""
import json, os, sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from video import font  # noqa: E402  (공통 도구: 가져다 쓰기만)

CREAM = (255, 244, 224)        # 추억 크림 #FFF4E0
MUSTARD = (232, 178, 58)       # 머스터드 #E8B23A
BROWN = (139, 94, 60)          # 사진첩 갈색 #8B5E3C (테두리)
LEAD = 0.06                    # 단어 강조를 소리보다 0.06초 먼저(word_timing 측정: 평균 +0.06초 늦게 잡힘)
POP = 0.12                     # 강조 단어가 커졌다 돌아오는 시간


def load_words(voice_dir):
    with open(os.path.join(voice_dir, "words.json"), encoding="utf-8") as f:
        return {k: [tuple(w) for w in v] for k, v in json.load(f).items()}


def _wrap(words, f, maxw, space):
    """단어를 최대 2줄로 나눈다(줄 길이가 고르게)"""
    ws = [f.getlength(w) for w, *_ in words]
    if sum(ws) + space * (len(ws) - 1) <= maxw or len(ws) < 2:
        return [list(range(len(words)))]
    best, cut = 1e9, 1
    for k in range(1, len(ws)):
        a = sum(ws[:k]) + space * (k - 1); b = sum(ws[k:]) + space * (len(ws) - k - 1)
        if max(a, b) < best:
            best, cut = max(a, b), k
    return [list(range(cut)), list(range(cut, len(words)))]


@lru_cache(512)
def _word(txt, size, color, stroke):
    f = font(size)
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    pad = stroke + 18
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l + 3, pad - t + 7), txt, font=f, fill=(40, 22, 10, 160),
                            stroke_width=stroke, stroke_fill=(40, 22, 10, 160))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=color, stroke_width=stroke, stroke_fill=BROWN)
    return im, pad - l, pad - t


def caption(words, t, size=78, maxw=960, stroke=8):
    """words: [(단어, 시작, 끝), ...], t: 이 문장 시작부터 지난 초 → RGBA 그림"""
    t = t + LEAD
    f = font(size)
    space = f.getlength(" ")
    rows = _wrap(words, f, maxw, space)
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.22)
    W = int(maxw + 80); H = lh * len(rows) + 60
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cur = max([i for i, (_, s, _) in enumerate(words) if s <= t], default=-1)
    for r, row in enumerate(rows):
        widths = [f.getlength(words[i][0]) for i in row]
        x = (W - (sum(widths) + space * (len(row) - 1))) / 2
        y = 30 + r * lh
        for i, wdt in zip(row, widths):
            txt, s, _ = words[i]
            if i == cur:
                k = min(max((t - s) / POP, 0), 1)
                scale = 1 + 0.12 * (1 - (2 * k - 1) ** 2) + 0.04       # 톡 커졌다가 살짝 큰 채로
                color = MUSTARD
            else:
                scale, color = 1.0, (CREAM if i < cur else (255, 244, 224, 150))
            im, ox, oy = _word(txt, int(size * scale), color, stroke)
            dx = (f.getlength(txt) * scale - wdt) / 2                   # 커진 만큼 가운데 기준으로
            dy = (asc * scale - asc) * 0.6
            canvas.alpha_composite(im, (int(x - ox - dx), int(y - oy - dy)))
            x += wdt + space
    return canvas
