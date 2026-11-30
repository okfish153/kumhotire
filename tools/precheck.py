"""업로드 전 검사기 (두 채널 공통)

대본(.md)과 업로드 글(.md)을 읽어, 사람이 기억해서 지키던 규칙을 기계로 확인한다.
영상을 만들거나 파일을 고치지 않는다. 읽고 알려 주기만 한다.

사용법:
  python3 tools/precheck.py docs/ep04_grandeur_tg_script.md
  python3 tools/precheck.py channels/chueok/docs/m001_라면_script.md
  (업로드 글은 이름의 _script.md → _upload.md 로 자동으로 찾는다. 따로 줄 때: --upload 경로)
  (음성 폴더가 있으면 실제 길이로 잰다. 따로 줄 때: --voice assets/voice/ep04)

결과: [오류] 고쳐야 함 / [주의] 사람이 한 번 보기 / [확인] 통과
오류가 하나라도 있으면 종료 코드 1.

참고: 아이디어 일부(제목·썸네일을 한 쌍으로 검사, 훅 점검)는
github.com/Jakeschincariol/youtube-agent-skill (MIT)에서 빌려 왔고, 코드는 우리 규칙에 맞게 새로 썼다.
"""
import argparse
import glob
import os
import re
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tts_lines import script_lines  # noqa: E402  (음성을 만드는 것과 같은 방식으로 대본을 읽는다)

CHANNELS = {
    "car": {"name": "차를 읽는 시간", "tag": "#차를읽는시간", "signature_required": False},
    "chueok": {"name": "추억을 읽는 시간", "tag": "#추억을읽는시간", "signature_required": True},
}
SIGNATURE = "그 시절엔 말이죠"

# 플랫폼: (업로드 글 제목에서 찾을 말, 해시태그 최소, 최대)
# 해시태그는 모든 플랫폼 3~5개 (페이스북은 3개로 쓴다, 2026-11-30 사용자 결정)
PLATFORMS = [
    ("유튜브 쇼츠", 3, 5),
    ("인스타그램 릴스", 3, 5),
    ("틱톡", 3, 5),
    ("네이버 클립", 3, 5),
    ("페이스북 릴스", 3, 5),
]
YOUTUBE_TITLE_MAX = 100          # 유튜브 제목 최대 글자 수

# 영상 안에서 하지 않는 말 (구독·댓글 요청, 시리즈 번호, 다음 편 예고)
BANNED_IN_VIDEO = [
    (r"구독", "구독 요청"), (r"좋아요", "좋아요 요청"), (r"알림\s*설정", "알림 요청"),
    (r"댓글", "댓글 요청"), (r"다음\s*(편|시간|이야기|영상)", "다음 편 예고"),
    (r"[0-9일이삼사오육칠팔구십]+\s*편", "시리즈 번호"), (r"시리즈", "시리즈 언급"),
]

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️⬀-⯿]")
SYLLABLE = re.compile("[가-힣]")
# 훅에 구체성이 있는지: 한글로 적은 숫자 + 단위, 또는 아라비아 숫자
KOR_NUM = re.compile(r"[일이삼사오육칠팔구십백천만억]+\s?(대|원|년|그릇|개|명|배|살|퍼센트|마력|킬로|봉지|병|장|번|층|평|위|세대)")
ARABIC = re.compile(r"\d")

TITLE_PX_MAX = 1040              # 제목 띠: 98px로 그리고 1040px보다 넓으면 줄인다 (ep01~04 title_band)
TITLE_SHRINK_WARN = 0.85         # 85%보다 작게 줄면 글자가 작아 보인다

# 길이 추정: EP03(216음절, 음성 46.8초)·EP04(223음절, 44.2초) 실측으로 맞춘 값
SYL_PER_SEC = 4.9
COUNTDOWN_SEC = 3.0
WARN_SEC, MAX_SEC = 55, 60


class Report:
    def __init__(self):
        self.rows = []

    def add(self, level, area, msg):
        self.rows.append((level, area, msg))

    def ok(self, area, msg):
        self.add("확인", area, msg)

    def warn(self, area, msg):
        self.add("주의", area, msg)

    def err(self, area, msg):
        self.add("오류", area, msg)

    def show(self):
        order = {"오류": 0, "주의": 1, "확인": 2}
        for level, area, msg in sorted(self.rows, key=lambda r: order[r[0]]):
            print(f"[{level}] {area}: {msg}")
        n = {k: sum(1 for r in self.rows if r[0] == k) for k in order}
        print(f"\n오류 {n['오류']} · 주의 {n['주의']} · 확인 {n['확인']}")
        return n["오류"]


