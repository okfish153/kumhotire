"""영상 → 프레임별 표정 수치 (MediaPipe Face Landmarker blendshape 52종, 로컬·무료).

몸 전체가 나오는 영상은 얼굴이 작아서 그대로는 잘 안 잡힌다. 그래서 관절 좌표
(motion_clean.json 또는 motion_raw.json)의 코·어깨 위치로 얼굴 주변을 잘라 키운 뒤 넣는다.
옆모습처럼 얼굴이 안 잡히는 프레임은 null이고, 그리는 쪽(cutout.py)이 직전 표정을 유지한다.

같은 영상(sha256)은 다시 분석하지 않는다: 출력 폴더의 face.json이 같은 영상이면 그대로 쓴다.

결과 face.json:
  source, sha256, fps, frames, step
  face: 프레임마다 {blendshape 이름: 0~1} 또는 null   (step마다 분석, 나머지는 가까운 값)

사용:
  python3 -m motion.face 영상.mp4 출력폴더 [--clean 출력폴더/motion_clean.json] [--step 2]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np

from . import skeleton as S

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/latest/face_landmarker.task")
DEFAULT_MODEL = Path(os.environ.get("FACE_MODEL", Path.home() / ".cache/motion/face_landmarker.task"))


def ensure_model(path: Path = DEFAULT_MODEL) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"표정 모델 내려받는 중 → {path}")
        urllib.request.urlretrieve(MODEL_URL, path)
    return path


def file_sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pose_px(motion: dict | None, i: int) -> np.ndarray | None:
    """i번째 프레임 관절의 화면 픽셀 좌표 (33,2). motion_clean(image_px) 또는 motion_raw(image) 모두 받음."""
    if not motion:
        return None
    if "image_px" in motion:
        p = motion["image_px"][i] if i < len(motion["image_px"]) else None
        if p is None:
            return None
        a = np.array([[np.nan if v is None else v for v in q[:2]] for q in p], dtype=float)
        return a
    p = motion["image"][i] if i < len(motion["image"]) else None
    if p is None:
        return None
    a = np.asarray(p, dtype=float)[:, :2]
    return a * [motion["width"], motion["height"]]


def face_crop(rgb: np.ndarray, px: np.ndarray | None) -> np.ndarray | None:
    """코를 가운데로 어깨너비의 1.3배 정사각형을 잘라 256px 이상으로 키움. 관절이 없으면 전체 화면."""
    h, w = rgb.shape[:2]
    if px is None:
        return rgb
    nose, ls, rs = px[S.NOSE], px[S.L_SHOULDER], px[S.R_SHOULDER]
    if not np.all(np.isfinite([*nose, *ls, *rs])):
        return None
    side = int(max(abs(ls[0] - rs[0]) * 1.3, 0.08 * max(w, h), 96))
    x0, y0 = max(int(nose[0]) - side // 2, 0), max(int(nose[1]) - side // 2, 0)
    crop = rgb[y0:min(y0 + side, h), x0:min(x0 + side, w)]
    if crop.size == 0:
        return None
    if crop.shape[0] < 256:
        s = 256 / crop.shape[0]
        crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    return np.ascontiguousarray(crop)


def extract_faces(video: str | Path, motion: dict | None = None, step: int = 2,
                  model: Path | None = None) -> dict:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    model = ensure_model(model or DEFAULT_MODEL)
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"영상을 열 수 없습니다: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(model)),
                                        running_mode=vision.RunningMode.IMAGE, num_faces=1,
                                        output_face_blendshapes=True)
    faces: list[dict | None] = []
    last = None
    with vision.FaceLandmarker.create_from_options(opts) as lm:
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if i % step == 0:
                last = None
                crop = face_crop(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), _pose_px(motion, i))
                if crop is not None:
                    res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop))
                    if res.face_blendshapes:
                        last = {c.category_name: round(c.score, 3)
                                for c in res.face_blendshapes[0] if c.category_name != "_neutral"}
            faces.append(last)
            i += 1
    cap.release()
    return dict(source=Path(video).name, sha256=file_sha256(video), fps=fps, frames=len(faces),
                step=step, face=faces)


def run(video: Path, out: Path, clean: Path | None = None, step: int = 2, force: bool = False) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / "face.json"
    if path.exists() and not force:
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("sha256") == file_sha256(video):
            print(f"이미 분석한 영상 → {path}")
            return path
    motion = None
    for cand in ([clean] if clean else []) + [out / "motion_clean.json", out / "motion_raw.json"]:
        if cand and Path(cand).exists():
            motion = json.loads(Path(cand).read_text(encoding="utf-8"))
            break
    m = extract_faces(video, motion, step)
    path.write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    found = sum(f is not None for f in m["face"])
    print(f"{m['frames']}프레임 중 {found}프레임에서 표정을 읽음 → {path}")
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description="영상에서 표정 수치 뽑기")
    ap.add_argument("video", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--clean", type=Path, help="얼굴 자르기에 쓸 motion_clean.json (없으면 출력 폴더에서 찾음)")
    ap.add_argument("--step", type=int, default=2, help="몇 프레임마다 분석할지 (기본 2)")
    ap.add_argument("--force", action="store_true", help="이미 분석했어도 다시")
    a = ap.parse_args()
    run(a.video, a.out_dir, a.clean, a.step, a.force)


if __name__ == "__main__":
    main()
