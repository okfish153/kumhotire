"""전문 해부 그림의 영어 라벨에 한글 이름을 바로 붙인다 (그림 안에서 바로 읽히게).

방법: 글자 인식(tesseract)으로 영어 라벨 위치를 찾고 → 아래 사전으로 우리말 이름을 찾고 →
영어 라벨 자리에 '우리말(굵게) + 영어(작게)'를 다시 쓴다. 그림(근육·뼈·선)은 건드리지 않는다.
사전에 없는 라벨은 화면에 '미번역'으로 출력하니 사전에 추가한다.
원본: assets/expert/commons/  → 결과: assets/expert/commons_ko/<이름>_ko.png
라이선스: CC BY는 고친 그림도 쓸 수 있다. 출처 줄에 '한국어 라벨 추가(변경)'을 꼭 적는다.
실행: python3 kb_label_ko.py [파일 이름 일부 ...]
필요: apt-get install tesseract-ocr, pip install pytesseract
"""
import json
import os
import re
import sys

import pytesseract
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "expert", "commons")
OUT = os.path.join(HERE, "assets", "expert", "commons_ko")
FONT_KO = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "fonts", "Pretendard-ExtraBold.ttf"))
FONT_EN = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "fonts", "Pretendard-SemiBold.ttf"))
KO_COLOR, EN_COLOR = (20, 81, 58), (110, 110, 110)

