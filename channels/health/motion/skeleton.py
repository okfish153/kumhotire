"""인체 뼈대 정의와 해부학 기준값.

MediaPipe Pose의 관절 33개를 뼈(segment)와 관절(joint)로 묶고,
관절마다 해부학적 움직임 범위(ROM)를 붙인다.

ROM 출처: 노인운동 KB 2부 13-1 (docs/expert/kb_part2_sarcopenia_pain_assessment.md, 교안 값).
엉덩관절 굽힘은 KB 근거 보강에 적힌 대로 기준마다 100~120°로 달라서 120°를 쓴다
(무릎을 굽힌 채 앉았다 일어나기에서는 100°를 쉽게 넘기 때문).
"""

from __future__ import annotations

import numpy as np

# MediaPipe Pose 관절 번호
NOSE = 0
L_EAR, R_EAR = 7, 8
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28
L_HEEL, R_HEEL = 29, 30
L_TOE, R_TOE = 31, 32  # MediaPipe 이름은 FOOT_INDEX
N_LANDMARKS = 33

NAMES_KO = {
    L_SHOULDER: "왼어깨", R_SHOULDER: "오른어깨", L_ELBOW: "왼팔꿈치", R_ELBOW: "오른팔꿈치",
    L_WRIST: "왼손목", R_WRIST: "오른손목", L_HIP: "왼엉덩이", R_HIP: "오른엉덩이",
    L_KNEE: "왼무릎", R_KNEE: "오른무릎", L_ANKLE: "왼발목", R_ANKLE: "오른발목",
    L_HEEL: "왼뒤꿈치", R_HEEL: "오른뒤꿈치", L_TOE: "왼발끝", R_TOE: "오른발끝",
}

# 좌우를 맞바꿀 때 쓰는 짝 (MediaPipe 순서)
LR_PAIRS = [(1, 4), (2, 5), (3, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16),
            (17, 18), (19, 20), (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32)]
LEG_PAIRS = [(23, 24), (25, 26), (27, 28), (29, 30), (31, 32)]

# 뼈: (이름, 부모 관절, 자식 관절). 길이가 변하지 않아야 한다.
# 순서가 중요하다: 몸통에서 바깥쪽으로 (길이 보정 때 부모부터 고친다)
BONES = [
    ("왼몸통", L_HIP, L_SHOULDER), ("오른몸통", R_HIP, R_SHOULDER),
    ("왼위팔", L_SHOULDER, L_ELBOW), ("오른위팔", R_SHOULDER, R_ELBOW),
    ("왼아래팔", L_ELBOW, L_WRIST), ("오른아래팔", R_ELBOW, R_WRIST),
    ("왼허벅지", L_HIP, L_KNEE), ("오른허벅지", R_HIP, R_KNEE),
    ("왼정강이", L_KNEE, L_ANKLE), ("오른정강이", R_KNEE, R_ANKLE),
    ("왼발뒤", L_ANKLE, L_HEEL), ("오른발뒤", R_ANKLE, R_HEEL),
    ("왼발", L_ANKLE, L_TOE), ("오른발", R_ANKLE, R_TOE),
]
# 길이 보정에서 몸통은 고정 기준으로 쓰고 고치지 않는다 (엉덩이·어깨가 뿌리)
LIMB_BONES = BONES[2:]

# 관절 각도 정의와 범위
# kind: hinge = 한 방향으로만 굽는 경첩관절, ball = 사방으로 도는 절구관절
# min/max: 해부학 범위(도). 굽힘을 양수로 잰다.
JOINTS = {
    "왼무릎 굽힘":   dict(kind="hinge", side="L", pts=(L_HIP, L_KNEE, L_ANKLE), min=0, max=150),
    "오른무릎 굽힘": dict(kind="hinge", side="R", pts=(R_HIP, R_KNEE, R_ANKLE), min=0, max=150),
    "왼팔꿈치 굽힘":   dict(kind="hinge", side="L", pts=(L_SHOULDER, L_ELBOW, L_WRIST), min=0, max=150),
    "오른팔꿈치 굽힘": dict(kind="hinge", side="R", pts=(R_SHOULDER, R_ELBOW, R_WRIST), min=0, max=150),
    "왼엉덩관절 굽힘":   dict(kind="ball", side="L", pts=(L_SHOULDER, L_HIP, L_KNEE), min=-30, max=120),
    "오른엉덩관절 굽힘": dict(kind="ball", side="R", pts=(R_SHOULDER, R_HIP, R_KNEE), min=-30, max=120),
    "왼어깨 올림":   dict(kind="ball", side="L", pts=(L_HIP, L_SHOULDER, L_ELBOW), min=0, max=180),
    "오른어깨 올림": dict(kind="ball", side="R", pts=(R_HIP, R_SHOULDER, R_ELBOW), min=0, max=180),
    "왼발목 발등굽힘":   dict(kind="hinge", side="L", pts=(L_KNEE, L_ANKLE, L_TOE), min=-50, max=20),
    "오른발목 발등굽힘": dict(kind="hinge", side="R", pts=(R_KNEE, R_ANKLE, R_TOE), min=-50, max=20),
}

