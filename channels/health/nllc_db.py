"""국민평생교육원(nllc-edu.com) 무료 강의 목록 데이터베이스.

사용법
  python3 nllc_db.py crawl            # 사이트에서 전체 과정 페이지를 받아 docs/expert/nllc/ 를 새로 만든다
  python3 nllc_db.py build            # 받아 둔 페이지(캐시)로 표만 다시 만든다
  python3 nllc_db.py search 낙상 치매   # 강의 제목·과정 이름·주제 꼬리표에서 찾기 (모든 단어 포함)
  python3 nllc_db.py topic 응급·안전    # 주제 꼬리표로 강의 목록

만드는 것 (docs/expert/nllc/)
  nllc_courses.csv   과정 1줄 = 1과정 (분야, 담당교수, 강의 수, 총 분, 채널 관련도, 주제)
  nllc_lectures.csv  강의 1줄 = 1강 (과정, 강 번호, 제목, 분, 주제 꼬리표)
  nllc_courses.json  과정 소개·대상·교수 약력까지 전부
  nllc_db.xlsx       위 둘 + 주제별 색인 (드라이브 시트용)

주의: 강의 '목록'(제목·시간·교수)만 모은다. 강의 영상·교안 내용은 로그인 뒤에만 보이며 여기 담지 않는다.
"""
import csv
import html
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "docs", "expert", "nllc")
CACHE = os.environ.get("NLLC_CACHE", "/tmp/nllc_cache")
BASE = "https://nllc-edu.com"

CATS = {114: "노인·복지", 115: "병원·행정", 116: "반려동물", 117: "심리·상담", 118: "돌봄·시터",
        119: "운동·스포츠", 120: "생활·서비스", 121: "비즈니스·전문직", 122: "AI·디지털",
        123: "안전·환경", 124: "아동·교육", 125: "뷰티·미용", 126: "산업·기술", 127: "창작·공예"}

# 채널 관련도: A = 핵심(노년 건강·운동·돌봄 지식), B = 일부 강의만 쓸 만함, C = 채널 주제 밖
TIER = {
    76: ("A", "교안을 받아 지식 베이스 1~3부로 정리함. 근거 확인 결과는 3부 '확인 결과' 표"),
    74: ("A", "해부·생리·훈련 원리·스트레칭·응급·체중·노인 — 노인운동전문가와 같은 교수, 겹치지 않는 해부학 3강이 보충"),
    204: ("A", "만성질환·인바디·웨어러블·영양·수면·명상·폼롤러·밴드 — 주제 씨앗이 많음. 상업적 표현은 걸러 들을 것"),
    123: ("A", "노화와 질환, 영양·식사, 보행 돕기, 구강, 감염 예방, 치매 일상 — 자녀 시청자용 '부모님 돌보기' 주제"),
    154: ("A", "노인 건강·우울·치매·응급·성공적 노화·사회 참여 — 넓게 훑는 개론"),
    163: ("A", "만성질환, 처방전 읽기, 복약 주의, 낙상 예방, 보행 보조기구, 병원 이용 — '병원 갈 때' 실용 주제"),
    153: ("A", "치매·뇌졸중·와상·만성질환 간병, 활력징후, 이동 돕기 — 보호자 관점"),
    65: ("A", "노년기 기초 건강관리 3강, 노인 자살 예방, 학대 대처, 공공복지 연계"),
    70: ("A", "집중력·기억력·지각력 인지 활동, 신체기능 인지 활동 — 참여형 따라하기 재료"),
    196: ("B", "낙상 예방, 관절 구축 예방, 욕창, 섬망 — 요양병원 실무라 일부만"),
    146: ("B", "노화와 치매, 노인 학대·자살, 노년 부부 관계 — 마음 건강 주제용"),
    143: ("B", "신체조절력·기억력·숫자 인지 게임 — 손주와 함께 하는 놀이 장치 아이디어"),
    168: ("B", "시니어 맞춤 지도법, 안전사고 예방 — 파크골프 편을 만든다면"),
    174: ("B", "건강·안전·추억 이야기 프로그램 — 진행 방식·말 걸기 참고"),
    193: ("B", "경로당 건강증진 프로그램 운영 — 공공 프로그램 소개용"),
    148: ("B", "기도폐쇄·생활응급·자동제세동기, 가정 내 안전사고 — 응급 주제는 채널 밖, 원리 확인만"),
    96: ("B", "폭설·태풍 등 계절 재난, 응급처치 4강 — 계절 달력(겨울 낙상·폭염) 보조"),
    113: ("B", "노인 미술치료·치매 노인 미술치료 이론(24~25강)만"),
    129: ("B", "노래 심리치료 — 음악과 정서 주제가 생기면"),
    77: ("B", "아이스브레이킹·게임 — 참여 장치 아이디어"),
    85: ("B", "스마트폰 과의존·디지털 디톡스 — 노년 스마트폰 주제가 생기면"),
    156: ("B", "텃밭·도시농업 프로그램 — 신체활동으로서의 텃밭 주제가 생기면"),
    182: ("B", "채널 운영용(대본 구성·자막·썸네일·SEO·지표). 건강 지식은 아님"),
    150: ("C", "노후 재무 — 건강 채널 주제 밖(추억·다른 채널 검토용)"),
}