# ------------------------------------------------------------------ 숫자 읽기
def numbers(text):
    """'1만 1,362대' → 11362, '2억 3,950만 원' → 239500000, '1,690만' → 16900000, '2005년' → 2005.
    링크 안의 숫자는 빼고 읽는다."""
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\"[^\"\n]*\"", " ", text)          # 사진 파일 이름 등 따옴표 안
    out = set()
    tok = re.compile(r"(?<![A-Za-z\d_.])(\d[\d,]*(?:\.\d+)?)\s*(억|만|천)?")
    i = 0
    while True:
        m = tok.search(text, i)
        if not m:
            break
        total, cur_end = 0.0, m.end()
        unit_scale = {"억": 1e8, "만": 1e4, "천": 1e3}
        val = float(m.group(1).replace(",", ""))
        if m.group(2):
            total += val * unit_scale[m.group(2)]
            # '1만 1,362' 처럼 단위 뒤에 바로 숫자가 이어지면 합친다
            while True:
                pos = cur_end + 1 if text[cur_end:cur_end + 1] == " " else cur_end
                n = tok.match(text, pos)
                if not n:
                    break
                v = float(n.group(1).replace(",", ""))
                if n.group(2):
                    total += v * unit_scale[n.group(2)]
                    cur_end = n.end()
                    continue
                total += v
                cur_end = n.end()
                break
        else:
            total = val
        out.add(round(total, 2))
        i = cur_end
    return out


