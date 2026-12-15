"""해부학 검사기: 관절 데이터를 해부학 규칙으로 검사하고 바로잡는다.

순서 (불가능한 자세를 먼저 고치고, 그다음에 다듬는다)
  1. 안 보이는 관절 표시 (보임정도 낮음)
  2. 좌우 바뀜 고치기 (옆모습에서 왼다리·오른다리 이름이 뒤바뀌는 인식 오류)
  3. 튐 지우기 (한 프레임 만에 몸 크기의 1/4 넘게 움직이는 점)
  4. 빈 곳 메우기 (0.5초 이하 끊김은 앞뒤를 이어서)
  5. 뼈 길이 검사 → 여러 뼈에 같이 걸린 '범인 관절'을 지우고 다시 메움
  5-2. 경첩관절 방향 (무릎이 뒤로 꺾이면 깊이 착각 → 반대로 접어 고침)
  6. 떨림 다듬기 (One-Euro 필터를 앞뒤로 한 번씩 → 늦어짐 없음) → 뼈 길이 고정
  8. 관절 범위 (KB 13-1 범위를 넘는지)
  9. 관절 속도 (사람이 낼 수 없는 속도)
 10. 발 닿음과 미끄러짐 (닿아 있는 동안 발을 고정)
 11. 균형 (무게중심이 발 사이에 있는지)
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, asdict

import numpy as np

from . import skeleton as S

VIS_MIN = 0.5            # 이보다 낮으면 '안 보임'
SHORT_GAP_SEC = 0.5      # 이보다 짧은 끊김은 메운다
SPIKE_BODY = 0.25        # 한 프레임 이동이 키의 25%를 넘으면 튐
BONE_WARN, BONE_ERR = 0.20, 0.35   # 뼈 길이가 중앙값에서 벗어난 비율
HINGE_MIN_FLEX = 15.0    # 이보다 굽혔을 때만 굽는 방향을 본다
ANG_SPEED_WARN = 720.0   # 도/초. 천천히 하는 운동에서 이보다 빠르면 인식 오류 의심
CONTACT_SPEED = 0.25     # 키/초. 이보다 느리면 발이 멈춘 것
CONTACT_HEIGHT = 0.04    # 키 비율. 발이 가장 낮은 자리에서 이만큼 안이면 바닥
CONTACT_MIN_SEC = 0.2
SLIDE_WARN = 0.03        # 키 비율. 닿아 있는 동안 이만큼 넘게 움직이면 미끄러짐
BOS_MARGIN = 0.03        # 키 비율. 발 넓이에 더하는 여유

SEV = {"info": 0, "warn": 1, "error": 2}


@dataclass
class Issue:
    kind: str           # 검사 이름
    severity: str       # info / warn / error
    target: str         # 관절·뼈 이름
    start: int
    end: int
    detail: str
    fixed: bool = False
    landmarks: list[int] = field(default_factory=list)


def _ranges(mask: np.ndarray, max_gap: int = 2) -> list[tuple[int, int]]:
    """True 구간을 (시작, 끝) 목록으로. 끝은 포함."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    out, s, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - p > max_gap + 1:
            out.append((int(s), int(p)))
            s = i
        p = i
    out.append((int(s), int(p)))
    return out


def _interp_short(x: np.ndarray, max_gap: int) -> tuple[np.ndarray, np.ndarray]:
    """1차원 시계열의 짧은 NaN 구간을 선형으로 메운다. (메운 결과, 아직 빈 곳)"""
    x = x.copy()
    nan = ~np.isfinite(x)
    if nan.all() or not nan.any():
        return x, nan
    idx = np.arange(len(x))
    good = ~nan
    filled = np.interp(idx, idx[good], x[good])
    for s, e in _ranges(nan, max_gap=0):
        inside = s > 0 and e < len(x) - 1
        if inside and (e - s + 1) <= max_gap:
            x[s:e + 1] = filled[s:e + 1]
    return x, ~np.isfinite(x)


