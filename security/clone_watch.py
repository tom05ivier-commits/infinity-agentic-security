#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Pemantau protokol klon otomatis untuk supervisor (read-only).

Memeriksa kesiapan surat izin klon, mencocokkan direktori target Lampiran 1
dengan allowlist (`security/clone_actions.py`), meringkas riwayat audit, dan
memastikan protokol bertindak tetap tersedia di workspace. Laporan ditulis ke
`system/reports/clone_watch.json` yang dibaca supervisor.

Modul ini **tidak menjalankan `git clone`**, tidak membuka jaringan, tidak
mengubah direktori target, dan tidak mengirim data. Klon ulang di atas
direktori yang sudah berisi data bersifat merusak (irreversible), sehingga
hanya keadaan clone yang ada yang diverifikasi.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security.clone_actions import ALLOWED, CloneActions  # noqa: E402

REPORT = ROOT / "system" / "reports" / "clone_watch.json"
PROTOCOL = ROOT / "docs" / "PROTOKOL-BERTINDAK.md"
AGENTS = ROOT / "AGENTS.md"
HISTORY_LIMIT = 10


def _sha256_short(path: Path) -> str | None:
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None
    return digest[:16]


def _git_remote(target: Path) -> str | None:
    """Baca URL origin dari .git/config tanpa menjalankan git."""
    config = target / ".git" / "config"
    try:
        lines = config.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    in_origin = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("["):
            in_origin = stripped == '[remote "origin"]'
            continue
        if in_origin and stripped.startswith("url"):
            _, _, value = stripped.partition("=")
            return value.strip() or None
    return None


def _git_head(target: Path) -> str | None:
    git_dir = target / ".git"
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if head.startswith("ref: "):
        ref = head[5:].strip()
        try:
            head = (git_dir / ref).read_text(encoding="utf-8").strip()
        except OSError:
            return ref
    return head[:12] or None


def _target_state(action: str, spec: dict[str, str]) -> dict[str, Any]:
    target = Path(spec.get("target", ""))
    exists = target.is_dir()
    is_git = (target / ".git").exists()
    remote = _git_remote(target) if is_git else None
    if not exists:
        note = "direktori target tidak ada"
    elif not is_git:
        note = "bukan checkout git; provenance tidak dapat diverifikasi"
    elif remote == spec.get("repo"):
        note = "remote origin sesuai Lampiran 1"
    else:
        note = "remote origin tidak sesuai Lampiran 1"
    return {
        "aksi": action,
        "target": str(target),
        "ada": exists,
        "git": is_git,
        "remote": remote,
        "remote_sesuai": remote == spec.get("repo") if remote else False,
        "head": _git_head(target) if is_git else None,
        "catatan": note,
    }


def _history() -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for record in CloneActions.history(HISTORY_LIMIT):
        summary.append(
            {
                "timestamp": record.get("timestamp"),
                "action": record.get("action"),
                "status": record.get("status"),
            }
        )
    return summary


def _protocol_state() -> dict[str, Any]:
    rules = 0
    if PROTOCOL.exists():
        rules = sum(
            1
            for line in PROTOCOL.read_text(encoding="utf-8").splitlines()
            if line.startswith("## ") and line[3:4].isdigit()
        )
    agents = ""
    if AGENTS.exists():
        agents = AGENTS.read_text(encoding="utf-8", errors="replace")
    return {
        "path": str(PROTOCOL.relative_to(ROOT)),
        "ada": PROTOCOL.exists(),
        "sha256": _sha256_short(PROTOCOL),
        "jumlah_aturan": rules,
        "dimuat_di_agents": "Protokol bertindak" in agents,
    }


def scan() -> dict[str, Any]:
    clone = CloneActions()
    readiness = clone.readiness()
    targets = [_target_state(name, spec) for name, spec in sorted(ALLOWED.items())]
    targets_ok = all(item["ada"] and item["git"] and item["remote_sesuai"] for item in targets)
    protocol = _protocol_state()
    protocol_ok = protocol["ada"] and protocol["dimuat_di_agents"]
    ready = (
        bool(readiness["letter_valid"])
        and bool(readiness["meta_valid"])
        and targets_ok
        and protocol_ok
    )
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "AKTIF" if ready else "PERHATIAN",
        "scope": "read-only: verifikasi clone yang ada, tanpa git clone & tanpa jaringan",
        "izin": readiness,
        "targets": targets,
        "riwayat": _history(),
        "protokol": protocol,
        "batas": {
            "klon_dijalankan": False,
            "jaringan": False,
            "data_dikirim": False,
            "target_diubah": False,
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
    parser = argparse.ArgumentParser(description="Pemantau protokol klon otomatis")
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
                        "targets": len(report["targets"]),
                        "protokol": report["protokol"]["jumlah_aturan"],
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
