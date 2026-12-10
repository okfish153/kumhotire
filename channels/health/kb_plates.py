"""노인운동 지식 베이스 해설판 (전문 해부 그림 + 한국어 이름표).

원칙 (2026-12-10 사용자 지시): 근육·해부·신경 그림은 직접 그리지 않는다.
라이선스가 확인된 전문 그림(OpenStax 해부생리학 교과서 등)을 원본 그대로 왼쪽에 두고,
오른쪽에 영어 라벨 → 우리말 이름 · 쉬운 이름을 붙인다. 출처·라이선스는 아래 띠에 적는다.
원본 파일과 라이선스 목록: assets/expert/commons/CREDITS.md
출력: assets/expert/kb1/kb1_aNN_<이름>.png (1600x900)
"""
import os
import sys

from PIL import Image, ImageDraw

from kb_figures import BHS, CREAM, F, GRAY, GREEN, INK, PB, PS, PX, W, H, YELLOW, canvas

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "expert", "commons_ko")  # 한글 라벨판 (kb_label_ko.py)
OUT = os.path.join(HERE, "assets", "expert", "kb1")

OX = "그림: OpenStax, Anatomy and Physiology (Rice University) · {lic} · 그림 안 한국어 라벨과 오른쪽 이름표는 채널이 추가(변경)"


def plate(name, title, sub, src, crop, rows, lic="CC BY 4.0", note=None, credit=None):
    im, d = canvas(title, sub, tag="해부도")
    pic = Image.open(os.path.join(SRC, src)).convert("RGB")
    if crop:
        pic = pic.crop(crop)
    box_w, box_h = 900, 650
    pic.thumbnail((box_w, box_h), Image.LANCZOS)
    px = 50 + (box_w - pic.width) // 2
    py = 195 + (box_h - pic.height) // 2
    d.rounded_rectangle([40, 190, 40 + box_w + 20, 190 + box_h + 10], 20, fill="#FFFFFF")
    im.paste(pic, (px, py))
    # 이름표
    x0, y0 = 990, 195
    n = len(rows)
    bottom = 760 if note else 835
    rh = min(84, (bottom - y0) / n)
    small = rh < 76
    fk, fe, fz = (27, 19, 21) if small else (31, 21, 24)
    for i, (en, ko, easy) in enumerate(rows):
        y = y0 + i * rh
        cy = y + (18 if small else 24)
        d.ellipse([x0, cy - 17, x0 + 34, cy + 17], fill=GREEN)
        d.text((x0 + 17, cy), str(i + 1), font=F(PX, 20), fill="#FFFFFF", anchor="mm")
        d.text((x0 + 50, cy), ko, font=F(PX, fk), fill=INK, anchor="lm")
        if easy:
            kw = d.textlength(ko, font=F(PX, fk))
            d.text((x0 + 60 + kw, cy + 2), easy, font=F(PB, fz), fill=GREEN, anchor="lm")
        d.text((x0 + 50, cy + (30 if small else 34)), en, font=F(PS, fe), fill=GRAY, anchor="lm")
    if note:
        d.rounded_rectangle([x0, 770, 1560, 840], 18, fill=YELLOW)
        d.multiline_text(((x0 + 1560) / 2, 805), note, font=F(PX, 21), fill=INK, anchor="mm", align="center", spacing=6)
    d.rectangle([0, H - 56, W, H], fill=INK)
    d.text((W / 2, H - 28), credit or OX.format(lic=lic), font=F(PS, 22), fill="#DDDDDD", anchor="mm")
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    im.save(p)
    return p


def a01():
    return plate("kb1_a01_body_front.png", "온몸 근육 지도 (앞)", "일상 동작 하나 = 근육 하나로 기억하기",
                 "1105_Anterior_and_Posterior_Views_of_Muscles_ko.png", (0, 0, 1304, 1500),
                 [("Sternocleidomastoid", "목빗근", "목 앞 대각선"),
                  ("Pectoralis major", "큰가슴근", "가슴 근육"),
                  ("Deltoid", "어깨세모근", "어깨 뚜껑"),
                  ("Biceps brachii", "위팔두갈래근", "알통"),
                  ("Serratus anterior", "앞톱니근", "옆구리 톱니"),
                  ("Rectus abdominis", "배곧은근", "배 한가운데"),
                  ("Abdominal external oblique", "배바깥빗근", "옆구리 비스듬"),
                  ("Iliopsoas", "엉덩허리근", "다리 들어 올림"),
                  ("Rectus femoris · Vastus lateralis · medialis", "넙다리네갈래근", "허벅지 앞"),
                  ("Tibialis anterior", "앞정강근", "발끝 드는 근육"),
                  ])


