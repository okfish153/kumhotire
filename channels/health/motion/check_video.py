"""해부학 영상검사기 — 한 번에 실행.

영상 (직접 찍은 것·참고 영상·Flow로 만든 것) → 관절 뽑기 → 해부학 검사·보정 → 결과물

결과 (출력폴더 안)
  report.md           사람이 읽는 검사 보고서 (점수, 판정, 문제 구간)
  report.json         같은 내용 (자동화용)
  motion_clean.json   검사·보정한 동작 데이터 (캐릭터에 입히는 재료)
  review.mp4          검토 영상 (내부용, 공개 금지)
  posemap.mp4         포즈 기반 AI 영상 생성용 뼈대 영상
  character.mp4       2D 캐릭터 따라 하기 미리보기

원본 영상은 동작을 읽는 데만 쓰고 결과 영상(posemap·character 오른쪽)에는 들어가지 않는다.
review.mp4와 character.mp4 왼쪽 칸에는 원본이 보이므로 내부 확인용으로만 쓴다.

사용:
  python3 -m motion.check_video 영상.mp4 출력폴더
  python3 -m motion.check_video --motion motion_raw.json 출력폴더   (관절 뽑기를 건너뜀)
  옵션: --no-video (보고서·데이터만), --no-source (character 왼쪽 칸에 원본 대신 뼈대만)
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

from . import anatomy, render
from . import skeleton as S
from .extract import extract, to_arrays


def _t(frame: int, fps: float) -> str:
    s = frame / fps
    return f"{int(s // 60)}:{s % 60:05.2f}"


def write_report(res: anatomy.Result, source: str, out: Path) -> dict:
    pts, verdict = anatomy.score(res)
    n = len(res.img_px)
    rom = {}
    for name, j in S.JOINTS.items():
        a = res.angles[name]
        if np.isfinite(a).any():
            rom[name] = dict(min=round(float(np.nanmin(a)), 1), max=round(float(np.nanmax(a)), 1),
                             range=f"{j['min']}~{j['max']}")
    counts = Counter((i.kind, i.severity) for i in res.issues)
    rep = dict(source=source, frames=n, fps=res.fps, seconds=round(n / res.fps, 2), view=res.view,
               score=pts, verdict=verdict, stats=res.stats, bone_lengths_m=res.bone_lengths,
               joint_ranges=rom, issues=res.issues_dict())
    (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=float), encoding="utf-8")

    L = [f"# 해부학 영상검사 보고서: {source}", "",
         f"- 길이 {n}프레임 · {n / res.fps:.1f}초 · {res.fps:.0f}fps · 촬영 방향 **{res.view}**",
         f"- 사람을 찾은 프레임 {res.stats['detected']}/{n}",
         f"- 떨림 (프레임당 흔들림, 키 대비): {res.stats['jitter_before'] * 100:.2f}% → 다듬은 뒤 {res.stats['jitter_after'] * 100:.2f}%",
         f"- **점수 {pts}/100 · 판정: {verdict}**", "",
         "## 문제 종류별 개수", "", "| 검사 | 심각도 | 개수 |", "|---|---|---|"]
    sev_ko = {"error": "오류", "warn": "주의", "info": "참고"}
    for (k, s), c in sorted(counts.items(), key=lambda x: (-anatomy.SEV[x[0][1]], x[0][0])):
        L.append(f"| {k} | {sev_ko[s]} | {c} |")
    L += ["", "## 관절 각도 범위 (보정 후)", "",
          "| 관절 | 영상 속 최소 | 최대 | 해부학 범위 (KB 13-1) |", "|---|---|---|---|"]
    for name, r in rom.items():
        L.append(f"| {name} | {r['min']:.0f}° | {r['max']:.0f}° | {r['range']}° |")
    L += ["", "## 문제 구간", "", "| 시간 | 프레임 | 심각도 | 검사 | 부위 | 내용 | 처리 |", "|---|---|---|---|---|---|---|"]
    for i in res.issues:
        L.append(f"| {_t(i.start, res.fps)}~{_t(i.end, res.fps)} | {i.start}~{i.end} | {sev_ko[i.severity]} | "
                 f"{i.kind} | {i.target} | {i.detail} | {'자동 보정' if i.fixed else '사람 확인'} |")
    L += ["", "## 읽는 법", "",
          "- **오류**: 사람 몸으로는 불가능한 자세 = 인식이 틀린 것. 자동 보정했어도 검토 영상에서 그 구간을 본다",
          "- **주의**: 가능하지만 의심스러운 것 (가려짐, 미끄러짐, 빠른 움직임, 균형)",
          "- **참고**: 앉은 구간처럼 문제는 아니지만 알아 둘 것",
          "- 관절 범위 기준은 노인운동 KB 2부 13-1 (교안 값). 영상 추정 오차를 감안해 +10°부터 주의, +25°부터 오류",
          "- 검토 영상: 초록 = 정상, 노랑 = 보정·주의, 빨강 = 오류, 회색 얇은 선 = 보정 전, 파란 원 = 바닥에 닿은 발, 흰 십자 = 무게중심",
          ""]
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")
    return rep


def save_motion(res: anatomy.Result, source: str, out: Path) -> None:
    def clean(a):
        return np.where(np.isfinite(a), np.round(a, 4), None).tolist()
    m = dict(source=source, fps=res.fps, width=res.width, height=res.height, frames=len(res.img_px),
             view=res.view, body_height_px=res.body_px,
             note="image_px: 화면 좌표(픽셀, 다듬고 발 고정). world_m: 3D(미터, 뼈 길이 고정, y 아래가 +). angles: 도",
             image_px=clean(res.img_px), world_m=clean(res.world),
             angles={k: clean(v) for k, v in res.angles.items()},
             contacts={S.NAMES_KO[j]: c.astype(int).tolist() for j, c in res.contacts.items()},
             bone_lengths_m=res.bone_lengths)
    (out / "motion_clean.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")


def run(out: Path, video: Path | None = None, motion_json: Path | None = None,
        make_video: bool = True, show_source: bool = True, ref: str | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if motion_json:
        m = json.loads(Path(motion_json).read_text(encoding="utf-8"))
    else:
        m = extract(video)
        (out / "motion_raw.json").write_text(json.dumps(m), encoding="utf-8")
    t1 = time.time()
    img, vis, world = to_arrays(m)
    res = anatomy.analyze(img, vis, world, m["fps"], m["width"], m["height"])
    rep = write_report(res, m["source"], out)
    save_motion(res, m["source"], out)
    if ref == "sts":   # 참고 영상 정답지와 비교 (의자 앉았다 일어나기)
        from . import reference as RF
        rdata = json.loads(RF.REF_OUT.read_text(encoding="utf-8"))
        sg, fps = RF.from_motion_clean(out / "motion_clean.json")
        cmp = RF.compare(sg, fps, rdata)
        rep["reference"] = cmp
        with open(out / "report.md", "a", encoding="utf-8") as f:
            f.write("\n" + RF.report_md(cmp, m["source"]))
        (out / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    t2 = time.time()
    if make_video:
        src = video if (video and show_source) else None
        render.review_video(res, out / "review.mp4", video)
        render.posemap_video(res, out / "posemap.mp4")
        render.character_video(res, out / "character.mp4", src)
    t3 = time.time()
    rep["timing_sec"] = dict(extract=round(t1 - t0, 1), analyze=round(t2 - t1, 1), render=round(t3 - t2, 1))
    print(f"점수 {rep['score']}/100 · {rep['verdict']} · 문제 {len(rep['issues'])}건 · "
          f"시간 뽑기 {t1 - t0:.1f}s / 검사 {t2 - t1:.1f}s / 그리기 {t3 - t2:.1f}s → {out}")
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description="해부학 영상검사기")
    ap.add_argument("video", nargs="?", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--motion", type=Path, help="이미 뽑은 motion_raw.json")
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--no-source", action="store_true")
    ap.add_argument("--ref", choices=["sts"], help="참고 영상 정답지와 비교 (sts = 의자 앉았다 일어나기)")
    a = ap.parse_args()
    if not a.video and not a.motion:
        ap.error("영상 또는 --motion 중 하나는 필요합니다")
    run(a.out_dir, a.video, a.motion, not a.no_video, not a.no_source, a.ref)


if __name__ == "__main__":
    main()
