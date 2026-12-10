"""노인운동 지식 베이스 그림 (1부: 노화·생리·근육).

채널 색으로 만든 숫자 도표·표·글 카드만 둔다. 근육·해부·신경·자세는 직접 그리지 않고
assets/expert/commons/ 의 전문 그림(OpenStax 등, 라이선스 기록)을 쓴다 (2026-12-10 사용자 지시). 1600x900(16:9)라 문서와 영상 양쪽에 쓴다.
출력: assets/expert/kb1/kb1_NN_<이름>.png
실행: python3 kb_figures.py            (전부)
      python3 kb_figures.py 07 09     (번호만)
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "assets", "expert", "kb1")
W, H = 1600, 900

CREAM, GREEN, YELLOW, INK, RED = "#FFF8E7", "#1F6B4F", "#FFD400", "#222222", "#E60012"
LGREEN, GRAY, LGRAY, BLUE, BROWN = "#DDEBE3", "#8A8A8A", "#E8E2D0", "#2F6FB0", "#8B5A2B"

BHS = os.path.join(HERE, "assets", "fonts", "BlackHanSans-Regular.ttf")
PB = os.path.join(ROOT, "assets", "fonts", "Pretendard-Bold.ttf")
PX = os.path.join(ROOT, "assets", "fonts", "Pretendard-ExtraBold.ttf")
PS = os.path.join(ROOT, "assets", "fonts", "Pretendard-SemiBold.ttf")


def F(path, size):
    return ImageFont.truetype(path, size)


def canvas(title, sub=None, tag="개념도"):
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 120], fill=GREEN)
    d.text((60, 60), title.replace("·", ", "), font=F(BHS, 64), fill="#FFFFFF", anchor="lm")
    if tag:
        tw = d.textlength(tag, font=F(PX, 28)) + 40
        d.rounded_rectangle([W - 60 - tw, 38, W - 60, 82], 22, fill=YELLOW)
        d.text((W - 60 - tw / 2, 60), tag, font=F(PX, 28), fill=INK, anchor="mm")
    if sub:
        d.text((60, 160), sub, font=F(PX, 38), fill=INK, anchor="lm")
    return im, d


def footer(d, text):
    d.rectangle([0, H - 56, W, H], fill=INK)
    d.text((W / 2, H - 28), text, font=F(PS, 24), fill="#DDDDDD", anchor="mm")


def box(d, xy, fill, text=None, font=None, color=INK, r=24, outline=None, width=0):
    d.rounded_rectangle(xy, r, fill=fill, outline=outline, width=width)
    if text:
        x0, y0, x1, y1 = xy
        d.multiline_text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=font, fill=color, anchor="mm",
                         align="center", spacing=10)


def arrow(d, p0, p1, color=INK, width=8, head=26):
    d.line([p0, p1], fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1, a2 = ang + math.radians(150), ang - math.radians(150)
    d.polygon([p1, (p1[0] + head * math.cos(a1), p1[1] + head * math.sin(a1)),
               (p1[0] + head * math.cos(a2), p1[1] + head * math.sin(a2))], fill=color)


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    im.save(p)
    return p


# ---------- 01 운동 봉투 (FITT) ----------
def f01():
    im, d = canvas("운동에도 '약 봉투'가 있습니다", "운동 처방 = FITT: 종류 · 세기 · 시간 · 횟수")
    # 봉투
    d.rounded_rectangle([120, 230, 760, 800], 30, fill="#FFFFFF", outline=GREEN, width=8)
    d.polygon([(120, 260), (440, 420), (760, 260)], outline=GREEN, fill=LGREEN)
    d.line([(120, 260), (440, 420), (760, 260)], fill=GREEN, width=8)
    d.text((440, 500), "오늘의 운동 봉투", font=F(BHS, 54), fill=GREEN, anchor="mm")
    rows = [("무엇을", "의자 앉았다 일어나기"), ("얼마나 세게", "10번 하면 조금 힘든 정도"),
            ("얼마 동안", "10번 × 1~2번"), ("일주일에", "2~3일 이상")]
    for i, (k, v) in enumerate(rows):
        y = 580 + i * 52
        d.text((170, y), k, font=F(PX, 32), fill=GREEN, anchor="lm")
        d.text((370, y), v, font=F(PB, 32), fill=INK, anchor="lm")
    # 오른쪽 FITT
    items = [("F", "Frequency", "빈도", "일주일에 몇 번"), ("I", "Intensity", "강도", "얼마나 세게"),
             ("T", "Time", "시간", "얼마 동안"), ("T", "Type", "종류", "무슨 운동")]
    for i, (L, en, ko, ez) in enumerate(items):
        y = 240 + i * 140
        d.rounded_rectangle([850, y, 1520, y + 116], 24, fill=GREEN if i % 2 == 0 else "#2C7D5E")
        d.text((910, y + 58), L, font=F(BHS, 80), fill=YELLOW, anchor="mm")
        d.text((990, y + 38), f"{ko}  ·  {en}", font=F(PX, 36), fill="#FFFFFF", anchor="lm")
        d.text((990, y + 84), ez, font=F(PB, 30), fill="#E8F2EC", anchor="lm")
    footer(d, "틀: 미국스포츠의학회(ACSM) 운동 처방 FITT · 봉투 예시는 채널 동작(H001) 기준")
    return save(im, "kb1_01_fitt_envelope.png")


# ---------- 02 신체 기능 5단계 ----------
def f02():
    im, d = canvas("신체 기능 5단계: 지금 내 칸은?", "목표: 한 칸 올라가기, 적어도 지금 칸 지키기")
    steps = [("1", "의존", "기본 생활 동작에 도움이 필요"), ("2", "연약", "가벼운 집안일, 외출이 힘듦"),
             ("3", "독립", "장보기·여행·운전·댄스"), ("4", "단련", "등산·자전거·대부분의 취미"),
             ("5", "아주 잘 단련", "시니어 대회·근력 운동")]
    x0, y0, sw, sh = 120, 800, 260, 105
    for i, (n, name, ex) in enumerate(steps):
        x = x0 + i * sw
        y = y0 - (i + 1) * sh
        col = [LGRAY, "#CFE3D7", GREEN, "#2C7D5E", "#174F3A"][i]
        d.rectangle([x, y, x0 + 5 * sw, y0], fill=col)
        tc = INK if i < 2 else "#FFFFFF"
        d.text((x + 24, y + 30), f"{n}단계", font=F(PX, 30), fill=YELLOW if i >= 2 else GREEN, anchor="lm")
        d.text((x + 24, y + 72), name, font=F(BHS, 40), fill=tc, anchor="lm")
    for i, (n, name, ex) in enumerate(steps):
        d.text((x0 + i * sw + 10, y0 + 14), ex, font=F(PB, 21), fill=INK, anchor="la")
    # 엘리베이터 화살표
    arrow(d, (1470, 760), (1470, 300), color=RED, width=10)
    d.text((1450, 260), "운동 = 엘리베이터", font=F(PX, 30), fill=RED, anchor="rm")
    footer(d, "틀: Spirduso 「Physical Dimensions of Aging」의 신체 기능 위계(교안 인용) · 진단 기준 아님")
    return save(im, "kb1_02_function_ladder.png")


# ---------- 03 고령화 단계 ----------
def f03():
    im, d = canvas("다섯 명 중 한 명이 65세 이상", "UN 기준: 65세 이상 인구 비율", tag="자료")
    bars = [("고령화사회", 7, None), ("고령사회", 14, "한국 2017년"), ("초고령사회", 20, "한국 2024년 12월")]
    base, scale = 760, 24
    for i, (name, pct, kr) in enumerate(bars):
        x = 250 + i * 400
        top = base - pct * scale
        d.rounded_rectangle([x, top, x + 220, base], 16, fill=[LGREEN, "#7FB79A", GREEN][i])
        d.text((x + 110, top - 50), f"{pct}%", font=F(BHS, 72), fill=INK, anchor="mm")
        d.text((x + 110, base + 40), name, font=F(PX, 36), fill=INK, anchor="mm")
        if kr:
            d.rounded_rectangle([x - 10, top + 20, x + 230, top + 76], 18, fill=YELLOW)
            d.text((x + 110, top + 48), kr, font=F(PX, 28), fill=INK, anchor="mm")
    footer(d, "자료: UN 분류 · 행정안전부 주민등록 인구 2024.12.23 기준 65세 이상 20.0% (보도 기준, 원문 확인 예정)")
    return save(im, "kb1_03_aging_society.png")


# ---------- 표 카드 공통 ----------
def table_card(title, sub, headers, rows, foot, name, widths, tag="표", note=None, hl_col=None):
    im, d = canvas(title, sub, tag=tag)
    x0, y0 = 80, 210
    tw = W - 160
    ws = [int(tw * w) for w in widths]
    rh = min(110, int(500 / (len(rows) + 1)))
    d.rectangle([x0, y0, x0 + tw, y0 + rh], fill=GREEN)
    x = x0
    for k, h in enumerate(headers):
        d.text((x + 26, y0 + rh / 2), h, font=F(PX, 36), fill="#FFFFFF", anchor="lm")
        x += ws[k]
    rows_h = []
    for r_i, row in enumerate(rows):
        lines = max(len(str(c).split("\n")) for c in row)
        h = rh * (1 if lines == 1 else 0.55 * lines + 0.2)
        y = y0 + rh + sum(rows_h)
        d.rectangle([x0, y, x0 + tw, y + h], fill="#FFFFFF" if r_i % 2 == 0 else "#F4EEDD")
        x = x0
        for k, c in enumerate(row):
            col = RED if hl_col is not None and k == hl_col else INK
            fnt = F(PX, 36) if k == 0 else F(PB, 34)
            d.multiline_text((x + 26, y + h / 2), str(c), font=fnt, fill=col if k else GREEN, anchor="lm", spacing=6)
            x += ws[k]
        rows_h.append(h)
    end = y0 + rh + sum(rows_h)
    d.rectangle([x0, y0, x0 + tw, end], outline=GREEN, width=3)
    if note:
        box(d, [x0, end + 30, x0 + tw, end + 105], YELLOW, note, F(PX, 32), r=20)
    footer(d, foot)
    return save(im, name)


# ---------- 04 근육량보다 근력이 먼저 (숫자표) ----------
def f04():
    return table_card("근육 '양'보다 '힘'이 먼저 빠집니다", "나이 들며 줄어드는 정도 (연구 숫자)",
        ["무엇이", "얼마나", "근거"],
        [("근육량", "30세 이후 10년마다 약 3~8%", "Volpi 등, 2004"),
         ("근력(힘)", "근육량보다 2~5배 빠르게 줄어듦", "Mitchell 등, 2012 정량 리뷰"),
         ("손힘(악력)", "5kg 낮을수록 사망 위험 16% 높음", "Leong 등, Lancet 2015"),
         ("근감소증 기준", "악력 남 28kg·여 18kg 미만 등", "AWGS 2019 (아시아 기준)")],
        "근거 등급·확인 상태는 지식 베이스 본문 표기와 같음 (2차 확인 항목 포함)",
        "kb1_04_strength_vs_mass.png", [0.22, 0.48, 0.30],
        note="그래서 '근육 크기'보다 '일어서는 힘'을 재고 키웁니다")


# ---------- 05 심폐 능력 감소가 빨라진다 ----------
def f05():
    im, d = canvas("숨차는 속도: 70대부터 빨라집니다", "10년마다 줄어드는 최대 산소 섭취량(VO2max) · 같은 사람을 따라간 연구", tag="자료")
    base = 760
    data = [("20~30대", 6, "3~6%"), ("70대 이후", 20, "20% 넘게")]
    for i, (a, v, lab) in enumerate(data):
        x = 330 + i * 520
        top = base - v * 24
        d.rounded_rectangle([x, top, x + 300, base], 18, fill=[LGREEN, RED][i])
        d.text((x + 150, top - 50), lab, font=F(BHS, 66), fill=INK, anchor="mm")
        d.text((x + 150, base + 44), a, font=F(PX, 40), fill=INK, anchor="mm")
    box(d, [1240, 330, 1560, 560], LGREEN, "보일러도\n약하게 틀 땐 괜찮다가\n세게 틀면 덜컹", F(PB, 30), r=20)
    footer(d, "근거: Fleg 등, Circulation 2005 (볼티모어 노화 종단 연구) · 단면 연구로는 10년에 약 10%")
    return save(im, "kb1_05_vo2max.png")


# ---------- 06 힘과 걸음이 말해 주는 것 ----------
def f06():
    im, d = canvas("손힘과 걸음 속도는 건강 신호", None, tag="자료")
    cards = [("악력(손힘)", "5kg 낮을수록", "사망 위험\n16% 높음", "17개국 139,691명, 평균 4년\nLeong 등, Lancet 2015"),
             ("걷는 속도", "초당 0.1m 빠를수록", "사망 위험\n약 12% 낮음", "65세 이상 34,485명, 6~21년\nStudenski 등, JAMA 2011")]
    for i, (h, c, big, src) in enumerate(cards):
        x = 100 + i * 720
        d.rounded_rectangle([x, 190, x + 680, 790], 30, fill="#FFFFFF", outline=GREEN, width=6)
        d.rounded_rectangle([x, 190, x + 680, 280], 30, fill=GREEN)
        d.rectangle([x, 250, x + 680, 280], fill=GREEN)
        d.text((x + 340, 235), h, font=F(BHS, 50), fill="#FFFFFF", anchor="mm")
        d.text((x + 340, 350), c, font=F(PX, 40), fill=INK, anchor="mm")
        d.multiline_text((x + 340, 500), big, font=F(BHS, 76), fill=RED, anchor="mm", align="center", spacing=8)
        d.multiline_text((x + 340, 700), src, font=F(PB, 26), fill=GRAY, anchor="mm", align="center", spacing=8)
    footer(d, "관찰 연구: '함께 나타난다'는 뜻. 힘을 키우면 위험이 준다는 것은 아직 확인 중 (Leong 2015 저자 의견)")
    return save(im, "kb1_06_grip_gait.png")


# ---------- 07 경운기와 스포츠카 (근섬유) ----------
def tractor(d, x, y, s=1.0, col=GREEN):
    d.rounded_rectangle([x, y + 60 * s, x + 190 * s, y + 150 * s], 14, fill=col)
    d.rectangle([x + 110 * s, y, x + 190 * s, y + 70 * s], fill=col)
    d.rectangle([x + 125 * s, y + 12 * s, x + 178 * s, y + 55 * s], fill="#CFE8F7")
    d.rectangle([x + 30 * s, y + 20 * s, x + 45 * s, y + 62 * s], fill=INK)
    d.ellipse([x + 105 * s, y + 95 * s, x + 225 * s, y + 215 * s], fill=INK)
    d.ellipse([x + 140 * s, y + 130 * s, x + 190 * s, y + 180 * s], fill=YELLOW)
    d.ellipse([x - 10 * s, y + 140 * s, x + 70 * s, y + 220 * s], fill=INK)
    d.ellipse([x + 15 * s, y + 165 * s, x + 45 * s, y + 195 * s], fill=YELLOW)


def sportscar(d, x, y, s=1.0, col=RED):
    d.polygon([(x, y + 120 * s), (x + 40 * s, y + 70 * s), (x + 150 * s, y + 40 * s), (x + 240 * s, y + 45 * s),
               (x + 300 * s, y + 85 * s), (x + 330 * s, y + 95 * s), (x + 330 * s, y + 135 * s), (x, y + 135 * s)], fill=col)
    d.polygon([(x + 120 * s, y + 70 * s), (x + 160 * s, y + 50 * s), (x + 235 * s, y + 52 * s), (x + 270 * s, y + 80 * s)], fill="#CFE8F7")
    for cx in (x + 70 * s, x + 255 * s):
        d.ellipse([cx - 36 * s, y + 100 * s, cx + 36 * s, y + 172 * s], fill=INK)
        d.ellipse([cx - 16 * s, y + 120 * s, cx + 16 * s, y + 152 * s], fill="#BBBBBB")


def f07():
    im, d = canvas("다리 근육엔 경운기와 스포츠카가 함께 삽니다", "근섬유 두 종류 (지근·속근)")
    cols = [(120, "1형 근섬유 · 지근 · 적근", "오래 버티는 근육", ["천천히, 오래", "유산소 · 걷기", "피로에 강함", "나이 들어도 비교적 유지"], "경운기 · 참치(붉은 살)"),
            (840, "2형 근섬유 · 속근 · 백근", "순간에 힘쓰는 근육", ["빠르게, 세게", "일어서기 · 헛디딜 때 버티기", "피로에 약함", "안 쓰면 먼저 줄어듦"], "스포츠카 · 넙치(흰 살)")]
    for i, (x, h, ez, pts, met) in enumerate(cols):
        d.rounded_rectangle([x, 190, x + 640, 790], 30, fill="#FFFFFF", outline=[GREEN, RED][i], width=6)
        d.text((x + 320, 230), h, font=F(PX, 34), fill=[GREEN, RED][i], anchor="mm")
        d.text((x + 320, 285), ez, font=F(BHS, 52), fill=INK, anchor="mm")
        if i == 0:
            tractor(d, x + 200, 330, 1.0)
        else:
            sportscar(d, x + 150, 340, 1.0)
        for k, p in enumerate(pts):
            d.text((x + 60, 600 + k * 44), "· " + p, font=F(PB, 32), fill=INK, anchor="lm")
        d.rounded_rectangle([x + 140, 545, x + 500, 585], 20, fill=[LGREEN, "#FDE2E2"][i])
        d.text((x + 320, 565), met, font=F(PX, 26), fill=INK, anchor="mm")
    box(d, [380, 800, 1220, 836], YELLOW, "걷기는 경운기만 돌립니다 → 스포츠카는 '빠르게 일어나기'로 깨우기", F(PX, 26), r=16)
    footer(d, "근거: 교안(근섬유 유형) · NSCA 노인 저항운동 입장문(Fragala 등 2019): 노화로 2형 섬유 위축, 근력·파워 훈련으로 늦춤")
    return save(im, "kb1_07_fiber_types.png")


# ---------- 08 밥과 반찬 ----------
def bowl(d, cx, top, r, fill, label, sub):
    # 밥 봉긋 + 그릇(아래 반원) + 굽
    d.ellipse([cx - r * 0.85, top, cx + r * 0.85, top + r * 0.8], fill="#FFFFFF", outline="#D8D0BC", width=4)
    d.pieslice([cx - r, top + r * 0.4 - r, cx + r, top + r * 0.4 + r], 0, 180, fill=fill)
    d.rectangle([cx - r * 0.35, top + r * 1.38, cx + r * 0.35, top + r * 1.5], fill=fill)
    d.text((cx, top + r * 0.85), label, font=F(BHS, int(r * 0.32)), fill="#FFFFFF", anchor="mm")
    d.text((cx, top + r * 1.5 + 36), sub, font=F(PB, 28), fill=INK, anchor="mm")


def f08():
    im, d = canvas("걷기는 밥, 근력과 균형 운동은 반찬", "넘어짐을 막으려면 반찬이 꼭 필요합니다")
    bowl(d, 420, 250, 210, GREEN, "걷기", "심장 · 폐 · 기분에 좋은 기본")
    bowl(d, 960, 340, 150, "#C8102E", "다리 힘", "의자 일어서기 · 뒤꿈치 들기")
    bowl(d, 1330, 340, 150, "#D98E04", "균형", "일자로 서기 · 한 발 서기")
    box(d, [110, 720, 760, 800], LGREEN, "걷기만 48주: 넘어짐이 줄지 않음\n(Easy Steps, 2015)", F(PX, 26), r=18)
    box(d, [800, 720, 1500, 800], YELLOW, "균형·기능 운동 포함: 넘어지는 횟수 23% 감소\n(Cochrane 고찰, 2019)", F(PX, 26), r=18)
    footer(d, "근거: Voukelatos 등, Age Ageing 2015 · Sherrington 등, Cochrane 2019 (CD012424) · WHO 2020")
    return save(im, "kb1_08_rice_side_dishes.png")


# ---------- 09 코어 (표) ----------
def f09():
    return table_card("코어는 '된장 항아리'입니다", "배·허리·골반을 감싼 근육 상자 (비유: 항아리)",
        ["항아리", "근육 이름", "쉬운 말"],
        [("뚜껑", "횡격막", "숨 쉬는 근육, 가슴과 배 사이 막"),
         ("옆벽과 앞벽", "배가로근(복횡근)", "배를 가로로 감싸는 천연 복대"),
         ("뒷벽", "뭇갈래근(다열근)", "척추 마디마디를 잡아 주는 근육"),
         ("바닥", "골반저근", "골반 밑을 받치는 그물 근육")],
        "교안(코어 원통) · Hodges·Richardson(복횡근) · 반론 Lederman 2010 · 해부 그림은 OpenStax 그림 사용",
        "kb1_09_core_jar.png", [0.22, 0.30, 0.48],
        note="준비 신호: 숨을 '후' 내쉬며 배꼽을 살짝 당기기 (숨 참지 않기)")


# ---------- 10 균형 센서 (표) ----------
def f10():
    return table_card("균형은 센서 세 개가 함께 잡습니다", "하나가 약해지면 나머지가 대신합니다",
        ["센서", "전문 용어", "비유", "생활 속 주의"],
        [("눈", "시각", "카메라", "어두우면 약해짐 → 밤 화장실에 불 켜기"),
         ("귀 속 평형 기관", "전정계", "물방울 수평계", "나이 들면 둔해짐 → 고개 빨리 돌리지 않기"),
         ("발바닥·관절 감각", "고유 수용 감각", "바퀴 센서", "두꺼운 실내화는 감각을 막음")],
        "교안(신경계 변화) · 눈 감고 균형 재기는 눈 센서를 빼는 검사 → 집에서 혼자 하지 않기 · 귀 그림은 OpenStax",
        "kb1_10_balance_sensors.png", [0.20, 0.18, 0.18, 0.44])


# ---------- 14 뼈는 눌러야 (표) ----------
def f14():
    return table_card("뼈는 '눌러 줘야' 단단해집니다", "운동별 뼈 자극",
        ["운동", "뼈 자극", "이유"],
        [("걷기·계단·가벼운 뛰기", "있음", "체중이 실리고 발이 땅을 누름"),
         ("근력 운동 (의자 일어서기 등)", "있음", "근육이 뼈를 당김"),
         ("수영", "거의 없음", "물에 떠서 눌리지 않음"),
         ("자전거", "거의 없음", "앉아서 해 체중이 덜 실림")],
        "근거: 호주왕립일반의학회(RACGP) 골다공증 지침 · MedlinePlus · ACSM 골다공증 운동 안내 (2차 확인)",
        "kb1_14_bone_loading.png", [0.38, 0.18, 0.44],
        note="수영·자전거는 심장·관절엔 좋지만 뼈 밀도엔 효과가 작음 · 골다공증이 있으면 충격 운동은 병원 상담 후")


# ---------- 15 준비·정리운동 (표) ----------
def f15():
    return table_card("천천히 시작, 천천히 끝내기", "운동 한 번의 순서 (비유: 자동차 예열과 후열)",
        ["순서", "시간", "무엇을", "왜"],
        [("준비운동", "5~15분", "제자리 걷기, 관절 돌리기", "심장·근육을 천천히 데움"),
         ("본운동", "정한 만큼", "근력·균형·걷기", "오늘의 운동 봉투"),
         ("정리운동", "5~15분", "천천히 걷기, 가벼운 스트레칭", "갑자기 멈추면 다리에 피가 고여\n머리가 핑 돌 수 있음")],
        "교안(준비·정리운동, 불충분한 정리운동 → 혈압 저하·어지럼·실신) · 짧은 영상 동작은 '천천히 시작·끝'으로 충분",
        "kb1_15_warmup_cooldown.png", [0.17, 0.15, 0.30, 0.38])


# ---------- 16 신경 가소성 (글 카드) ----------
def f16():
    im, d = canvas("뇌 속 길은 '쓰는 만큼' 넓어집니다", "신경 가소성: 자주 쓰는 신경 길은 넓어지고, 안 쓰는 길은 풀이 덮입니다", tag="자료")
    cards = [("1년 걷기 운동", "기억 담당 해마\n2% 커짐", "55~80세 120명 무작위 시험\nErickson 등, PNAS 2011"),
             ("WHO 2020 지침", "신체 활동은\n노인 인지 건강에 이로움", "세계보건기구 신체활동·\n좌식행동 지침")]
    for i, (h, big, src) in enumerate(cards):
        x = 100 + i * 720
        d.rounded_rectangle([x, 220, x + 680, 790], 30, fill="#FFFFFF", outline=GREEN, width=6)
        d.rounded_rectangle([x, 220, x + 680, 310], 30, fill=GREEN)
        d.rectangle([x, 280, x + 680, 310], fill=GREEN)
        d.text((x + 340, 265), h, font=F(BHS, 50), fill="#FFFFFF", anchor="mm")
        d.multiline_text((x + 340, 480), big, font=F(BHS, 58), fill=GREEN, anchor="mm", align="center", spacing=12)
        d.multiline_text((x + 340, 690), src, font=F(PB, 28), fill=GRAY, anchor="mm", align="center", spacing=8)
    footer(d, "교안(대뇌 겉질 활성 ↔ 생활 속 사용량, Nudo 1996) · Erickson 2011 · WHO 2020")
    return save(im, "kb1_16_neuroplasticity.png")


FIGS = {"01": f01, "02": f02, "03": f03, "04": f04, "05": f05, "06": f06, "07": f07, "08": f08, "09": f09,
        "10": f10, "14": f14, "15": f15, "16": f16}

if __name__ == "__main__":
    keys = sys.argv[1:] or list(FIGS)
    for k in keys:
        print(FIGS[k]())
