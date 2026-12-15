"""영상 → 프레임별 관절 좌표 (MediaPipe Pose Landmarker).

결과 motion_raw.json:
  fps, width, height, frames
  image: 프레임마다 33개 [x, y, z, 보임정도]  (x·y는 0~1 화면 비율, 사람이 안 잡히면 null)
  world: 프레임마다 33개 [x, y, z]            (미터, 엉덩이 가운데가 원점, y는 아래쪽이 +)

사용:
  python3 -m motion.extract 영상.mp4 출력폴더 [--model 경로]
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_full/float16/latest/pose_landmarker_full.task")
DEFAULT_MODEL = Path(os.environ.get("POSE_MODEL", Path.home() / ".cache/motion/pose_landmarker_full.task"))


def ensure_model(path: Path = DEFAULT_MODEL) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"자세 모델 내려받는 중 → {path}")
        urllib.request.urlretrieve(MODEL_URL, path)
    return path


def extract(video: str | Path, model: Path | None = None, max_frames: int | None = None) -> dict:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    model = ensure_model(model or DEFAULT_MODEL)
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"영상을 열 수 없습니다: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    opts = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    image_seq, world_seq = [], []
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok or (max_frames and i >= max_frames):
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                      int(round(i * 1000.0 / fps)))
            if res.pose_landmarks:
                p = res.pose_landmarks[0]
                q = res.pose_world_landmarks[0]
                image_seq.append([[l.x, l.y, l.z, (l.visibility or 0.0)] for l in p])
                world_seq.append([[l.x, l.y, l.z] for l in q])
            else:
                image_seq.append(None)
                world_seq.append(None)
            i += 1
    cap.release()
    return dict(source=str(Path(video).name), fps=fps, width=w, height=h,
                frames=len(image_seq), image=image_seq, world=world_seq)


def to_arrays(m: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """motion dict → (image (N,33,3), vis (N,33), world (N,33,3)). 빈 프레임은 NaN."""
    n = m["frames"]
    img = np.full((n, 33, 3), np.nan)
    vis = np.zeros((n, 33))
    world = np.full((n, 33, 3), np.nan)
    for i in range(n):
        if m["image"][i] is not None:
            a = np.asarray(m["image"][i], dtype=float)
            img[i] = a[:, :3]
            vis[i] = a[:, 3]
        if m["world"][i] is not None:
            world[i] = np.asarray(m["world"][i], dtype=float)
    return img, vis, world


def main() -> None:
    ap = argparse.ArgumentParser(description="영상에서 관절 좌표 뽑기")
    ap.add_argument("video")
    ap.add_argument("out_dir")
    ap.add_argument("--model", type=Path, default=None)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    m = extract(a.video, a.model)
    (out / "motion_raw.json").write_text(json.dumps(m), encoding="utf-8")
    found = sum(x is not None for x in m["image"])
    print(f"{m['frames']}프레임 중 {found}프레임에서 사람을 찾음 → {out / 'motion_raw.json'}")


if __name__ == "__main__":
    main()
