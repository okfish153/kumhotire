"""학습: CMU 3D를 무작위 카메라로 비춰 2D를 만들고(소음·거울·속도 증강) 3D를 맞히게 한다.

python3 -m motion_engine.lift.train <cmu_train.npz> <출력.pt> [--steps 6000]
"""
from __future__ import annotations

import argparse
import math
import time

import numpy as np
import torch

from ..skeleton import J
from .model import FLIP, IN_IDX, Lifter

T_WIN = 121


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def look_at(cam, target, roll=0.0):
    """월드(Y 위) → OpenCV 카메라(x 오른쪽, y 아래, z 앞) 회전 R (행 = 카메라 축)."""
    z = target - cam
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 1, 0])
    x /= np.linalg.norm(x) + 1e-9
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ R
    return R


class Sampler:
    def __init__(self, npz, val_frac=0.05, seed=0):
        d = np.load(npz)
        P, lens, names = d["P"], d["lens"], d["names"]
        offs = np.concatenate([[0], np.cumsum(lens)])
        subj = np.array([n.split("_")[0] for n in names])
        rng = np.random.default_rng(seed)
        us = np.unique(subj)
        val_s = set(rng.choice(us, max(1, int(len(us) * val_frac)), replace=False))
        self.train = [P[offs[i]:offs[i + 1]] for i in range(len(lens)) if subj[i] not in val_s]
        self.val = [P[offs[i]:offs[i + 1]] for i in range(len(lens)) if subj[i] in val_s]
        self.rng = np.random.default_rng(seed + 1)
        print(f"학습 {len(self.train)}개 · 검증 {len(self.val)}개 (검증 피험자 {sorted(val_s)})")

    def window(self, seqs, rng):
        w = np.array([len(s) for s in seqs], float)
        s = seqs[rng.choice(len(seqs), p=w / w.sum())]
        speed = rng.uniform(0.75, 1.3)
        span = (T_WIN - 1) * speed
        if len(s) - 1 < span:
            speed = (len(s) - 1) / (T_WIN - 1)
            span = len(s) - 1
        t0 = rng.uniform(0, len(s) - 1 - span)
        t = t0 + np.arange(T_WIN) * speed
        i0 = np.floor(t).astype(int)
        i1 = np.minimum(i0 + 1, len(s) - 1)
        a = (t - i0)[:, None, None]
        return s[i0] * (1 - a) + s[i1] * a

    def sample(self, B, val=False, noise=True):
        rng = self.rng if not val else np.random.default_rng(123)
        seqs = self.val if val else self.train
        X = np.zeros((B, T_WIN, len(IN_IDX), 2), np.float32)
        Y = np.zeros((B, T_WIN, 25, 3), np.float32)
        D = np.zeros((B, T_WIN), np.float32)
        for b in range(B):
            P = self.window(seqs, rng).astype(np.float64)
            if rng.random() < 0.5:                       # 거울
                P = P[:, FLIP] * [-1, 1, 1]
            pel = (P[:, J["l_hip"]] + P[:, J["r_hip"]]) / 2
            target = pel.mean(0)
            yaw = rng.uniform(0, 2 * math.pi)
            dist = rng.uniform(2.5, 7.0)
            hcam = rng.uniform(0.4, 2.0)
            cam = target + rot_y(yaw) @ np.array([0, 0, dist])
            cam[1] = hcam
            tgt = target + np.array([0, rng.uniform(-0.3, 0.2), 0])
            R = look_at(cam, tgt, rng.normal(0, 0.04))
            Pc = (P - cam) @ R.T                          # 카메라 좌표
            if Pc[..., 2].min() < 0.5:
                Pc[..., 2] += 0.5 - Pc[..., 2].min()
            rays = Pc[..., :2] / Pc[..., 2:3]
            hip = (rays[:, J["l_hip"]] + rays[:, J["r_hip"]]) / 2
            sh = (rays[:, J["l_shoulder"]] + rays[:, J["r_shoulder"]]) / 2
            s2 = np.linalg.norm(sh - hip, axis=-1).mean() + 1e-6
            x = (rays[:, IN_IDX] - hip[:, None]) / s2
            if noise:
                x = x + rng.normal(0, 0.025, x.shape) + rng.normal(0, 0.04, (1, len(IN_IDX), 2))
                m = rng.random(x.shape[:2]) < 0.02          # 가끔 크게 튐
                x[m] += rng.normal(0, 0.25, (m.sum(), 2))
            hip3 = (Pc[:, J["l_hip"]] + Pc[:, J["r_hip"]]) / 2
            sh3 = (Pc[:, J["l_shoulder"]] + Pc[:, J["r_shoulder"]]) / 2
            s3 = np.linalg.norm(sh3 - hip3, axis=-1).mean()
            X[b] = x
            Y[b] = (Pc - hip3[:, None]) / s3
            D[b] = hip3[:, 2] * s2 / s3
        return torch.from_numpy(X), torch.from_numpy(Y), torch.from_numpy(D)


def train(npz, out, steps=6000, B=48, lr=1e-3, threads=4, init=None):
    torch.set_num_threads(threads)
    torch.manual_seed(0)
    S = Sampler(npz)
    net = Lifter()
    if init:                                    # 이어서 학습 (자료를 늘렸을 때). 없는 층(깊이 머리)은 새로
        print(net.load_state_dict(torch.load(init, map_location="cpu", weights_only=True)["state"], strict=False))
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=0.05)
    Xv, Yv, Dv = S.sample(256, val=True)
    t0 = time.time()
    for it in range(1, steps + 1):
        net.train()
        X, Y, D = S.sample(B)
        P, Dp = net(X)
        loss = (P - Y).norm(dim=-1).mean() + 0.5 * ((P[:, 1:] - P[:, :-1]) - (Y[:, 1:] - Y[:, :-1])).norm(dim=-1).mean()
        loss = loss + 2.0 * (Dp - D).abs().mean() + 2.0 * ((Dp[:, 1:] - Dp[:, :-1]) - (D[:, 1:] - D[:, :-1])).abs().mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
        if it % 250 == 0 or it == steps:
            net.eval()
            with torch.no_grad():
                Pv, Dpv = net(Xv)
                v = (Pv - Yv).norm(dim=-1).mean().item()
                dv = ((Dpv - Dv).abs() / Dv).mean().item()
            print(f"{it:5d} 손실 {loss.item():.4f} 검증 {v:.4f} (몸통 길이 단위 ≈ {v * 50:.1f}cm) 깊이 {dv * 100:.1f}% {time.time() - t0:.0f}s", flush=True)
            torch.save({"cfg": net.cfg, "state": net.state_dict()}, out)
    return net


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("npz")
    ap.add_argument("out")
    ap.add_argument("--steps", type=int, default=6000)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--init")
    a = ap.parse_args()
    train(a.npz, a.out, a.steps, lr=a.lr, init=a.init)
