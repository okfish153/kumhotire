"""H001 롱폼 유튜브 자막 파일(.srt) — h002_srt.py와 같은 방식.

롱폼 시간표(h001_fall.build_timeline) + 수업판 두 편(65번 일자로 서기, 77번 의자 앉았다 일어나기)의 대사 시각.
근거 번호·【】·〔화면 메모〕는 뺀다.  python3 h001_srt.py → output/h001_fall_long.srt
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_fall as HF  # noqa: E402
import h002_srt as SR  # noqa: E402

LESSONS = {"65": "h001_tandem_lesson", "77": "h001_sts_lesson"}


def clean(t):
    t = re.sub(r"\s*\[[EF]\d+\]", "", t)
    t = re.sub(r"\s*〔[^〕]*〕", "", t)
    return t.strip()


def main():
    tl, total = HF.build_timeline()
    cues = []
    for x in tl:
        if "video" in x["meta"]:
            cues += SR.lesson_cues(LESSONS[x["no"]], x["start"])
            continue
        text = clean(x["text"])
        if not text:
            continue
        pg = SR.pages(text)
        tot = sum(n for _, n in pg) or 1
        t = x["start"]
        for s, n in pg:
            d = x["dur"] * n / tot
            cues.append((t, t + d, s))
            t += d
    cues.sort(key=lambda c: c[0])
    out = []
    for i, (a, b, text) in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else b + 1
        b = min(b + 0.25, nxt - 0.02)
        out.append(f"{i + 1}\n{SR.ts(a)} --> {SR.ts(b)}\n{text}\n")
    p = os.path.join(HERE, "output", "h001_fall_long.srt")
    open(p, "w", encoding="utf-8").write("\n".join(out))
    print(p, len(cues), "줄")


if __name__ == "__main__":
    main()
