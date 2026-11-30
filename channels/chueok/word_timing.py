"""단어마다 읽히는 시각 찾기 (「추억을 읽는 시간」 전용) → 단어 강조 자막(karaoke.py)에 쓴다

꼬망 목소리(Chirp3-HD)는 구글 TTS가 단어 시각을 알려 주지 않는다. 그래서 대본은 이미 알고 있으니
음성 파형에서 '말하는 구간'과 '쉬는 구간'을 찾아, 단어를 글자 수(읽는 음절 수) 비율로 말하는 구간에 나눠 앉히고
쉬는 구간(쉼표·띄어 읽기)에는 단어 경계를 붙인다. 받아쓰기가 아니라 '대본 ↔ 음성 맞추기'라 글자가 틀릴 일이 없다.
추가 설치 없음(numpy만).

사용법: python3 channels/chueok/word_timing.py <대본.md> <음성 폴더>
       → <음성 폴더>/words.json  {"line_01": [["그", 0.05, 0.21], ...], ...}
"""
import json, os, re, sys, wave

import numpy as np

HOP = 0.01                     # 10ms 단위로 본다


def read_wav(path):
    with wave.open(path) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        a = a.reshape(-1, 2).mean(1)
    return a, sr


# ---------------------------------------------------------------- 읽는 음절 수
def _sino(n):
    """정수를 한자어로 읽을 때 음절 수 (1980 → 천구백팔십 = 5)"""
    if n == 0:
        return 1
    total, groups = 0, []
    while n:
        groups.append(n % 10000); n //= 10000
    for gi, g in enumerate(groups):
        if not g:
            continue
        ds = [g // 1000 % 10, g // 100 % 10, g // 10 % 10, g % 10]
        s = 0
        for p, d in enumerate(ds):             # p: 0=천 1=백 2=십 3=일
            if d:
                s += (1 if (d > 1 or p == 3) else 0) + (1 if p < 3 else 0)
        if gi >= 1 and g == 1:                  # '일만' → '만'
            s = 0
        total += s + (1 if gi else 0)          # 만·억·조
    return total


def syllables(word):
    s = 0
    for tok in re.findall(r"[가-힣]|\d[\d,]*(?:\.\d+)?|[A-Za-z]+|%", word):
        if re.match(r"[가-힣]", tok):
            s += 1
        elif tok[0].isdigit():
            whole, _, frac = tok.replace(",", "").partition(".")
            s += _sino(int(whole)) + (1 + len(frac) if frac else 0)
        elif tok == "%":
            s += 3                               # 퍼센트
        else:
            s += len(tok) if tok.isupper() else max(1, len(tok) // 2)
    return max(s, 1)


# ---------------------------------------------------------------- 말하는 구간
def voiced_mask(a, sr):
    hop = int(sr * HOP)
    n = len(a) // hop
    rms = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10)
    db = 20 * np.log10(rms)
    floor, peak = np.percentile(db, 10), np.percentile(db, 95)
    v = db > max(floor + 0.3 * (peak - floor), peak - 38)
    v = _fill(v, True, 6)                     # 60ms보다 짧은 끊김(받침·자음)은 말하는 중으로
    v = _fill(v, False, 3)                    # 30ms보다 짧은 소리는 잡음으로
    return v


def _fill(v, val, maxlen):
    """v 안에서 (not val)인 짧은 구간을 val로 채운다"""
    v = v.copy()
    idx = np.flatnonzero(v == val)
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= maxlen + 1:
            v[a + 1:b] = val
    return v


def runs(v):
    """(시작, 끝) 프레임 목록: False 구간"""
    out, i = [], 0
    while i < len(v):
        if not v[i]:
            j = i
            while j < len(v) and not v[j]:
                j += 1
            out.append((i, j)); i = j
        else:
            i += 1
    return out


# ---------------------------------------------------------------- 맞추기
def align(wav, text, min_pause=0.12):
    """[(단어, 시작초, 끝초), ...]"""
    a, sr = read_wav(wav)
    v = voiced_mask(a, sr)
    on = np.flatnonzero(v)
    if not len(on):
        return []
    s0, s1 = on[0], on[-1] + 1
    words = text.split()
    wts = np.array([syllables(w) for w in words], float)
    cum = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()          # 단어 경계(음절 비율)

    vc = np.concatenate([[0], np.cumsum(v[s0:s1])])                  # 말한 시간 누적
    tot = vc[-1]
    pauses = [(s0 + i, s0 + j) for i, j in runs(v[s0:s1]) if (j - i) * HOP >= min_pause]

    # 쉬는 구간 → 가장 가까운 단어 경계에 붙인다(긴 쉼부터, 순서가 꼬이지 않게)
    anchor = {0: (s0, s0), len(words): (s1, s1)}                     # 경계 번호 → (앞 단어 끝, 다음 단어 시작)
    avg = 1 / len(words)
    for ps, pe in sorted(pauses, key=lambda p: p[0] - p[1]):
        pos = vc[ps - s0] / tot
        punct = [k for k in range(1, len(words)) if re.search(r"[,.?!…~]$", words[k - 1])]
        cands = sorted(range(1, len(words)), key=lambda k: abs(cum[k] - pos) - (0.6 * avg if k in punct else 0))
        for k in cands[:2]:
            if k in anchor or abs(cum[k] - pos) > 1.2 * avg:
                continue
            lo = max(b for b in anchor if b < k); hi = min(b for b in anchor if b > k)
            if anchor[lo][1] <= ps and pe <= anchor[hi][0]:
                anchor[k] = (ps, pe)
                break

    # 붙인 경계 사이는 말한 시간을 음절 비율로 나눈다
    keys = sorted(anchor)
    start = np.zeros(len(words)); end = np.zeros(len(words))
    for lo, hi in zip(keys[:-1], keys[1:]):
        f0, f1 = anchor[lo][1], anchor[hi][0]                       # 이 구간의 말하는 범위
        c0, c1 = vc[f0 - s0], vc[f1 - s0]
        span = cum[hi] - cum[lo]
        for k in range(lo, hi):
            for edge, arr in ((cum[k], start), (cum[k + 1], end)):
                target = c0 + (edge - cum[lo]) / span * (c1 - c0)
                fr = s0 + int(np.searchsorted(vc, target, side="left"))
                arr[k] = min(max(fr, f0), f1)
        start[lo], end[hi - 1] = f0, f1
    return [(w, round(float(s) * HOP, 3), round(float(e) * HOP, 3)) for w, s, e in zip(words, start, end)]


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools"))
    import tts_lines as T
    script, vdir = sys.argv[1], sys.argv[2]
    out = {}
    for k, t in enumerate(T.script_lines(script), 1):
        key = f"line_{k:02d}"
        out[key] = align(os.path.join(vdir, key + ".wav"), t)
        print(key, " ".join(f"{w}@{s:.2f}" for w, s, _ in out[key]))
    with open(os.path.join(vdir, "words.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
