"""참고 영상 정답지 + 동작 비교 (의자 앉았다 일어나기).

1) 정답지 만들기 (build_reference)
   docs/motion_library/mocap/refs/*_sts.json = Gemini가 유튜브 참고 영상을 보고 적은 키포즈 각도.
   Gemini 값은 서로 모순되는 경우가 있어 해부학으로 먼저 거른다.
   옆에서 본 자세에서는 기하학적으로 반드시
       엉덩관절 굽힘 = 몸통 숙임 + 허벅지 각도
       무릎 굽힘     = 허벅지 각도 + 정강이 기울기
   이므로 두 식에서 나온 허벅지 각도가 크게 다르면(> 20°) 그 키포즈는 버린다.
   남은 값으로 단계별 중앙값과 범위를 만든다.

2) 비교 (compare)
   어떤 동작(검사기 motion_clean.json, 트레이너 리그)이든 옆모습 2D 관절에서 같은 각도를 재고,
   일어서기·앉기 단계를 자동으로 찾아 정답지와 견준다 → 점수와 고칠 점.

사용:
  python3 -m motion.reference build                       → 정답지 저장
  python3 -m motion.reference compare motion_clean.json    → 비교 보고
  python3 -m motion.reference trainer                      → trainer_motion.py 동작 비교
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np

HEALTH = Path(__file__).resolve().parents[1]
REFS = HEALTH / "docs/motion_library/mocap/refs"
REF_OUT = REFS / "_consensus_sts.json"

CONSIST_TOL = 20.0
CHANNEL_DESCENT_MIN = 1.5   # 엉덩이가 선 높이에서 의자까지 내려가는 시간. '내릴 땐 셋'(1부 6장) 중 실제 하강 구간의 최소
TOUCH_RATIO_MAX = 0.5       # 닿기 직전 속도가 가장 빠를 때의 절반 이하 = 마지막에 느려짐 (털썩 없음)      # 두 식에서 나온 허벅지 각도 차이 허용 (도)
PHASES = ["seated", "seat_off", "mid_rise", "standing", "mid_descent", "pre_touch"]
PHASE_KO = dict(seated="앉음", lean_forward="숙이기", seat_off="엉덩이 뜸", mid_rise="일어서는 중",
                standing="선 자세", mid_descent="앉는 중", pre_touch="닿기 직전")
METRIC_KO = dict(trunk_lean="몸통 숙임", hip_flex="엉덩관절 굽힘", knee_flex="무릎 굽힘",
                 shank_tilt="정강이 기울기", thigh="허벅지 각도")


def _sec(t: str | None) -> float | None:
    if not t:
        return None
    try:
        parts = [float(x) for x in str(t).split(":")]
    except ValueError:
        return None
    v = 0.0
    for p in parts:
        v = v * 60 + p
    return v


# ───────────── 1. 정답지 ─────────────

def build_reference(refs_dir: Path = REFS) -> dict:
    kept: dict[str, list[dict]] = {p: [] for p in PHASES + ["lean_forward"]}
    dropped, durations = [], dict(rise=[], descent=[], seat_off_to_stand=[], lean_to_seat_off=[])
    sources = []
    for f in sorted(glob.glob(str(refs_dir / "*_sts.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        vid = d.get("_video", Path(f).stem)
        n_keep = 0
        for k in d.get("keyposes", []):
            name = k.get("name")
            if name not in kept:
                continue
            tr, hp, kn, sh = (k.get(x) for x in ("trunk_lean", "hip_flex", "knee_flex", "shank_tilt"))
            if None in (tr, hp, kn, sh):
                dropped.append(dict(video=vid, phase=name, t=k.get("t"), why="값 없음 (정면 영상 등)"))
                continue
            th1, th2 = hp - tr, kn - sh
            if abs(th1 - th2) > CONSIST_TOL:
                dropped.append(dict(video=vid, phase=name, t=k.get("t"),
                                    why=f"모순: 엉덩관절−몸통 = 허벅지 {th1:.0f}°, 무릎−정강이 = 허벅지 {th2:.0f}°"))
                continue
            thigh = (th1 + th2) / 2
            # 두 식을 맞추도록 엉덩관절·무릎을 허벅지 평균으로 다시 계산 (몸통·정강이는 그대로)
            kept[name].append(dict(video=vid, t=k.get("t"), trunk_lean=tr, thigh=thigh,
                                   hip_flex=tr + thigh, knee_flex=thigh + sh, shank_tilt=sh))
            n_keep += 1
        for r in d.get("reps", []):
            s, so, fs, sd, st = (_sec(r.get(x)) for x in ("start", "seat_off", "full_stand", "start_down", "seat_touch"))
            if so and fs and fs > so:
                durations["seat_off_to_stand"].append(fs - so)
            if s and fs and fs > s:
                durations["rise"].append(fs - s)
            if sd and st and st > sd:
                durations["descent"].append(st - sd)
        sources.append(dict(video=vid, view=d.get("camera_view"), arms=d.get("arm_mode"), kept=n_keep))
    phases = {}
    for name, rows in kept.items():
        if not rows:
            continue
        ph = dict(n=len(rows), videos=sorted({r["video"] for r in rows}))
        for m in ("trunk_lean", "thigh", "hip_flex", "knee_flex", "shank_tilt"):
            v = np.array([r[m] for r in rows], float)
            ph[m] = dict(median=round(float(np.median(v)), 1), lo=round(float(v.min()), 1), hi=round(float(v.max()), 1))
        phases[name] = ph
    dur = {k: dict(median=round(float(np.median(v)), 2), lo=round(float(min(v)), 2), hi=round(float(max(v)), 2), n=len(v))
           for k, v in durations.items() if v}
    ref = dict(movement="의자 앉았다 일어나기 (팔짱, 팔걸이 없는 의자)",
               rule=f"옆모습 기하 일관성: |(엉덩관절−몸통) − (무릎−정강이)| ≤ {CONSIST_TOL}°",
               sources=sources, phases=phases, durations_sec=dur, dropped=dropped)
    return ref


# ───────────── 2. 옆모습 각도 재기 ─────────────

def sagittal(A: np.ndarray, K: np.ndarray, H: np.ndarray, S: np.ndarray, forward: float = 1.0) -> dict:
    """(N,2) 화면 좌표(y 아래가 +)의 발목·무릎·엉덩이·어깨 → 각도 (도). forward = 앞 방향 x 부호."""
    def ang(p, q, up):
        dx, dy = (q[:, 0] - p[:, 0]) * forward, q[:, 1] - p[:, 1]
        return np.degrees(np.arctan2(dx, -dy if up else dy))
    trunk = ang(H, S, True)          # 엉덩이→어깨, 앞으로 숙이면 +
    thigh = ang(H, K, False)         # 엉덩이→무릎, 앞으로 들리면 + (앉으면 90)
    shank = ang(A, K, True)          # 발목→무릎, 무릎이 앞으로 가면 +
    return dict(trunk_lean=trunk, thigh=thigh, shank_tilt=shank, hip_flex=trunk + thigh, knee_flex=thigh + shank,
                hip_y=H[:, 1])


def find_reps(sg: dict, fps: float, frac: float = 0.10) -> list[dict]:
    """무릎 굽힘으로 앉음(>60°)·선 자세(<20°) 구간을 나누고,
    엉덩이 높이가 앉은 높이↔선 높이 사이를 frac(10%) 넘게 벗어나는 순간을 '엉덩이 뜸'·'의자에 닿음'으로 잡는다.
    (앉은 채 몸을 숙이면 엉덩이 점이 조금 움직이므로 3% 같은 작은 문턱은 너무 이르다)"""
    knee, hip_y = sg["knee_flex"], sg["hip_y"]
    n = len(knee)
    seated, standing = knee > 60, knee < 20

    def runs(mask):
        out, t = [], 0
        while t < n:
            if mask[t]:
                s0 = t
                while t < n and mask[t]:
                    t += 1
                out.append((s0, t - 1))
            t += 1
        return out

    sit_runs, stand_runs = runs(seated), runs(standing)
    reps = []
    for (s0, s1) in sit_runs:
        nxt = [r for r in stand_runs if r[0] > s1]
        if not nxt:
            break
        st0, st1 = nxt[0]
        after = [r for r in sit_runs if r[0] > st1]
        base = float(np.nanmedian(hip_y[s0:s1 + 1]))
        top = float(np.nanmedian(hip_y[st0:st1 + 1]))
        travel = abs(top - base) or 1.0
        sign = 1.0 if top > base else -1.0       # 화면 y는 아래가 + → 일어서면 y가 줄어듦
        up = lambda i: (hip_y[i] - base) * sign / travel   # 0 = 앉은 높이, 1 = 선 높이
        i_seated = s0 + int(np.nanargmin(sg["trunk_lean"][s0:s1 + 1]))
        i_off = next((i for i in range(i_seated, st0 + 1) if up(i) > frac), s1)
        i_full = next((i for i in range(i_off, st1 + 1) if up(i) > 1 - frac), st0)
        k_off = knee[i_off]
        i_mid = next((i for i in range(i_off, i_full + 1) if knee[i] <= k_off / 2), (i_off + i_full) // 2)
        rep = dict(seated=i_seated, seat_off=i_off, mid_rise=i_mid, standing=(st0 + st1) // 2,
                   t_off_to_stand=(i_full - i_off) / fps)
        if after:
            a0, a1 = after[0]
            base2 = float(np.nanmedian(hip_y[a0:a1 + 1]))
            up2 = lambda i: (hip_y[i] - base2) * sign / travel
            i_down = next((i for i in range(st0, a0 + 1) if up2(i) < 1 - frac and i > (st0 + st1) // 2), st1)
            i_touch = next((i for i in range(i_down, a1 + 1) if up2(i) < frac), a0)
            k_t = knee[i_touch]
            rep["mid_descent"] = next((i for i in range(i_down, i_touch + 1) if knee[i] >= k_t / 2), (i_down + i_touch) // 2)
            rep["pre_touch"] = max(i_down, i_touch - int(round(0.2 * fps)))
            rep["t_descent"] = (i_touch - i_down) / fps
            v = np.abs(np.gradient(hip_y[i_down:i_touch + 1])) * fps / travel     # 엉덩이 속도 (오르내림 높이/초)
            last = max(1, int(round(0.15 * fps)))
            rep["touch_speed_ratio"] = float(np.mean(v[-last:]) / (np.max(v) or 1.0))
        reps.append(rep)
    return reps


# ───────────── 3. 비교 ─────────────

def compare(sg: dict, fps: float, ref: dict) -> dict:
    reps = find_reps(sg, fps)
    rows, penalties = [], []
    for name in PHASES:
        if name not in ref["phases"]:
            continue
        frames = [r[name] for r in reps if name in r]
        if not frames:
            continue
        for m in ("trunk_lean", "hip_flex", "knee_flex", "shank_tilt"):
            got = float(np.nanmedian([sg[m][i] for i in frames]))
            rr = ref["phases"][name][m]
            lo, hi = rr["lo"] - 5, rr["hi"] + 5           # Gemini 눈대중 오차 ±5° 여유
            off = 0.0 if lo <= got <= hi else (got - hi if got > hi else got - lo)
            rows.append(dict(phase=name, metric=m, got=round(got, 1), ref_median=rr["median"],
                             ref_lo=rr["lo"], ref_hi=rr["hi"], off=round(off, 1)))
            penalties.append(min(abs(off), 30.0))
    tim = []
    for key, rk in (("t_off_to_stand", "seat_off_to_stand"), ("t_descent", "descent")):
        v = [r[key] for r in reps if key in r]
        if v and rk in ref["durations_sec"]:
            got = float(np.median(v))
            rr = ref["durations_sec"][rk]
            off = 0.0 if rr["lo"] * 0.8 <= got <= rr["hi"] * 1.2 else got - rr["median"]
            if rk == "descent" and got > rr["median"]:
                off = 0.0   # 채널 규칙 '내릴 땐 셋'(운동처방 KB 1부 6장): 천천히 앉는 것은 의도. 참고 영상보다 느려도 감점 안 함
            tim.append(dict(what=rk, got=round(got, 2), ref_median=rr["median"], ref_lo=rr["lo"], ref_hi=rr["hi"],
                            off=round(off, 2)))
    # 채널 규칙 (운동처방 KB 1부 6장 신장성 수축 '올릴 땐 하나, 내릴 땐 셋', 털썩 없이)
    rules = []
    dv = [r["t_descent"] for r in reps if "t_descent" in r]
    if dv:
        d = float(np.median(dv))
        ok = d >= CHANNEL_DESCENT_MIN
        rules.append(dict(rule="내릴 땐 셋: 엉덩이가 내려가는 시간", got=f"{d:.2f}초", need=f"{CHANNEL_DESCENT_MIN}초 이상", ok=ok))
        if not ok:
            tim.append(dict(what="descent(채널 규칙)", got=round(d, 2), ref_median=CHANNEL_DESCENT_MIN,
                            ref_lo=CHANNEL_DESCENT_MIN, ref_hi=3.0, off=round(d - CHANNEL_DESCENT_MIN, 2)))
    tv = [r["touch_speed_ratio"] for r in reps if "touch_speed_ratio" in r]
    if tv:
        t_ = float(np.median(tv))
        ok = t_ <= TOUCH_RATIO_MAX
        rules.append(dict(rule="털썩 없이: 닿기 직전 0.15초 엉덩이 속도 / 가장 빠른 속도", got=f"{t_:.2f}",
                          need=f"{TOUCH_RATIO_MAX} 이하", ok=ok))
        if not ok:
            tim.append(dict(what="닿는 속도(털썩)", got=round(t_, 2), ref_median=TOUCH_RATIO_MAX, ref_lo=0,
                            ref_hi=TOUCH_RATIO_MAX, off=round(t_ - TOUCH_RATIO_MAX, 2)))
    score = max(0, round(100 - 2.0 * sum(penalties) / max(1, len(penalties)) * 4 - 10 * sum(1 for t in tim if t["off"])))
    advice = []
    for r in sorted(rows, key=lambda r: -abs(r["off"])):
        if abs(r["off"]) < 1:
            continue
        more = "더" if r["off"] < 0 else "덜"
        advice.append(f"{PHASE_KO[r['phase']]}: {METRIC_KO[r['metric']]} {r['got']:.0f}° → 참고 {r['ref_lo']:.0f}~{r['ref_hi']:.0f}° "
                      f"({abs(r['off']):.0f}° {more} {'굽히기' if r['metric'] != 'shank_tilt' else '앞으로'})")
    for t in tim:
        if t["off"]:
            advice.append(f"{t['what']}: {t['got']} → 기준 {t['ref_lo']}~{t['ref_hi']}")
    return dict(reps_found=len(reps), score=score, rows=rows, timing=tim, rules=rules, advice=advice[:10])


def from_motion_clean(path: Path) -> tuple[dict, float]:
    """검사기 motion_clean.json → 옆모습 각도 (가까운 쪽·먼 쪽 다리 평균)."""
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    P = np.array([[[np.nan if v is None else v for v in pt] for pt in fr] for fr in m["image_px"]], float)
    avg = lambda a, b: (P[:, a] + P[:, b]) / 2
    A, K, H, S = avg(27, 28), avg(25, 26), avg(23, 24), avg(11, 12)
    toe, heel = avg(31, 32), avg(29, 30)
    forward = 1.0 if np.nanmedian(toe[:, 0] - heel[:, 0]) >= 0 else -1.0
    return sagittal(A, K, H, S, forward), float(m["fps"])


def from_trainer(fps: float = 30.0, reps: int = 2, source: str = "mocap") -> tuple[dict, float]:
    """trainer_motion.py의 동작을 trainer_rig 옆모습 관절로 바꿔 각도를 잰다."""
    sys.path.insert(0, str(HEALTH))
    import trainer_motion as TM
    import trainer_rig as TR
    n = int(TM.REP * reps * fps)
    pts = {k: np.zeros((n, 2)) for k in "AKHS"}
    for i in range(n):
        p = TR.side_points(TM.sts_pose(i / fps, source=source), (0.0, 0.0), 1.0)
        for k in "AKHS":
            pts[k][i] = p[k]
    return sagittal(pts["A"], pts["K"], pts["H"], pts["S"], 1.0), fps


def report_md(res: dict, title: str) -> str:
    L = [f"## 참고 영상과 비교: {title}", "", f"- 찾은 반복 {res['reps_found']}회 · **비교 점수 {res['score']}/100**", "",
         "| 단계 | 각도 | 이 동작 | 참고 중앙값 | 참고 범위 | 벗어남 |", "|---|---|---|---|---|---|"]
    for r in res["rows"]:
        L.append(f"| {PHASE_KO[r['phase']]} | {METRIC_KO[r['metric']]} | {r['got']:.0f}° | {r['ref_median']:.0f}° | "
                 f"{r['ref_lo']:.0f}~{r['ref_hi']:.0f}° | {'' if not r['off'] else f'{r['off']:+.0f}°'} |")
    if res["timing"]:
        L += ["", "| 시간 | 이 동작 | 참고 중앙값 | 참고 범위 |", "|---|---|---|---|"]
        for t in res["timing"]:
            u = "" if "속도" in t["what"] else "초"
            L.append(f"| {t['what']} | {t['got']}{u} | {t['ref_median']}{u} | {t['ref_lo']}~{t['ref_hi']}{u} |")
    if res.get("rules"):
        L += ["", "| 채널 규칙 | 이 동작 | 기준 | 통과 |", "|---|---|---|---|"]
        for r in res["rules"]:
            L.append(f"| {r['rule']} | {r['got']} | {r['need']} | {'통과' if r['ok'] else '고치기'} |")
    if res["advice"]:
        L += ["", "**고칠 점**", ""] + [f"- {a}" for a in res["advice"]]
    return "\n".join(L) + "\n"


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        ref = build_reference()
        REF_OUT.write_text(json.dumps(ref, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"정답지 → {REF_OUT}")
        for name, ph in ref["phases"].items():
            print(f"  {PHASE_KO.get(name, name):8} n={ph['n']}  몸통 {ph['trunk_lean']['median']}° "
                  f"엉덩관절 {ph['hip_flex']['median']}° 무릎 {ph['knee_flex']['median']}° 정강이 {ph['shank_tilt']['median']}°")
        print(f"  버린 키포즈 {len(ref['dropped'])}개")
        return
    ref = json.loads(REF_OUT.read_text(encoding="utf-8"))
    if cmd == "compare":
        sg, fps = from_motion_clean(Path(sys.argv[2]))
        print(report_md(compare(sg, fps, ref), Path(sys.argv[2]).parent.name))
    elif cmd == "trainer":
        sg, fps = from_trainer()
        print(report_md(compare(sg, fps, ref), "trainer_motion.py (CMU 실측 곡선)"))


if __name__ == "__main__":
    main()