TAGS = [
    ("낙상·보행", r"낙상|보행|이동 돕기|이동돕기|휠체어|보조기구"),
    ("근육·근감소", r"근육|근감소|근력"),
    ("운동·스트레칭", r"운동|스트레칭|가동성|MOBILITY|기능성|폼롤러|밴드|훈련의 원리|파크골프의 개요|신체조절력|신체기능인지"),
    ("해부·생리", r"해부|생리학|운동 역학|용어의 이해"),
    ("노화 일반", r"노화|노인과|노년기의 이해|시니어의 이해|시니어의 건강|노인의 특성|고령화|성공적인 노화"),
    ("치매·인지", r"치매|인지|기억|집중력|지각력|사고력|두뇌|섬망"),
    ("영양·식사", r"영양|식사|식단|식생활|체중|경관"),
    ("만성질환", r"만성질환|대사증후군|고혈압|당뇨|노인성 질환|노인성 만성|질병의 이해|뇌졸중|중풍|파킨슨|퇴행성|질환"),
    ("응급·안전", r"응급|심폐소생|CPR|기도폐쇄|제세동|안전|화재|재난|태풍|지진|폭설|황사"),
    ("마음 건강", r"우울|자살|정신 건강|명상|호흡법|정서|스트레스|분노|감정|심리치료|미술치료|음악치료|소진"),
    ("수면", r"수면"),
    ("약·처방전", r"약물|투약|복약|처방전"),
    ("돌봄 기술", r"배설|청결|위생|체위|욕창|구강|임종|호스피스|간병|침상|목욕|기저귀|활력징후|관절 구축"),
    ("병원·제도 이용", r"병원|의료 시스템|진료|장기요양|바우처|공공복지|방문요양|주간보호|시설 입소|복지 서비스"),
    ("여가·사회 참여", r"여가|사회 참여|자원봉사|레크|게임|추억|회상|노래|프로그램 운영|경로당 모임"),
    ("디지털 건강", r"디지털|웨어러블|스마트워치|앱|InBody|임피던스|라이프 로그"),
    ("감염", r"감염|전염병"),
    ("인권·학대", r"인권|학대"),
    ("채널 운영", r"유튜브|썸네일|대본|자막|SEO|알고리즘|촬영|편집|콘텐츠 제작|퍼스널 브랜딩"),
]
HEALTH_CATS = {"노인·복지", "운동·스포츠", "병원·행정", "심리·상담", "돌봄·시터", "안전·환경"}


