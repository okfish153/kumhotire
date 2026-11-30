"""완성 영상 소리 크기 맞추기 (「추억을 읽는 시간」 전용)

ffmpeg loudnorm을 두 번 돌린다: 1번째에 소리 크기를 재고, 2번째에 잰 값으로 고르게 맞춘다(한 번만 돌리면 소리가 출렁인다).
기준: 통합 음량 -14 LUFS(유튜브·인스타·틱톡에서 흔히 쓰는 기준), 최고점 -1.5 dBTP, 음량 폭 11.
영상은 다시 만들지 않고 그대로 복사, 소리만 AAC 192k로 다시 만든다.

사용법: python3 channels/chueok/loudness.py output/m001_라면_1min.mp4            → 같은 파일을 고쳐 씀
       python3 channels/chueok/loudness.py 입력.mp4 출력.mp4
       python3 channels/chueok/loudness.py 입력.mp4 --check                       → 재기만 함
"""
import json, os, re, subprocess, sys, tempfile

I, TP, LRA = -14.0, -1.5, 11.0


def measure(path, extra=""):
    af = f"loudnorm=I={I}:TP={TP}:LRA={LRA}{extra}:print_format=json"
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", af, "-vn", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return json.loads(re.findall(r"\{[^{}]+\}", err)[-1])


def normalize(src, dst):
    m = measure(src)
    extra = (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
             f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    tmp = tempfile.NamedTemporaryFile(suffix=os.path.splitext(dst)[1], dir=os.path.dirname(os.path.abspath(dst)), delete=False).name
    subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-map", "0", "-c:v", "copy",
                           "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}{extra},aresample=48000",
                           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
    os.replace(tmp, dst)
    after = measure(dst)
    print(f"{os.path.basename(dst)}: {float(m['input_i']):.1f} → {float(after['input_i']):.1f} LUFS, "
          f"최고점 {float(after['input_tp']):.1f} dBTP")
    return after


if __name__ == "__main__":
    src = sys.argv[1]
    if "--check" in sys.argv:
        m = measure(src)
        print(f"{src}: {float(m['input_i']):.1f} LUFS, 최고점 {float(m['input_tp']):.1f} dBTP, 음량 폭 {float(m['input_lra']):.1f}")
    else:
        normalize(src, sys.argv[2] if len(sys.argv) > 2 else src)
