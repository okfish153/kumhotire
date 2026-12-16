"""정면 2D 캐릭터(cutout) 시험: 정답을 아는 합성 동작으로 확인한다.

실행: cd channels/health && python3 -m motion.test_cutout
"""

from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path

from PIL import Image

from . import anatomy, check_video, synthetic
from . import skeleton as S
from .cutout import DEFAULT_RIG, face_state, sample, track_from_clean
from .cutout_rig import Rig, _rot
from .extract import to_arrays


def _clean(tmp: Path) -> dict:
    m = synthetic.make(inject=False)
    r = anatomy.analyze(*to_arrays(m), m["fps"], m["width"], m["height"])
    check_video.save_motion(r, m["source"], tmp)
    return json.loads((tmp / "motion_clean.json").read_text(encoding="utf-8"))


def test_angles_follow_source(clean: dict) -> float:
    """캐릭터 뼈 각도 = 보정된 관절의 화면 각도 (허벅지·정강이·위팔)."""
    track = track_from_clean(clean)
    worst = 0.0
    for i in range(0, len(track), 15):
        p = clean["image_px"][i]
        for bone, (a, b) in (("thigh_r", (S.R_HIP, S.R_KNEE)), ("shin_r", (S.R_KNEE, S.R_ANKLE)),
                             ("upper_arm_l", (S.L_SHOULDER, S.L_ELBOW))):
            want = math.degrees(math.atan2(p[b][1] - p[a][1], p[b][0] - p[a][0]))
            got = track[i]["angles"][bone]
            worst = max(worst, abs((got - want + 180) % 360 - 180))
    assert worst < 0.01, f"뼈 각도가 원본과 다름: 최대 {worst:.3f}°"
    return worst


def test_feet_on_ground(clean: dict) -> float:
    """발이 뜨지 않는 동작(의자 앉았다 일어나기)에서 가장 낮은 발끝 = 바닥선."""
    rig = Rig(str(DEFAULT_RIG), (1080, 1920)).prepare()
    track = track_from_clean(clean)
    ground = rig.cfg["ground"] * 1920
    worst = 0.0
    for i in range(0, len(track), 20):
        pose = sample(track, track[i]["t"])
        world = rig.render(pose, Image.new("RGBA", (1080, 1920)))
        tips = []
        for name, p in rig.parts.items():
            if "contact_tip" in p:
                x, y, rot = world[name]
                vx = (p["contact_tip"][0] - p["pivot"][0]) * rig.scale
                vy = (p["contact_tip"][1] - p["pivot"][1]) * rig.scale
                tips.append(y + _rot(vx, vy, rot)[1])
        expect = ground - pose["lift"] * rig.torso_px
        worst = max(worst, abs(max(tips) - expect))
    assert worst < 1.0, f"발이 바닥선에서 {worst:.1f}px 벗어남"
    return worst


def test_jump_option() -> None:
    """기본은 항상 바닥 / --jump면 발목이 올라간 만큼 뜸 (발 닿음이 없는 프레임만)."""
    p0 = [[540.0, 1000.0]] * 33
    p0 = [list(q) for q in p0]
    for j, (x, y) in {S.L_HIP: (560, 1000), S.R_HIP: (520, 1000), S.L_SHOULDER: (570, 700),
                      S.R_SHOULDER: (510, 700), S.L_KNEE: (560, 1200), S.R_KNEE: (520, 1200),
                      S.L_ANKLE: (560, 1400), S.R_ANKLE: (520, 1400)}.items():
        p0[j] = [x, y]
    frames = [[[x, y - (100 if i >= 5 else 0)] for x, y in p0] for i in range(10)]
    clean = dict(fps=30, width=1080, height=1920, image_px=frames,
                 contacts={"왼뒤꿈치": [1] * 5 + [0] * 5})
    assert all(f["lift"] == 0 for f in track_from_clean(clean))
    lifted = track_from_clean(clean, allow_jump=True)
    assert lifted[0]["lift"] == 0 and abs(lifted[9]["lift"] - 100 / 300) < 1e-6


def test_face_states() -> None:
    assert face_state({"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9}) == {"eyes": "closed", "mouth": "closed"}
    assert face_state({"jawOpen": 0.6})["mouth"] == "wide"
    assert face_state({"jawOpen": 0.2})["mouth"] == "open"
    assert face_state({"mouthSmileLeft": 0.7, "mouthSmileRight": 0.7})["mouth"] == "smile"
    prev = {"eyes": "half", "mouth": "smile"}
    assert face_state(None, prev) == prev   # 얼굴 못 읽은 프레임은 직전 유지


def main() -> None:
    if not DEFAULT_RIG.exists():
        from .cutout_placeholder import make
        make(DEFAULT_RIG.parent)
    with tempfile.TemporaryDirectory() as d:
        clean = _clean(Path(d))
    print("1. 뼈 각도 옮김:", f"통과 (최대 오차 {test_angles_follow_source(clean):.4f}°)")
    print("2. 발 바닥 고정:", f"통과 (최대 {test_feet_on_ground(clean):.2f}px)")
    test_jump_option()
    print("3. 점프 옵션 (기본 바닥 고정): 통과")
    test_face_states()
    print("4. 표정 상태 바꾸기: 통과")
    print("모두 통과")


if __name__ == "__main__":
    main()
