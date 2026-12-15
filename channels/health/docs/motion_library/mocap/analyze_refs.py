"""참고 영상 프레임 분석 → 동작 키포즈·타이밍 (H001 2차판).
Gemini가 유튜브 영상을 직접 보고 구간을 0.25~0.5초 단위로 분석해, 관절 각도·발 위치·속도를 JSON으로 낸다.
원본 영상 화면은 쓰지 않는다. 결과(숫자)만 캐릭터 애니메이션에 쓴다.
실행: python3 analyze_refs.py  → refs/<id>_<동작>.json
"""
import json, os, sys, urllib.request, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "refs"); os.makedirs(OUT, exist_ok=True)
STS = [("CZWDbfpoYF4", "00:00-00:30"), ("zf2y6Pvm2Nw", "02:30-03:15"), ("mz9So3gEgH4", "00:06-00:40"),
       ("qkV0UvjXgcs", "00:38-01:02"), ("D7KExoUhSA0", "00:20-00:40"), ("X_jJDBAkTrM", "00:37-01:15")]
BAL = [("VUq6IgQAVJM", "01:00-01:26"), ("n5lc_PYZODs", "00:08-01:16")]
P_STS = """You are a biomechanics motion-capture analyst. Watch the segment {seg} of this video frame by frame.
The demonstrator performs chair sit-to-stand (rising from a chair and sitting back down).
Report what you actually see; write null if a value cannot be seen. Angles in degrees.
Definitions: trunk_lean = angle of shoulder-hip line from vertical (forward positive). hip_flex = 180 - angle(shoulder,hip,knee). knee_flex = 180 - angle(hip,knee,ankle). shank_tilt = angle of knee-ankle line from vertical (knee forward of ankle positive). head_pitch: down positive.
Return ONLY JSON:
{{"camera_view":"side|front|oblique|mixed","side_view_times":["mm:ss-mm:ss"],"arm_mode":"crossed on chest|hands on thighs|hands on chair|arms forward|other","chair":"armless/armrest, height relative to knee",
"foot_setup":{{"feet_width":"e.g. hip width","heel_position_vs_knee_when_seated_cm":number,"feet_flat":true}},
"reps":[{{"start":"mm:ss.s","seat_off":"mm:ss.s","full_stand":"mm:ss.s","start_down":"mm:ss.s","seat_touch":"mm:ss.s"}}],
"keyposes":[{{"name":"seated|lean_forward|seat_off|mid_rise|standing|mid_descent|pre_touch","t":"mm:ss.s","trunk_lean":n,"hip_flex":n,"knee_flex":n,"shank_tilt":n,"head_pitch":n,"elbow_flex":n,"shoulder_flex":n}}],
"style_notes":["breathing cues, tempo cues, coaching cues visible as captions"],
"form_errors_shown":["..."]}}
Measure keyposes for at least two different reps if visible. Times must be within the segment."""
P_BAL = """You are a biomechanics motion-capture analyst. Watch the segment {seg} of this video frame by frame.
It shows a staged standing balance test: feet side by side, semi-tandem (instep of one foot touching big toe of the other), tandem (heel directly in front of toes), and possibly one-leg stance.
Report what you see; null if not visible. Return ONLY JSON:
{{"camera_view":"...","stages":[{{"name":"side_by_side|semi_tandem|tandem|one_leg","start":"mm:ss.s","end":"mm:ss.s",
"foot_offset_forward_footlengths":n,"foot_offset_lateral_footwidths":n,"which_foot_front":"left|right",
"how_feet_moved_into_position":"describe step sequence and duration in seconds",
"arms":"position and movement","support":"helper/chair/none and hand contact","sway":"describe sway: direction, amplitude (small/medium/large), frequency (slow/fast)",
"trunk":"upright/lean","gaze":"forward/down"}}],
"transitions_seconds":n,"coaching_captions":["..."],"safety_setup":"..."}}"""
def ask(job):
    vid, seg, kind = job
    P = (P_STS if kind == "sts" else P_BAL).format(seg=seg)
    body = json.dumps({"model": "gemini-3.1-pro-preview", "messages": [{"role": "user", "content": [
        {"type": "text", "text": P}, {"type": "image_url", "image_url": {"url": f"https://www.youtube.com/watch?v={vid}"}}]}]}).encode()
    for _ in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body,
                {"Authorization": "Bearer dummy", "Content-Type": "application/json"}), timeout=900))
            s = r["choices"][0]["message"]["content"]; s = s[s.find("{"):s.rfind("}") + 1]
            d = json.loads(s); d["_video"] = vid; d["_segment"] = seg
            json.dump(d, open(os.path.join(OUT, f"{vid}_{kind}.json"), "w"), ensure_ascii=False, indent=1)
            return vid, "ok"
        except Exception as e:
            err = str(e)
    return vid, "fail " + err
jobs = [(v, s, "sts") for v, s in STS] + [(v, s, "bal") for v, s in BAL]
with cf.ThreadPoolExecutor(8) as ex:
    for v, st in ex.map(ask, jobs):
        print(v, st, flush=True)
