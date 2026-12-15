"""CMU 모션 캡처(ASF/AMC) → 옆모습(시상면) 관절 각도.

출처: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu)
  "The data used in this project was obtained from mocap.cs.cmu.edu.
   The database was created with funding from NSF EIA-0196217."
  누구나 자유롭게 쓸 수 있음(상업 포함, 원 데이터 재판매만 금지). 영상에는 관절 각도만 쓴다.

각도 규칙은 trainer_rig.py와 같다: 수직에서 잰 도, 앞(+)이 양수.
  pelvis·spine·head : 위로 향한 마디(골반→허리, 허리→목, 목→머리)
  thigh·uarm·farm   : 아래로 향한 마디(엉덩→무릎, 어깨→팔꿈치, 팔꿈치→손목)
  shank             : 위로 향한 마디(발목→무릎)

사용: python3 -I mocap_cmu.py <asf> <amc> [out.json]
"""
import json
import sys

import numpy as np


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _euler(vals, order):
    # 고정축 순서(첫 축 먼저): R = R_last ... R_first  (AMC 관례)
    m = np.eye(3)
    for ax, v in zip(order, vals):
        m = _rot(ax, v) @ m
    return m


def parse_asf(path):
    bones, hier = {}, {}
    lines = open(path, errors="ignore").read().splitlines()
    i, sec = 0, None
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith(":"):
            sec = ln.split()[0]
            i += 1
            continue
        if sec == ":root":
            p = ln.split()
            if p and p[0] == "order":
                root_order = [x.lower() for x in p[1:]]
            if p and p[0] == "axis":
                root_axis = p[1].lower()
        if sec == ":bonedata" and ln == "begin":
            b = {"dof": []}
            i += 1
            while lines[i].strip() != "end":
                p = lines[i].split()
                if p[0] == "name":
                    b["name"] = p[1]
                elif p[0] == "direction":
                    b["dir"] = np.array(list(map(float, p[1:4])))
                elif p[0] == "length":
                    b["len"] = float(p[1])
                elif p[0] == "axis":
                    vals = list(map(float, p[1:4]))
                    order = p[4].lower()
                    b["C"] = _euler(vals, order)
                elif p[0] == "dof":
                    b["dof"] = p[1:]
                i += 1
            bones[b["name"]] = b
        if sec == ":hierarchy":
            p = ln.split()
            if p and p[0] not in ("begin", "end"):
                hier[p[0]] = p[1:]
        i += 1
    return bones, hier


def parse_amc(path):
    frames, cur = [], None
    for ln in open(path, errors="ignore"):
        ln = ln.strip()
        if not ln or ln[0] in "#:":
            continue
        p = ln.split()
        if len(p) == 1 and p[0].isdigit():
            cur = {}
            frames.append(cur)
            continue
        if cur is not None:
            cur[p[0]] = list(map(float, p[1:]))
    return frames


def fk(bones, hier, frame):
    """한 프레임의 관절 끝 위치(마디 이름 → 끝점)와 root 위치."""
    pos = {}
    r = frame["root"]
    rootR = _euler(r[3:6], "xyz")
    pos["root"] = np.array(r[0:3])
    glob = {"root": rootR}

    def walk(parent):
        for ch in hier.get(parent, []):
            b = bones[ch]
            vals = frame.get(ch, [])
            m = np.eye(3)
            for d, v in zip(b["dof"], vals):
                m = _rot(d[1], v) @ m
            C = b["C"]
            L = C @ m @ C.T
            g = glob[parent] @ L
            glob[ch] = g
            pos[ch] = pos[parent] + g @ (b["dir"] * b["len"])
            walk(ch)

    walk("root")
    return pos


def sagittal(asf, amc, side="r"):
    bones, hier = parse_asf(asf)
    frames = parse_amc(amc)
    P = [fk(bones, hier, f) for f in frames]
    # 앞 방향: 골반 좌우축 × 위, 처음 1초 평균(발은 고정)
    lat = np.mean([p["lhipjoint"] - p["rhipjoint"] for p in P[:120]], axis=0)
    up = np.array([0.0, 1.0, 0.0])
    lat[1] = 0
    lat /= np.linalg.norm(lat)
    fwd = np.cross(lat, up)  # 왼쪽 × 위 = 앞
    # 처음 자세에서 발끝이 앞이 되도록 부호 확인
    toe = np.mean([p[side + "toes"] - p[side + "tibia"] for p in P[:120]], axis=0)
    if toe @ fwd < 0:
        fwd = -fwd
    fwd0 = fwd

    def ang(v, down=False):
        f = v @ fwd
        u = v @ up
        if down:
            return float(np.degrees(np.arctan2(f, -u)))
        return float(np.degrees(np.arctan2(f, u)))

    out = []
    for p in P:
        lat = p["lhipjoint"] - p["rhipjoint"]
        lat[1] = 0
        lat /= np.linalg.norm(lat)
        f2 = np.cross(lat, up)
        fwd = f2 if f2 @ fwd0 >= 0 else -f2
        fwd0 = fwd
        hip = (p["lhipjoint"] + p["rhipjoint"]) / 2
        knee, ank = p[side + "femur"], p[side + "tibia"]
        lb, tx, neck, head = p["lowerback"], p["thorax"], p["lowerneck"], p["head"]
        sh, el, wr = p[side + "clavicle"], p[side + "humerus"], p[side + "radius"]
        out.append(dict(
            pelvis=ang(lb - hip),
            trunk=ang(neck - hip),
            spine=ang(neck - lb) - ang(lb - hip),
            head=ang(head - neck),
            thigh=ang(knee - hip, down=True),
            shank=ang(knee - ank),
            uarm=ang(el - sh, down=True),
            farm=ang(wr - el, down=True),
            hip_y=float(hip @ up), hip_x=float(hip @ fwd),
            ank_x=float(ank @ fwd), ank_y=float(ank @ up),
        ))
    return out


if __name__ == "__main__":
    res = sagittal(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        json.dump(res, open(sys.argv[3], "w"))
    for k in range(0, len(res), 60):
        r = res[k]
        print(f"{k/120:5.1f}s " + " ".join(f"{n}={r[n]:6.1f}" for n in
              ("pelvis", "trunk", "thigh", "shank", "uarm", "farm", "hip_y")))
