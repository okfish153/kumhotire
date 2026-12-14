"""노트북(NotebookLM) 소스용 구글 문서판 만들기 (「건강을 읽는 시간」).

저장소의 지식 베이스·원칙·근거 카드·동작 도서관을 노트북에 넣기 좋은 마크다운으로 바꾼다.
- 작업 메모 주석(<!-- -->) 지움
- 그림 줄 ![설명](경로) → [그림: 설명] (경로는 노트북에서 열리지 않음)
- 표 칸 안의 굵게(**) 지움 (구글 문서 변환 때 별표가 글자로 남음)
- 맨 위에 출처 줄(원본 파일·만든 날) 붙임
결과: output/notebook_sources/NN_*.md → 드라이브 「노트북 소스 (구글 문서판)」 폴더에 구글 문서로 올린다.

실행: python3 notebook_sources.py   (channels/health 에서)
"""
import re
from datetime import date
from pathlib import Path

import motion_library_sheet as mls

ROOT = Path(__file__).parent
OUT = ROOT / "output" / "notebook_sources"
TODAY = date.today().isoformat()

# (파일 번호, 드라이브 제목, 원본 경로)
SOURCES = [
    ("01", "[원칙] 채널 원칙", "docs/channel_principles.md"),
    ("02", "[KB_노인운동 1부] 노화·생리·근육 (교안 1~7장)", "docs/expert/kb_part1_aging_muscle.md"),
    ("03", "[KB_노인운동 2부] 근감소증·부상과 통증·평가 (교안 8~14장)", "docs/expert/kb_part2_sarcopenia_pain_assessment.md"),
    ("04", "[KB_노인운동 3부] 운동 원칙·처방·질환별 운동·영양·응급 (교안 15~21장)", "docs/expert/kb_part3_principles_prescription_nutrition.md"),
    ("05", "[KB_노인운동 부록] 권장량·바로잡기·검토표", "docs/expert/senior_exercise_reference.md"),
    ("06", "[KB_헬스케어 1부] 비의료 건강관리·몸·대사·체성분·영양 (교안 1~7장)", "docs/expert/kb_hc_part1_paradigm_body_data.md"),
    ("07", "[KB_헬스케어 2부] 스트레칭·호흡·수면·기록·응급 (교안 8~14장)", "docs/expert/kb_hc_part2_movement_mind_sleep_safety.md"),
    ("08", "[KB_헬스케어 3부] 코칭·운동 달력·콘텐츠·사례 (교안 15~20장)", "docs/expert/kb_hc_part3_coaching_content_case.md"),
    ("09", "[KB_운동처방 1부] 용어·해부·근육·생리 (교안 1~7장)", "docs/expert/kb_rx_part1_terms_anatomy_physiology.md"),
    ("10", "[KB_운동처방 2부] 훈련 원리·스트레칭·체중·처방의 실제 (교안 8~13장)", "docs/expert/kb_rx_part2_principles_stretching_weight_prescription.md"),
    ("11", "[KB_운동처방 3부] 노인·유소년·부상과 통증·응급·인권 (교안 14~20장)", "docs/expert/kb_rx_part3_senior_youth_injury_emergency_rights.md"),
    ("13", "[근거_H001] 겨울 낙상 근거 카드", "docs/h001_fall_evidence.md"),
    ("14", "[근거_H002] 만 보 근거 카드", "docs/h002_steps_evidence.md"),
    ("15", "[근거_F01] 바닥에서 일어나기 근거 카드", "docs/motion_library/evidence_F01_floor_rise.md"),
]
MOTION = ("12", "[동작] 동작 도서관 문서판 (카드 27장·공통 줄)")
GUIDE = ("00", "[00_읽는 법] 노트북 소스 안내와 답변 규칙")

COMMENT = re.compile(r"<!--.*?-->", re.S)
IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")


def clean(text: str) -> str:
    text = COMMENT.sub("", text)
    text = IMAGE.sub(lambda m: f"[그림: {m.group(1)}]" if m.group(1) else "[그림]", text)
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            line = line.replace("**", "")
        lines.append(line)
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def header(src: str) -> str:
    return (f"> 노트북 소스 · 원본 `channels/health/{src}` · 문서판 만든 날 {TODAY}. "
            "확인 표시(확인·2차·교과서·보류·확인불가·수정)와 읽는 법은 「[00_읽는 법]」 참고.\n\n")


