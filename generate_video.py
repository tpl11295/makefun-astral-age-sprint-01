#!/usr/bin/env python3
"""ASTRAL AGE — Episode 1: The Sigil Road.
Builds video.mp4 (45s, 1080x1920, H.264 + AAC) from 8 original stills
generated for this entry, plus a synthesised 80s New Age synth-pad score,
then renders keyframes.jpg with the exact commands from the kit rules.

Stills: stills/shot-01.jpg .. shot-08.jpg (1080x1920, converted from the
generated WebP originals in stills/raw/). Audio: numpy/scipy synthesis,
chords Am9 -> Fmaj7 -> Cmaj7 -> G6, detuned saws + sine sub, slow filter
sweep. Motion: slow Ken Burns zoom per shot (in on odd shots, out on even),
hard cuts, 169 frames (5.633s) per shot, 8 shots = 45.07s.
"""
import os, subprocess, sys, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STILLS = os.path.join(HERE, "stills")
RAW = {
    1: "media-generation-astral-shot-1-0-3a49ebfb-a069-4dae-853c-6f3a412254b8.webp",
    2: "media-generation-astral-shot-2-0-80b197ce-d969-4869-9749-c314790d39b2.webp",
    3: "media-generation-astral-shot-3-0-8d7f9259-40fd-4043-a3db-4fb87f5dacc6.webp",
    4: "media-generation-astral-shot-4-0-d53b7ed1-4d88-4538-96d8-14b9630922d4.webp",
    5: "media-generation-astral-shot-5-0-9efca544-33ec-40be-a312-d66efaa1a209.webp",
    6: "media-generation-astral-shot-6-0-39e57a94-78e0-4084-896b-4f4a701e9b5e.webp",
    7: "media-generation-astral-shot-7-0-9ea65461-0ec1-463f-a50f-128f695f0c1b.webp",
    8: "media-generation-astral-shot-8-0-0057a0f8-1bda-4c91-bdcc-d8a9dfd7db69.webp",
}
FRAMES_PER_SHOT = 169          # 169/30 = 5.6333 s
FPS = 30
N_SHOTS = 8
DURATION = N_SHOTS * FRAMES_PER_SHOT / FPS   # 45.0667 s
SR = 44100


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def prep_stills():
    """Convert the generated WebP originals to 1080x1920 JPGs."""
    from PIL import Image
    for n, raw in RAW.items():
        src = os.path.join(STILLS, raw)
        dst = os.path.join(STILLS, f"shot-{n:02d}.jpg")
        im = Image.open(src).convert("RGB")
        im = im.resize((1080, 1920), Image.LANCZOS)
        im.save(dst, quality=90)
        print("still", dst, im.size)


def saw(freq, t):
    return 2.0 * ((freq * t) % 1.0) - 1.0


