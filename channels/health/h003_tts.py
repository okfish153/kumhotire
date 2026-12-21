"""H003 롱폼 문장별 음성 (구글 TTS Chirp3-HD Gacrux — 채널 확정 목소리, h001_tts.py와 같은 방식).

대본 docs/h003_stairs_script.md 의 B1~B8 번호 문장을 읽어 assets/voice/h003/line_<번호>.wav 로 만든다.
〔…수업판 영상〕 줄은 그 영상의 소리를 그대로 쓴다(export_lessons). 문장 안 〔화면 …〕 메모·근거 번호·【】는 읽지 않는다.
키는 넣지 않는다(프록시가 넣음). 실행: python3 h003_tts.py [번호…] / python3 h003_tts.py lessons
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h001_tts as T1  # noqa: E402

SCRIPT = os.path.join(HERE, "docs", "h003_stairs_script.md")
OUT = os.path.join(HERE, "assets", "voice", "h003")
SR = T1.SR
LESSONS = {"71": "output/h003_squat_lesson.mp4", "73": "output/h003_stepup_lesson.mp4"}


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


SAY = [  # 숫자·영어를 사람이 말하듯(받아쓰기 자막은 원문 그대로)
    ("0.1킬로칼로리", "영 점 일 킬로칼로리"), ("0.05", "영 점 영오"),
    ("6 METs", "육 메츠"), ("8.6에서 9.6", "팔 점 육에서 구 점 육"),
    ("13.7%", "십삼 점 칠 퍼센트"), ("16~23%", "십육에서 이십삼 퍼센트"), ("10~17%", "십에서 십칠 퍼센트"),
    ("32%", "삼십이 퍼센트"), ("468명", "사백육십팔 명"), ("45만", "사십오만"), ("12년 반", "십이 년 반"),
    ("30분에서 60분", "삼십 분에서 육십 분"), ("1분", "일 분"), ("2분", "이 분"), ("12주", "십이 주"),
    ("20킬로그램", "이십 킬로그램"), ("60킬로그램", "육십 킬로그램"), ("15센티미터", "십오 센티미터"),
    ("50칸", "오십 칸"), ("50계단", "오십 계단"), ("180칸", "백팔십 칸"),
    ("107", "백칠"), ("261", "이백육십일"), ("316", "삼백십육"), ("346", "삼백사십육"), ("100", "백"),
    ("40대", "사십 대"), ("4주", "사 주"), ("MRI", "엠알아이"), ("7미터 반", "칠 미터 반"),
    ("분은 1,", "분은 일,"), ("분은 2도", "분은 이도"),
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