class OneEuro:
    """One-Euro 필터 (Casiez 2012). 느릴 때는 많이, 빠를 때는 덜 다듬는다."""

    def __init__(self, fps: float, min_cutoff: float = 1.2, beta: float = 0.3, d_cutoff: float = 1.0):
        self.fps, self.min_cutoff, self.beta, self.d_cutoff = fps, min_cutoff, beta, d_cutoff

    @staticmethod
    def _alpha(cutoff: float, fps: float) -> float:
        tau = 1.0 / (2 * np.pi * cutoff)
        return 1.0 / (1.0 + tau * fps)

    def run(self, x: np.ndarray) -> np.ndarray:
        y = x.copy()
        prev = prev_d = None
        ad = self._alpha(self.d_cutoff, self.fps)
        for i, v in enumerate(x):
            if not np.isfinite(v):
                prev = prev_d = None
                continue
            if prev is None:
                prev, prev_d = v, 0.0
                y[i] = v
                continue
            d = (v - prev) * self.fps
            dh = ad * d + (1 - ad) * prev_d
            a = self._alpha(self.min_cutoff + self.beta * abs(dh), self.fps)
            prev = a * v + (1 - a) * prev
            prev_d = dh
            y[i] = prev
        return y

    def zero_phase(self, x: np.ndarray) -> np.ndarray:
        return (self.run(x) + self.run(x[::-1])[::-1]) / 2.0


def smooth(arr: np.ndarray, fps: float, scale: float, min_cutoff: float = 1.2, beta: float = 0.3) -> np.ndarray:
    """(N,33,D) 배열을 좌표마다 다듬는다. scale은 단위 맞춤용 (beta가 키 단위로 같게 동작)."""
    f = OneEuro(fps, min_cutoff, beta / max(scale, 1e-9))
    out = arr.copy()
    for j in range(arr.shape[1]):
        for d in range(arr.shape[2]):
            out[:, j, d] = f.zero_phase(arr[:, j, d])
    return out


@dataclass
class Result:
    fps: float
    width: int
    height: int
    img_px: np.ndarray          # (N,33,2) 다듬고 고친 화면 좌표 (픽셀)
    world: np.ndarray           # (N,33,3) 다듬고 고친 3D 좌표 (미터)
    raw_img_px: np.ndarray      # (N,33,2) 원래 화면 좌표
    reliable: np.ndarray        # (N,33) 이 관절을 믿을 수 있는가
    angles: dict[str, np.ndarray]
    contacts: dict[int, np.ndarray]   # 관절 번호 → (N,) 바닥에 닿음
    com_px: np.ndarray          # (N,2) 무게중심 (픽셀)
    view: str
    issues: list[Issue]
    bone_lengths: dict[str, float]
    status: np.ndarray          # (N,33) 0 정상 / 1 보정·주의 / 2 오류
    body_px: float
    stats: dict

    def issues_dict(self) -> list[dict]:
        return [asdict(i) for i in self.issues]


