"""단어 강조 자막 + 소리 크기 맞추기 시험 영상 → output/karaoke_test.mp4 (실제 에피소드 아님)"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, ROOT, os.path.join(ROOT, "tools")]
from PIL import Image
import audio, karaoke as K, kkomang_voice as V, loudness, word_timing as WT
from video import paste

LINES = ["오늘 라면값이 또 오른다는 소식, 들으셨죠?",
         "그 시절엔 말이죠, 1980년 라면 한 봉지가 100원이었어요."]   # 시험용 문장(숫자 확인 안 함, 게시 금지)
VD = os.path.join(HERE, "assets", "voice", "karaoke_test"); os.makedirs(VD, exist_ok=True)
starts, words, t = [], [], 0.4
for k, s in enumerate(LINES, 1):
    p = os.path.join(VD, f"line_{k:02d}.wav")
    if not os.path.exists(p):
        V.kkomang(s, p)
    words.append(WT.align(p, s)); starts.append(t)
    t += len(audio.read_wav(p)) / audio.SR + 0.35
TOTAL, FPS = t + 0.6, 30
base = Image.open(os.path.join(HERE, "assets", "character", "kkomang_base.png")).convert("RGBA")
tmp = tempfile.mkdtemp()
audio.build_mix(TOTAL, [os.path.join(VD, f"line_{k:02d}.wav") for k in (1, 2)], starts, [], f"{tmp}/a.wav", style="cute")
ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                       "-r", str(FPS), "-i", "-", "-i", f"{tmp}/a.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                       "-crf", "20", "-c:a", "aac", "-shortest", f"{tmp}/v.mp4"], stdin=subprocess.PIPE)
for f in range(int(TOTAL * FPS)):
    tt = f / FPS
    c = Image.new("RGBA", (1080, 1920), (255, 244, 224, 255))
    c.alpha_composite(Image.new("RGBA", (1080, 420), (139, 94, 60, 255)), (0, 1400))
    paste(c, base, 540, 860, 760 / base.height)
    i = max([k for k, s in enumerate(starts) if s <= tt], default=0)
    paste(c, K.caption(words[i], tt - starts[i]), 540, 1610)
    ff.stdin.write(c.convert("RGB").tobytes())
ff.stdin.close(); ff.wait()
out = os.path.join(HERE, "output", "karaoke_test.mp4")
loudness.normalize(f"{tmp}/v.mp4", out)
for w in words: print(w)
