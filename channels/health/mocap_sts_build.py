"""CMU 실측 모션 캡처 → 의자 앉았다 일어나기 두 구간(일어서기·앉기)을 트레이너 리그 각도로 저장.

고른 시도(120fps, 사람 실측):
  일어서기 = 114_04 "Getting up from chair" 0.0~2.8초 (천천히, 상체 숙임 최대 47°, 엉덩이 뜸 1.0초)
  앉기     = 113_15 "Sit in chair and get up" 0.6~2.8초 (엉덩이 뒤로 빼며 천천히 앉음)
보정: 사람마다 의자 높이·표지 위치가 달라, 시작·끝 자세를 리그의 앉은/선 자세에 맞추는 오프셋을
엉덩이 높이 진행률(0=앉음, 1=섬)에 따라 이어 붙인다. 곡선 모양(언제·얼마나 빨리)은 실측 그대로.

사용: python3 -I mocap_sts_build.py <cmu dl 폴더>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mocap_cmu  # noqa: E402

OUT = os.path.join(HERE, "docs/motion_library/mocap/cmu")
SEAT = dict(total=4.0, thigh=88.0, shank=6.0)
STAND = dict(total=2.5, thigh=1.5, shank=4.0)   # 선 자세도 무릎을 5° 남짓 살짝 굽힘(잠그지 않기)
PHASES = [
    ("rise", "114", "114_04", 0.0, 2.8, 1.0),
    ("lower", "113", "113_15", 0.6, 2.8, 0.8),   # 앉기는 상체 숙임이 61°로 커서 80%로 (일어서기와 맞춤)
]


def build(dl):
    os.makedirs(OUT, exist_ok=True)
    for name, subj, trial, t0, t1, trunk_gain in PHASES:
        d = mocap_cmu.sagittal(f"{dl}/{subj}.asf", f"{dl}/{trial}.amc")
        seg = d[int(t0 * 120): int(t1 * 120) + 1]
        a, b = seg[0], seg[-1]
        y0, y1 = a["hip_y"], b["hip_y"]
        st, en = (SEAT, STAND) if name == "rise" else (STAND, SEAT)
        hd0, hd1 = a["head"] - a["trunk"], b["head"] - b["trunk"]
        rows = []
        for r in seg:
            s = (r["hip_y"] - y0) / (y1 - y0)
            s = min(1.0, max(0.0, s))
            row = {}
            for k in ("thigh", "shank"):
                off = (st[k] - a[k]) * (1 - s) + (en[k] - b[k]) * s
                row[k] = r[k] + off
            # 표지 위치 차이로 무릎이 뒤로 꺾여 보이지 않게(정강이 1.5° 아래는 20%만 반영)
            if row["shank"] < 1.5:
                row["shank"] = 1.5 - (1.5 - row["shank"]) * 0.2
            base = a["trunk"] * (1 - s) + b["trunk"] * s
            tgt = st["total"] * (1 - s) + en["total"] * s
            row["total"] = tgt + trunk_gain * (r["trunk"] - base)
            row["head_m"] = (r["head"] - r["trunk"]) - (hd0 * (1 - s) + hd1 * s)
            row["hip_s"] = s
            rows.append({k: round(v, 2) for k, v in row.items()})
        meta = dict(source=f"CMU Graphics Lab Motion Capture Database, trial {trial}",
                    url=f"https://mocap.cs.cmu.edu/subjects/{subj}/{trial}.amc",
                    window=[t0, t1], fps=120, trunk_gain=trunk_gain,
                    credit="The data used in this project was obtained from mocap.cs.cmu.edu. "
                           "The database was created with funding from NSF EIA-0196217.")
        path = f"{OUT}/sts_{name}.json"
        json.dump(dict(meta=meta, frames=rows), open(path, "w"), ensure_ascii=False)
        pk = max(rows, key=lambda r: r["total"])
        print(name, trial, len(rows), "frames, trunk peak", pk["total"], "->", path)


if __name__ == "__main__":
    build(sys.argv[1])
