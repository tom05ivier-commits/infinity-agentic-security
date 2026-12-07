#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Shorts 02 untuk @TomiVier: pempek Palembang, 40 detik, 1080x1920.

Mesin render dipakai ulang dari make_hy4_short.py. Narasi dan panels
ditulis ulang sesuai analisis kanal (kuliner lokal dengan hook pertanyaan).
"""

import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw

DEST = "/root/workspace/youtube-shorts/tomi-vier"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_hy4_short as base  # noqa: E402

W, H = 1080, 1920
FPS, DURATION = 24, 40.0
SCENE_LEN = 8.0

base.W, base.H = W, H
base.FPS, base.DURATION = FPS, DURATION
base.TOTAL_FRAMES = int(FPS * DURATION)
base.SCENES = [{"start": i * SCENE_LEN, "end": (i + 1) * SCENE_LEN} for i in range(5)]
base.CROSS = 0.5
base.OUT = os.path.join(DEST, "shorts-02.mp4")
base.POSTER = os.path.join(DEST, "shorts-02-poster.png")
base.VIDEO_TITLE = "Kapal apa yang bisa dimakan? Pempek Palembang — @TomiVier"
base.WORK = os.path.join(DEST, ".build-02")

base.NARRATION = [
    "Kapal apa yang bisa dimakan? Jawabannya pempek Palembang.",
    "Pempek terbuat dari ikan dan tepung, lalu digoreng sampai keemasan.",
    "Dimakannya dengan kuah cuko: asam, manis, dan pedas jadi satu.",
    "Teksturnya kenyal, rasanya gurih. Satu gigitan langsung ketahuan.",
    "Kalau ke Palembang, jangan lewatkan pempek. Coba, lalu cerita versi kamu.",
]

base.CAPTIONS = [
    "Kapal apa yang bisa dimakan?",
    "Jawabannya: pempek Palembang!",
    "Ikan + tepung, digoreng keemasan",
    "Kuah cuko: asam, manis, pedas",
    "Ke Palembang? Jangan lewatkan pempek.",
]

sprite, paste, ease = base.sprite, base.paste, base.ease_out
CYAN, BLUE, RED = base.CYAN, base.BLUE, base.RED
WHITE, MUTED, DIM = base.WHITE, base.MUTED, base.DIM


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def text(im, items, local, start=0.4, step=0.55):
    for i, (value, size, color, y, anchor) in enumerate(items):
        a = ease((local - start - i * step) / 0.7)
        if a > 0:
            paste(im, sprite(value, size, color, bold=True), W // 2, y, a, anchor)


def frame(local, t):
    return canvas()


def scene_question(local, t):
    im = canvas()
    d = ImageDraw.Draw(im)
    a = ease(local / 0.9)
    cx = W // 2
    text(im, [("KAPAL", 34, CYAN, 470, "mm"),
              ("apa yang", 62, WHITE, 560, "mm"),
              ("bisa dimakan?", 72, WHITE, 660, "mm")], local)
    r = 190 + int(9 * math.sin(t * 3))
    d.ellipse([cx - r, 1040 - r, cx + r, 1040 + r], fill=(220, 160, 62, int(230 * a)), outline=(255, 214, 130, 240), width=6)
    d.ellipse([cx - r + 38, 1040 - 30, cx + r - 38, 1040 + 55], fill=(180, 110, 40, int(210 * a)))
    paste(im, sprite("PEMPEK", 42, (30, 22, 12), bold=True), cx, 1010, a, "mm")
    text(im, [("jawabannya →", 38, CYAN, 1380, "mm")], local, 2.2)
    return im


def scene_ingredients(local, t):
    im = canvas()
    d = ImageDraw.Draw(im)
    a = ease(local / 0.8)
    text(im, [("DARI IKAN", 44, CYAN, 470, "mm"),
              ("+ TEPUNG", 72, WHITE, 570, "mm")], local)
    d.ellipse([210, 800, 500, 1010], fill=(96, 168, 210, int(220 * a)), outline=CYAN + (240,), width=5)
    d.polygon([(500, 905), (590, 855), (590, 955)], fill=(96, 168, 210, int(220 * a)))
    d.ellipse([420, 850, 446, 876], fill=(12, 26, 53, 255))
    d.rounded_rectangle([600, 830, 900, 1010], radius=24, fill=(230, 220, 200, int(230 * a)))
    paste(im, sprite("→", 78, CYAN, bold=True), 540, 880, ease((local - 1.5) / 0.7), "mm")
    text(im, [("digoreng keemasan", 40, WHITE, 1180, "mm")], local, 2.4)
    return im


def scene_cuko(local, t):
    im = canvas()
    d = ImageDraw.Draw(im)
    a = ease(local / 0.8)
    text(im, [("KUAH CUKO", 64, WHITE, 500, "mm")], local)
    d.ellipse([330, 820, 750, 1140], fill=(108, 36, 34, int(235 * a)), outline=(220, 120, 80, 255), width=6)
    d.ellipse([365, 855, 715, 980], fill=(150, 48, 40, int(220 * a)))
    for i, (label, color, x) in enumerate([("ASAM", CYAN, 270), ("MANIS", WHITE, 540), ("PEDAS", RED, 810)]):
        q = ease((local - 1.0 - i * 0.6) / 0.6)
        paste(im, sprite(label, 34, color, bold=True), x, 1300, q, "mm")
    return im


def scene_texture(local, t):
    im = canvas()
    text(im, [("KENYAL", 82, CYAN, 580, "mm"),
              ("GURIH", 92, WHITE, 750, "mm"),
              ("satu gigitan,", 36, MUTED, 1060, "mm"),
              ("langsung ketahuan", 42, WHITE, 1160, "mm")], local)
    return im


def scene_closing(local, t):
    im = canvas()
    text(im, [("PEMPEK", 74, WHITE, 620, "mm"),
              ("PALEMBANG", 82, CYAN, 760, "mm"),
              ("jangan dilewatkan", 38, MUTED, 1010, "mm"),
              ("Coba, lalu cerita", 36, WHITE, 1230, "mm"),
              ("versi kamu", 46, CYAN, 1310, "mm")], local)
    return im


base.SCENE_FUNCS = [scene_question, scene_ingredients, scene_cuko, scene_texture, scene_closing]


def build_narration():
    os.makedirs(base.WORK, exist_ok=True)
    wavs, engines = [], []
    for i, value in enumerate(base.NARRATION):
        wav = os.path.join(base.WORK, f"narr{i}.wav")
        engines.append(base.synthesize(value, wav))
        wavs.append(wav)
    print("   mesin TTS:", ", ".join(engines))
    parts = []
    for i, wav in enumerate(wavs):
        dur = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", wav,
        ], text=True).strip())
        tempo = base.clamp(dur / 7.2, 0.72, 1.45)
        delay = int(base.SCENES[i]["start"] * 1000) + 320
        parts.append(f"[{i}:a]atempo={tempo:.4f},adelay={delay}|{delay}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(parts)))
    filt = ";".join(parts) + ";" + mix + f"amix=inputs={len(parts)}:duration=longest:normalize=0[voice]"
    narration = os.path.join(base.WORK, "narration.wav")
    cmd = ["ffmpeg", "-y"]
    for wav in wavs:
        cmd += ["-i", wav]
    cmd += ["-filter_complex", filt, "-map", "[voice]", "-ar", "44100", "-ac", "1",
            "-t", str(DURATION), "-c:a", "pcm_s16le", narration]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return narration


base.build_narration = build_narration


if __name__ == "__main__":
    base.main()
