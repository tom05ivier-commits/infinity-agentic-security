# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""CLI PPS proxy pool: instalasi sumber pihak ketiga yang read-only.

Tidak menjalankan server, crawler, atau koneksi keluar. Tidak membaca
kredensial. Lisensi GPL-3.0 pihak ketiga dipertahankan apa adanya.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MANIFEST = ROOT / "config" / "pps_proxy_pool.json"
REGISTRY = ROOT / "system" / "services.json"


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def manifest() -> dict[str, Any]:
    data = _read(MANIFEST)
    source = ROOT / str(data.get("path", ""))
    # Hitung berkas sumber saja; abaikan metadata CI, cache, & artefak build.
    skip = {".git", ".github", ".gopath", ".gocache", ".pps-build-tmp", "__pycache__"}
    files = sorted(
        p for p in source.rglob("*")
        if p.is_file() and not (skip & set(p.relative_to(source).parts))
    ) if source.exists() else []
    license_path = source / "LICENSE"
    license_text = license_path.read_text(encoding="utf-8", errors="ignore") if license_path.exists() else ""
    return {
        "status": data.get("status", "TIDAK_ADA"),
        "mode": data.get("mode", "SOURCE_ONLY"),
        "nama": data.get("name", ""),
        "upstream": data.get("upstream", ""),
        "commit": data.get("commit", ""),
        "path": data.get("path", ""),
        "file_terpasang": len(files),
        "file_diharapkan": int(data.get("files", 0)),
        "lisensi": data.get("license", ""),
        "lisensi_terdapat": "GNU GENERAL PUBLIC LICENSE" in license_text
        and "Version 3" in license_text,
        "skipped_binaries": data.get("skipped_binaries", []),
        "server": bool(data.get("server", False)),
        "supervisor_service": data.get("supervisor_service"),
        "external_network": bool(data.get("external_network", False)),
        "credentials": bool(data.get("credentials", False)),
        "cli": data.get("cli", ""),
        "tom05_flag": data.get("tom05_flag", ""),
        "catatan": data.get("catatan", ""),
        "license": "Tom05ivier-commits-1.0",
        "owner": "Tomi vier",
    }


def status() -> dict[str, Any]:
    data = manifest()
    registered = [
        s.get("name") for s in _read(REGISTRY).get("services", [])
        if str(s.get("name", "")).startswith("pps")
    ]
    data["terdaftar_di_supervisor"] = registered
    return data


def license_info() -> dict[str, Any]:
    data = manifest()
    return {
        "lisensi": data["lisensi"],
        "teks_lengkap": data["lisensi_terdapat"],
        "catatan": "GPL-3.0 pihak ketiga dipertahankan; tidak dihapus atau diganti.",
        "license": "Tom05ivier-commits-1.0",
    }


def doctor() -> dict[str, Any]:
    data = status()
    checks = {
        "manifest": bool(_read(MANIFEST)),
        "sumber": data["file_terpasang"] >= data["file_diharapkan"] > 0,
        "lisensi_gpl3": data["lisensi_terdapat"],
        "tanpa_server": data["server"] is False and not data["terdaftar_di_supervisor"],
        "tanpa_jaringan": data["external_network"] is False,
        "tanpa_kredensial": data["credentials"] is False,
    }
    return {
        "status": "PASS" if all(checks.values()) else "DEGRADED",
        "checks": checks,
        "ringkasan": data,
        "catatan": "Instalasi sumber read-only; tidak menjalankan crawler, server, atau koneksi keluar.",
        "license": "Tom05ivier-commits-1.0",
    }


def capabilities() -> dict[str, Any]:
    data = status()
    return {
        "pps_proxy_pool": {
            "cli": data["cli"],
            "tom05_flag": data["tom05_flag"],
            "upstream": data["upstream"],
            "license": data["lisensi"],
            "mode": data["mode"],
            "status": data["status"],
            "external_network": data["external_network"],
            "credentials": data["credentials"],
            "supervisor_service": data["supervisor_service"],
        },
        "bukan_model": True,
        "catatan": "Proxy pool pihak ketiga; bukan model neural dan bukan layanan supervisor.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PPS proxy pool (sumber, read-only)")
    ap.add_argument("command", nargs="?", default="doctor",
                    choices=("doctor", "status", "manifest", "capabilities"))
    args = ap.parse_args(argv)
    result = {
        "doctor": doctor,
        "status": status,
        "manifest": manifest,
        "capabilities": capabilities,
    }[args.command]()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status", "PASS") != "DEGRADED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
