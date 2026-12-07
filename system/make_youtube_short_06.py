#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Shorts 06: Tempoyak Ikan Patin Jambi, 60 detik, 1080x1920.

Delapan scene mengikuti storyboard pemilik kanal. Render lokal berupa
motion graphics 2D; prompt T2V fotorealistik disimpan di SHORTS-06.md.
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
FPS, DURATION = 24, 60.0
LENGTHS = [5, 6, 7, 8, 9, 8, 9, 8]

base.W, base.H = W, H
base.FPS, base.DURATION = FPS, DURATION
base.TOTAL_FRAMES = int(FPS * DURATION)
start = 0.0
base.SCENES = []
for length in LENGTHS:
    base.SCENES.append({"start": start, "end": start + length})
    start += length
base.CROSS = 0.4
base.OUT = os.path.join(DEST, "shorts-06.mp4")
base.POSTER = os.path.join(DEST, "shorts-06-poster.png")
base.VIDEO_TITLE = "Tempoyak Ikan Patin: Durian Dimasak Sama Ikan?! — @TomiVier"
base.WORK = os.path.join(DEST, ".build-06")

base.NARRATION = [
    "Pernah kebayang buah durian yang manis dan harum malah dimasak bareng ikan sungai jadi kuah kuning kental?",
    "Kenalin, kuliner ikonik kebanggaan masyarakat Jambi: Tempoyak Ikan Patin!",
    "Potongan ikan patin sungai yang lembut dalam kuah kuning kental menggoda, tapi sama sekali nggak pakai santan!",
    "Kuliner ini lahir dari kecerdikan masyarakat Melayu Sumatera saat musim panen raya durian.",
    "Biar buah durian yang melimpah nggak terbuang busuk, dagingnya diawetkan dengan garam dan difermentasi jadi Tempoyak.",
    "Uniknya, kekentalan kuah ini murni datang dari daging durian fermentasi!",
    "Bareng cabai rawit, kunyit, dan ikan patin segar, aroma durian berubah jadi perpaduan asam, pedas, gurih, dan creamy yang bikin nagih!",
    "Kalau dikasih sepiring Tempoyak Ikan Patin ini, kamu tim langsung sikat atau masih ragu? Tulis di kolom komentar dan subscribe ya!",
]

base.CAPTIONS = [
    "Durian Dimasak Sama Ikan?!",
    "Tempoyak Ikan Patin!",
    "Tanpa santan!",
    "Panen raya durian Jambi",
    "Diawetkan + difermentasi",
    "Kental dari durian, bukan santan",
    "Asam • Pedas • Gurih • Creamy",
    "Berani Coba atau Skip?",
]