# 영어 라벨 → 우리말 (대한해부학회 우리말 용어 + 괄호에 쉬운 말/한자 이름)
KO = {
    # 가로막 (1113)
    "central tendon of diaphragm": "가로막 중심널힘줄", "sternum": "복장뼈",
    "vena cava passing through caval opening": "대정맥 (대정맥구멍 통과)",
    "esophagus passing through esophageal hiatus": "식도 (식도구멍 통과)",
    "aorta passing through aortic hiatus": "대동맥 (대동맥구멍 통과)",
    "diaphragm": "가로막 (횡격막)", "12th floating ribs": "열두째 갈비뼈 (뜬갈비뼈)",
    "left psoas major": "왼쪽 큰허리근", "left quadratus lumborum": "왼쪽 허리네모근",
    "diaphragm inferior view": "가로막 (아래에서 본 모습)",
    "vertebrae": "척추뼈",
    # 다리
    "tibialis anterior": "앞정강근", "tibialis posterior": "뒤정강근",
    "fibularis longus": "긴종아리근", "peroneus longus": "긴종아리근", "fibularis brevis": "짧은종아리근",
    "fibularis tertius": "셋째종아리근", "extensor digitorum longus": "긴발가락폄근",
    "extensor hallucis longus": "긴엄지폄근", "flexor digitorum longus": "긴발가락굽힘근",
    "flexor hallucis longus": "긴엄지굽힘근", "superior extensor retinaculum": "위폄근지지띠",
    "inferior extensor retinaculum": "아래폄근지지띠", "gastrocnemius lateral head": "장딴지근 (가쪽 갈래)",
    "gastrocnemius medial head": "장딴지근 (안쪽 갈래)", "gastrocnemius dissected": "장딴지근 (잘라 냄)",
    "gastrocnemius": "장딴지근", "plantaris": "장딴지빗근", "soleus": "가자미근", "soleus cut": "가자미근 (잘림)",
    "soleus and gastrocnemius": "가자미근과 장딴지근", "popliteus": "오금근",
    "calcaneal achilles tendon": "발꿈치힘줄 (아킬레스힘줄)", "calcaneus heel": "발꿈치뼈 (뒤꿈치)",
    "superficial muscles of the right lower leg anterior view": "오른쪽 종아리 얕은 근육 (앞모습)",
    "superficial muscles of the right lower leg posterior view": "오른쪽 종아리 얕은 근육 (뒷모습)",
    "deep muscles of the right lower leg posterior view": "오른쪽 종아리 깊은 근육 (뒷모습)",
    # 엉덩이·허벅지
    "quadratus lumborum": "허리네모근", "psoas major": "큰허리근", "iliacus": "엉덩근", "lliacus": "엉덩근",
    "iliopsoas": "엉덩허리근", "lliopsoas": "엉덩허리근", "pectineus": "두덩근", "crest of ilium": "엉덩뼈능선",
    "iliac crest": "엉덩뼈능선", "iliac crests": "엉덩뼈능선", "sacrum": "엉치뼈", "pubis": "두덩뼈",
    "adductor longus": "긴모음근", "adductor brevis": "짧은모음근", "adductor magnus": "큰모음근",
    "adductor group": "모음근 무리", "gracilis": "두덩정강근", "tensor fascia latae": "넙다리근막긴장근",
    "tensor fasciae latae": "넙다리근막긴장근", "rectus femoris": "넙다리곧은근", "sartorius": "넙다리빗근",
    "vastus medialis": "안쪽넓은근", "vastus lateralis": "가쪽넓은근",
    "quadriceps tendon or patellar tendon": "넙다리네갈래근힘줄", "patellar ligament": "무릎인대",
    "femur": "넙다리뼈", "gluteus medius cut": "중간볼기근 (잘림)", "gluteus medius dissected": "중간볼기근 (잘라 냄)",
    "gluteus medius": "중간볼기근", "gluteus minimus": "작은볼기근", "gluteus maximus cut": "큰볼기근 (잘림)",
    "gluteus maximus dissected": "큰볼기근 (잘라 냄)", "gluteus maximus": "큰볼기근", "piriformis": "궁둥구멍근",
    "obturator internis": "속폐쇄근", "obturator externus": "바깥폐쇄근", "superior gemellus": "위쌍둥이근",
    "inferior gemellus": "아래쌍둥이근", "gemellus muscles": "쌍둥이근", "quadratus femoris": "넙다리네모근",
    "biceps femoris": "넙다리두갈래근", "semimembranosus": "반막근", "semitendinosus": "반힘줄근",
    "superficial pelvic and thigh muscles of right leg anterior view": "오른쪽 골반·허벅지 얕은 근육 (앞모습)",
    "deep pelvic and thigh muscles of right leg anterior view": "오른쪽 골반·허벅지 깊은 근육 (앞모습)",
    "pelvic and thigh muscles of right leg posterior view": "오른쪽 골반·허벅지 근육 (뒷모습)",
    # 몸통·팔·머리 (온몸)
    "occipitofrontalis frontal belly": "뒤통수이마근 (이마힘살)", "occipitofrontalis occipital belly": "뒤통수이마근 (뒤통수힘살)",
    "epicranial aponeurosis": "머리덮개널힘줄", "sternocleidomastoid": "목빗근", "splenius capitis": "머리널판근",
    "levator scapulae": "어깨올림근", "trapezius": "등세모근", "rhomboids": "마름근", "deltoid": "어깨세모근",
    "supraspinatus": "가시위근", "infraspinatus": "가시아래근", "teres minor": "작은원근", "teres major": "큰원근",
    "pectoralis major": "큰가슴근", "pectoralis minor": "작은가슴근", "serratus anterior": "앞톱니근",
    "anterior serratus muscles": "앞톱니근", "serratus posterior inferior": "아래뒤톱니근",
    "latissimus dorsi": "넓은등근", "rectus abdominis": "배곧은근", "abdominal external oblique": "배바깥빗근",
    "external oblique": "배바깥빗근", "internal oblique": "배속빗근", "transversus abdominis": "배가로근",
    "biceps brachii": "위팔두갈래근", "biceps": "위팔두갈래근", "triceps brachii": "위팔세갈래근",
    "brachialis": "위팔근", "brachioradialis": "위팔노근", "pronator teres": "원엎침근",
    "flexor carpi radialis": "노쪽손목굽힘근", "flexor carpi ulnaris": "자쪽손목굽힘근",
    "extensor carpi radialis": "노쪽손목폄근", "extensor carpi ulnaris": "자쪽손목폄근",
    "extensor digitorum": "손가락폄근", "adductor longus abd": "긴모음근",
    "major muscles of the body right side superficial left side deep anterior view": "온몸의 주요 근육 (앞모습)\n오른쪽 = 얕은 근육, 왼쪽 = 깊은 근육",
    "major muscles of the body right side superficial left side deep posterior view": "온몸의 주요 근육 (뒷모습)\n오른쪽 = 얕은 근육, 왼쪽 = 깊은 근육",
    # 배
    "rectus sheath": "배곧은근집", "linea alba of the rectus sheath": "백색선", "aponeurosis of internal oblique": "배속빗근 널힘줄",
    "rectus abdominis enclosed within rectus sheath": "배곧은근 (배곧은근집 안)",
    "tendinous intersections between the anterior segments of the rectus abdominis": "나눔힘줄 (식스팩 마디선)",
    "ilia of hip bones": "엉덩뼈", "llia of hip bones": "엉덩뼈",
    "superficial and deep abdominal muscles anterior lateral view": "배의 얕은 근육과 깊은 근육 (앞옆모습)",
    "posterior abdominal muscles anterior view": "배 뒤쪽(허리) 근육 (앞에서 본 모습)",
    # 골반 바닥
    "pubic crest": "두덩뼈능선", "urethral canal": "요도", "vaginal canal females only": "질 (여성만)",
    "rectal canal": "곧창자(직장)", "pubococcygeus": "두덩꼬리근", "levator ani": "항문올림근",
    "iliococcygeus": "엉덩꼬리근", "lliococcygeus": "엉덩꼬리근",
    "pelvic diaphragm superior view": "골반가로막 (위에서 본 모습)",
    # 귀
    "stapes attached to oval window": "등자뼈 (안뜰창에 붙음)", "malleus": "망치뼈", "incus": "모루뼈",
    "vestibule": "안뜰 (균형)", "auricle": "귓바퀴", "vestibular nerve": "안뜰신경 (균형 신호)",
    "cochlear nerve": "달팽이신경 (소리 신호)", "round window": "달팽이창", "ear canal": "바깥귀길",
    "cochlea": "달팽이관 (소리)", "eustachian tube": "귀관 (유스타키오관)", "tympanic membrane": "고막",
    "tympanic cavity": "고실", "external ear": "바깥귀", "middle ear": "가운데귀", "inner ear": "속귀",
    # 근섬유
    "nucleus": "세포핵", "muscle fiber": "근섬유", "mitochondrion": "미토콘드리아 (에너지 공장)",
    "sarcolemma": "근육세포막", "light i band": "밝은 띠 (I띠)", "myofibril": "근원섬유", "dark a band": "어두운 띠 (A띠)",
    "sarcoplasmic reticulum": "근육세포질그물", "sarcomere": "근육원섬유마디", "thin actin filament": "가는 잔섬유 (액틴)",
    "thick myosin filament": "굵은 잔섬유 (미오신)", "h zone": "H띠", "z disc": "Z선", "i band": "I띠",
    "a band": "A띠", "m line": "M선",
    # 신경근육이음부
    "myelin sheath surrounding axon of motor neuron": "말이집 (운동신경 축삭을 감싼 피복)", "axon terminal": "축삭 끝",
    "synaptic end bulb at the neuromuscular junction": "시냅스 끝망울 (신경근육이음부)", "myofibril of muscle fiber": "근원섬유",
    "sarcoplasm": "근육세포질", "synaptic end bulb": "시냅스 끝망울", "synaptic vesicle containing ach": "시냅스 소포 (아세틸콜린 담음)",
    "nerve impulse action potential": "신경 신호 (활동전위)", "synaptic cleft": "시냅스 틈새", "motor end plate": "운동종판",
    "ach": "아세틸콜린", "synaptic vesicle": "시냅스 소포", "ach receptor": "아세틸콜린 수용체",
    "synaptic vesicle releases ach by exocytosis": "소포가 아세틸콜린을 내보냄",
    "binding of ach to its receptor opens the channel": "아세틸콜린이 붙으면 통로가 열림",
    # 척추
    "cervical vertebrae c1 c7 form cervical curve": "목뼈 7개 (C1~C7) = 목 굽이",
    "thoracic vertbrae t1 t12 form thoracic curve": "등뼈 12개 (T1~T12) = 등 굽이",
    "lumbar vertebrae l1 l5 form lumbar curve": "허리뼈 5개 (L1~L5) = 허리 굽이",
    "fused vertebrae of sacrum and coccyx form sacrococcygeal curve": "엉치뼈·꼬리뼈 = 골반 굽이",
    "intervertebral disc": "척추사이원반 (디스크)", "coccyx": "꼬리뼈",
    # 2부: 관절 종류 (909)
    "ball and socket joint hip joint": "(f) 절구관절 (엉덩관절)",
    "pivot joint between c1 and c2 vertebrae": "(a) 중쇠관절 (목뼈 1·2번 사이)",
    "hinge joint elbow": "(b) 경첩관절 (팔꿉관절)",
    "condyloid joint between radius and carpal bones of wrist": "(e) 타원관절 (손목)",
    "plane joint between tarsal bones": "(d) 평면관절 (발목뼈 사이)",
    "saddle joint between trapezium carpal bone and 1st metacarpal bone": "(c) 안장관절 (엄지손가락 뿌리)",
    # 2부: 몸의 움직임 II (손목·발목)
    "pronation radius rotates over ulna": "엎침",
    "supination radius and ulna are parallel": "뒤침",
    "dorsiflexion": "발등굽힘",
    "plantar flexion": "발바닥굽힘",
    "inversion": "안쪽번짐",
    "eversion": "가쪽번짐",
    "fig g": "(g) 엎침과 뒤침",
    "fig h": "(h) 발등굽힘과 발바닥굽힘",
    "fig i": "(i) 안쪽번짐과 가쪽번짐",
    # 2부: 몸의 움직임 I (굽힘·폄·벌림·모음·돌림)
    "flexion": "굽힘", "extension": "폄", "abduction": "벌림", "adduction": "모음",
    "circumduction": "휘돌림", "rotation": "돌림", "lateral rotation": "가쪽돌림", "medial rotation": "안쪽돌림",
    "fig a": "(a)(b) 어깨와 무릎의 굽힘과 폄",
    "fig c": "(c) 목의 굽힘과 폄",
    "fig d": "(d) 척주(등뼈 기둥)의 굽힘과 폄",
    "fig e": "(e) 어깨에서 팔의 벌림·모음·휘돌림",
    "fig f": "(f) 머리·목·다리의 돌림",
    # 3부: 나이와 뼈량 (615), 골다공증 척추 (722)
    "peak bone mass": "가장 많은 뼈량", "decreasing bone mass with age": "나이 들며 줄어드는 뼈량",
    "male": "남성", "female": "여성", "bone loss due to menopause": "폐경 뒤 빨라지는 뼈 손실",
    "bone growth": "뼈가 자라는 시기", "fig age": "나이 (세)",
    "normal vertebrae": "정상 척추뼈", "bone loss amplifies curvature": "약해져 굽은 척추",
}