def tags_for(title, course_cats, tier="C"):
    out = []
    for name, pat in TAGS:
        if re.search(pat, title, re.I):
            out.append(name)
    # 관련도 C이면서 아동·반려동물 같은 분야인 과정의 '안전·놀이' 같은 낱말은 노년 건강과 무관하므로 건강 분야 과정에만 꼬리표를 단다
    if tier == "C" and not (set(course_cats) & HEALTH_CATS):
        out = [t for t in out if t in ("채널 운영",)]
    return out


def get(url, fn):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, fn)
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return open(p, encoding="utf-8", errors="ignore").read()
    for i in range(4):
        r = subprocess.run(["curl", "-sSL", "-A", "Mozilla/5.0", "--max-time", "40", "-o", p, url])
        if r.returncode == 0 and os.path.exists(p) and os.path.getsize(p) > 1000:
            break
        time.sleep(3 * (i + 1))
    time.sleep(0.8)  # 사이트에 부담 주지 않게 천천히
    return open(p, encoding="utf-8", errors="ignore").read()


def crawl(refresh=False):
    if refresh and os.path.isdir(CACHE):
        for f in os.listdir(CACHE):
            os.remove(os.path.join(CACHE, f))
    catof, first_cat = {}, {}
    for c, n in CATS.items():
        pg = 1
        while True:
            t = get(f"{BASE}/web/{c}?page={pg}", f"cat{c}_p{pg}.html")
            ids = list(dict.fromkeys(re.findall(r"godetail\('(\d+)'\)", t)))
            new = [i for i in ids if n not in catof.get(i, [])]
            for i in ids:
                if n not in catof.setdefault(i, []):
                    catof[i].append(n)
                first_cat.setdefault(i, c)
            pages = set(int(x) for x in re.findall(r"page=(\d+)", t))
            if not new or pg + 1 not in pages:
                break
            pg += 1
    json.dump({"catof": catof, "first_cat": first_cat}, open(os.path.join(CACHE, "index.json"), "w"), ensure_ascii=False)
    for i, c in first_cat.items():
        get(f"{BASE}/web/{c}?wmod=detail&idx={i}", f"d{c}_{i}.html")