sprite, paste, ease = base.sprite, base.paste, base.ease_out
CYAN, BLUE, RED = base.CYAN, base.BLUE, base.RED
WHITE, MUTED, DIM = base.WHITE, base.MUTED, base.DIM
GOLD = (246, 190, 74)
YOLK = (224, 152, 40)


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def title(im, lines, local, start_at=0.3, step=0.45):
    for i, (value, size, color, y) in enumerate(lines):
        a = ease((local - start_at - i * step) / 0.7)
        if a > 0:
            paste(im, sprite(value, size, color, bold=True), W // 2, y, a, "mm")


def pot(im, y, width=430, color=(150, 70, 45)):
    d = ImageDraw.Draw(im)
    d.ellipse([W // 2 - width // 2, y - 34, W // 2 + width // 2, y + 78], fill=YOLK + (245,), outline=GOLD + (255,), width=5)
    d.rounded_rectangle([W // 2 - width // 2, y + 18, W // 2 + width // 2, y + 210], radius=40, fill=color + (245,))
    return d


def fish(im, cx, cy, scale=1.0):
    d = ImageDraw.Draw(im)
    w, h = int(160 * scale), int(58 * scale)
    d.ellipse([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], fill=(250, 248, 236, 250), outline=(210, 205, 190, 255), width=3)
    d.polygon([(cx + w // 2 - 6, cy), (cx + w // 2 + 52 * scale, cy - 42 * scale), (cx + w // 2 + 52 * scale, cy + 42 * scale)], fill=(246, 242, 228, 250))
    d.ellipse([cx - w // 2 + 22 * scale, cy - 10 * scale, cx - w // 2 + 34 * scale, cy + 2 * scale], fill=(30, 30, 30, 255))


def durian(im, cx, cy, r):
    d = ImageDraw.Draw(im)
    for k in range(18):
        a = 2 * math.pi * k / 18
        x, y = cx + (r - 12) * math.cos(a), cy + (r - 12) * math.sin(a)
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(76, 128, 58, 245))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(96, 146, 66, 250), outline=(52, 96, 40, 255), width=4)


def scene_hook(local, t):
    im = canvas()
    title(im, [("DURIAN DIMASAK", 52, WHITE, 410), ("SAMA IKAN?!", 74, CYAN, 500)], local)
    pot(im, 1120)
    fish(im, W // 2 - 80, 1100, 0.9)
    durian(im, W // 2 + 280, 1050, 120)
    paste(im, sprite("TEMPOYAK IKAN PATIN", 30, GOLD, bold=True), W // 2, 1600, ease((local - 1.2) / 0.8), "mm")
    return im


def scene_pour(local, t):
    im = canvas()
    title(im, [("KUAH KUNING", 54, WHITE, 430), ("MIRIP SANTAN", 44, CYAN, 520)], local)
    pot(im, 1020, 460)
    fish(im, W // 2, 1010, 1.15)
    d = ImageDraw.Draw(im)
    a = ease((local - 0.5) / 0.8)
    d.rectangle([W // 2 - 18, 620, W // 2 + 18, 980], fill=GOLD + (int(230 * a),))
    paste(im, sprite("TANPA SANTAN!", 42, RED, bold=True), W // 2, 1500, ease((local - 2.5) / 0.7), "mm")
    return im


def scene_detail(local, t):
    im = canvas()
    title(im, [("IKAN PATIN", 64, WHITE, 430), ("KUAH FERMENTASI", 42, CYAN, 520)], local)
    pot(im, 1000, 500)
    fish(im, W // 2 - 60, 990, 1.2)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([W // 2 + 180, 900, W // 2 + 230, 1080], radius=18, fill=RED + (240,))
    d.line([(W // 2 - 300, 930), (W // 2 - 230, 830)], fill=(130, 160, 80, 240), width=12)
    paste(im, sprite("CABAI • SERAI • KUNYIT", 32, GOLD, bold=True), W // 2, 1510, ease((local - 2.4) / 0.8), "mm")
    return im


def scene_orchard(local, t):
    im = canvas()
    d = ImageDraw.Draw(im)
    a = ease(local / 1.0)
    d.rounded_rectangle([0, 1320, W, H], radius=0, fill=(46, 78, 42, int(230 * a)))
    for x in (180, 540, 900):
        d.ellipse([x - 200, 620, x + 200, 1050], fill=(40, 96, 42, int(220 * a)))
        for dx, dy in ((-90, 100), (40, 60), (120, 140)):
            durian(im, x + dx, 980 + dy, 48)
    title(im, [("PANEN RAYA", 60, WHITE, 380), ("DURIAN SUMATERA", 44, GOLD, 470)], local)
    return im


def scene_jar(local, t):
    im = canvas()
    title(im, [("DIAWETKAN", 60, WHITE, 420), ("DENGAN GARAM", 46, CYAN, 510)], local)
    d = ImageDraw.Draw(im)
    a = ease((local - 0.4) / 0.8)
    d.rounded_rectangle([390, 830, 690, 1340], radius=48, fill=(210, 232, 240, int(180 * a)), outline=WHITE + (230,), width=6)
    d.rounded_rectangle([410, 1080, 670, 1320], radius=34, fill=YOLK + (int(240 * a),))
    for x in range(440, 660, 32):
        d.ellipse([x, 900, x + 18, 930], fill=(255, 255, 255, int(235 * a)))
    paste(im, sprite("→ TEMPOYAK", 40, GOLD, bold=True), W // 2, 1500, ease((local - 3.0) / 0.8), "mm")
    return im


def scene_spice(local, t):
    im = canvas()
    title(im, [("KENTAL DARI", 52, WHITE, 410), ("DURIAN FERMENTASI", 46, CYAN, 500)], local)
    pot(im, 1000, 500, (90, 62, 40))
    d = ImageDraw.Draw(im)
    for k in range(7):
        x = 420 + k * 40
        y = 960 + int(18 * math.sin(t * 3 + k))
        d.ellipse([x, y, x + 22, y + 22], fill=RED + (240,))
    paste(im, sprite("CABAI + KUNYIT + SERAI", 34, GOLD, bold=True), W // 2, 1510, ease((local - 2.6) / 0.8), "mm")
    return im


def scene_sim(local, t):
    im = canvas()
    title(im, [("ASAM • PEDAS", 54, WHITE, 420), ("GURIH • CREAMY", 58, CYAN, 520)], local)
    pot(im, 1010, 520, (138, 72, 42))
    fish(im, W // 2 - 70, 1000, 1.1)
    d = ImageDraw.Draw(im)
    for k in range(9):
        x = 360 + (k * 47) % 360
        y = 990 - int(20 * (0.5 + 0.5 * math.sin(t * 4 + k)))
        d.ellipse([x, y, x + 16, y + 16], outline=GOLD + (220,), width=3)
    paste(im, sprite("AROMA DURIAN BERUBAH", 34, GOLD, bold=True), W // 2, 1510, ease((local - 2.6) / 0.8), "mm")
    return im


def scene_cta(local, t):
    im = canvas()
    title(im, [("BERANI COBA", 66, WHITE, 400), ("ATAU SKIP?", 78, CYAN, 510)], local)
    pot(im, 1000, 500)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([620, 990, 920, 1160], radius=26, fill=(252, 250, 242, 245), outline=(220, 215, 205, 255), width=4)
    paste(im, sprite("nasi putih", 30, MUTED), 770, 1060, ease((local - 1.0) / 0.8), "mm")
    paste(im, sprite("Tulis di komentar + subscribe", 36, GOLD, bold=True), W // 2, 1540, ease((local - 2.4) / 0.8), "mm")
    return im


base.SCENE_FUNCS = [scene_hook, scene_pour, scene_detail, scene_orchard,
                    scene_jar, scene_spice, scene_sim, scene_cta]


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
        room = LENGTHS[i] - 1.0
        tempo = base.clamp(dur / room, 0.72, 1.45)
        delay = int(base.SCENES[i]["start"] * 1000) + 250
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
