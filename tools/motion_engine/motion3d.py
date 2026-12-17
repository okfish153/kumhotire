"""표준 3D 동작 형식 motion3d/1: 저장·불러오기·기본 계산.

{"schema": "motion3d/1", "fps": 30, "joints": [...], "positions": [N][J][3] (미터, Y 위),
 "contacts": {"l_foot": [0/1...], "r_foot": [...]}, "meta": {...}}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .skeleton import J, JOINTS


@dataclass
class Motion3D:
    fps: float
    P: np.ndarray                      # (N, J, 3)
    contacts: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.P)

    def joint(self, name: str) -> np.ndarray:
        return self.P[:, J[name]]

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        d = {"schema": "motion3d/1", "fps": self.fps, "joints": JOINTS,
             "positions": np.round(self.P, 4).tolist(),
             "contacts": {k: np.asarray(v).astype(int).tolist() for k, v in self.contacts.items()},
             "meta": self.meta}
        path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return path

    @staticmethod
    def load(path: str | Path) -> "Motion3D":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        assert d["schema"] == "motion3d/1", d.get("schema")
        P = np.asarray(d["positions"], dtype=float)
        if d["joints"] != JOINTS:   # 이름 순서가 다르면 맞춤
            idx = [d["joints"].index(n) for n in JOINTS]
            P = P[:, idx]
        return Motion3D(d["fps"], P, {k: np.asarray(v, bool) for k, v in d.get("contacts", {}).items()},
                        d.get("meta", {}))

    def resample(self, fps: float) -> "Motion3D":
        """시간 보간으로 fps 바꾸기 (예: CMU 120fps → 30fps)."""
        t_old = np.arange(self.n) / self.fps
        t_new = np.arange(0, t_old[-1] + 1e-9, 1.0 / fps)
        P = np.empty((len(t_new), *self.P.shape[1:]))
        for j in range(self.P.shape[1]):
            for a in range(3):
                P[:, j, a] = np.interp(t_new, t_old, self.P[:, j, a])
        idx = np.clip(np.round(t_new * self.fps).astype(int), 0, self.n - 1)
        con = {k: np.asarray(v)[idx] for k, v in self.contacts.items()}
        return Motion3D(fps, P, con, dict(self.meta))

    def bone_lengths(self) -> dict:
        from .skeleton import PARENT
        out = {}
        for c, p in PARENT.items():
            if p:
                out[c] = float(np.nanmedian(np.linalg.norm(self.P[:, J[c]] - self.P[:, J[p]], axis=-1)))
        return out


def foot_contacts(P: np.ndarray, fps: float, height_tol=0.05, speed_tol=0.35) -> dict:
    """발이 바닥 가까이(5cm) 있고 거의 멈춰 있으면(초속 35cm 이하) 닿음."""
    out = {}
    for side in "lr":
        pts = P[:, [J[f"{side}_heel"], J[f"{side}_toe"], J[f"{side}_ankle"]]]
        low = pts[:, :, 1].min(1)
        v = np.zeros(len(P))
        if len(P) > 1:
            sp = np.linalg.norm(np.diff(pts.mean(1), axis=0), axis=-1) * fps
            v[1:] = sp
            v[0] = sp[0]
        out[f"{side}_foot"] = (low < low.min() + height_tol) & (v < speed_tol)
    return out
