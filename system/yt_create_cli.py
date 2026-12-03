#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Perintah `yt create` — pembungkus generator Shorts lokal IT Agenty.

Bukan klien YouTube dan tidak mengunggah apa pun. Semua berkas ditulis ke
direktori tujuan absolut yang sudah dipilih pengguna (artifact destination).
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path("/root/workspace")
DEST = ROOT / "youtube-shorts" / "tomi-vier"
PRESETS = {
    "shorts-02": {
        "script": ROOT / "system" / "make_youtube_short_02.py",
        "video": DEST / "shorts-02.mp4",
        "title": "Pempek Palembang Asli: 1 Gigitan Ketahuan",
    },
    "shorts-06": {
        "script": ROOT / "system" / "make_youtube_short_06.py",
        "video": DEST / "shorts-06.mp4",
        "title": "Tempoyak Ikan Patin Asli Jambi dalam 60 Detik",
    },
}


def info(video: Path) -> dict:
    if not video.is_file():
        return {"status": "GAGAL", "error": "berkas tidak ada"}
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_name,width,height",
        "-of", "json", str(video),
    ], text=True)
    return {"status": "OK", "path": str(video), "bytes": video.stat().st_size,
            "probe": json.loads(out)}


def cleanup(dry_run: bool) -> dict:
    """Hapus MP4 di tujuan artefak setelah video dibagikan; simpan bukti di manifest."""
    records = []
    for video in sorted(DEST.glob("*.mp4")):
        records.append({"nama": video.name, "ukuran": video.stat().st_size,
                        "sha256": hashlib.sha256(video.read_bytes()).hexdigest()})
    if dry_run:
        return {"status": "DRY_RUN", "destination": str(DEST), "akan_dihapus": records}
    for record in records:
        (DEST / record["nama"]).unlink()
    manifest_path = DEST / "manifest.json"
    if records and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        existing = {r["nama"]: r for r in manifest.get("deleted_local_videos", [])}
        for record in records:
            existing[record["nama"]] = record
        manifest["deleted_local_videos"] = list(existing.values())
        manifest["artifacts"] = [a for a in manifest.get("artifacts", []) if not a.endswith(".mp4")]
        if "upload" in manifest:
            manifest["upload"]["status"] = "DIBAGIKAN_KE_APLIKASI_YOUTUBE"
        for key in ("shorts_02", "shorts_06"):
            if key in manifest:
                manifest[key]["video"] = None
                manifest[key]["status"] = "DIBAGIKAN_LOKAL_DIHAPUS"
        manifest["artifacts_verified"] = all(Path(a).is_file() for a in manifest["artifacts"])
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"status": "SELESAI", "destination": str(DEST), "dihapus": records}


def generate(name: str, dry_run: bool) -> dict:
    preset = PRESETS[name]
    command = [sys.executable, str(preset["script"])]
    if dry_run:
        return {"preset": name, "dry_run": True, "command": command, "title": preset["title"]}
    subprocess.run(command, check=True, cwd=str(ROOT))
    result = info(preset["video"])
    result.update({"preset": name, "title": preset["title"], "destination": str(DEST)})
    return result


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] == "create":
        argv = argv[1:]
    parser = argparse.ArgumentParser(prog="yt create", description="Generator Shorts lokal @TomiVier")
    parser.add_argument("preset", nargs="?", choices=[*PRESETS, "all", "cleanup"], help="preset video atau cleanup")
    parser.add_argument("--list", action="store_true", help="tampilkan preset")
    parser.add_argument("--dry-run", action="store_true", help="cetak perintah tanpa merender")
    args = parser.parse_args(argv)
    if args.list or not args.preset:
        print(json.dumps({
            "destination": str(DEST),
            "presets": {k: {"script": str(v["script"]), "title": v["title"]} for k, v in PRESETS.items()},
        }, indent=2))
        return 0
    if args.preset == "cleanup":
        print(json.dumps(cleanup(args.dry_run), indent=2))
        return 0
    names = list(PRESETS) if args.preset == "all" else [args.preset]
    results = [generate(name, args.dry_run) for name in names]
    print(json.dumps({"results": results}, indent=2))
    return 0 if all(r.get("status") in ("OK", None) for r in results) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        os._exit(0)