def motion_doc() -> str:
    head = [c for c, _ in mls.CARD_COLS]
    out = ["# 동작 도서관 문서판 (카드 27장·공통 줄)", "",
           "> 노트북 소스 · 원본 `channels/health/motion_library_sheet.py`(드라이브 구글 시트 「동작 도서관」과 같은 내용) · "
           f"문서판 만든 날 {TODAY}", ""]
    for k, v in mls.GUIDE:
        out.append(f"- **{k}:** {v}")
    out += ["", "## 동작 카드", ""]
    for card in mls.CARDS:
        out.append(f"### {card[0]} {card[2]} ({card[1]}, {card[-1]})")
        out.append("")
        for name, val in zip(head[3:], card[3:]):
            if val and val != "-":
                out.append(f"- **{name}:** {val}")
        vids = [v for v in mls.VIDEOS if v[0] == card[0]]
        if vids:
            out.append("- **참고 영상(공부용, 화면 사용 금지):** " + " / ".join(
                f"{v[2]} {v[3]} (볼 구간 {v[4]})" for v in vids))
        out.append("")
    out += ["## 공통 줄 (모든 카드에 붙음)", ""]
    group = None
    for g, item, body, line, evid in mls.COMMON:
        if g != group:
            out += ["", f"### {g}", ""]
            group = g
        extra = f" 대사·화면: {line}." if line and line != "-" else ""
        out.append(f"- **{item}:** {body}.{extra} (근거: {evid})")
    return "\n".join(out).strip() + "\n"


def guide_doc(instructions: str) -> str:
    rows = [f"| {GUIDE[1]} | 이 문서 |", f"| {MOTION[1]} | motion_library_sheet.py |"]
    rows += [f"| {t} | {s} |" for _, t, s in SOURCES]
    return f"""# 노트북 소스 안내와 답변 규칙 (건강을 읽는 시간)

> 문서판 만든 날 {TODAY}. 이 노트북의 소스는 모두 채널 저장소(channels/health)의 원고를 구글 문서로 바꾼 것이다. 원본이 바뀌면 문서판도 다시 만들어 동기화한다.

## 소스 목록

| 드라이브 제목 | 원본 |
|---|---|
{chr(10).join(rows)}

## 확인 표시 읽는 법

- **등급:** S = 국가 지침·계통적 고찰·메타분석 / A = 큰 코호트·무작위 대조 시험·학회 합의 / B = 공공기관·대학·병원 자료 / C = 언론(단서로만)
- **확인:** 원문(논문·기관 페이지)을 직접 열어 숫자를 옮김
- **2차:** 원문 대신 요약·초록·다른 자료로 확인. 대본에 쓰기 전 원문 확인 필요
- **교과서:** 교과서 수준의 일반 지식
- **보류:** 출처·숫자가 불확실해 지금은 쓰지 않음
- **확인불가:** 출처를 찾지 못함. 쓰지 않음
- **수정:** 교안 내용이 틀리거나 오래돼서 바로잡음. 바로잡은 내용을 따름
- 지식 베이스의 칸: 전문(교안 내용) / 쉬운 말(코치 대사) / 비유 / 근거 보강 / 채널 활용 / 관련 동작. 장마다 끝에 '확인 결과' 표가 있고, 그 표의 '채널에서 쓰는 말'이 채널의 최종 표현이다
- 동작 번호: M 핵심 동작, F 안전 동작, W 걷기, P 준비·정리, T 자가 검사, S 의자 스트레칭. 참고 영상 번호: V(운동처방 1부), W(2부), Y(3부) — 모두 공부용

## 답변 규칙

{instructions}
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.md"):
        old.unlink()
    instr = (ROOT / "docs" / "notebook_instructions.md").read_text(encoding="utf-8")
    full = re.search(r"## 전체판.*?```\n(.*?)```", instr, re.S).group(1).strip()
    files = []
    (OUT / f"{GUIDE[0]}_guide.md").write_text(guide_doc(full), encoding="utf-8")
    files.append((GUIDE[1], f"{GUIDE[0]}_guide.md"))
    for no, title, src in SOURCES:
        body = clean((ROOT / src).read_text(encoding="utf-8"))
        first, _, rest = body.partition("\n")
        name = f"{no}_{Path(src).stem}.md"
        (OUT / name).write_text(first + "\n\n" + header(src) + rest.lstrip(), encoding="utf-8")
        files.append((title, name))
    (OUT / f"{MOTION[0]}_motion_library.md").write_text(motion_doc(), encoding="utf-8")
    files.append((MOTION[1], f"{MOTION[0]}_motion_library.md"))
    for title, name in sorted(files, key=lambda x: x[1]):
        p = OUT / name
        print(f"{name}\t{p.stat().st_size}\t{title}")


if __name__ == "__main__":
    main()
