#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Pemantau metadata `inbox/` untuk supervisor — tanpa menyimpan isi berkas.

Berkas di `inbox/` dapat memuat dokumen pribadi, foto, dan bukti tanda tangan.
Modul ini sengaja hanya mencatat nama, ukuran, dan sidik jari sha256 (byte
dibaca per potongan hanya untuk hashing, tidak pernah disimpan sebagai teks).
Tidak ada ekstraksi teks, tidak
ada pengiriman data, tidak ada akses jaringan, dan tidak ada koneksi ke
identitas pemilik. Data diri Owner/CEO tetap bersumber dari `AGENTS.md`.

Layanan `process` ini dijalankan supervisor dan menulis laporan read-only ke
`system/reports/inbox_watch.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security.privacy import redact  # noqa: E402

INBOX = ROOT / "inbox"
REPORT = ROOT / "system" / "reports" / "inbox_watch.json"
MAX_HASH_BYTES = 64 * 1024 * 1024
CHUNK = 1024 * 1024


def _sha256(path: Path) -> str | None:
    """Hitung sidik jari tanpa menyimpan potongan konten apa pun."""
    if path.stat().st_size > MAX_HASH_BYTES:
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()[:16]


def scan() -> dict[str, Any]:
    """Kumpulkan metadata saja; jangan pernah baca/ekstrak isi dokumen."""
    files: list[dict[str, Any]] = []
    errors: list[str] = []
    if not INBOX.exists() or not INBOX.is_dir():
        return {
            "status": "TIDAK_ADA",
            "scope": "metadata_only",
            "jumlah_berkas": 0,
            "total_ukuran": 0,
            "berkas": [],
            "kesalahan": [f"direktori tidak ada: {INBOX.name}"],
        }

    total = 0
    try:
        entries = sorted(INBOX.rglob("*"), key=lambda p: str(p).lower())
    except OSError as exc:
        entries = []
        errors.append(redact(f"gagal membaca daftar: {type(exc).__name__}"))

    for path in entries:
        try:
            if not path.is_file() or path.is_symlink():
                continue
            info = path.stat()
            total += info.st_size
            files.append(
                {
                    "nama": redact(path.name)[:160],
                    "ukuran": info.st_size,
                    "sha256": _sha256(path),
                }
            )
        except OSError as exc:
            errors.append(redact(f"{path.name}: {type(exc).__name__}"))

    return {
        "status": "AKTIF" if files else "KOSONG",
        "scope": "metadata_only",
        "jumlah_berkas": len(files),
        "total_ukuran": total,
        "berkas": files,
        "kesalahan": errors,
        "batas": {
            "isi_dibaca_sebagai_teks": False,
            "teks_diekstraksi": False,
            "data_pribadi_dikirim": False,
            "jaringan": False,
            "hash_dari_byte": True,
            "hash_disimpan_penuh": False,
            "maks_hash_byte": MAX_HASH_BYTES,
        },
        "identitas_owner": {
            "sumber": "AGENTS.md",
            "dari_inbox": False,
            "catatan": "Inbox bukan sumber data diri Owner/CEO.",
        },
        "lisensi": "Tom05ivier-commits-1.0",
    }


def write_report(report: dict[str, Any]) -> Path:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    temporary = REPORT.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temporary, REPORT)
    return REPORT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pemantau metadata inbox")
    parser.add_argument("--interval", type=float, default=300.0)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)

    stop = False

    def handle(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, handle)
    signal.signal(signal.SIGINT, handle)

    interval = max(60.0, args.interval)
    while not stop:
        report = scan()
        write_report(report)
        if args.once:
            print(
                json.dumps(
                    {
                        "status": report["status"],
                        "jumlah_berkas": report["jumlah_berkas"],
                        "total_ukuran": report["total_ukuran"],
                        "laporan": str(REPORT.relative_to(ROOT)),
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        deadline = time.monotonic() + interval
        while not stop and time.monotonic() < deadline:
            time.sleep(min(1.0, deadline - time.monotonic()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
