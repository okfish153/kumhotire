"""H003 롱폼 유튜브 자막 파일(.srt) 만들기 — 시청자가 자막을 켜고 끌 수 있고, 유튜브 검색에도 도움.

롱폼 시간표(h003_stairs.build_timeline)와 수업판 두 편의 시간표(대사 시작 시각)를 그대로 써서
문장마다(긴 문장은 화면 자막과 같이 두 줄씩 나눠) 시각을 붙인다. 근거 번호·【】·〔화면 메모〕는 뺀다.
python3 h003_srt.py → output/h003_stairs_long.srt
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h003_stairs as ST  # noqa: E402
import h001_fall as HF  # noqa: E402


def ts(t):
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def pages(text):
    """화면 자막과 같은 줄 나눔(한 화면 두 줄), 글자 수 비율로 시간 나눔."""
    text = text.replace("【", "").replace("】", "")
    f = HF.F(*HF.SUB_FONT)
    rows = HF.wrap([(w, False) for w in text.split()], f, 1700)
    pgs = [rows[i:i + 2] for i in range(0, len(rows), 2)]
    out = []
    for pg in pgs:
        lines = [" ".join(w for w, _ in r) for r in pg]
        out.append(("\n".join(lines), sum(len(x) for x in lines)))
    return out


def lesson_cues(mod_name, t0):
    import importlib
    m = importlib.import_module(mod_name)
    cues = []
    for s in m.TL:
        for k, off in s["voice"]:
            txt = re.sub(r"\s+", " ", m.LINES[k])
            st = t0 + s["t0"] + off
            dd = m.dur_of(k)
            pg = pages(txt)                      # 긴 대사는 화면 자막처럼 두 줄씩 나눔
            tot = sum(n for _, n in pg) or 1
            for text, n in pg:
                cues.append((st, st + dd * n / tot, text))
                st += dd * n / tot
    return cues


def main():
    tl, total = ST.build_timeline()
    cues = []
    for x in tl:
        if "video" in x["meta"]:
            mod = "h003_squat_lesson" if x["no"] == "71" else "h003_stepup_lesson"
            cues += lesson_cues(mod, x["start"])
            continue
        pg = pages(x["text"])
        tot = sum(n for _, n in pg) or 1
        t = x["start"]
        for text, n in pg:
            d = x["dur"] * n / tot
            cues.append((t, t + d, text))
            t += d
    cues.sort(key=lambda c: c[0])
    out = []
    for i, (a, b, text) in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else b + 1
        b = min(b + 0.25, nxt - 0.02)
        out.append(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{text}\n")
    p = os.path.join(HERE, "output", "h003_stairs_long.srt")
    open(p, "w", encoding="utf-8").write("\n".join(out))
    print(p, len(cues), "줄")


if __name__ == "__main__":
    main()
