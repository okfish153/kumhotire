"""H004 롱폼 문장별 음성 (구글 TTS Chirp3-HD Gacrux — 채널 확정 목소리, h001_tts.py와 같은 방식).

대본 docs/h004_hiking_script.md 의 B1~B8 번호 문장을 읽어 assets/voice/h004/line_<번호>.wav 로 만든다.
〔…수업판 영상〕 줄은 그 영상의 소리를 그대로 쓴다(export_lessons). 문장 안 〔화면 …〕 메모·근거 번호·【】는 읽지 않는다.
키는 넣지 않는다(프록시가 넣음). 실행: python3 h004_tts.py [번호…] / python3 h004_tts.py lessons
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_tts as T1  # noqa: E402

SCRIPT = os.path.join(HERE, "docs", "h004_hiking_script.md")
OUT = os.path.join(HERE, "assets", "voice", "h004")
SR = T1.SR
LESSONS = {"63": "output/h004_sideleg_lesson.mp4", "65": "output/h004_sidestep_lesson.mp4"}


def lines():
    """[(번호, 원문)] — B1~B8 구간의 '숫자. ' 로 시작하는 줄."""
    out, on = [], False
    for raw in open(SCRIPT, encoding="utf-8"):
        s = raw.rstrip("\n")
        if s.startswith("## B1"):
            on = True
        if s.startswith("## 쇼츠"):
            break
        m = re.match(r"^(\d+)\. (.+)$", s)
        if on and m:
            out.append((m.group(1), m.group(2)))
    return out


def clean(t):
    """화면·자막용: 근거 번호와 〔화면 메모〕를 뺌(【】 강조는 남김)."""
    t = re.sub(r"\s*\[[^\]]*\]", "", t)    # [C1] [D1 Kipp 2022] [KB …] [채널 제안] 같은 근거 표시
    t = re.sub(r"\s*〔[^〕]*〕", "", t)
    return t.strip()


SAY = [  # 숫자·기호를 사람이 말하듯(받아쓰기 자막은 원문 그대로)
    ("5,665명", "오천육백육십오 명"), ("52.5세", "오십이 점 오 세"), ("3만 583건", "삼만 오백팔십삼 건"),
    ("115명", "백십오 명"), ("12에서 25퍼센트", "십이에서 이십오 퍼센트"), ("37명", "서른일곱 명"),
    ("45명", "마흔다섯 명"), ("8명", "여덟 명"), ("10명", "열 명"), ("4도", "사 도"), ("1년", "일 년"),
    ("9년", "구 년"), ("50대", "오십 대"), ("4분의 1", "사분의 일"),
]


def speak_text(t):
    s = clean(t).replace("【", "").replace("】", "").strip()
    for a, b in SAY:
        s = s.replace(a, b)
    return s


def export_lessons(meta):
    for no, vid in LESSONS.items():
        p = os.path.join(HERE, vid)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vn", "-ac", "1", "-ar", str(SR),
                        os.path.join(OUT, f"line_{no}.wav")], check=True)
        text = dict(lines())[no]
        meta[no] = {"dur": round(T1.dur(p), 3), "text": text, "video": vid}
        print(no, meta[no]["dur"], vid)


def main():
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[1:]
    meta_path = os.path.join(OUT, "timing.json")
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    if args == ["lessons"]:
        export_lessons(meta)
    else:
        want = set(args)
        for no, text in lines():
            if want and no not in want:
                continue
            if no in LESSONS:
                continue
            raw = os.path.join(OUT, f"_raw_{no}.wav")
            T1.tts(speak_text(text), raw)
            T1.trim(raw, os.path.join(OUT, f"line_{no}.wav"))
            os.remove(raw)
            meta[no] = {"dur": round(T1.dur(os.path.join(OUT, f"line_{no}.wav")), 3), "text": text}
            print(no, meta[no]["dur"], flush=True)
        if not want:
            export_lessons(meta)
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