def analyze(img_norm: np.ndarray, vis: np.ndarray, world: np.ndarray, fps: float,
            width: int, height: int) -> Result:
    n = img_norm.shape[0]
    issues: list[Issue] = []
    status = np.zeros((n, 33), dtype=int)

    def mark(frames: tuple[int, int], lms, sev: str):
        s, e = frames
        for j in lms:
            status[s:e + 1, j] = np.maximum(status[s:e + 1, j], SEV[sev] if sev != "info" else 0)

    img = img_norm[..., :2] * np.array([width, height], dtype=float)
    raw_img = img.copy()
    world = world.copy()
    detected = np.isfinite(img[:, 0, 0])
    if detected.sum() < 3:
        raise ValueError("사람이 잡힌 프레임이 거의 없습니다. 몸 전체가 보이게 다시 찍어 주세요.")
    body = S.body_height_px(img)
    max_gap = max(1, int(round(SHORT_GAP_SEC * fps)))

    for s, e in _ranges(~detected, max_gap=0):
        issues.append(Issue("사람 못 찾음", "error" if e - s + 1 > max_gap else "warn", "전체",
                            s, e, f"{e - s + 1}프레임 동안 사람을 찾지 못함", fixed=(e - s + 1) <= max_gap))

    # 1. 안 보이는 관절: 짧으면 메우고, 길면 MediaPipe 추정값을 남기되 '믿기 어려움'으로 표시
    low = (vis < VIS_MIN) & detected[:, None]
    reliable = ~low & detected[:, None]
    for j, name in S.NAMES_KO.items():
        for s, e in _ranges(low[:, j], max_gap=1):
            long_gap = (e - s + 1) > max_gap
            if long_gap:
                issues.append(Issue("가려짐", "warn", name, s, e,
                                    f"{(e - s + 1) / fps:.1f}초 동안 잘 안 보여 추정값을 씀", landmarks=[j]))
                mark((s, e), [j], "warn")
            else:
                img[s:e + 1, j] = np.nan
                world[s:e + 1, j] = np.nan

    # 2. 좌우 바뀜
    swapped = np.zeros(n, dtype=bool)
    legs_l = [a for a, _ in S.LEG_PAIRS]
    legs_r = [b for _, b in S.LEG_PAIRS]
    prev = None
    for t in range(n):
        if not detected[t]:
            continue
        if prev is not None:
            cur_l, cur_r = img[t, legs_l], img[t, legs_r]
            p_l, p_r = img[prev, legs_l], img[prev, legs_r]
            same = np.nansum(np.linalg.norm(cur_l - p_l, axis=1) + np.linalg.norm(cur_r - p_r, axis=1))
            swap = np.nansum(np.linalg.norm(cur_l - p_r, axis=1) + np.linalg.norm(cur_r - p_l, axis=1))
            if same > 0.15 * body and swap < 0.5 * same:
                for a, b in S.LEG_PAIRS:
                    for arr in (img, world, raw_img):
                        arr[t, [a, b]] = arr[t, [b, a]]
                    vis[t, [a, b]] = vis[t, [b, a]]
                    reliable[t, [a, b]] = reliable[t, [b, a]]
                swapped[t] = True
        prev = t
    for s, e in _ranges(swapped, max_gap=1):
        issues.append(Issue("좌우 바뀜", "warn", "다리", s, e,
                            "왼다리와 오른다리 이름이 뒤바뀌어 바로잡음", fixed=True, landmarks=legs_l + legs_r))
        mark((s, e), legs_l + legs_r, "warn")

    # 3. 튐: 앞뒤 프레임 모두에서 멀리 떨어진 점
    spikes = np.zeros((n, 33), dtype=bool)
    for t in range(1, n - 1):
        d_prev = np.linalg.norm(img[t] - img[t - 1], axis=1)
        d_next = np.linalg.norm(img[t] - img[t + 1], axis=1)
        d_skip = np.linalg.norm(img[t + 1] - img[t - 1], axis=1)
        sp = (d_prev > SPIKE_BODY * body) & (d_next > SPIKE_BODY * body) & (d_skip < SPIKE_BODY * body)
        spikes[t] = np.nan_to_num(sp, nan=False).astype(bool)
    for j, name in S.NAMES_KO.items():
        for s, e in _ranges(spikes[:, j], max_gap=0):
            issues.append(Issue("튐", "warn", name, s, e, "한 프레임 만에 크게 튀어 지우고 메움",
                                fixed=True, landmarks=[j]))
            mark((s, e), [j], "warn")
    img[spikes] = np.nan
    world[spikes] = np.nan

    # 4. 짧은 빈 곳 메우기
    def fill(max_g: int):
        for arr in (img, world):
            for j in range(33):
                for d in range(arr.shape[2]):
                    arr[:, j, d], _ = _interp_short(arr[:, j, d], max_g)

    fill(max_gap)

    # 5. 뼈 길이 검사 (다듬기 전에 해야 튐이 흐려지지 않는다)
    #    여러 뼈에 같이 걸린 관절 = 범인. 그 관절을 지우고 앞뒤로 다시 메운다 (2D·3D 모두)
    lengths: dict[str, float] = {}
    dev_all = {}
    for name, a, b in S.BONES:
        L = np.linalg.norm(world[:, b] - world[:, a], axis=1)
        good = reliable[:, a] & reliable[:, b] & np.isfinite(L)
        med = float(np.nanmedian(L[good])) if good.sum() >= 3 else float(np.nanmedian(L))
        lengths[name] = med
        # 짧은 뼈(발 등)는 떨림만으로도 비율이 크게 변한다 → 그 뼈의 평소 흔들림(MAD)으로 기준을 넓힌다
        mad = float(np.nanmedian(np.abs(L[good] - med))) * 1.4826 if good.sum() >= 3 else 0.0
        noise_rel = mad / med
        # 기준으로 나눈 값: 1 넘으면 주의, BONE_ERR/BONE_WARN 넘으면 오류
        thr = max(BONE_WARN, 4.0 * noise_rel)
        dev_all[name] = np.nan_to_num(np.abs(L - med) / med / thr * BONE_WARN, nan=0.0)
    culprit = np.zeros((n, 33), dtype=bool)
    for t in range(n):
        bad = [(a, b) for name, a, b in S.BONES if dev_all[name][t] > BONE_WARN]
        if not bad:
            continue
        cnt = Counter(j for ab in bad for j in ab)
        top = max(cnt.values())
        if top >= 2:
            for j, c in cnt.items():
                if c == top:
                    culprit[t, j] = True
        else:  # 뼈 하나만 이상하면 몸통에서 먼 쪽 관절을 의심
            for a, b in bad:
                culprit[t, b] = True
    for name, a, b in S.BONES:
        dev = dev_all[name]
        for sev in ("error", "warn"):
            m = dev > BONE_ERR if sev == "error" else (dev > BONE_WARN) & (dev <= BONE_ERR)
            for s, e in _ranges(m, max_gap=1):
                peak = float(np.max(dev[s:e + 1]))
                who = [S.NAMES_KO.get(j, str(j)) for j in (a, b) if culprit[s:e + 1, j].any()]
                issues.append(Issue("뼈 길이", sev, name, s, e,
                                    f"뼈 길이가 평소 흔들림을 넘어 크게 달라짐 (기준의 {peak / BONE_WARN:.1f}배)"
                                    + (f" → {'·'.join(who)} 위치를 다시 메움" if who else ""),
                                    fixed=True, landmarks=[a, b]))
                mark((s, e), [a, b], "warn")
    culprit_long = np.zeros_like(culprit)
    for j in range(33):
        for s, e in _ranges(culprit[:, j], max_gap=1):
            culprit_long[max(0, s - 1):min(n, e + 2), j] = True
    img[culprit_long] = np.nan
    world[culprit_long] = np.nan
    fill(max(max_gap, int(fps)))

    # 5-2. 경첩관절 방향: 무릎은 발끝 쪽으로만 굽는다 (다듬기 전에 고쳐야 앞뒤 프레임이 섞이지 않는다)
    for side, (hip, knee, ankle, heel, toe) in {
        "왼": (S.L_HIP, S.L_KNEE, S.L_ANKLE, S.L_HEEL, S.L_TOE),
        "오른": (S.R_HIP, S.R_KNEE, S.R_ANKLE, S.R_HEEL, S.R_TOE),
    }.items():
        foot = world[:, toe] - world[:, heel]
        foot_med = np.nanmedian(foot, axis=0)
        bad = np.zeros(n, dtype=bool)
        for t in range(n):
            h, k, a = world[t, hip], world[t, knee], world[t, ankle]
            if not np.all(np.isfinite([h, k, a])):
                continue
            flex = 180.0 - S.angle_between(h - k, a - k)
            if flex < HINGE_MIN_FLEX:
                continue
            ha = a - h
            proj = h + ha * np.dot(k - h, ha) / max(np.dot(ha, ha), 1e-9)
            off = k - proj
            f = foot[t] if np.all(np.isfinite(foot[t])) else foot_med
            # 위아래 성분은 빼고 수평 방향만 비교 (y가 위아래)
            if np.dot(off[[0, 2]], f[[0, 2]]) < 0 and np.dot(off[[0, 2]], foot_med[[0, 2]]) < 0:
                bad[t] = True
                # 깊이 착각: 엉덩이-발목 선을 기준으로 무릎을 반대편으로 접는다
                # (엉덩이·발목을 잇는 선에 대한 대칭이라 허벅지·정강이 길이는 그대로)
                world[t, knee] = 2 * proj - k
        for s, e in _ranges(bad, max_gap=1):
            issues.append(Issue("무릎 꺾임 방향", "error", f"{side}무릎", s, e,
                                "무릎이 뒤로 꺾인 모양 = 깊이 착각. 앞으로 굽게 바로잡음",
                                fixed=True, landmarks=[knee]))
            mark((s, e), [knee], "error")

    # 6. 떨림 다듬기 (다듬기 전후 가속도로 떨림 크기를 잰다) → 뼈 길이 고정
    def jitter(a: np.ndarray) -> float:
        acc = a[2:] - 2 * a[1:-1] + a[:-2]
        v = np.linalg.norm(acc, axis=-1)
        return float(np.nanmean(v)) if np.isfinite(v).any() else float("nan")

    jit_before = jitter(img) / body
    img = smooth(img, fps, scale=body)
    world = smooth(world, fps, scale=1.7)
    jit_after = jitter(img) / body

    for name, a, b in S.LIMB_BONES:
        v = world[:, b] - world[:, a]
        nv = np.linalg.norm(v, axis=1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            new_b = world[:, a] + v / nv * lengths[name]
        delta = new_b - world[:, b]
        world[:, b] = new_b
        # 자식 관절도 같이 옮긴다 (팔꿈치를 옮기면 손목도 따라감)
        for name2, a2, b2 in S.LIMB_BONES:
            if a2 == b:
                world[:, b2] += delta

    # 8. 관절 범위 (KB 13-1)
    angles = S.joint_angles(world)
    for name, j in S.JOINTS.items():
        a = angles[name]
        extra = S.ANKLE_EXTRA_MARGIN if "발목" in name else 0.0
        for sev, margin in (("error", S.ROM_ERROR_MARGIN + extra), ("warn", S.ROM_WARN_MARGIN + extra)):
            over = (a > j["max"] + margin) | (a < j["min"] - margin)
            if sev == "warn":
                over &= ~((a > j["max"] + S.ROM_ERROR_MARGIN + extra) | (a < j["min"] - S.ROM_ERROR_MARGIN - extra))
            for s, e in _ranges(np.nan_to_num(over, nan=False).astype(bool), max_gap=1):
                seg = a[s:e + 1]
                peak = float(np.nanmax(seg)) if np.nanmax(seg) > j["max"] else float(np.nanmin(seg))
                issues.append(Issue("관절 범위", sev, name, s, e,
                                    f"{peak:.0f}° (해부학 범위 {j['min']}~{j['max']}°)",
                                    landmarks=[j["pts"][1]]))
                mark((s, e), [j["pts"][1]], sev)

    # 9. 관절 속도
    for name, j in S.JOINTS.items():
        sp = np.abs(np.gradient(angles[name])) * fps
        for s, e in _ranges(np.nan_to_num(sp > ANG_SPEED_WARN, nan=False).astype(bool), max_gap=1):
            issues.append(Issue("관절 속도", "warn", name, s, e,
                                f"초당 {np.nanmax(sp[s:e + 1]):.0f}°로 너무 빠름 (인식 오류 의심)",
                                landmarks=[j["pts"][1]]))
            mark((s, e), [j["pts"][1]], "warn")

    # 10. 발 닿음·미끄러짐·고정 (화면 좌표, 고정 카메라 가정)
    contacts: dict[int, np.ndarray] = {}
    min_len = max(1, int(round(CONTACT_MIN_SEC * fps)))
    for j in (S.L_HEEL, S.R_HEEL, S.L_TOE, S.R_TOE):
        y = img[:, j, 1]
        speed = np.linalg.norm(np.gradient(img[:, j], axis=0), axis=1) * fps / body
        floor = np.nanpercentile(y, 95)
        c = (speed < CONTACT_SPEED) & (y > floor - CONTACT_HEIGHT * body)
        c = np.nan_to_num(c, nan=False).astype(bool)
        keep = np.zeros(n, dtype=bool)
        for s, e in _ranges(c, max_gap=1):
            if e - s + 1 >= min_len:
                keep[s:e + 1] = True
        contacts[j] = keep
        for s, e in _ranges(keep, max_gap=0):
            seg = img[s:e + 1, j]
            anchor = np.nanmedian(seg, axis=0)
            off = np.abs(seg[:, 0] - anchor[0]) / body
            for s2, e2 in _ranges(off > SLIDE_WARN / 2, max_gap=2):
                drift = float(np.nanmax(off[s2:e2 + 1]))
                if e2 - s2 + 1 >= min_len and drift > SLIDE_WARN:
                    issues.append(Issue("발 미끄러짐", "warn", S.NAMES_KO[j], s + s2, s + e2,
                                        f"바닥에 닿아 있는 동안 키의 {drift * 100:.1f}%만큼 밀려 제자리에 고정함",
                                        fixed=True, landmarks=[j]))
                    mark((s + s2, s + e2), [j], "warn")
            # 고정: 닿아 있는 동안 중앙값 자리에. 앞뒤 3프레임은 섞어서 이어 붙임
            img[s:e + 1, j] = anchor
            blend = 3
            for k in range(1, blend + 1):
                w = 1 - k / (blend + 1)
                for t in (s - k, e + k):
                    if 0 <= t < n and not keep[t]:
                        img[t, j] = w * anchor + (1 - w) * img[t, j]

    # 11. 균형: 무게중심이 발 넓이 안에 있는가
    com = np.zeros((n, 2))
    total = 0.0
    for name, a_list, b_list, mass, frac in S.SEGMENT_MASS:
        pa = np.nanmean(img[:, a_list], axis=1)
        pb = np.nanmean(img[:, b_list], axis=1)
        com += mass * (pa + frac * (pb - pa))
        total += mass
    com /= total
    seated = np.zeros(n, dtype=bool)
    thigh = np.nanmedian(np.linalg.norm(img[:, S.L_KNEE] - img[:, S.L_HIP], axis=1))
    for hip, knee in ((S.L_HIP, S.L_KNEE), (S.R_HIP, S.R_KNEE)):
        seated |= np.nan_to_num(np.abs(img[:, hip, 1] - img[:, knee, 1]) < 0.45 * thigh, nan=False).astype(bool)
    out_bos = np.zeros(n, dtype=bool)
    feet = [S.L_HEEL, S.R_HEEL, S.L_TOE, S.R_TOE]
    for t in range(n):
        on = [j for j in feet if contacts[j][t]]
        if not on or not np.isfinite(com[t, 0]):
            continue
        xs = img[t, on, 0]
        lo, hi = np.nanmin(xs) - BOS_MARGIN * body, np.nanmax(xs) + BOS_MARGIN * body
        out_bos[t] = not (lo <= com[t, 0] <= hi)
    for s, e in _ranges(out_bos & ~seated, max_gap=2):
        if e - s + 1 >= min_len:
            issues.append(Issue("균형", "warn", "무게중심", s, e,
                                "무게중심이 발 넓이 밖. 의자·벽을 짚는 구간이 아니면 넘어지는 자세"))
    for s, e in _ranges(out_bos & seated, max_gap=2):
        if e - s + 1 >= min_len:
            issues.append(Issue("균형", "info", "무게중심", s, e, "앉아 있는 구간 (의자가 몸을 받침)"))

    # 보는 방향
    sw = np.nanmedian(np.linalg.norm(img[:, S.L_SHOULDER] - img[:, S.R_SHOULDER], axis=1))
    tl = np.nanmedian(np.linalg.norm(S.mid(img[:, S.L_SHOULDER], img[:, S.R_SHOULDER])
                                     - S.mid(img[:, S.L_HIP], img[:, S.R_HIP]), axis=1))
    ratio = sw / tl
    view = "옆면" if ratio < 0.35 else ("정면" if ratio > 0.6 else "비스듬히")
    if view == "정면":
        issues.append(Issue("촬영 방향", "info", "전체", 0, n - 1,
                            "정면 영상은 무릎·엉덩이 굽힘 각도의 깊이 추정이 덜 정확함 (앉았다 일어나기는 옆면 권장)"))

    stats = dict(jitter_before=jit_before, jitter_after=jit_after, detected=int(detected.sum()),
                 shoulder_torso_ratio=float(ratio))
    issues.sort(key=lambda i: (i.start, -SEV[i.severity]))
    return Result(fps, width, height, img, world, raw_img, reliable, angles, contacts, com, view,
                  issues, lengths, status, body, stats)


def score(res: Result) -> tuple[int, str]:
    """100점에서 깎는다. 고친 문제는 조금, 못 고친 오류는 크게."""
    n = len(res.img_px)
    pts = 100.0
    for i in res.issues:
        frac = (i.end - i.start + 1) / n
        if i.severity == "error":
            pts -= (8 if i.fixed else 25) * min(1.0, 0.3 + frac * 3)
        elif i.severity == "warn":
            pts -= (2 if i.fixed else 6) * min(1.0, 0.3 + frac * 3)
    pts = max(0, int(round(pts)))
    unfixed_err = any(i.severity == "error" and not i.fixed for i in res.issues)
    if unfixed_err or pts < 60:
        verdict = "다시 찍기 권장"
    elif pts < 85:
        verdict = "보정 후 사용 가능 (검토 영상 확인)"
    else:
        verdict = "바로 사용 가능"
    return pts, verdict
