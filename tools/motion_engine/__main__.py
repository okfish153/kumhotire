"""motion_engine 명령 (저장소의 tools 폴더에서 실행: cd tools && python3 -m motion_engine ...)

  video  영상 → 관절 → (검사기 보정) → 카메라 보정 → 표준 3D(motion3d) + BVH + 원하는 방향 2D 캐릭터
  cmu    CMU 모션캡처 ASF/AMC → 표준 3D + BVH
  bvh    표준 3D → BVH
  view   표준 3D → 원하는 방향의 2D 관절(motion_clean 형식) [+ 2D 캐릭터 영상]
  preview3d  표준 3D → Blender 마네킹 3D 렌더 (3D 경로 확인용)
  bench  렌더 영상 + 정답 → 정확도 표
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("GLOG_minloglevel", "2")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HEALTH = REPO / "channels" / "health"


@contextlib.contextmanager
def quiet(enabled=True):
    """MediaPipe C++ 로그 숨김 (예외는 블록 밖에서 정상 출력)."""
    if not enabled:
        yield
        return
    sys.stderr.flush()
    saved, null = os.dup(2), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 2)
    try:
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)
        os.close(null)


def _view(v: str) -> float:
    from .project import VIEWS
    return VIEWS[v] if v in VIEWS else float(v)


def render_cutout(clean_like: dict, out_mp4: Path, size: str, rig: str | None, face: str | None = None):
    """건강 채널 2D 캐릭터 렌더러로 그림 (지금은 그쪽 cutout.py를 씀)."""
    tmp = out_mp4.with_suffix(".view.json")
    tmp.write_text(json.dumps(clean_like))
    cmd = [sys.executable, "-m", "motion.cutout", str(tmp), str(out_mp4.resolve()), "--size", size]
    if rig:
        cmd += ["--rig", str(Path(rig).resolve())]
    if face:
        cmd += ["--face", str(Path(face).resolve())]
    subprocess.run(cmd, cwd=HEALTH, check=True)


def preview3d(m3d_path: Path, out_mp4: Path, yaw: float = 30, frames: int | None = None):
    from .bvh import write_bvh
    from .motion3d import Motion3D
    mo = Motion3D.load(m3d_path)
    work = out_mp4.with_suffix("")
    work.mkdir(parents=True, exist_ok=True)
    bvh = write_bvh(mo, work / "motion.bvh")
    cfg = {"yaw": yaw}
    if frames:
        cfg["frame_end"] = frames
    subprocess.run(["blender", "-b", "-P", str(HERE / "bench" / "blender_scene.py"), "--", str(bvh),
                    str(work), json.dumps(cfg)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(round(mo.fps)), "-i",
                    str(work / "f_%04d.png"), "-pix_fmt", "yuv420p", "-crf", "18", str(out_mp4)], check=True)
    print(f"3D 마네킹 미리보기 → {out_mp4}")


def cmd_video(a):
    from .bench.run import anatomy_clean
    from .bvh import write_bvh
    from .camera import track_camera
    from .detect import detect
    from .project import project
    from .sources import from_mediapipe
    import numpy as np
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rawp = out / f"raw_{a.model}.json"
    if rawp.exists() and not a.force:
        raw = json.loads(rawp.read_text())
        print(f"관절: 이미 뽑은 결과 사용 → {rawp}")
    else:
        with quiet(not a.verbose):
            raw = detect(a.video, model=a.model, max_people=a.people, pick=a.pick)
        rawp.write_text(json.dumps(raw))
    found = sum(x is not None for x in raw["image"])
    print(f"관절: {raw['frames']}프레임 중 {found}프레임에서 사람을 찾음")
    src = raw
    if not a.no_anatomy:
        clean = anatomy_clean(raw)
        if clean is not None:
            (out / "motion_clean.json").write_text(json.dumps(clean, ensure_ascii=False))
            src = clean
            print("검사기: 해부학 보정 적용 (channels/health/motion)")
    px = np.array([[q[:2] for q in fr] if fr else [[np.nan, np.nan]] * 33 for fr in raw["image"]],
                  dtype=float) * [raw["width"], raw["height"]]
    cam = None if a.static_camera else track_camera(a.video, px, a.hfov)
    mo = from_mediapipe(src, camera_track=cam, hfov_deg=a.hfov)
    mo.save(out / "motion3d.json")
    write_bvh(mo, out / "motion.bvh")
    cinfo = mo.meta["camera"]
    print(f"표준 3D → {out / 'motion3d.json'}, BVH → {out / 'motion.bvh'} "
          f"(카메라 {'움직임 보정함' if cinfo['moving'] else '고정으로 판단'})")
    for v in a.views.split(","):
        w, h = (int(x) for x in a.size.lower().split("x"))
        cl = project(mo, _view(v), size=(w, h))
        (out / f"view_{v}.json").write_text(json.dumps(cl))
        if not a.no_render:
            render_cutout(cl, out / f"character_{v}.mp4", a.size, a.rig)
    if a.preview3d:
        preview3d(out / "motion3d.json", out / "preview3d.mp4", frames=a.preview3d_frames)


def main():
    ap = argparse.ArgumentParser(prog="motion_engine", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video", help="영상 → 표준 3D + BVH + 2D 캐릭터")
    v.add_argument("video")
    v.add_argument("out_dir")
    v.add_argument("--model", default="heavy", choices=["full", "heavy"])
    v.add_argument("--people", type=int, default=1, help="한 화면에서 찾을 사람 수 (여럿이면 --pick으로 고름)")
    v.add_argument("--pick", default="largest", choices=["largest", "center"])
    v.add_argument("--views", default="front", help="front,three_quarter,left,right,back 또는 각도(쉼표로 여러 개)")
    v.add_argument("--size", default="1080x1920")
    v.add_argument("--rig", help="2D 캐릭터 rig.json")
    v.add_argument("--hfov", type=float, default=66.0, help="촬영 렌즈 가로 화각 (휴대폰 기본 약 66°)")
    v.add_argument("--static-camera", action="store_true", help="카메라 움직임 보정 끄기 (삼각대 고정)")
    v.add_argument("--no-anatomy", action="store_true", help="해부학 검사기 보정 끄기")
    v.add_argument("--no-render", action="store_true")
    v.add_argument("--preview3d", action="store_true", help="Blender 3D 마네킹 미리보기도 만들기")
    v.add_argument("--preview3d-frames", type=int)
    v.add_argument("--force", action="store_true")
    v.add_argument("--verbose", action="store_true")

    c = sub.add_parser("cmu", help="CMU ASF/AMC → 표준 3D + BVH")
    c.add_argument("asf")
    c.add_argument("amc")
    c.add_argument("out_dir")
    c.add_argument("--start", type=float, default=0.0)
    c.add_argument("--end", type=float)
    c.add_argument("--fps", type=float, default=30.0)

    b = sub.add_parser("bvh", help="표준 3D → BVH")
    b.add_argument("motion3d")
    b.add_argument("out")

    w = sub.add_parser("view", help="표준 3D → 원하는 방향 2D 관절 (+ 캐릭터 영상)")
    w.add_argument("motion3d")
    w.add_argument("out_json")
    w.add_argument("--view", default="front")
    w.add_argument("--size", default="1080x1920")
    w.add_argument("--follow", action="store_true", help="수평 이동 빼고 제자리로")
    w.add_argument("--render", help="2D 캐릭터 영상 경로")
    w.add_argument("--rig")
    w.add_argument("--face", help="표정 face.json (motion.face 결과)")

    p = sub.add_parser("preview3d", help="표준 3D → Blender 마네킹 렌더")
    p.add_argument("motion3d")
    p.add_argument("out_mp4")
    p.add_argument("--yaw", type=float, default=30)
    p.add_argument("--frames", type=int)

    bn = sub.add_parser("bench", help="렌더 영상 + 정답 → 정확도")
    bn.add_argument("video")
    bn.add_argument("gt")
    bn.add_argument("--models", default="full,heavy")
    bn.add_argument("--out")

    a = ap.parse_args()
    if a.cmd == "video":
        cmd_video(a)
    elif a.cmd == "cmu":
        from .bvh import write_bvh
        from .sources import from_cmu
        mo = from_cmu(a.asf, a.amc, start=a.start, end=a.end).resample(a.fps)
        out = Path(a.out_dir)
        mo.save(out / "motion3d.json")
        write_bvh(mo, out / "motion.bvh")
        print(f"{mo.n}프레임 → {out / 'motion3d.json'}, {out / 'motion.bvh'}")
    elif a.cmd == "bvh":
        from .bvh import write_bvh
        from .motion3d import Motion3D
        print(write_bvh(Motion3D.load(a.motion3d), a.out))
    elif a.cmd == "view":
        from .motion3d import Motion3D
        from .project import project
        w_, h_ = (int(x) for x in a.size.lower().split("x"))
        cl = project(Motion3D.load(a.motion3d), _view(a.view), size=(w_, h_), follow=a.follow or None)
        Path(a.out_json).write_text(json.dumps(cl))
        if a.render:
            render_cutout(cl, Path(a.render), a.size, a.rig, a.face)
    elif a.cmd == "preview3d":
        preview3d(Path(a.motion3d), Path(a.out_mp4), a.yaw, a.frames)
    elif a.cmd == "bench":
        from .bench.run import run
        with quiet():
            run(a.video, a.gt, a.models.split(","), a.out)


if __name__ == "__main__":
    main()
