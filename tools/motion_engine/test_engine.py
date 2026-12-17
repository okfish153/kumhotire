"""엔진 시험 (잡음 없는 기하 시험 + 형식 왕복).

실행: cd tools && python3 -m motion_engine.test_engine [CMU asf amc]
CMU 파일이 없으면 내장 합성 걷기로 시험한다.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np

from .bvh import TREE, read_bvh, write_bvh
from .camera import intrinsics
from .evaluate import compare
from .motion3d import Motion3D, foot_contacts
from .project import project
from .skeleton import J, JOINTS
from .sources import from_cmu, from_mediapipe

MP_OF = {0: "nose", 11: "l_shoulder", 12: "r_shoulder", 13: "l_elbow", 14: "r_elbow", 15: "l_wrist",
         16: "r_wrist", 17: "l_hand", 18: "r_hand", 19: "l_hand", 20: "r_hand", 21: "l_hand", 22: "r_hand",
         23: "l_hip", 24: "r_hip", 25: "l_knee", 26: "r_knee", 27: "l_ankle", 28: "r_ankle",
         29: "l_heel", 30: "r_heel", 31: "l_toe", 32: "r_toe"}


def synthetic_walk(n=90, fps=30.0) -> Motion3D:
    """간단한 합성 걷기 (CMU 없을 때). 왼쪽=+X, 위=+Y, 앞=+Z로 걸음."""
    P = np.zeros((n, len(JOINTS), 3))
    for i in range(n):
        t = i / fps
        ph = 2 * np.pi * t
        z = 1.1 * t
        pel = np.array([0, 0.95 + 0.02 * np.cos(2 * ph), z])
        P[i, J["pelvis"]] = pel
        P[i, J["spine"]] = pel + [0, 0.12, 0]
        P[i, J["chest"]] = pel + [0, 0.3, 0.01]
        P[i, J["neck"]] = pel + [0, 0.5, 0.02]
        P[i, J["head"]] = pel + [0, 0.62, 0.03]
        P[i, J["head_top"]] = pel + [0, 0.78, 0.03]
        P[i, J["nose"]] = pel + [0, 0.66, 0.13]
        for s, sg in (("l", 1), ("r", -1)):
            sw = np.sin(ph) * sg
            sh = pel + [0.18 * sg, 0.46, 0.02]
            P[i, J[f"{s}_shoulder"]] = sh
            el = sh + [0.02 * sg, -0.28 * np.cos(0.4 * sw), -0.28 * np.sin(0.4 * sw)]
            P[i, J[f"{s}_elbow"]] = el
            P[i, J[f"{s}_wrist"]] = el + [0, -0.25 * np.cos(0.4 * sw + 0.3), -0.25 * np.sin(0.4 * sw + 0.3) + 0.05]
            P[i, J[f"{s}_hand"]] = P[i, J[f"{s}_wrist"]] + [0, -0.08, 0.01]
            hp = pel + [0.09 * sg, -0.05, 0]
            P[i, J[f"{s}_hip"]] = hp
            a = 0.45 * np.sin(ph) * -sg
            kn = hp + [0, -0.42 * np.cos(a), 0.42 * np.sin(a)]
            P[i, J[f"{s}_knee"]] = kn
            b = a - 0.5 * max(0, np.sin(ph + 1.2) * -sg)
            an = kn + [0, -0.42 * np.cos(b), 0.42 * np.sin(b)]
            P[i, J[f"{s}_ankle"]] = an
            P[i, J[f"{s}_heel"]] = an + [0, -0.06, -0.05]
            P[i, J[f"{s}_toe"]] = an + [0, -0.07, 0.15]
    P[:, :, 1] -= P[:, :, 1].min()
    mo = Motion3D(fps, P, meta={"source": "synthetic walk"})
    mo.contacts = foot_contacts(P, fps)
    return mo


def fake_mediapipe(mo: Motion3D, yaw_deg=30.0, dist=4.5, size=(960, 540), cam_height=1.1) -> dict:
    """정답 3D를 가상 카메라로 정확히 찍은 것처럼 MediaPipe 결과(raw 형식)를 만든다."""
    w, h = size
    K = intrinsics(w, h)
    center = mo.P[:, J["pelvis"]].mean(0)
    left = np.median(mo.joint("l_hip") - mo.joint("r_hip"), 0)
    fwd = np.cross(left, [0, 1.0, 0])
    fwd /= np.linalg.norm(fwd)
    side = np.cross([0, 1.0, 0], fwd)
    yaw = np.radians(yaw_deg)
    cam = center + (fwd * np.cos(yaw) + side * np.sin(yaw)) * dist
    cam[1] = cam_height
    zc = center - cam
    zc /= np.linalg.norm(zc)                       # OpenCV z = 앞
    xc = np.cross(zc, [0, 1.0, 0])                 # 오른쪽 (y 위 × ... )
    xc /= np.linalg.norm(xc)
    yc = np.cross(zc, xc)                          # 아래
    Rcw = np.stack([xc, yc, zc])                   # 세계 → 카메라
    image, world = [], []
    for i in range(mo.n):
        Pw = mo.P[i]
        Pc = (Pw - cam) @ Rcw.T
        uv = (K @ Pc.T).T
        uv = uv[:, :2] / uv[:, 2:3]
        hip_c = (Pc[J["l_hip"]] + Pc[J["r_hip"]]) / 2
        img33 = np.zeros((33, 4))
        wld33 = np.zeros((33, 3))
        for k in range(33):
            name = MP_OF.get(k, "nose" if k <= 10 else "head")
            if k in (7, 8):   # 귀: 머리 좌우
                lv = (Pc[J["l_shoulder"]] - Pc[J["r_shoulder"]])
                lv /= np.linalg.norm(lv)
                p = Pc[J["head"]] + lv * 0.07 * (1 if k == 7 else -1)
            else:
                p = Pc[J[name]]
            q = K @ p
            img33[k] = [q[0] / q[2] / w, q[1] / q[2] / h, 0.0, 0.99]
            wld33[k] = p - hip_c
        image.append(img33.tolist())
        world.append(wld33.tolist())
    return {"source": "fake", "fps": mo.fps, "width": w, "height": h, "frames": mo.n,
            "image": image, "world": world}


def main():
    if len(sys.argv) >= 3:
        gt = from_cmu(sys.argv[1], sys.argv[2]).resample(30)
    else:
        gt = synthetic_walk()
    with tempfile.TemporaryDirectory() as d:
        # 1. 형식 저장·불러오기
        p = gt.save(Path(d) / "m.json")
        back = Motion3D.load(p)
        assert np.allclose(back.P, gt.P, atol=1e-3)
        print("1. motion3d 저장·불러오기: 통과")
        # 2. BVH 왕복
        bp = write_bvh(gt, Path(d) / "m.bvh")
        pos, fps = read_bvh(bp)
        errs = [np.linalg.norm(pos[j] - gt.P[:, J[j]], axis=-1).mean() for j, _, _ in TREE]
        err = float(np.mean(errs) * 100)
        assert err < 2.5, f"BVH 왕복 오차 {err:.2f}cm"
        print(f"2. BVH 왕복: 통과 (평균 {err:.2f}cm)")
    # 3. 잡음 없는 영상 관절 → 3D 복원 (화면 좌표 + 3D 모양 → 이동 경로·중력·바닥)
    for yaw in (0, 30, 80):
        est = from_mediapipe(fake_mediapipe(gt, yaw), lifter=False)
        r = compare(gt, est)
        assert r["mpjpe_global_cm"] < 3.0 and r["flex_rmse_mean_deg"] < 3.0, (yaw, r)
        print(f"3. 3D 복원 (카메라 {yaw}°): 통과 (전체 {r['mpjpe_global_cm']:.2f}cm, "
              f"경로 {r['root_cm']:.2f}cm, 굽힘 {r['flex_rmse_mean_deg']:.2f}°, 크기 {r['scale']:.3f})")
    # 4. 어느 방향으로든 다시 보기: 결과가 화면 안, 줄임 비율 0~1.2
    for yaw in (0, 35, 90, 180):
        c = project(gt, yaw)
        a = np.array(c["image_px"])
        assert a[..., 0].min() > -5 and a[..., 0].max() < c["width"] + 5
        assert a[..., 1].min() > -5 and a[..., 1].max() < c["height"] + 5
        st = np.concatenate([np.asarray(v) for v in c["bone_stretch"].values()])
        assert st.min() >= 0 and st.max() <= 1.2
    print("4. 다른 방향 투영 (0·35·90·180°): 통과")
    # 5. 학습 모델(2D만 보고 3D): 잡음 없는 2D에서 몸 모양·경로가 맞는지
    from . import lift as LF
    if LF.available():
        for yaw in (0, 30, 80, 150):
            r = compare(gt, from_mediapipe(fake_mediapipe(gt, yaw)))
            assert r["mpjpe_global_cm"] < 12.0 and r["flex_rmse_mean_deg"] < 20.0, (yaw, r)  # 합성 걷기는 실제 동작이 아니라 느슨하게 (정확도는 bench)
            print(f"5. 학습 모델 (카메라 {yaw}°): 통과 (전체 {r['mpjpe_global_cm']:.2f}cm, 자세 {r['pa_mpjpe_cm']:.2f}cm, "
                  f"경로 {r['root_cm']:.2f}cm, 굽힘 {r['flex_rmse_mean_deg']:.2f}°)")
    else:
        print("5. 학습 모델: 건너뜀 (torch 또는 lift/lifter.pt 없음)")
    print("모두 통과")


if __name__ == "__main__":
    main()