def synth_audio(path):
    """80s New Age pad: Am9 -> Fmaj7 -> Cmaj7 -> G6, one chord per ~11.27 s."""
    from scipy.signal import butter, sosfiltfilt
    chords = [
        [110.00, 130.81, 164.81, 196.00, 246.94],   # Am9  (A2 C3 E3 G3 B3)
        [87.31, 130.81, 174.61, 220.00],            # Fmaj7 (F2 C3 F3 A3)
        [130.81, 164.81, 196.00, 246.94],           # Cmaj7 (C3 E3 G3 B3)
        [98.00, 146.83, 196.00, 246.94],            # G6    (G2 D3 G3 B3)
    ]
    n = int(DURATION * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    per = n // len(chords)
    for ci, freqs in enumerate(chords):
        a, b = ci * per, (ci + 1) * per if ci < len(chords) - 1 else n
        tt = t[a:b]
        chord = np.zeros(b - a)
        for f in freqs:
            chord += 0.30 * saw(f * 1.003, tt) + 0.30 * saw(f * 0.997, tt)
            chord += 0.45 * np.sin(2 * np.pi * f * tt)
        chord += 0.50 * np.sin(2 * np.pi * (freqs[0] / 2) * tt)  # sine sub
        # slow swell inside the chord + crossfade edges
        env = np.minimum(1.0, np.arange(b - a) / (SR * 1.5))
        env *= np.minimum(1.0, (b - a - np.arange(b - a)) / (SR * 1.5))
        chord *= env
        sig[a:b] += chord
    # slow filter sweep: dark -> airy -> dark
    sweep = 500 + 3500 * np.sin(np.pi * t / DURATION) ** 2
    # apply a gentle one-pole lowpass with time-varying cutoff (blockwise)
    out = np.zeros(n)
    alpha_block = 512
    y = 0.0
    for i in range(0, n, alpha_block):
        fc = sweep[i]
        a1 = np.exp(-2 * np.pi * fc / SR)
        blk = sig[i:i + alpha_block]
        for j, x in enumerate(blk):
            y = (1 - a1) * x + a1 * y
            out[i + j] = y
    # slow breathing LFO + master fades, normalise
    out *= 0.85 + 0.15 * np.sin(2 * np.pi * t / 9.0)
    fade = np.minimum(1.0, t / 2.0) * np.minimum(1.0, (DURATION - t) / 3.0)
    out *= fade
    out /= np.max(np.abs(out)) * 1.05
    stereo = np.stack([out, out], axis=1)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(stereo, -1, 1) * 32767).astype("<i2").tobytes())
    print("audio", path, os.path.getsize(path), "bytes")


def build_video():
    segs = []
    for n in range(1, N_SHOTS + 1):
        img = os.path.join(STILLS, f"shot-{n:02d}.jpg")
        seg = os.path.join(HERE, f"seg-{n:02d}.mp4")
        if n % 2 == 1:   # zoom in
            z = "1+0.08*on/168"
        else:            # zoom out
            z = "1.08-0.08*on/168"
        vf = (
            f"scale=2160:3840,"
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={FRAMES_PER_SHOT}:s=1080x1920:fps={FPS}"
        )
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS),
             "-i", img, "-vf", vf, "-frames:v", str(FRAMES_PER_SHOT),
             "-c:v", "libx264", "-preset", "medium", "-crf", "22",
             "-pix_fmt", "yuv420p", seg])
        segs.append(seg)
    lst = os.path.join(HERE, "concat.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    silent = os.path.join(HERE, "video-silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", silent])
    audio = os.path.join(HERE, "audio.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", audio,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
         "-movflags", "+faststart", "-shortest",
         os.path.join(HERE, "video.mp4")])
    for s in segs + [silent, lst]:
        os.unlink(s)
    print("video.mp4", os.path.getsize(os.path.join(HERE, "video.mp4")), "bytes")


def keyframes():
    """EXACT commands from the kit rules (no edits)."""
    os.chdir(HERE)
    script = """D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \\
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
"""
    subprocess.run(["bash", "-c", script], check=True)
    from PIL import Image
    im = Image.open(os.path.join(HERE, "keyframes.jpg"))
    size = os.path.getsize(os.path.join(HERE, "keyframes.jpg"))
    print("keyframes.jpg", im.size, size, "bytes")
    assert im.size == (1004, 886), im.size
    if size > 1_048_576:
        print("OVER 1 MiB — re-running tile with -q:v 8")
        subprocess.run(["bash", "-c",
            'ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 8 keyframes.jpg'],
            check=True)
        size = os.path.getsize(os.path.join(HERE, "keyframes.jpg"))
        print("keyframes.jpg now", size, "bytes")
    assert size <= 1_048_576
    for i in range(8):
        os.unlink(os.path.join(HERE, f"still-{i}.png"))


if __name__ == "__main__":
    prep_stills()
    synth_audio(os.path.join(HERE, "audio.wav"))
    build_video()
    keyframes()
    print("DONE: video.mp4 + keyframes.jpg in", HERE)