def a02():
    return plate("kb1_a02_body_back.png", "온몸 근육 지도 (뒤)", "일어서기·걷기의 주인공은 몸 뒤쪽에 많습니다",
                 "1105_Anterior_and_Posterior_Views_of_Muscles_ko.png", (0, 1500, 1304, 3033),
                 [("Trapezius", "등세모근", "어깨·등 마름모"),
                  ("Levator scapulae", "어깨올림근", "어깨 으쓱"),
                  ("Triceps brachii", "위팔세갈래근", "팔 뒤쪽, 밀고 일어나기"),
                  ("Latissimus dorsi", "넓은등근", "등 날개"),
                  ("Gluteus medius", "중간볼기근", "골반 수평"),
                  ("Gluteus maximus", "큰볼기근", "엉덩이 큰 근육"),
                  ("Biceps femoris · Semitendinosus · Semimembranosus", "넙다리뒤근", "허벅지 뒤"),
                  ("Gastrocnemius", "장딴지근", "종아리 겉"),
                  ("Soleus", "가자미근", "종아리 속"),
                  ])


def a03():
    return plate("kb1_a03_hip_thigh.png", "엉덩이와 허벅지 근육", "의자에서 일어나기·계단 오르기의 엔진",
                 "1122_Gluteal_Muscles_that_Move_the_Femur_ko.png", None,
                 [("Gluteus maximus", "큰볼기근", "일어서기 담당"),
                  ("Gluteus medius", "중간볼기근", "한 발 설 때 골반 받침"),
                  ("Psoas major · Iliacus", "큰허리근 · 엉덩근", "합쳐서 엉덩허리근"),
                  ("Rectus femoris", "넙다리곧은근", "허벅지 앞 가운데"),
                  ("Vastus lateralis · medialis", "가쪽·안쪽넓은근", "허벅지 앞 바깥·안"),
                  ("Biceps femoris", "넙다리두갈래근", "허벅지 뒤 바깥"),
                  ("Semitendinosus · Semimembranosus", "반힘줄근 · 반막근", "허벅지 뒤 안쪽"),
                  ("Adductor group", "모음근 무리", "다리 모으기"),
                  ],
                 note="허벅지 앞 네 근육 = 넙다리네갈래근(대퇴사두근)\n허벅지 뒤 세 근육 = 넙다리뒤근(햄스트링)")


def a04():
    return plate("kb1_a04_lower_leg.png", "종아리와 정강이 근육", "문턱 넘기(앞)와 까치발(뒤)",
                 "1123_Muscles_of_the_Leg_that_Move_the_Foot_and_Toes_ko.png", None,
                 [("Tibialis anterior", "앞정강근", "발끝 드는 문지기"),
                  ("Fibularis longus", "긴종아리근", "발목 바깥 받침"),
                  ("Extensor digitorum longus", "긴발가락폄근", "발가락 들기"),
                  ("Gastrocnemius", "장딴지근", "종아리 겉, 까치발"),
                  ("Soleus", "가자미근", "종아리 속, 오래 서기"),
                  ("Calcaneal (Achilles) tendon", "발꿈치힘줄", "아킬레스힘줄"),
                  ("Calcaneus (heel)", "발꿈치뼈", "뒤꿈치"),
                  ],
                 note="왼쪽 = 오른쪽 다리 앞모습, 가운데·오른쪽 = 뒷모습\n앞정강근이 약하면 발끝이 끌려 문턱에 걸리기 쉬움")


def a05():
    return plate("kb1_a05_abdomen.png", "배를 감싸는 근육 (코어의 벽)", "된장 항아리 비유의 옆벽·앞벽과 뒷벽",
                 "1112_Muscles_of_the_Abdomen_ko.png", None,
                 [("Rectus abdominis", "배곧은근", "배 한가운데"),
                  ("External oblique", "배바깥빗근", "옆구리 겉"),
                  ("Internal oblique", "배속빗근", "옆구리 속"),
                  ("Transversus abdominis", "배가로근", "천연 복대"),
                  ("Quadratus lumborum", "허리네모근", "허리 옆 받침"),
                  ("Psoas major", "큰허리근", "허리에서 다리로"),
                  ("Iliacus", "엉덩근", "골반 안쪽"),
                  ],
                 note="위 = 배 앞·옆 (가운데 네모 안이 배가로근)\n아래 = 몸 안쪽에서 본 허리·골반 근육")


