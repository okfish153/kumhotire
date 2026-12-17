"""시간 합성곱 들어올리기 모델: 2D 관절 시퀀스 → 3D 관절 시퀀스 (같은 길이, 앞뒤 프레임을 보고 깊이를 정함)."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..skeleton import JOINTS, J

# 입력: MediaPipe에서 바로 보이는 20점 (몸통 중간·머리 끝 같은 만든 점은 넣지 않음)
INPUT = ["nose", "head", "l_shoulder", "l_elbow", "l_wrist", "l_hand", "r_shoulder", "r_elbow", "r_wrist", "r_hand",
         "l_hip", "l_knee", "l_ankle", "l_heel", "l_toe", "r_hip", "r_knee", "r_ankle", "r_heel", "r_toe"]
IN_IDX = [J[k] for k in INPUT]
# 좌우 바꾸기 (거울 증강)
FLIP = [J[n.replace("l_", "#").replace("r_", "l_").replace("#", "r_")] for n in JOINTS]


class Block(nn.Module):
    def __init__(self, ch, dil, drop):
        super().__init__()
        self.c1 = nn.Conv1d(ch, ch, 3, dilation=dil, padding=dil, padding_mode="replicate")
        self.c2 = nn.Conv1d(ch, ch, 1)
        self.n1, self.n2 = nn.BatchNorm1d(ch), nn.BatchNorm1d(ch)
        self.d = nn.Dropout(drop)

    def forward(self, x):
        y = self.d(torch.relu(self.n1(self.c1(x))))
        y = self.d(torch.relu(self.n2(self.c2(y))))
        return x + y


class Lifter(nn.Module):
    def __init__(self, ch=256, dils=(1, 3, 9, 27), drop=0.15, traj=True):
        super().__init__()
        self.cfg = dict(ch=ch, dils=list(dils), drop=drop, traj=traj)
        self.traj = traj
        self.inp = nn.Conv1d(len(INPUT) * 2, ch, 3, padding=1, padding_mode="replicate")
        self.n0 = nn.BatchNorm1d(ch)
        self.blocks = nn.ModuleList([Block(ch, d, drop) for d in dils])
        self.out = nn.Conv1d(ch, len(JOINTS) * 3, 1)
        if traj:   # 엉덩이 깊이 비율 r = Z·s2d/s3d (1 근처, 앉고 서며 바뀌는 앞뒤 거리)
            self.depth = nn.Conv1d(ch, 1, 1)

    def forward(self, x):            # x (B,T,20,2) → (B,T,25,3)
        B, T = x.shape[:2]
        h = torch.relu(self.n0(self.inp(x.reshape(B, T, -1).transpose(1, 2))))
        for b in self.blocks:
            h = b(h)
        y = self.out(h).transpose(1, 2).reshape(B, T, len(JOINTS), 3)
        if self.traj:
            return y, 1.0 + self.depth(h)[:, 0]
        return y


def normalize_2d(rays: np.ndarray):
    """rays (T,25,2) 정규화 카메라 좌표(x/z, y/z) → 엉덩이 가운데 기준, 몸통 길이로 나눔. (입력, 크기)"""
    hip = (rays[:, J["l_hip"]] + rays[:, J["r_hip"]]) / 2
    sh = (rays[:, J["l_shoulder"]] + rays[:, J["r_shoulder"]]) / 2
    s = np.linalg.norm(sh - hip, axis=-1).mean() + 1e-6
    return (rays[:, IN_IDX] - hip[:, None]) / s, s
