#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Video 5 detik: foto dengan gerak mulut dan badan mengikuti amplitudo suara.

Ini animasi 2D lokal berbasis envelope audio, BUKAN lip-sync neural. Tidak ada
model Wav2Lip/SadTalker di perangkat, jadi hasilnya perkiraan: mulut dibuka
sesuai kerasnya suara dan foto melakukan zoom/geser halus mengikuti ritme.
"""

import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path("/root/workspace")
sys.path.insert(0, str(ROOT / "system"))
import make_hy4_short as base  # noqa: E402

SRC = ROOT / "inbox" / "FB_IMG_1794251770799.jpg"
DEST = ROOT / "youtube-shorts" / "tomi-vier"
OUT = DEST / "agent-halo-lipsync-5s.mp4"
WORK = DEST / ".build-lipsync"
FPS, DURATION = 24, 5.0
FRAMES = int(FPS * DURATION)
TEXT = "Halo, nama saya Tomi."
# Titik mulut pada foto asli 720x1187 (perkiraan dari crop).
MOUTH_X, MOUTH_Y, MOUTH_W = 270, 495, 74


def envelope(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as w:
        rate = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    per = max(1, rate // FPS)
    values = []
    for i in range(FRAMES):
        chunk = pcm[i * per:(i + 1) * per]
        values.append(float(np.sqrt(np.mean(chunk ** 2))) if chunk.size else 0.0)
    arr = np.array(values, dtype=np.float32)
    if arr.max() > 0:
        arr = arr / arr.max()
    # ratakan sedikit agar tidak berkedip
    kernel = np.ones(3, dtype=np.float32) / 3
    return np.convolve(np.pad(arr, (1, 1), mode="edge"), kernel, mode="valid")


def render_frame(base_image: Image.Image, env: float, i: int) -> Image.Image:
    zoom = 1.0 + 0.010 * env + 0.0006 * i
    w, h = base_image.size
    cx, cy = w / 2, h / 2
    box = (cx - cx / zoom, cy - cy / zoom, cx + cx / zoom, cy + cy / zoom)
    im = base_image.crop(tuple(int(v) for v in box)).resize((w, h), Image.LANCZOS)

    sx, sy = w / 720, h / 1187
    mx, my = MOUTH_X * sx, MOUTH_Y * sy
    mw = MOUTH_W * sx
    openness = 0.25 + 0.75 * env
    mh = 3 + 13 * openness

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([mx - mw / 2, my - mh / 2, mx + mw / 2, my + mh / 2],
              fill=(112, 58, 52, int(150 * openness)))
    d.ellipse([mx - mw / 2 + 8, my - mh / 2 + 2, mx + mw / 2 - 8, my + mh / 2 - 2],
              fill=(168, 92, 84, int(90 * openness)))
    layer = layer.filter(ImageFilter.GaussianBlur(4))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    wav = WORK / "halo.wav"
    engine = base.synthesize(TEXT, str(wav))
    env = envelope(wav)
    src = Image.open(SRC).convert("RGB")
    scale = max(1080 / src.width, 1920 / src.height)
    sized = src.resize((int(src.width * scale), int(src.height * scale)), Image.LANCZOS)
    left = (sized.width - 1080) // 2
    top = (sized.height - 1920) // 2
    canvas = sized.crop((left, top, left + 1080, top + 1920))
    for i in range(FRAMES):
        render_frame(canvas, float(env[i]), i).save(WORK / f"f{i:04d}.png")

    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(WORK / "f%04d.png"),
        "-i", str(wav),
        "-filter_complex", "[1:a]apad,atrim=0:5[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(DURATION),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", str(OUT),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_name,width,height",
        "-of", "json", str(OUT),
    ], text=True))
    print(json.dumps({"status": "OK", "path": str(OUT), "tts": engine,
                      "mode": "envelope-2d (bukan lip-sync neural)",
                      "frame_env_mean": float(env.mean()), "probe": probe}, indent=2))


if __name__ == "__main__":
    main()
