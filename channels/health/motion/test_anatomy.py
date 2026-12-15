"""해부학 검사기 시험: 정답을 아는 합성 동작으로 확인한다.

실행: cd channels/health && python3 -m motion.test_anatomy
"""

from __future__ import annotations

import numpy as np

from . import anatomy, synthetic
from . import skeleton as S
from .extract import to_arrays


def _overlap(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def _truth_angles() -> dict[str, np.ndarray]:
    n = int(synthetic.SEC * synthetic.FPS)
    world = np.stack([synthetic.pose(i / synthetic.FPS) for i in range(n)])
    return S.joint_angles(world)


def test_clean_no_false_alarm() -> None:
    m = synthetic.make(inject=False)
    r = anatomy.analyze(*to_arrays(m), m["fps"], m["width"], m["height"])
    bad = [i for i in r.issues if i.severity != "info"]
    assert not bad, f"깨끗한 동작에서 오탐 {len(bad)}건: {[(i.kind, i.target, i.start) for i in bad]}"
    assert anatomy.score(r)[0] >= 95


def test_injected_errors_found() -> dict:
    m = synthetic.make(inject=True)
    r = anatomy.analyze(*to_arrays(m), m["fps"], m["width"], m["height"])
    found = {}
    for kind, ans in m["answers"].items():
        if kind == "짧은 가림(메움)":
            continue
        hits = [i for i in r.issues if i.kind == kind and _overlap((i.start, i.end), ans["frames"])]
        if kind in ("무릎 꺾임 방향", "가려짐", "튐"):
            hits = [i for i in hits if i.target == ans["target"]]
        if kind == "뼈 길이":
            hits = [i for i in hits if "왼발목" in i.detail]  # 범인 관절까지 맞혀야 통과
        if kind == "발 미끄러짐":
            hits = [i for i in hits if i.target.startswith("오른")]
        found[kind] = bool(hits)
    missing = [k for k, v in found.items() if not v]
    assert not missing, f"못 찾은 오류: {missing}"
    # 짧은 가림은 문제로 올리지 않고 조용히 메워야 한다
    s, e = m["answers"]["짧은 가림(메움)"]["frames"]
    assert not any(i.kind == "가려짐" and i.target == "왼손목" and _overlap((i.start, i.end), (s, e)) for i in r.issues)
    assert np.isfinite(r.img_px[s:e + 1, S.L_WRIST]).all()
    return found


def test_correction_accuracy() -> dict:
    """보정 전후로 무릎 각도가 정답에 얼마나 가까운지."""
    truth = _truth_angles()
    m = synthetic.make(inject=True)
    img, vis, world = to_arrays(m)
    raw = S.joint_angles(world)
    r = anatomy.analyze(img, vis, world, m["fps"], m["width"], m["height"])
    out = {}
    for name in ("오른무릎 굽힘", "왼무릎 굽힘", "왼엉덩관절 굽힘"):
        e_raw = float(np.sqrt(np.nanmean((raw[name] - truth[name]) ** 2)))
        e_fix = float(np.sqrt(np.nanmean((r.angles[name] - truth[name]) ** 2)))
        out[name] = (round(e_raw, 2), round(e_fix, 2))
        assert e_fix < e_raw, f"{name}: 보정 뒤 오차가 늘어남 {e_raw:.2f} → {e_fix:.2f}"
    # 무릎 꺾임 구간에서 오른무릎이 다시 앞으로 굽었는지 (각도 차 5° 이내)
    seg = slice(75, 88)
    gap = float(np.nanmax(np.abs(r.angles["오른무릎 굽힘"][seg] - truth["오른무릎 굽힘"][seg])))
    out["무릎 꺾임 구간 최대 오차"] = round(gap, 2)
    assert gap < 5.0
    return out


def test_reference() -> dict:
    """정답지: 모순된 키포즈를 버리는지 / 비교: 합성 동작에서 반복 2회와 단계를 찾는지."""
    import json, tempfile
    from pathlib import Path
    from . import reference as RF
    with tempfile.TemporaryDirectory() as d:
        good = dict(name="seat_off", t="0:01.0", trunk_lean=40, hip_flex=130, knee_flex=100, shank_tilt=10)  # 허벅지 90 = 90
        bad = dict(name="seat_off", t="0:02.0", trunk_lean=40, hip_flex=55, knee_flex=85, shank_tilt=5)      # 허벅지 15 vs 80
        Path(d, "x_sts.json").write_text(json.dumps(dict(_video="x", keyposes=[good, bad], reps=[])), encoding="utf-8")
        ref = RF.build_reference(Path(d))
        assert ref["phases"]["seat_off"]["n"] == 1 and len(ref["dropped"]) == 1
    m = synthetic.make(inject=False)
    r = anatomy.analyze(*to_arrays(m), m["fps"], m["width"], m["height"])
    P = r.img_px
    avg = lambda a, b: (P[:, a] + P[:, b]) / 2
    sg = RF.sagittal(avg(27, 28), avg(25, 26), avg(23, 24), avg(11, 12), 1.0)
    reps = RF.find_reps(sg, m["fps"])
    assert len(reps) == 2, f"반복 {len(reps)}회 (정답 2회)"
    # 합성 동작의 엉덩이 뜸은 1.5~2.3초(숙이기) 끝 무렵 ~ 3.8초(선 자세) 사이
    t_off = reps[0]["seat_off"] / m["fps"]
    assert 1.8 < t_off < 3.2, f"엉덩이 뜸 {t_off:.2f}초"
    return dict(reps=len(reps), seat_off_sec=round(t_off, 2))


if __name__ == "__main__":
    test_clean_no_false_alarm()
    print("1. 깨끗한 동작 오탐 없음: 통과")
    f = test_injected_errors_found()
    print(f"2. 심어 둔 오류 찾기: 통과 {f}")
    acc = test_correction_accuracy()
    print("3. 보정 정확도 (RMSE 도, 보정 전 → 후):")
    for k, v in acc.items():
        print(f"   {k}: {v}")
    print(f"4. 참고 정답지 거르기·단계 찾기: 통과 {test_reference()}")
    print("모두 통과")
