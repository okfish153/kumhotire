"""학습 자료 만들기: CMU 모션캡처(ASF/AMC) → 표준 25관절 3D (30fps) → 한 파일(npz).

python3 -m motion_engine.lift.data <CMU 폴더> <출력.npz> [--list selected.json] [--exclude 02,114]

CMU 데이터베이스는 모든 용도(상업 포함) 무료: "The data used in this project was obtained from mocap.cs.cmu.edu.
The database was created with funding from NSF EIA-0196217."
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from ..sources import from_cmu


def _one(args):
    asf, amc, fps = args
    try:
        st = max(1, round(fps / 30))
        mo = from_cmu(asf, amc, fps=fps, stride=st)
        P = mo.P.astype(np.float32)
        if len(P) < 40 or not np.all(np.isfinite(P)):
            return None
        h = np.percentile(P[:, 5, 1] - np.minimum(P[:, 19, 1], P[:, 24, 1]), 90)
        if not 1.2 < h < 2.2:          # 키가 이상하면 (단위·뼈대 문제) 버림
            return None
        return Path(amc).stem, P
    except Exception:
        return None


def build(root: str, out: str, listing: str | None = None, exclude=("02", "114")):
    root = Path(root)
    fps_of = {}
    if listing and Path(listing).exists():
        for t, txt in json.loads(Path(root / "list.json").read_text()) if (root / "list.json").exists() else []:
            try:
                fps_of[t] = float(txt[7])
            except Exception:
                pass
    jobs = []
    for amc in sorted(root.glob("*.amc")):
        subj = amc.stem.split("_")[0]
        if subj in exclude:
            continue
        asf = root / f"{subj}.asf"
        if asf.exists():
            jobs.append((str(asf), str(amc), fps_of.get(amc.stem, 120.0)))
    names, seqs = [], []
    with ProcessPoolExecutor() as ex:
        for r in ex.map(_one, jobs, chunksize=4):
            if r:
                names.append(r[0])
                seqs.append(r[1])
    lens = np.array([len(s) for s in seqs])
    np.savez_compressed(out, P=np.concatenate(seqs), lens=lens, names=np.array(names))
    print(f"{len(seqs)}/{len(jobs)} 시퀀스, {lens.sum()} 프레임 ({lens.sum() / 30 / 60:.1f}분) → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("out")
    ap.add_argument("--list")
    ap.add_argument("--exclude", default="02,114")
    a = ap.parse_args()
    build(a.root, a.out, a.list or "x", tuple(a.exclude.split(",")))
