#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Supervisor monitor: ping Wi-Fi gateway and passively sample traffic."""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import wifi_ping_cli  # noqa: E402

INTERVAL_SECONDS = 300.0
REFERENCE_MBPS = 6.0
SYS_CLASS_NET = Path("/sys/class/net")
REPORT = ROOT / "system" / "reports" / "wifi_ping_watch.json"


@dataclass(frozen=True)
class CounterSnapshot:
    interface: str
    rx_bytes: int
    tx_bytes: int
    sampled_at: float


def read_counters(
    interface: str,
    *,
    sys_class_net: Path = SYS_CLASS_NET,
    sampled_at: float | None = None,
) -> CounterSnapshot:
    statistics = sys_class_net / interface / "statistics"
    try:
        rx_bytes = int((statistics / "rx_bytes").read_text(encoding="ascii").strip())
        tx_bytes = int((statistics / "tx_bytes").read_text(encoding="ascii").strip())
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"cannot read interface traffic counters: {exc}") from exc
    return CounterSnapshot(
        interface=interface,
        rx_bytes=rx_bytes,
        tx_bytes=tx_bytes,
        sampled_at=time.monotonic() if sampled_at is None else sampled_at,
    )


def measure_throughput(
    previous: CounterSnapshot | None, current: CounterSnapshot
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": "BASELINE",
        "measurement": "passive_interface_byte_counters",
        "reference_mbps": REFERENCE_MBPS,
        "reference_is_capacity_or_limit": False,
        "note": "observed traffic rate, not available link capacity; reference only",
        "rx_mbps": None,
        "tx_mbps": None,
        "interval_seconds": None,
    }
    if previous is None or previous.interface != current.interface:
        return result

    elapsed = current.sampled_at - previous.sampled_at
    rx_delta = current.rx_bytes - previous.rx_bytes
    tx_delta = current.tx_bytes - previous.tx_bytes
    if elapsed <= 0 or rx_delta < 0 or tx_delta < 0:
        result["status"] = "COUNTER_RESET_OR_INVALID_INTERVAL"
        return result

    result.update(
        {
            "status": "MEASURED",
            "rx_mbps": round(rx_delta * 8 / elapsed / 1_000_000, 3),
            "tx_mbps": round(tx_delta * 8 / elapsed / 1_000_000, 3),
            "interval_seconds": round(elapsed, 2),
        }
    )
    return result


def collect_sample(
    previous: CounterSnapshot | None = None,
    *,
    gateway_finder: Callable[[], tuple[str, str] | None] = wifi_ping_cli.find_default_wifi_gateway,
    counter_reader: Callable[[str], CounterSnapshot] = read_counters,
    pinger: Callable[[str, str], list[float]] = wifi_ping_cli.ping_gateway,
) -> tuple[dict[str, Any], CounterSnapshot | None]:
    report: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "interval_seconds": INTERVAL_SECONDS,
        "reference_mbps": REFERENCE_MBPS,
        "status": "ERROR",
        "interface": None,
        "gateway": None,
        "ping": {"status": "NOT_RUN"},
        "throughput": {"status": "UNAVAILABLE"},
        "errors": [],
        "policy": {
            "target": "active_local_wifi_gateway_only",
            "external_probe": False,
            "bandwidth_shaping": False,
        },
    }
    try:
        target = gateway_finder()
    except RuntimeError as exc:
        report["errors"].append(str(exc))
        return report, None

    if target is None:
        report["status"] = "NO_ACTIVE_WIFI_GATEWAY"
        report["ping"] = {"status": "NOT_RUN", "packets_sent": 0}
        report["errors"].append("no active Wi-Fi default gateway; no packets sent")
        return report, None

    interface, gateway = target
    report["interface"] = interface
    report["gateway"] = gateway
    current: CounterSnapshot | None = None
    try:
        current = counter_reader(interface)
        report["throughput"] = measure_throughput(previous, current)
    except RuntimeError as exc:
        report["errors"].append(str(exc))

    try:
        results = pinger(gateway, interface)
        received = len(results)
        report["ping"] = {
            "status": "OK" if received == wifi_ping_cli.PING_COUNT else "PACKET_LOSS",
            "packets_sent": wifi_ping_cli.PING_COUNT,
            "packets_received": received,
            "packet_loss_percent": round(
                (wifi_ping_cli.PING_COUNT - received) * 100 / wifi_ping_cli.PING_COUNT,
                1,
            ),
            "rtt_min_ms": round(min(results), 2) if results else None,
            "rtt_avg_ms": round(sum(results) / received, 2) if results else None,
            "rtt_max_ms": round(max(results), 2) if results else None,
        }
    except RuntimeError as exc:
        report["ping"] = {"status": "ERROR", "packets_sent": None}
        report["errors"].append(str(exc))

    if report["errors"]:
        report["status"] = "ERROR"
    elif report["ping"]["status"] == "PACKET_LOSS":
        report["status"] = "DEGRADED"
    elif report["throughput"]["status"] == "MEASURED":
        report["status"] = "ACTIVE"
    else:
        report["status"] = "BASELINE"
    return report, current


def write_report(report: dict[str, Any]) -> Path:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".wifi_ping_watch.", suffix=".tmp", dir=REPORT.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=False)
        os.replace(temporary, REPORT)
    finally:
        temporary.unlink(missing_ok=True)
    return REPORT


def run(*, once: bool = False) -> int:
    stopped = False

    def handle(_signum: int, _frame: object) -> None:
        nonlocal stopped
        stopped = True

    signal.signal(signal.SIGTERM, handle)
    signal.signal(signal.SIGINT, handle)
    previous: CounterSnapshot | None = None
    while not stopped:
        started = time.monotonic()
        report, previous = collect_sample(previous)
        write_report(report)
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "interface": report["interface"],
                    "ping": report["ping"]["status"],
                    "throughput": report["throughput"]["status"],
                    "report": str(REPORT.relative_to(ROOT)),
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if once:
            return 0
        deadline = started + INTERVAL_SECONDS
        while not stopped and time.monotonic() < deadline:
            time.sleep(min(1.0, deadline - time.monotonic()))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Monitor Wi-Fi gateway every five minutes without bandwidth shaping."
    )
    parser.add_argument("--once", action="store_true", help="collect one safe sample")
    args = parser.parse_args(argv)
    return run(once=args.once)


if __name__ == "__main__":
    raise SystemExit(main())