def a06():
    return plate("kb1_a06_pelvic_floor.png", "골반 바닥 근육 (코어의 바닥)", "위에서 내려다본 골반",
                 "1115_Muscles_of_the_Pelvic_Floor_ko.png", None,
                 [("Pelvic diaphragm", "골반가로막", "골반 밑 그물"),
                  ("Levator ani", "항문올림근", "바닥 근육의 큰 몫"),
                  ("Pubococcygeus", "두덩꼬리근", "앞쪽 줄"),
                  ("Iliococcygeus", "엉덩꼬리근", "옆쪽 줄"),
                  ("Sacrum", "엉치뼈", "골반 뒤 뼈"),
                  ],
                 note="숨을 내쉴 때 배·바닥 근육이 함께 조여지고,\n숨을 참으면 압력이 아래로 몰립니다 (숨 참지 않기)")


def a07():
    return plate("kb1_a07_ear.png", "귀의 구조: 균형 센서는 속귀에", "바깥귀 · 가운데귀 · 속귀",
                 "1404_The_Structures_of_the_Ear_ko.png", None,
                 [("External ear", "바깥귀", "소리 모으기"),
                  ("Tympanic membrane", "고막", ""),
                  ("Middle ear", "가운데귀", "작은 뼈 3개"),
                  ("Inner ear", "속귀", "듣기 + 균형"),
                  ("Vestibule", "안뜰(전정)", "기울기 감지"),
                  ("Vestibular nerve", "안뜰신경", "균형 신호 전달"),
                  ("Cochlea", "달팽이관", "소리 감지"),
                  ],
                 note="속귀의 안뜰과 반고리관이 기울기·회전을 느낍니다\n= 균형 센서 3개 중 '물방울 수평계'")


def a08():
    return plate("kb1_a08_muscle_fiber.png", "근육을 확대하면: 근섬유의 구조", "근육 → 근섬유 → 근원섬유 → 마디",
                 "1022_Muscle_Fibers_(small)_ko.png", None,
                 [("Muscle fiber", "근섬유", "근육 세포 하나"),
                  ("Myofibril", "근원섬유", "섬유 속 가는 줄"),
                  ("Sarcomere", "근육원섬유마디", "줄어드는 단위"),
                  ("Thin (actin) filament", "가는 잔섬유", "액틴"),
                  ("Thick (myosin) filament", "굵은 잔섬유", "미오신"),
                  ("Mitochondrion", "미토콘드리아", "에너지 공장"),
                  ("Sarcolemma", "근육세포막", ""),
                  ],
                 note="가는 줄과 굵은 줄이 미끄러져 겹치면 근육이 짧아짐\n(1형·2형 구분은 이 그림에 없음, 글 설명 참고)")


def a09():
    return plate("kb1_a09_motor_end_plate.png", "신경이 근육에 명령을 전하는 곳", "운동 단위의 끝: 신경근육이음부",
                 "1009_Motor_End_Plate_and_Innervation_ko.png", None,
                 [("Axon of motor neuron", "운동신경 축삭", "명령 전선"),
                  ("Myelin sheath", "말이집", "전선 피복"),
                  ("Neuromuscular junction", "신경근육이음부", "전선과 근육의 연결점"),
                  ("Motor end-plate", "운동종판", "근육 쪽 받는 판"),
                  ("ACh (acetylcholine)", "아세틸콜린", "신호 물질"),
                  ("Muscle fiber", "근섬유", "명령을 받는 근육 세포"),
                  ],
                 note="운동 단위 = 운동신경 하나 + 그 신경의 근섬유들\n나이 들면 운동신경 수가 줄어듦 (반장과 반원 비유)")


def a10():
    return plate("kb1_a10_spine.png", "척추: 네 개의 굽이", "옆에서 보면 S자, 이 굽이가 충격을 나눕니다",
                 "715_Vertebral_Column_ko.png", None,
                 [("7 Cervical vertebrae (C1–C7)", "목뼈 7개", "목 굽이"),
                  ("12 Thoracic vertebrae (T1–T12)", "등뼈 12개", "등 굽이"),
                  ("5 Lumbar vertebrae (L1–L5)", "허리뼈 5개", "허리 굽이"),
                  ("Sacrum · Coccyx", "엉치뼈 · 꼬리뼈", "골반 굽이"),
                  ("Intervertebral disc", "척추사이원반", "디스크, 뼈 사이 쿠션"),
                  ],
                 lic="CC BY 3.0",
                 note="골다공증으로 등뼈가 눌리면 등이 굽고\n키가 줄 수 있습니다 (2부에서 다룸)")


PLATES = {"01": a01, "02": a02, "03": a03, "04": a04, "05": a05, "06": a06, "07": a07, "08": a08, "09": a09, "10": a10}

if __name__ == "__main__":
    for k in (sys.argv[1:] or list(PLATES)):
        print(PLATES[k]())
