"""H001 문장별 음성 (구글 TTS Chirp3-HD Gacrux, 2026-12-12 블라인드 선택 3번).

대본 docs/h001_fall_script.md 의 B1~B8 번호 문장을 읽어 assets/voice/h001/line_<번호>.wav 로 만든다.
세는 문장("하나. 둘. ... 열.")은 숫자마다 따로 만들어 1초 간격으로 붙인다(화면 초시계와 맞추려고).
키는 넣지 않는다(프록시가 넣음). 실행: python3 h001_tts.py [번호…]
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "docs", "h001_fall_script.md")
OUT = os.path.join(HERE, "assets", "voice", "h001")
VOICE = "ko-KR-Chirp3-HD-Gacrux"
NUMS = ["하나", "둘", "셋", "넷", "다섯", "여섯", "일곱", "여덟", "아홉", "열"]
SR = 24000


def lines():
    """[(번호 문자열, 원문)] — B1~B8 구간의 '숫자. ' 로 시작하는 줄."""
    out, on = [], False
    for raw in open(SCRIPT, encoding="utf-8"):
        s = raw.rstrip("\n")
        if s.startswith("## B1"):
            on = True
        if s.startswith("## 쇼츠"):
            break
        m = re.match(r"^(\d+(?:-\d)?)\. (.+)$", s)
        if on and m:
            out.append((m.group(1), m.group(2)))
    return out


def speak_text(t):
    t = re.sub(r"\s*\[F\d+\](\[F\d+\])*", "", t)
    t = t.replace("【", "").replace("】", "")
    return t.strip()


def count_seq(t):
    """세는 문장이면 (앞말, 숫자 개수, 뒷말) 아니면 None."""
    m = re.search(r"하나[.,] ?둘[.,] ?셋[.,]", t)
    if not m:
        return None
    rest = t[m.start():]
    n = 0
    pos = 0
    for i, w in enumerate(NUMS):
        mm = re.match(rf"\s*{w}[.,]?", rest[pos:])
        if not mm:
            break
        pos += mm.end()
        n = i + 1
    return t[:m.start()].strip(), n, rest[pos:].strip()


def tts(text, path):
    body = {"input": {"text": text}, "voice": {"languageCode": "ko-KR", "name": VOICE},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": SR}}
    req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-Goog-Api-Key": "dummy"})
    r = json.load(urllib.request.urlopen(req, timeout=120))
    open(path, "wb").write(base64.b64decode(r["audioContent"]))


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).decode())


def trim(src, dst):
    """앞뒤 무음을 잘라 낸다."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                    "-ar", str(SR), "-ac", "1", dst], check=True)


def tight_trim(src, dst, pre=0.03, rel_db=-24.0):
    """숫자 세기용: 앞의 숨소리·작은 소리까지 잘라 '소리가 실제로 시작하는 곳'이 파일 첫머리(pre초 뒤)에 오게 한다.
    (2026-12-17 사용자: 세는 간격이 빨라졌다 느려졌다 함 → 원인은 숫자 파일마다 앞 숨소리 길이가 0~0.67초로 달랐던 것)"""
    import numpy as np
    with wave.open(src) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    hop = int(sr * 0.005)
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) / 32768 + 1e-9)
    on = int(np.argmax(db > db.max() + rel_db)) * hop
    a = max(0, on - int(pre * sr))
    y = x[a:].copy()
    f = min(len(y), int(0.01 * sr))
    y[:f] *= np.linspace(0, 1, f)
    with wave.open(dst, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())


SPACING = {"81": 5.0}  # 의자 앉았다 일어나기 한 번 5초: 올릴 땐 하나(1.3초), 내릴 땐 셋(3초) — 운동처방 KB 1부 6장


def build_count(no, pre, n, post):
    """숫자를 1초 간격 격자에 놓는다. 타이밍 json도 남긴다(초시계용)."""
    tmp = os.path.join(OUT, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    parts, t, marks = [], 0.0, {}
    if pre:
        tts(pre, f"{tmp}/pre_raw.wav"); trim(f"{tmp}/pre_raw.wav", f"{tmp}/pre.wav")
        parts.append((f"{tmp}/pre.wav", 0.0)); t = dur(f"{tmp}/pre.wav") + 0.6
    start = t
    gap = SPACING.get(no, 1.0)
    for i in range(n):
        p = f"{tmp}/n{i}.wav"
        if not os.path.exists(f"{tmp}/n{i}_raw.wav"):
            tts(NUMS[i] + ".", f"{tmp}/n{i}_raw.wav")
        trim(f"{tmp}/n{i}_raw.wav", p)
        tight_trim(p, p)
        parts.append((p, start + i * gap))
    marks = {"count_start": start, "count_n": n, "gap": gap}
    t = start + n * gap
    if post:
        tts(post, f"{tmp}/post_raw.wav"); trim(f"{tmp}/post_raw.wav", f"{tmp}/post.wav")
        parts.append((f"{tmp}/post.wav", t + 0.3)); t += 0.3 + dur(f"{tmp}/post.wav")
    inputs, filt = [], []
    for k, (p, at) in enumerate(parts):
        inputs += ["-i", p]
        filt.append(f"[{k}]adelay={int(at * 1000)}:all=1[a{k}]")
    filt.append("".join(f"[a{k}]" for k in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0,apad=whole_dur={t + 0.05}[o]")
    out = os.path.join(OUT, f"line_{no}.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[o]",
                    "-ar", str(SR), "-ac", "1", out], check=True)
    for f in ("pre.wav", "pre_raw.wav", "post.wav", "post_raw.wav"):
        if os.path.exists(f"{tmp}/{f}"):
            os.remove(f"{tmp}/{f}")
    return marks


def main():
    os.makedirs(OUT, exist_ok=True)
    want = set(sys.argv[1:])
    meta_path = os.path.join(OUT, "timing.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    for no, text in lines():
        if want and no not in want:
            continue
        if text.startswith("〔"):      # 영상 자리표시(예: 77 따라하기 수업판) — 목소리는 그 영상에서
            continue
        sp = speak_text(text)
        cs = count_seq(sp)
        if cs and cs[1] >= 5:
            meta[no] = build_count(no, *cs)
        else:
            raw = os.path.join(OUT, f"_raw_{no}.wav")
            tts(sp, raw); trim(raw, os.path.join(OUT, f"line_{no}.wav")); os.remove(raw)
            meta[no] = {}
        meta[no]["dur"] = round(dur(os.path.join(OUT, f"line_{no}.wav")), 3)
        meta[no]["text"] = text
        print(no, meta[no]["dur"], flush=True)
    json.dump(meta, open(meta_path, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
