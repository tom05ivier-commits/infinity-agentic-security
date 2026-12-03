#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Video 5 detik: foto profil + narasi TTS "Halo, nama saya Tomi".

Render lokal, tanpa layanan video berbayar. Bukan lip-sync; foto tetap diam dengan
zoom halus (Ken Burns) dan suara hasil TTS lokal.
"""

import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path("/root/workspace")
sys.path.insert(0, str(ROOT / "system"))
import make_hy4_short as base  # noqa: E402

SRC = ROOT / "inbox" / "FB_IMG_1794251770799.jpg"
DEST = ROOT / "youtube-shorts" / "tomi-vier"
OUT = DEST / "agent-halo-5s.mp4"
WORK = DEST / ".build-halo"
TEXT = "Halo, nama saya Tomi."
DURATION = 5.0


def main():
    if not SRC.is_file():
        raise SystemExit(f"foto tidak ditemukan: {SRC}")
    WORK.mkdir(parents=True, exist_ok=True)
    wav = WORK / "halo.wav"
    engine = base.synthesize(TEXT, str(wav))
    filt = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "zoompan=z='min(zoom+0.0007,1.08)':x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=24,format=yuv420p[v];"
        "[1:a]apad,atrim=0:5[a]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-framerate", "24", "-t", str(DURATION),
        "-i", str(SRC), "-i", str(wav),
        "-filter_complex", filt, "-map", "[v]", "-map", "[a]",
        "-t", str(DURATION), "-c:v", "libx264", "-preset", "veryfast",
        "-c:a", "aac", "-shortest", str(OUT),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_name,width,height",
        "-of", "json", str(OUT),
    ], text=True))
    print(json.dumps({"status": "OK", "path": str(OUT), "tts": engine, "probe": probe}, indent=2))


if __name__ == "__main__":
    main()