EN_FIX = {"lliopsoas": "iliopsoas", "lliacus": "iliacus", "lliococcygeus": "iliococcygeus",
          "llia of hip bones": "ilia of hip bones", "light i band": "light I band", "i band": "I band",
          "dark a band": "dark A band", "a band": "A band", "m line": "M line", "z disc": "Z disc", "h zone": "H zone",
          "ach": "ACh", "ach receptor": "ACh receptor", "thoracic vertbrae t1 t12 form thoracic curve": "thoracic vertebrae T1-T12",
          "ball and socket joint hip joint": "ball-and-socket joint (hip)", "pivot joint between c1 and c2 vertebrae": "pivot joint (C1-C2)",
          "hinge joint elbow": "hinge joint (elbow)", "condyloid joint between radius and carpal bones of wrist": "condyloid joint (wrist)",
          "plane joint between tarsal bones": "plane joint (tarsal bones)",
          "saddle joint between trapezium carpal bone and 1st metacarpal bone": "saddle joint (thumb base)",
          "pronation radius rotates over ulna": "pronation", "supination radius and ulna are parallel": "supination",
          "fig g": "pronation and supination", "fig h": "dorsiflexion and plantar flexion", "fig i": "inversion and eversion",
          "fig a": "flexion and extension", "fig c": "neck", "fig d": "vertebral column", "fig e": "upper limb", "fig f": "rotation", "fig age": "age (years)",
          "bone loss amplifies curvature": "bone loss amplifies curvature"}