# ------------------------------------------------------------------ 대본
def section(md, keyword):
    """'## …keyword…' 제목 아래 내용 (다음 ## 전까지)"""
    m = re.search(rf"^##[^\n]*{keyword}[^\n]*\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    return m.group(1) if m else ""


def table_rows(md_section):
    rows = []
    for ln in md_section.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if ln.strip().startswith("|") and c and c[0].isdigit():
            rows.append(c)
    return rows


def fixed_title(md):
    m = re.search(r"고정 제목:\s*\*\*(.+?)\*\*\s*/\s*\*\*(.+?)\*\*", md)
    return (m.group(1).strip(), m.group(2).strip()) if m else None


def title_scale(line):
    """영상과 같은 글꼴(Pretendard Black 98px, 외곽선 9)로 폭을 재서 줄어드는 비율을 돌려준다"""
    try:
        from PIL import ImageFont
        fnt = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Pretendard-Black.ttf"), 98)
    except Exception:
        return None
    w = fnt.getlength(line.replace("*", "")) + 18
    return min(1.0, TITLE_PX_MAX / w)


def voice_seconds(folder):
    files = sorted(glob.glob(os.path.join(folder, "line_*.wav")))
    if not files:
        return None
    s = 0.0
    for f in files + glob.glob(os.path.join(folder, "count*.wav")):
        with wave.open(f) as w:
            s += w.getnframes() / w.getframerate()
    return s


def check_script(path, ch, rep, voice_dir=None):
    md = open(path, encoding="utf-8").read()
    area = "대본"

    # 고정 2줄 제목
    t = fixed_title(md)
    if not t:
        rep.err(area, "고정 제목 2줄을 찾지 못함 ('- 고정 제목: **첫 줄** / **둘째 줄**')")
    else:
        rep.ok(area, f"고정 제목: {t[0]} / {t[1]}")
        for k, line in enumerate(t, 1):
            sc = title_scale(line)
            if sc is None:
                rep.warn(area, "제목 폭을 재지 못함 (assets/fonts/Pretendard-Black.ttf 없음)")
                break
            if sc < TITLE_SHRINK_WARN:
                rep.warn(area, f"제목 {k}줄이 화면에 넣으려면 {sc:.0%}로 줄어듦 → 글자가 작아 보임, 줄이기 권함: '{line}'")

    lines = script_lines(path)
    rows = table_rows(section(md, "대본"))
    if not lines:
        rep.err(area, "'## 녹음용 대본' 표를 찾지 못함")
        return md, []
    rep.ok(area, f"대사 {len(lines)}문장")
    if not 8 <= len(lines) <= 14:
        rep.warn(area, f"문장 수 {len(lines)}개 (보통 11개 안팎)")

    # 훅: 첫 문장에 숫자나 구체적인 것
    first = lines[0]
    if KOR_NUM.search(first) or ARABIC.search(first):
        rep.ok(area, f"훅에 숫자가 있음: '{first}'")
    else:
        rep.warn(area, f"훅(첫 문장)에 숫자가 없음 — 숫자·오늘 이슈가 첫 1~2초에 들리는지 확인: '{first}'")
    if len(SYLLABLE.findall(first)) > 22:
        rep.warn(area, f"훅이 김 ({len(SYLLABLE.findall(first))}음절) — 첫 1~2초 안에 끝나기 어려움")

    # 퀴즈
    quiz = [i for i, r in enumerate(rows) if "퀴즈" in " ".join(r[1:3])]
    if not quiz:
        rep.warn(area, "퀴즈 문장이 없음 (구성 칸이나 대사에 '퀴즈')")
    else:
        q = lines[quiz[0]] if quiz[0] < len(lines) else ""
        if "?" not in q:
            rep.warn(area, f"퀴즈 문장이 물음표로 끝나지 않음: '{q}'")
        if re.search(r"하나[.,…\s]*둘", q):
            rep.warn(area, "퀴즈 대사 안에 '하나, 둘'이 있음 — 카운트다운은 count.wav로 따로 만든다(대사에 넣으면 두 번 나옴)")
        rep.ok(area, f"퀴즈 {quiz[0] + 1}번 문장 (뒤에 '하나... 둘... 셋!'은 음성 도구가 count.wav로 만듦)")

    # 끝 문장 → 첫 문장
    last = lines[-1]
    if last.rstrip().endswith(","):
        rep.ok(area, "끝 문장이 쉼표로 끝남")
    else:
        rep.err(area, f"끝 문장이 쉼표로 끝나지 않음 (첫 문장으로 이어져야 함): '{last}'")
    rep.add("확인", area, f"이어 읽기(귀로 확인): '{last} {first}'")

    # 영상 안에서 하지 않는 말
    for i, ln in enumerate(lines, 1):
        for pat, what in BANNED_IN_VIDEO:
            if re.search(pat, ln):
                rep.err(area, f"{i}번 문장에 {what}: '{ln}'")

    # 시그니처
    if SIGNATURE not in " ".join(lines):
        (rep.err if ch["signature_required"] else rep.warn)(area, f"'{SIGNATURE}'가 대사에 없음")

    # 아라비아 숫자 (음성은 읽는 대로 적어야 한다)
    for i, ln in enumerate(lines, 1):
        if ARABIC.search(ln):
            rep.warn(area, f"{i}번 대사에 아라비아 숫자 — 음성은 읽는 대로 한글로: '{ln}'")

    # 길이
    sec = voice_seconds(voice_dir) if voice_dir else None
    if sec:
        how = f"음성 파일 실측 {sec:.1f}초 ({voice_dir})"
    else:
        syl = sum(len(SYLLABLE.findall(x)) for x in lines)
        sec = syl / SYL_PER_SEC + (COUNTDOWN_SEC if quiz else 0)
        how = f"추정 약 {sec:.0f}초 ({syl}음절 ÷ 초당 {SYL_PER_SEC}" + (" + 카운트다운 3초)" if quiz else ")")
    if sec > MAX_SEC:
        rep.err(area, f"1분 넘음: {how}")
    elif sec > WARN_SEC:
        rep.warn(area, f"1분에 가까움: {how}")
    else:
        rep.ok(area, f"길이 {how}")

    # 근거 표 (대본이 가리키는 다른 문서 — 계획서·롱폼 대본 — 의 근거 표도 함께 본다)
    base = os.path.dirname(os.path.abspath(path))
    for ref in re.findall(r"`([^`\s]+\.md)`", md):
        for cand in (os.path.join(ROOT, ref), os.path.join(base, ref)):
            if os.path.isfile(cand) and os.path.abspath(cand) != os.path.abspath(path):
                md += "\n\n" + open(cand, encoding="utf-8").read()
                rep.ok(area, f"함께 읽은 근거 문서: {os.path.relpath(cand, ROOT)}")
                break
    ev = section(md, "근거")
    ev_rows = [ln for ln in ev.splitlines() if ln.startswith("|") and not re.match(r"\|\s*[-:]+", ln)]
    if len(ev_rows) < 2:
        rep.err(area, "근거 표가 없음 ('## 숫자와 근거')")
    else:
        rep.ok(area, f"근거 표 {len(ev_rows) - 1}줄")

    if EMOJI.search(md):
        rep.warn(area, "이모지가 있음 (드라이브 구글 문서에서 깨짐)")
    return md, lines


# ------------------------------------------------------------------ 업로드 글
def platform_blocks(md):
    """'### N. 플랫폼' 단위로 자른다"""
    parts = re.split(r"^#{2,3} (?=\d+\.)", md, flags=re.M)
    blocks = {}
    for p in parts[1:]:
        head = p.splitlines()[0]
        for name, _, _ in PLATFORMS:
            if name.split()[0] in head:
                blocks[name] = p
    return blocks


def hashtags(block, name):
    if name == "네이버 클립":
        m = re.search(r"해시태그[^\n]*", block)
        return re.findall(r"`([^`]+)`", m.group(0)) if m else []
    return re.findall(r"#[^\s#`]+", block)


def check_upload(path, script_md, ch, rep):
    area = "업로드 글"
    md = open(path, encoding="utf-8").read()
    if EMOJI.search(md):
        rep.err(area, "이모지가 있음 (드라이브 구글 문서에서 깨짐)")

    blocks = platform_blocks(md)
    has_photo = bool(re.search(r"Commons|사진", section(script_md, "사진"))) or "Wikimedia" in md
    tag_word = ch["tag"].lstrip("#")
    for name, lo, hi in PLATFORMS:
        b = blocks.get(name)
        if b is None:
            rep.err(area, f"{name} 칸이 없음")
            continue
        tags = hashtags(b, name)
        if not lo <= len(tags) <= hi:
            rep.err(area, f"{name} 해시태그 {len(tags)}개 (허용 {lo}~{hi}개)")
        elif tags and tags[-1].lstrip("#") != tag_word:
            rep.warn(area, f"{name} 마지막 해시태그: {tags[-1]} (채널 태그 {ch['tag']}로 끝내야 함)")
        else:
            rep.ok(area, f"{name} 해시태그 {len(tags)}개")
        if "목소리" not in b:
            rep.err(area, f"{name}에 목소리(AI 음성) 크레딧이 없음")
        if has_photo and "사진" not in b:
            rep.err(area, f"{name}에 사진 크레딧이 없음")

    yt = blocks.get("유튜브 쇼츠", "")
    m = re.search(r"제목\s*\n```\n(.+?)\n```", yt)
    if m:
        n = len(m.group(1))
        (rep.err if n > YOUTUBE_TITLE_MAX else rep.ok)(area, f"유튜브 제목 {n}자 (최대 {YOUTUBE_TITLE_MAX}자)")

    # 숫자: 업로드 글(플랫폼 칸)의 숫자가 대본(근거 표 포함)에 있는지
    body = "\n".join(blocks.values())
    body = re.sub(r"https?://\S+", " ", body)
    body = re.sub(r"#\S+", " ", body)
    body = "\n".join(ln for ln in body.splitlines() if not re.match(r"\s*(사진|그림|음악|목소리)\s*:", ln))
    known = numbers(script_md)          # 기준은 대본(근거 표)만. 업로드 글 안의 근거 표는 기준으로 쓰지 않는다
    missing = sorted(x for x in numbers(body) - known if x >= 10)
    if missing:
        shown = ", ".join((str(int(x)) if 1900 <= x <= 2100 else f"{int(x):,}") if x == int(x) else str(x) for x in missing)
        rep.warn(area, f"대본·근거 표에서 찾지 못한 숫자: {shown} — 근거 표와 같은지 확인")
    else:
        rep.ok(area, "업로드 글의 숫자가 모두 대본·근거 표에 있음")


# ------------------------------------------------------------------ 실행
def main():
    ap = argparse.ArgumentParser(description="업로드 전 검사기 (두 채널 공통)")
    ap.add_argument("script", help="대본 .md (…_script.md)")
    ap.add_argument("--upload", help="업로드 글 .md (기본: _script.md → _upload.md)")
    ap.add_argument("--voice", help="음성 폴더 (line_XX.wav). 있으면 실제 길이로 잰다")
    ap.add_argument("--channel", choices=CHANNELS, help="기본: 경로로 판단 (channels/chueok/ → 추억)")
    a = ap.parse_args()

    key = a.channel or ("chueok" if "channels/chueok" in os.path.abspath(a.script).replace(os.sep, "/") else "car")
    ch = CHANNELS[key]
    print(f"== {ch['name']} · {os.path.relpath(a.script, ROOT)}\n")

    rep = Report()
    script_md, _ = check_script(a.script, ch, rep, a.voice)
    up = a.upload or a.script.replace("_script.md", "_upload.md")
    if os.path.exists(up) and up != a.script:
        check_upload(up, script_md, ch, rep)
    else:
        rep.warn("업로드 글", f"아직 없음 ({os.path.relpath(up, ROOT)})")
    sys.exit(1 if rep.show() else 0)


if __name__ == "__main__":
    main()
