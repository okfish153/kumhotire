"""우리 캐릭터 영상 vs 참고 영상 비교 검수 (Gemini 3.1 Pro가 두 영상을 같이 보고 점수·고칠 점을 낸다).
실행: python3 critic_sts.py <우리 mp4> [참고 유튜브 id] [구간]
결과: critic_<날짜시각>.json (이 폴더)
"""
import base64
import datetime
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
P = """You are a senior animation director and a biomechanics expert reviewing a 2D cut-out character animation of a chair sit-to-stand exercise
(arms folded across the chest, armless chair, side view) made for a senior-health YouTube channel.
VIDEO A = our character animation. VIDEO B = a real human demonstration (reference, segment {seg}).
Compare A against B and against correct technique (trunk leans forward before seat-off, hips lift, knees extend, slow controlled lowering with hips back).
Be strict and specific. Score 1-10 each: motion_naturalness, timing_and_tempo, joint_coordination, balance_plausibility (center of mass over feet at seat-off),
body_shape_integrity (no broken joints, gaps, seams, twisted hands, stretched parts), arm_pose_readability (does it read as folded arms), overall_professional_quality.
Return ONLY JSON: {{"scores":{{...}},"visible_defects":[{{"time_in_A":"s.s","part":"...","problem":"...","fix":"..."}}],
"timing_compare":"...", "top3_fixes":["...","...","..."]}}"""


def critic(mp4, ref="zf2y6Pvm2Nw", seg="02:30-03:15"):
    v = base64.b64encode(open(mp4, "rb").read()).decode()
    body = json.dumps({"model": "gemini-3.1-pro-preview", "messages": [{"role": "user", "content": [
        {"type": "text", "text": P.format(seg=seg)},
        {"type": "text", "text": "VIDEO A:"},
        {"type": "image_url", "image_url": {"url": f"data:video/mp4;base64,{v}"}},
        {"type": "text", "text": "VIDEO B:"},
        {"type": "image_url", "image_url": {"url": f"https://www.youtube.com/watch?v={ref}"}}]}]}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body,
        {"Authorization": "Bearer dummy", "Content-Type": "application/json"}), timeout=900))
    s = r["choices"][0]["message"]["content"]
    d = json.loads(s[s.find("{"):s.rfind("}") + 1])
    d["_ours"], d["_ref"] = os.path.basename(mp4), f"{ref} {seg}"
    out = os.path.join(HERE, f"critic_{datetime.datetime.now():%Y%m%d_%H%M}.json")
    json.dump(d, open(out, "w"), ensure_ascii=False, indent=1)
    return d, out


if __name__ == "__main__":
    d, out = critic(*sys.argv[1:])
    print(json.dumps(d, ensure_ascii=False, indent=1))
    print(out)