def text_of(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>|</li>|</tr>|</h\d>|</div>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[ \t\xa0]+", " ", t)


def parse():
    idx = json.load(open(os.path.join(CACHE, "index.json")))
    out = []
    for i, c in idx["first_cat"].items():
        t = open(os.path.join(CACHE, f"d{c}_{i}.html"), encoding="utf-8", errors="ignore").read()
        s = text_of(t)
        a = s.find("과정소개", s.find("사용자 총 평점"))
        body = s[a:] if a >= 0 else s

        def grab(pat):
            m = re.search(pat, body, re.S)
            return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        lectures, seen = [], set()
        for n, ti, m in re.findall(r"(\d+)강\s*:\s*(.+?)\s+(\d+)분", body):
            if n in seen:
                continue
            seen.add(n)
            lectures.append({"no": int(n), "title": re.sub(r"\s+", " ", ti).strip(), "min": int(m)})
        name = grab(r"자격증/면허증\s*(.*?)\s*등급")
        if not name:
            m = re.search(r'title="(.+?) 상세정보"', t)
            name = m.group(1) if m else ""
        cats = idx["catof"][i]
        tier, note = TIER.get(int(i), ("C", ""))
        ctags = sorted({tg for L in lectures for tg in tags_for(L["title"], cats, tier)},
                       key=[x[0] for x in TAGS].index)
        for L in lectures:
            L["tags"] = tags_for(L["title"], cats, tier)
        out.append({
            "idx": int(i), "name": name, "categories": cats,
            "tier": tier, "tier_note": note, "topics": ctags,
            "professor": grab(r"담당교수\s*(\S+\s*교수)"),
            "professor_bio": grab(r"교수소개\s*(.*?)\s*FAQ"),
            "ministry": grab(r"주무부처\s*:\s*(\S+)"),
            "issuer": grab(r"발급기관\s*(\S+)\s*수강금액"),
            "reg_no": grab(r"(제\s*\d{4}-\d+\s*호)"),
            "n_lectures": len(lectures), "total_min": sum(L["min"] for L in lectures),
            "intro": grab(r"과정소개\s*(.*?)이런 분들께"),
            "for_whom": grab(r"이런 분들께 유용해요!\s*(.*?)자격증"),
            "url": f"{BASE}/web/{c}?wmod=detail&idx={i}",
            "lectures": lectures,
        })
    out.sort(key=lambda o: ("ABC".index(o["tier"]), o["categories"][0], o["name"]))
    return out


def write(courses):
    os.makedirs(OUT, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d")
    json.dump({"source": BASE, "collected": stamp, "courses": courses},
              open(os.path.join(OUT, "nllc_courses.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ch = ["idx", "과정", "관련도", "쓸 곳", "분야", "담당교수", "주무부처(표기)", "발급기관", "민간자격 등록번호",
          "강의 수", "총 분", "주제", "주소"]
    rows_c = [[o["idx"], o["name"], o["tier"], o["tier_note"], " / ".join(o["categories"]), o["professor"],
               o["ministry"], o["issuer"], o["reg_no"], o["n_lectures"], o["total_min"], ", ".join(o["topics"]), o["url"]]
              for o in courses]
    lh = ["과정 idx", "과정", "관련도", "강", "강의 제목", "분", "주제"]
    rows_l = [[o["idx"], o["name"], o["tier"], L["no"], L["title"], L["min"], ", ".join(L["tags"])]
              for o in courses for L in o["lectures"]]
    for fn, h, rows in (("nllc_courses.csv", ch, rows_c), ("nllc_lectures.csv", lh, rows_l)):
        with open(os.path.join(OUT, fn), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(h)
            w.writerows(rows)
    # 주제별 색인 (A·B 과정만)
    rows_t = []
    for tg, _ in TAGS:
        for o in courses:
            if o["tier"] == "C":
                continue
            for L in o["lectures"]:
                if tg in L["tags"]:
                    rows_t.append([tg, o["tier"], o["name"], L["no"], L["title"], L["min"], o["url"]])
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    for k, (title, h, rows) in enumerate((("과정", ch, rows_c), ("강의", lh, rows_l),
                                          ("주제별 색인", ["주제", "관련도", "과정", "강", "강의 제목", "분", "주소"], rows_t))):
        ws = wb.active if k == 0 else wb.create_sheet()
        ws.title = title
        ws.append(h)
        for r in rows:
            ws.append(r)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F6B4F")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            width = max(len(str(c.value or "")) for c in col[:200])
            ws.column_dimensions[col[0].column_letter].width = min(60, max(6, width * 1.6))
    wb.save(os.path.join(OUT, "nllc_db.xlsx"))
    print(f"{len(courses)}개 과정, {len(rows_l)}개 강의, 주제 색인 {len(rows_t)}줄 → {OUT}")


def load():
    return json.load(open(os.path.join(OUT, "nllc_courses.json"), encoding="utf-8"))["courses"]


def search(words):
    for o in load():
        for L in o["lectures"]:
            hay = f'{o["name"]} {L["title"]} {" ".join(L["tags"])}'
            if all(w.lower() in hay.lower() for w in words):
                print(f'[{o["tier"]}] {o["name"]} {L["no"]}강 {L["title"]} ({L["min"]}분)  {o["url"]}')


def topic(tag):
    for o in load():
        hits = [L for L in o["lectures"] if tag in L["tags"]]
        if hits and o["tier"] != "C":
            print(f'## [{o["tier"]}] {o["name"]} — {o["url"]}')
            for L in hits:
                print(f'   {L["no"]}강 {L["title"]} ({L["min"]}분)')


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "crawl":
        crawl(refresh="--refresh" in sys.argv)
        write(parse())
    elif cmd == "build":
        write(parse())
    elif cmd == "search":
        search(sys.argv[2:])
    elif cmd == "topic":
        topic(" ".join(sys.argv[2:]))
