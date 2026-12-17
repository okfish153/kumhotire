"""카메라 움직임(팬·틸트·회전·줌) 추정과 보정.

배경 특징점(사람 영역 제외)을 프레임마다 따라가 '첫 프레임 기준 카메라 회전 R_t와 초점거리 f_t'를 구한다.
사람의 관절을 이 회전으로 되돌리면 카메라가 움직인 영상에서도 몸의 실제 이동만 남는다.
(카메라가 통째로 걸어가며 찍는 경우의 평행 이동은 이 모델 밖: 그런 영상은 meta에 경고)
"""
from __future__ import annotations

import cv2
import numpy as np


def intrinsics(w: int, h: int, hfov_deg: float = 66.0) -> np.ndarray:
    """초점거리 추정: 휴대폰 기본 렌즈 가로 화각 약 66° (16:9 동영상)."""
    f = (w / 2) / np.tan(np.radians(hfov_deg) / 2)
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])


def _person_mask(shape, pts: np.ndarray | None, pad=0.2) -> np.ndarray:
    m = np.full(shape[:2], 255, np.uint8)
    if pts is None:
        return m
    ok = np.all(np.isfinite(pts), 1)
    if not ok.any():
        return m
    p = pts[ok]
    x0, y0 = p.min(0)
    x1, y1 = p.max(0)
    dx, dy = (x1 - x0) * pad + 20, (y1 - y0) * pad + 40
    cv2.rectangle(m, (int(x0 - dx), int(y0 - dy * 1.5)), (int(x1 + dx), int(y1 + dy)), 0, -1)
    return m


def track_camera(video: str, person_px: np.ndarray | None = None, hfov_deg: float = 66.0,
                 max_frames: int | None = None) -> dict:
    """영상 → {"R": (N,3,3) 첫 프레임 기준 회전, "f": (N,) 초점거리, "K0", "quality": (N,)}

    person_px: (N,33,2) 관절 픽셀 좌표 (사람 영역을 배경에서 빼는 데 씀)
    """
    cap = cv2.VideoCapture(str(video))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    K0 = intrinsics(w, h, hfov_deg)
    f0 = K0[0, 0]
    H_acc = np.eye(3)               # 프레임 t → 프레임 0 (이미지 좌표)
    Hs, quality = [np.eye(3)], [1.0]
    ok, prev = cap.read()
    if not ok:
        raise RuntimeError(f"영상을 열 수 없습니다: {video}")
    prev_g = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
    i = 1
    while True:
        ok, frame = cap.read()
        if not ok or (max_frames and i >= max_frames):
            break
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mask = _person_mask(g.shape, None if person_px is None or i - 1 >= len(person_px) else person_px[i - 1])
        p0 = cv2.goodFeaturesToTrack(prev_g, 400, 0.01, 8, mask=mask)
        A = None
        q = 0.0
        if p0 is not None and len(p0) >= 12:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, p0, None, winSize=(21, 21), maxLevel=3)
            good = st.ravel() == 1
            if good.sum() >= 10:
                A, inl = cv2.estimateAffinePartial2D(p1[good], p0[good], method=cv2.RANSAC,
                                                     ransacReprojThreshold=2.0)
                q = float(inl.sum()) / len(p0) if inl is not None else 0.0
        step = np.eye(3)
        if A is not None:
            step[:2] = A            # 프레임 i → 프레임 i-1
        H_acc = H_acc @ step
        Hs.append(H_acc.copy())
        quality.append(q)
        prev_g = g
        i += 1
    cap.release()

    # 각 프레임의 회전·줌: 배경 격자점을 프레임 0으로 옮긴 뒤 방향 벡터끼리 Kabsch
    gx, gy = np.meshgrid(np.linspace(0.1, 0.9, 7) * w, np.linspace(0.1, 0.9, 5) * h)
    grid = np.stack([gx.ravel(), gy.ravel(), np.ones(gx.size)], 1)
    Rs, fs = [], []
    for H in Hs:
        s = np.sqrt(abs(np.linalg.det(H[:2, :2])))     # 줌 배율 (t → 0)
        f_t = f0 / max(s, 1e-6)
        x0 = (H @ grid.T).T
        x0 = x0[:, :2] / x0[:, 2:3]
        bt = np.stack([(grid[:, 0] - w / 2) / f_t, (grid[:, 1] - h / 2) / f_t, np.ones(len(grid))], 1)
        b0 = np.stack([(x0[:, 0] - w / 2) / f0, (x0[:, 1] - h / 2) / f0, np.ones(len(grid))], 1)
        bt /= np.linalg.norm(bt, axis=1, keepdims=True)
        b0 /= np.linalg.norm(b0, axis=1, keepdims=True)
        M = b0.T @ bt
        U, _, Vt = np.linalg.svd(M)
        D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
        Rs.append(U @ D @ Vt)                            # b0 ≈ R b_t
        fs.append(f_t)
    return {"R": np.array(Rs), "f": np.array(fs), "K0": K0, "quality": np.array(quality),
            "size": (w, h)}


def rotation_angles(R: np.ndarray) -> tuple[float, float, float]:
    """회전행렬 → (팬, 틸트, 롤) 도. 보고서용."""
    yaw = np.degrees(np.arctan2(R[0, 2], R[2, 2]))
    pitch = np.degrees(np.arcsin(-np.clip(R[1, 2], -1, 1)))
    roll = np.degrees(np.arctan2(R[1, 0], R[1, 1]))
    return float(yaw), float(pitch), float(roll)