def norm(t):
    t = t.lower().replace("|", "i")
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


NKO = {norm(k): v for k, v in KO.items()}


def ocr_lines(im):
    s = 2
    g = im.convert("L")
    d = pytesseract.image_to_data(g.resize((g.width * s, g.height * s)), output_type=pytesseract.Output.DICT,
                                  config="--psm 11")
    words = []
    for i, t in enumerate(d["text"]):
        if float(d["conf"][i]) < 45 or not re.search(r"[A-Za-z]", t):
            continue
        if len(re.sub(r"[^A-Za-z]", "", t)) < 2 and t not in ("A", "I", "H", "M", "Z", "|"):
            continue
        words.append((t, d["left"][i] // s, d["top"][i] // s, d["width"][i] // s, d["height"][i] // s))
    words.sort(key=lambda w: (w[2], w[1]))
    lines = []
    for w in words:
        for ln in lines:
            p = ln[-1]
            if abs(w[2] - p[2]) < max(p[4], w[4]) * 0.7 and -2 <= w[1] - (p[1] + p[3]) < max(p[4], 12) * 1.4:
                ln.append(w)
                break
        else:
            lines.append([w])
    out = [[" ".join(w[0] for w in ln), min(w[1] for w in ln), min(w[2] for w in ln),
            max(w[1] + w[3] for w in ln), max(w[2] + w[4] for w in ln)] for ln in lines]
    # 같은 줄인데 둘로 갈라진 것 합치기
    out.sort(key=lambda o: o[1])
    merged = True
    while merged:
        merged = False
        for a in out:
            for c in out:
                h = max(a[4] - a[2], c[4] - c[2])
                if a is not c and abs(a[2] - c[2]) < h * 0.6 and -2 <= c[1] - a[3] < h * 1.2:
                    a[:] = [a[0] + " " + c[0], a[1], min(a[2], c[2]), c[3], max(a[4], c[4])]
                    out.remove(c)
                    merged = True
                    break
            if merged:
                break
    return sorted(out, key=lambda o: (o[2], o[1]))


def match(text):
    n = norm(text)
    if n in NKO:
        return n
    return None


def find_blocks(lines):
    """한 줄 또는 바로 아래 줄을 이어 붙여 사전에 있는 라벨을 찾는다 (긴 것 우선)."""
    used, found = set(), []
    for i, ln in enumerate(lines):
        if i in used:
            continue
        chain, best = [i], None
        for _ in range(6):
            b = lines[chain[-1]]
            text = " ".join(lines[j][0] for j in chain)
            if match(text):
                best = list(chain)
            h = b[4] - b[2]
            nxt = [j for j, m in enumerate(lines) if j not in used and j not in chain and -4 <= m[2] - b[4] < max(14, h * 1.0)
                   and (abs(m[1] - lines[chain[0]][1]) < 12 or abs(m[3] - lines[chain[0]][3]) < 12
                        or (m[1] >= lines[chain[0]][1] - 30 and m[3] <= max(lines[k][3] for k in chain) + 30))]
            if not nxt:
                break
            chain.append(min(nxt, key=lambda j: lines[j][2]))
        if best:
            for j in best:
                used.add(j)
            x0 = min(lines[j][1] for j in best); y0 = min(lines[j][2] for j in best)
            x1 = max(lines[j][3] for j in best); y1 = max(lines[j][4] for j in best)
            hs = [lines[j][4] - lines[j][2] for j in best]
            found.append(dict(key=match(" ".join(lines[j][0] for j in best)), box=[x0, y0, x1, y1],
                              n=len(best), lh=max(hs)))
    missed = [lines[i] for i in range(len(lines)) if i not in used and len(re.sub(r"[^A-Za-z]", "", lines[i][0])) >= 4]
    return found, missed


def dark(px, x, y):
    try:
        v = px[x, y]
    except IndexError:
        return False
    return (sum(v[:3]) / 3) < 110


def side_of_leader(im, box):
    x0, y0, x1, y1 = box
    px = im.load()
    cy0, cy1 = y0, y1
    right = any(dark(px, x, y) for x in range(min(im.width - 1, x1 + 3), min(im.width, x1 + 40)) for y in range(cy0, cy1, 2))
    left = any(dark(px, x, y) for x in range(max(0, x0 - 40), max(0, x0 - 3)) for y in range(cy0, cy1, 2))
    return "R" if right and not left else "L"


def label_image(fname, extra=()):
    im = Image.open(os.path.join(SRC, fname)).convert("RGB")
    lines = ocr_lines(im)
    blocks, missed = find_blocks(lines)
    for b in extra:  # 글자 인식이 놓친 라벨: (x0, y0, x1, y1, 영어 키)
        blocks = [o for o in blocks if o["box"][2] < b[0] or o["box"][0] > b[2] or o["box"][3] < b[1] or o["box"][1] > b[3]]
        blocks.append(dict(key=norm(b[4]), box=list(b[:4]), n=b[5] if len(b) > 5 else 1, lh=b[6] if len(b) > 6 else (b[3] - b[1])))
    d = ImageDraw.Draw(im)
    single = sorted(b["lh"] for b in blocks if b["n"] == 1) or [20]
    lh = single[len(single) // 2]
    fpx = max(12, int(lh / 0.72))
    plans = []
    for b in blocks:
        x0, y0, x1, y1 = b["box"]
        ko = NKO[b["key"]]
        caption = b["key"].startswith("fig ") or ("view" in b["key"] and len(b["key"]) > 25) or "major muscles" in b["key"] or b["key"].endswith("curve")
        align = "C" if caption else side_of_leader(im, b["box"])
        fk = ImageFont.truetype(FONT_KO, int(fpx * 0.92))
        fe = ImageFont.truetype(FONT_EN, max(10, int(fpx * 0.56)))
        en = EN_FIX.get(b["key"], re.sub(r"\s+", " ", b["key"]))
        limit = max((x1 - x0) * 1.25, fk.size * 6)
        if "\n" not in ko and d.textlength(ko, font=fk) > limit and " " in ko:
            parts, rows = ko.split(" "), [""]
            for wd in parts:
                t = (rows[-1] + " " + wd).strip()
                if d.textlength(t, font=fk) > limit and rows[-1]:
                    rows.append(wd)
                else:
                    rows[-1] = t
            ko = "\n".join(rows)
        plans.append(dict(b=b, ko=ko, en=en, align=align, fk=fk, fe=fe))
    # 그리기: 먼저 영어를 모두 지우고, 그다음 새 글자
    soft = fname in INPAINT
    for p in plans:
        x0, y0, x1, y1 = p["b"]["box"]
        pad = 40 if p["align"] == "C" else 3
        if soft:  # 색 바탕: 위아래 바탕색을 이어 메움 (흰 상자 대신)
            pxl = im.load()
            ya, yb = max(0, y0 - 6), min(im.height - 1, y1 + 6)
            xs = range(max(0, x0 - pad), min(im.width, x1 + pad + 1))
            ring = sorted([pxl[x, ya] for x in xs] + [pxl[x, yb] for x in xs], key=sum)
            med = ring[len(ring) * 3 // 4]  # 밝은 쪽 (축·선 회색을 피함)
            for x in xs:
                ca, cb = pxl[x, ya], pxl[x, yb]
                # 선·눈금·글자 조각을 집었으면 주변 가운데 색으로
                if abs(sum(ca) - sum(med)) / 3 > 40:
                    ca = med
                if abs(sum(cb) - sum(med)) / 3 > 40:
                    cb = med
                for y in range(ya + 1, yb + (1 if yb == im.height - 1 else 0)):  # 그림 끝줄까지
                    t = (y - ya) / (yb - ya)
                    pxl[x, y] = tuple(int(ca[i] * (1 - t) + cb[i] * t) for i in range(3))
        else:
            d.rectangle([x0 - pad, y0 - 3, x1 + pad, y1 + 3], fill="white")
    sw = {"stroke_width": 3, "stroke_fill": "white"} if soft else {}
    boxes = []
    for p in plans:
        x0, y0, x1, y1 = p["b"]["box"]
        ko_lines = p["ko"].split("\n")
        kh = p["fk"].size * 1.12
        total_ko = kh * len(ko_lines)
        cy = (y0 + y1) / 2
        avail = max(y1 - y0 + 6, kh * len(ko_lines))
        # 영어 작은 글자를 넣을 자리가 있는지 (위아래 다른 라벨과 겹치지 않게)
        others = []
        for q in plans:
            if q is p:
                continue
            qx0, qy0, qx1, qy1 = q["b"]["box"]
            qn = len(q["ko"].split("\n")) * q["fk"].size * 1.12
            qc = (qy0 + qy1) / 2
            others.append((qx0 - 10, min(qy0, qc - qn / 2), qx1 + 10, max(qy1, qc + qn / 2)))
        eh = p["fe"].size * 1.15
        top = cy - (total_ko + eh) / 2
        bot = cy + (total_ko + eh) / 2
        wk = max(d.textlength(t, font=p["fk"]) for t in ko_lines)
        we = d.textlength(p["en"], font=p["fe"]) if not p["align"] == "C" else 0
        width = max(wk, we)
        if p["align"] == "R":
            bx0, bx1 = x1 - width, x1
        elif p["align"] == "L":
            bx0, bx1 = x0, x0 + width
        else:
            bx0, bx1 = (x0 + x1) / 2 - width / 2, (x0 + x1) / 2 + width / 2
        clash = any(not (bx1 < o[0] - 2 or bx0 > o[2] + 2 or bot < o[1] - 2 or top > o[3] + 2) for o in others)
        show_en = p["align"] != "C" and not clash and p["b"]["key"] not in NO_EN and top > 0 and bot < im.height
        if not show_en:
            top = cy - total_ko / 2
        y = top
        for t in ko_lines:
            w = d.textlength(t, font=p["fk"])
            x = {"R": x1 - w, "L": x0, "C": (x0 + x1) / 2 - w / 2}[p["align"]]
            x = max(2, min(x, im.width - w - 2))
            d.text((x, y), t, font=p["fk"], fill=KO_COLOR, **sw)
            y += kh
        if show_en:
            en = p["en"][:1].upper() + p["en"][1:]
            en = re.sub(r"\bach\b", "ACh", en)
            room = (x1 - 2) if p["align"] == "R" else (im.width - x0 - 2)
            words, en_lines = en.split(), [""]
            for wd in words:
                t = (en_lines[-1] + " " + wd).strip()
                if d.textlength(t, font=p["fe"]) > room and en_lines[-1]:
                    en_lines.append(wd)
                else:
                    en_lines[-1] = t
            for t in en_lines:
                w = d.textlength(t, font=p["fe"])
                x = {"R": x1 - w, "L": x0, "C": (x0 + x1) / 2 - w / 2}[p["align"]]
                x = max(2, x)
                region = [int(x), int(y), int(min(im.width - 1, x + w)), int(min(im.height - 1, y + p["fe"].size))]
                pxl = im.load()
                hit = (not soft) and any(dark(pxl, xx, yy) for xx in range(region[0], region[2], 2) for yy in range(region[1], region[3], 2))
                if hit:
                    break
                d.text((x, y), t, font=p["fe"], fill=EN_COLOR, **({"stroke_width": 2, "stroke_fill": "white"} if soft else {}))
                y += eh
        boxes.append((p["b"]["key"], p["ko"]))
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, os.path.splitext(fname)[0] + "_ko.png")
    im.save(out)
    return out, boxes, missed


# 글자 인식이 놓친 라벨 (사람이 그림을 보고 위치를 적음): (x0, y0, x1, y1, 영어 키, 줄 수, 한 줄 높이)
EXTRA = {
    "1404_The_Structures_of_the_Ear.jpg": [(21, 654, 174, 689, "ear canal")],
    "1009_Motor_End_Plate_and_Innervation.jpg": [(179, 1164, 330, 1235, "motor end plate", 2, 35),
                                                 (1059, 1608, 1182, 1667, "synaptic vesicle", 2, 30),
                                                 (1058, 1506, 1122, 1540, "ach")],
    "1022_Muscle_Fibers_(small).jpg": [(9, 118, 57, 155, "light i band", 2, 18), (231, 624, 281, 638, "i band"),
                                       (520, 624, 570, 638, "i band")],
    "1115_Muscles_of_the_Pelvic_Floor.jpg": [(729, 1091, 836, 1125, "iliacus")],
    "715_Vertebral_Column.jpg": [(386, 86, 604, 132, "cervical vertebrae c1 c7 form cervical curve", 2, 16),
                                 (384, 187, 606, 233, "thoracic vertbrae t1 t12 form thoracic curve", 2, 16),
                                 (386, 296, 606, 342, "lumbar vertebrae l1 l5 form lumbar curve", 2, 16),
                                 (0, 277, 99, 313, "intervertebral disc", 2, 13),
                                 (388, 378, 598, 442, "fused vertebrae of sacrum and coccyx form sacrococcygeal curve", 3, 16)],
    "1122_Gluteal_Muscles_that_Move_the_Femur.jpg": [(108, 922, 172, 977, "iliac crest", 2, 22),
                                                     (398, 343, 496, 370, "gracilis")],
    "1105_Anterior_and_Posterior_Views_of_Muscles.jpg": [(951, 357, 1172, 389, "biceps brachii")],
    "909_Types_of_Synovial_Joints.jpg": [(740, 80, 975, 132, "ball and socket joint hip joint", 2, 22),
                                         (136, 326, 345, 406, "pivot joint between c1 and c2 vertebrae", 3, 22),
                                         (20, 807, 166, 860, "hinge joint elbow", 2, 22),
                                         (1025, 875, 1276, 955, "condyloid joint between radius and carpal bones of wrist", 3, 22),
                                         (940, 1231, 1206, 1283, "plane joint between tarsal bones", 2, 22),
                                         (190, 1328, 426, 1435, "saddle joint between trapezium carpal bone and 1st metacarpal bone", 4, 22)],
    "Body_Movements_II.jpg": [(10, 37, 106, 139, "pronation radius rotates over ulna", 4, 20),
                              (290, 29, 399, 131, "supination radius and ulna are parallel", 4, 20),
                              (20, 662, 390, 690, "fig g", 1, 22), (470, 662, 800, 690, "fig h", 1, 22),
                              (944, 662, 1190, 690, "fig i", 1, 22)],
    "Body_Movements_I.jpg": [(860, 800, 938, 822, "rotation"),
                             (1186, 1093, 1253, 1134, "lateral rotation", 2, 20),
                             (1186, 1213, 1253, 1254, "medial rotation", 2, 20),
                             (12, 664, 735, 690, "fig a", 1, 22), (835, 664, 1255, 708, "fig c", 1, 22),
                             (12, 1446, 312, 1512, "fig d", 1, 22), (362, 1446, 778, 1512, "fig e", 1, 22),
                             (835, 1446, 1245, 1472, "fig f", 1, 22)],
    "615_Age_and_Bone_Mass.jpg": [(270, 83, 434, 103, "peak bone mass"),
                                  (594, 83, 710, 157, "decreasing bone mass with age", 3, 22),
                                  (472, 163, 524, 183, "male"), (332, 215, 405, 236, "female"),
                                  (530, 337, 668, 385, "bone loss due to menopause", 2, 22),
                                  (160, 417, 232, 471, "bone growth", 2, 24),
                                  (396, 530, 536, 553, "fig age")],
    "722_Feature_Osteoprosis_of_Spine.jpg": [(112, 445, 203, 489, "normal vertebrae", 2, 22),
                                             (390, 445, 567, 494, "bone loss amplifies curvature", 2, 22)],
}

# 색 바탕 위 라벨: 흰 상자 대신 주변 색으로 메우고 글자에 흰 테두리
INPAINT = {"615_Age_and_Bone_Mass.jpg"}
NO_EN = {"female"}  # 작은 영어가 그림 위에 겹치는 라벨

# 세로로 누운 축 이름: (지울 칸 x0, y0, x1, y1, 한국어) → 90도 돌려 붙임
ROTATED = {
    "615_Age_and_Bone_Mass.jpg": [(2, 95, 52, 505, "뼈량 (몸 전체 뼈 칼슘 무게, g)")],
}


def put_rotated(path, fname):
    if fname not in ROTATED:
        return
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, text in ROTATED[fname]:
        d.rectangle([x0, y0, x1, y1], fill="white")
        f = ImageFont.truetype(FONT_KO, 18)
        w = int(d.textlength(text, font=f)) + 4
        tile = Image.new("RGB", (w, 26), "white")
        ImageDraw.Draw(tile).text((2, 2), text, font=f, fill=KO_COLOR)
        tile = tile.rotate(90, expand=True)
        im.paste(tile, (x0 + (x1 - x0 - tile.width) // 2, y0 + (y1 - y0 - tile.height) // 2))
    im.save(path)

if __name__ == "__main__":
    names = sorted(f for f in os.listdir(SRC) if f.lower().endswith((".jpg", ".png")))
    pick = sys.argv[1:]
    for f in names:
        if pick and not any(k in f for k in pick):
            continue
        out, boxes, missed = label_image(f, EXTRA.get(f, ()))
        put_rotated(out, f)
        print("==", out, f"라벨 {len(boxes)}개")
        for m in missed:
            print("   미번역:", m[0], m[1:])
