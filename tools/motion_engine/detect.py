"""영상 → MediaPipe 관절 (건강 채널 검사기의 motion_raw.json과 같은 모양).

  image: 프레임마다 33개 [x, y, z, 보임정도] (x·y 0~1)
  world: 프레임마다 33개 [x, y, z] (미터, 엉덩이 원점, y 아래 +)
여러 사람이 나오면 pick으로 고른다: "largest"(가장 큰 사람, 기본) / "center"(화면 가운데)
"""
from __future__ import annotations

import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np

MODELS = {
    "full": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task",
    "heavy": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task",
}
CACHE = Path(os.environ.get("MOTION_MODEL_DIR", Path.home() / ".cache/motion"))


def model_path(kind: str = "full") -> Path:
    p = CACHE / f"pose_landmarker_{kind}.task"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f"자세 모델({kind}) 내려받는 중 → {p}")
        urllib.request.urlretrieve(MODELS[kind], p)
    return p


def _choose(res, w, h, pick, prev_center):
    if not res.pose_landmarks:
        return None
    best, score = None, -1e18
    for k, lm in enumerate(res.pose_landmarks):
        xs = np.array([p.x for p in lm]) * w
        ys = np.array([p.y for p in lm]) * h
        size = (xs.max() - xs.min()) * (ys.max() - ys.min())
        c = np.array([xs.mean(), ys.mean()])
        if pick == "center":
            s = -np.linalg.norm(c - [w / 2, h / 2])
        else:
            s = size
        if prev_center is not None:          # 직전 프레임 사람과 가까울수록 우선 (사람 바뀜 방지)
            s -= np.linalg.norm(c - prev_center) * (size ** 0.5) * 0.02
        if s > score:
            best, score = k, s
    return best


def detect(video: str | Path, model: str = "full", max_people: int = 1, pick: str = "largest",
           max_frames: int | None = None) -> dict:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"영상을 열 수 없습니다: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    opts = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path(model))),
        running_mode=vision.RunningMode.VIDEO, num_poses=max_people,
        min_pose_detection_confidence=0.5, min_pose_presence_confidence=0.5, min_tracking_confidence=0.5)
    image_seq, world_seq, prev_c = [], [], None
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok or (max_frames and i >= max_frames):
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                      int(round(i * 1000.0 / fps)))
            k = _choose(res, w, h, pick, prev_c)
            if k is None:
                image_seq.append(None)
                world_seq.append(None)
            else:
                p, q = res.pose_landmarks[k], res.pose_world_landmarks[k]
                image_seq.append([[l.x, l.y, l.z, (l.visibility or 0.0)] for l in p])
                world_seq.append([[l.x, l.y, l.z] for l in q])
                prev_c = np.array([np.mean([l.x for l in p]) * w, np.mean([l.y for l in p]) * h])
            i += 1
    cap.release()
    return dict(source=Path(video).name, fps=fps, width=w, height=h, frames=len(image_seq),
                image=image_seq, world=world_seq, model=model)
