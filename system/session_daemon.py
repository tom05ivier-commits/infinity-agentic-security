# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Snapshot sesi persisten untuk workspace seluler IT Agenty.

Layanan ini tidak membuka koneksi keluar, tidak membaca kredensial, dan tidak
menjalankan perintah. Ia hanya menggabungkan fakta yang sudah ada: server
OpenCode yang terdeteksi watchdog, status heartbeat supervisor, dan isi antrean
relai chat yang bertahan saat koneksi putus.

Ini padanan orisinal dari gagasan "sesi yang tidak drop", bukan implementasi
Termina-TCP dan bukan kode TerminaLLM.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sys  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REPORT = ROOT / "system" / "reports" / "mobile_sessions.json"
HEARTBEAT = ROOT / "system" / "reports" / "heartbeat.json"
DISPATCH = ROOT / "system" / "reports" / "chat_dispatch"
DEFAULT_INTERVAL = 30.0
LICENSE = "Tom05ivier-commits-1.0"
OWNER = "Tomi vier"
_STOP = False

try:
    from system.opencode_watch import discover as discover_opencode
except Exception:  # pragma: no cover - fallback bila watchdog belum ada
    def discover_opencode() -> list[dict[str, Any]]:  # type: ignore[misc]
        return []


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _count_files(path: Path) -> int:
    try:
        return sum(1 for item in path.iterdir() if item.suffix == ".json")
    except OSError:
        return 0


def snapshot() -> dict[str, Any]:
    """Buat laporan sesi yang hanya berisi status, bukan isi pesan."""
    heartbeat = _load(HEARTBEAT) or {}
    services = heartbeat.get("services", {})
    alive = [
        name
        for name, item in services.items()
        if isinstance(item, dict) and item.get("alive")
    ]
    servers = discover_opencode()
    inbox = _count_files(DISPATCH / "inbox")
    outbox = _count_files(DISPATCH / "outbox")
    processed = _count_files(DISPATCH / "processed")
    return {
        "status": "OK",
        "schema": "agenty-mobile-sessions/1",
        "timestamp": _now(),
        "owner": OWNER,
        "license": LICENSE,
        "persistence": "berkas antrean dan laporan, bukan koneksi langsung",
        "opencode_servers": [
            {"port": item.get("port"), "pid": item.get("pid")} for item in servers
        ],
        "alive_services": len(alive),
        "queue": {"inbox": inbox, "outbox": outbox, "processed": processed},
        "survives_disconnect": True,
        "note": "Tidak ada token, PTY, atau koneksi keluar yang disimpan.",
    }


def write_report(payload: dict[str, Any]) -> Path:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    temp = REPORT.with_name(f".{REPORT.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, REPORT)
    return REPORT


def loop(interval: float = DEFAULT_INTERVAL) -> None:
    global _STOP

    def stop(_signum: int, _frame: Any) -> None:
        global _STOP
        _STOP = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not _STOP:
        write_report(snapshot())
        time.sleep(max(1.0, interval))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Snapshot sesi workspace seluler")
    parser.add_argument("command", nargs="?", default="once", choices=("once", "loop"))
    parser.add_argument("--interval", type=float, default=DEFAULT_INTERVAL)
    args = parser.parse_args(argv)
    if args.command == "loop":
        loop(args.interval)
    else:
        payload = snapshot()
        write_report(payload)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
