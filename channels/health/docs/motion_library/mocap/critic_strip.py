"""프레임 띠(초당 6장, 시각 표시) 검수: Gemini가 동영상을 1초 1장으로만 보는 한계를 피해 모든 자세를 본다.
실행: python3 critic_strip.py <mp4> [시작초] [길이초] [crop=w:h:x:y]
"""
import base64, json, os, subprocess, sys, tempfile, urllib.request, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
P = """This image is a contact sheet of a 2D cut-out character animation, 6 frames per second (read left-to-right, top-to-bottom; each frame has its time stamp), showing one 5-second rep of chair sit-to-stand with arms folded, side view, from a senior-exercise video.
Motion data is from real optical motion capture (CMU). Act as a strict senior animation director + biomechanist.
Score 1-10: motion_naturalness, joint_coordination, balance_plausibility, body_shape_integrity (gaps, seams, distorted parts), arm_pose_readability, overall.
List concrete defects with frame time and exact fix. Return ONLY JSON {"scores":{},"defects":[{"t":..,"part":"","problem":"","fix":""}],"top3":[]}"""
def run(mp4, t0="0", dur="5", crop="440:560:420:110"):
    png = tempfile.mktemp(suffix=".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t0, "-i", mp4, "-t", dur, "-vf",
        f"fps=6,crop={crop},drawtext=text='%{{pts\\:flt}}':x=8:y=8:fontsize=22:fontcolor=black,scale=220:-1,tile=10x3",
        "-frames:v", "1", png], check=True)
    v = base64.b64encode(open(png, "rb").read()).decode()
    body = json.dumps({"model": "gemini-3.1-pro-preview", "messages": [{"role": "user", "content": [
        {"type": "text", "text": P}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + v}}]}]}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body,
        {"Authorization": "Bearer dummy", "Content-Type": "application/json"}), timeout=900))
    s = r["choices"][0]["message"]["content"]
    d = json.loads(s[s.find("{"):s.rfind("}") + 1])
    out = os.path.join(HERE, f"critic_strip_{datetime.datetime.now():%Y%m%d_%H%M}.json")
    json.dump(d, open(out, "w"), ensure_ascii=False, indent=1)
    return d, out, png
if __name__ == "__main__":
    d, out, png = run(*sys.argv[1:])
    print(json.dumps(d, ensure_ascii=False, indent=1)); print(out, png)