# 영상 추정 오차를 감안한 여유 (도). 범위 + WARN 넘으면 주의, + ERROR 넘으면 인식 오류로 본다.
ROM_WARN_MARGIN = 10.0
ROM_ERROR_MARGIN = 25.0
# 발목은 MediaPipe 발 관절이 흔들려서 여유를 더 준다
ANKLE_EXTRA_MARGIN = 15.0

# 몸의 부위별 무게 비율과 무게중심 위치 (Winter, Biomechanics and Motor Control of Human Movement 표 근사)
# (이름, 시작점 목록, 끝점 목록, 무게 비율, 시작점에서 무게중심까지 비율)
SEGMENT_MASS = [
    ("머리", [L_EAR, R_EAR], [L_EAR, R_EAR], 0.081, 0.0),
    ("몸통", [L_SHOULDER, R_SHOULDER], [L_HIP, R_HIP], 0.497, 0.5),
    ("왼위팔", [L_SHOULDER], [L_ELBOW], 0.028, 0.436), ("오른위팔", [R_SHOULDER], [R_ELBOW], 0.028, 0.436),
    ("왼아래팔", [L_ELBOW], [L_WRIST], 0.022, 0.682), ("오른아래팔", [R_ELBOW], [R_WRIST], 0.022, 0.682),
    ("왼허벅지", [L_HIP], [L_KNEE], 0.100, 0.433), ("오른허벅지", [R_HIP], [R_KNEE], 0.100, 0.433),
    ("왼정강이", [L_KNEE], [L_ANKLE], 0.0465, 0.433), ("오른정강이", [R_KNEE], [R_ANKLE], 0.0465, 0.433),
    ("왼발", [L_HEEL], [L_TOE], 0.0145, 0.5), ("오른발", [R_HEEL], [R_TOE], 0.0145, 0.5),
]

# 그림용 연결선
DRAW_EDGES = [
    (L_SHOULDER, R_SHOULDER), (L_HIP, R_HIP),
    (L_SHOULDER, L_HIP), (R_SHOULDER, R_HIP),
    (L_SHOULDER, L_ELBOW), (L_ELBOW, L_WRIST), (R_SHOULDER, R_ELBOW), (R_ELBOW, R_WRIST),
    (L_HIP, L_KNEE), (L_KNEE, L_ANKLE), (R_HIP, R_KNEE), (R_KNEE, R_ANKLE),
    (L_ANKLE, L_HEEL), (L_HEEL, L_TOE), (L_ANKLE, L_TOE),
    (R_ANKLE, R_HEEL), (R_HEEL, R_TOE), (R_ANKLE, R_TOE),
]


def mid(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a + b) / 2.0


def angle_between(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """두 벡터 사이 각도(도). 마지막 축이 좌표. NaN은 그대로 전달."""
    nu = np.linalg.norm(u, axis=-1)
    nv = np.linalg.norm(v, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        c = np.sum(u * v, axis=-1) / (nu * nv)
    return np.degrees(np.arccos(np.clip(c, -1.0, 1.0)))


def joint_angles(world: np.ndarray) -> dict[str, np.ndarray]:
    """world (N,33,3) → 관절 이름별 굽힘 각도 (N,) 도.

    무릎·팔꿈치: 다 펴면 0, 굽힐수록 커짐 (180 - 세 점 사이 각)
    엉덩관절: 몸통과 허벅지가 일직선이면 0, 앞으로 굽힐수록 커짐
    어깨: 팔을 몸통 옆에 내리면 0, 머리 위로 들면 180
    발목: 정강이와 발이 직각이면 0, 발끝을 몸 쪽으로 당기면 양수(발등굽힘)
    """
    out: dict[str, np.ndarray] = {}
    for name, j in JOINTS.items():
        a, b, c = (world[:, i] for i in j["pts"])
        inner = angle_between(a - b, c - b)
        if "발목" in name:
            out[name] = 90.0 - inner
        elif "어깨" in name:
            out[name] = inner
        elif "엉덩관절" in name:
            flex = 180.0 - inner
            # 허벅지가 몸통 뒤로 가면(폄) 음수: 허벅지 방향이 몸 앞쪽(발끝 방향)과 반대인지로 판정
            out[name] = flex
        else:
            out[name] = 180.0 - inner
    return out


def body_height_px(img_px: np.ndarray) -> float:
    """영상 속 사람 키(픽셀) 대략값: 코~발 거리의 상위 분위수."""
    head = img_px[:, NOSE, 1]
    feet = np.nanmax(img_px[:, [L_HEEL, R_HEEL, L_TOE, R_TOE], 1], axis=1)
    h = feet - head
    h = h[np.isfinite(h)]
    return float(np.percentile(h, 90)) * 1.1 if h.size else float("nan")
