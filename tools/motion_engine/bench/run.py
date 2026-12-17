"""벤치마크 실행: 렌더 영상(정답 동작을 아는) → 엔진 → 정답과 비교.

python3 -m motion_engine.bench.run <장면.mp4> <정답.m3d.json> [--name A] [--out 결과.json]
여러 방식(카메라 보정 유무, 검사기 보정 유무, 모델 full/heavy)을 한 번에 비교한다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ..detect import detect
from ..evaluate import compare, table
from ..motion3d import Motion3D
from ..sources import from_mediapipe

HEALTH = Path(__file__).resolve().parents[3] / "channels" / "health"


def anatomy_clean(raw: dict) -> dict | None:
    """건강 채널 해부학 검사기로 보정 (있으면). 결과는 motion_clean.json 모양."""
    if not (HEALTH / "motion" / "anatomy.py").exists():
        return None
    sys.path.insert(0, str(HEALTH))
    try:
        import tempfile

        from motion import anatomy, check_video
        from motion.extract import to_arrays
        r = anatomy.analyze(*to_arrays(raw), raw["fps"], raw["width"], raw["height"])
        with tempfile.TemporaryDirectory() as d:
            check_video.save_motion(r, raw["source"], Path(d))
            return json.loads((Path(d) / "motion_clean.json").read_text(encoding="utf-8"))
    finally:
        sys.path.pop(0)


def run(video: str, gt_path: str, models=("full",), out: str | None = None) -> dict:
    gt = Motion3D.load(gt_path)
    results, cache = {}, Path(video).with_suffix("")
    for mdl in models:
        rp = Path(f"{cache}_raw_{mdl}.json")
        if rp.exists():
            raw = json.loads(rp.read_text())
        else:
            raw = detect(video, model=mdl)
            rp.write_text(json.dumps(raw))
        cam = None
        from ..camera import track_camera
        import numpy as np
        px = np.array([[q[:2] for q in fr] if fr else [[np.nan, np.nan]] * 33 for fr in raw["image"]],
                      dtype=float) * [raw["width"], raw["height"]]
        cam = track_camera(video, px)
        results[f"{mdl} 기본"] = compare(gt, from_mediapipe(raw, None, lifter=False))
        results[f"{mdl} +카메라보정"] = compare(gt, from_mediapipe(raw, camera_track=cam, lifter=False))
        clean = anatomy_clean(raw)
        if clean is not None:
            results[f"{mdl} +검사기+카메라보정"] = compare(gt, from_mediapipe(clean, camera_track=cam, lifter=False))
        from .. import lift as LF
        if LF.available():
            results[f"{mdl} 학습"] = compare(gt, from_mediapipe(raw, None))
            results[f"{mdl} 학습+카메라보정"] = compare(gt, from_mediapipe(raw, camera_track=cam))
            if clean is not None:
                results[f"{mdl} 학습+검사기+카메라보정"] = compare(gt, from_mediapipe(clean, camera_track=cam))
    print(table(results))
    if out:
        Path(out).write_text(json.dumps(results, ensure_ascii=False, indent=1))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("gt")
    ap.add_argument("--models", default="full")
    ap.add_argument("--out")
    a = ap.parse_args()
    run(a.video, a.gt, a.models.split(","), a.out)


if __name__ == "__main__":
    main()
