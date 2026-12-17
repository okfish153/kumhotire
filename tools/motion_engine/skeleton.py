"""표준 뼈대: 모든 입력(MediaPipe·CMU 모션캡처·이후 다른 모델)을 이 관절로 맞춘다.

좌표계 (표준 3D 동작, motion3d/1):
  - 단위 미터, 오른손 좌표계, **Y 위**, 바닥 = y 0
  - 처음 카메라 기준: x 오른쪽, z 카메라 쪽(+), 카메라는 -z를 바라봄 (OpenGL 카메라와 같음)
  - 관절 이름의 l/r은 **인물 기준** 왼쪽/오른쪽
"""
import numpy as np

JOINTS = [
    "pelvis", "spine", "chest", "neck", "head", "head_top", "nose",
    "l_shoulder", "l_elbow", "l_wrist", "l_hand",
    "r_shoulder", "r_elbow", "r_wrist", "r_hand",
    "l_hip", "l_knee", "l_ankle", "l_heel", "l_toe",
    "r_hip", "r_knee", "r_ankle", "r_heel", "r_toe",
]
J = {n: i for i, n in enumerate(JOINTS)}

# 부모 관계 (BVH 계층과 같음). head_top·nose·heel은 끝점(End Site 성격)
PARENT = {
    "pelvis": None, "spine": "pelvis", "chest": "spine", "neck": "chest", "head": "neck",
    "head_top": "head", "nose": "head",
    "l_shoulder": "chest", "l_elbow": "l_shoulder", "l_wrist": "l_elbow", "l_hand": "l_wrist",
    "r_shoulder": "chest", "r_elbow": "r_shoulder", "r_wrist": "r_elbow", "r_hand": "r_wrist",
    "l_hip": "pelvis", "l_knee": "l_hip", "l_ankle": "l_knee", "l_heel": "l_ankle", "l_toe": "l_ankle",
    "r_hip": "pelvis", "r_knee": "r_hip", "r_ankle": "r_knee", "r_heel": "r_ankle", "r_toe": "r_ankle",
}

# 평가에 쓰는 공통 관절 (입력마다 정의가 거의 같은 것만)
EVAL_JOINTS = ["l_shoulder", "l_elbow", "l_wrist", "r_shoulder", "r_elbow", "r_wrist",
               "l_hip", "l_knee", "l_ankle", "r_hip", "r_knee", "r_ankle"]

# 관절 굽힘 각도 (세 점 사이 각, 펴짐 = 0°)
FLEX = {
    "l_knee": ("l_hip", "l_knee", "l_ankle"), "r_knee": ("r_hip", "r_knee", "r_ankle"),
    "l_elbow": ("l_shoulder", "l_elbow", "l_wrist"), "r_elbow": ("r_shoulder", "r_elbow", "r_wrist"),
    "l_hip": ("chest", "l_hip", "l_knee"), "r_hip": ("chest", "r_hip", "r_knee"),
    "l_shoulder": ("l_hip", "l_shoulder", "l_elbow"), "r_shoulder": ("r_hip", "r_shoulder", "r_elbow"),
}


def flex_angles(P: np.ndarray) -> dict:
    """P (N,J,3) → {관절: (N,) 굽힘 각도(도)}"""
    out = {}
    for k, (a, b, c) in FLEX.items():
        u = P[:, J[a]] - P[:, J[b]]
        v = P[:, J[c]] - P[:, J[b]]
        cos = np.sum(u * v, -1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9)
        out[k] = 180.0 - np.degrees(np.arccos(np.clip(cos, -1, 1)))
    return out
