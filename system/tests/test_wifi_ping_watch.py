# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Tests for the Wi-Fi supervisor monitor."""

from __future__ import annotations

import sys
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import wifi_ping_watch


class WifiPingWatchTests(unittest.TestCase):
    def test_reads_interface_counters_and_measures_observed_rates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            statistics = Path(temporary) / "wlan0" / "statistics"
            statistics.mkdir(parents=True)
            (statistics / "rx_bytes").write_text("751000", encoding="ascii")
            (statistics / "tx_bytes").write_text("127000", encoding="ascii")
            current = wifi_ping_watch.read_counters(
                "wlan0", sys_class_net=Path(temporary), sampled_at=101.0
            )

        previous = wifi_ping_watch.CounterSnapshot("wlan0", 1000, 2000, 100.0)
        result = wifi_ping_watch.measure_throughput(previous, current)
        self.assertEqual(result["status"], "MEASURED")
        self.assertEqual(result["rx_mbps"], 6.0)
        self.assertEqual(result["tx_mbps"], 1.0)
        self.assertFalse(result["reference_is_capacity_or_limit"])

    def test_no_wifi_route_sends_no_ping_and_resets_baseline(self) -> None:
        pings: list[tuple[str, str]] = []
        report, next_snapshot = wifi_ping_watch.collect_sample(
            wifi_ping_watch.CounterSnapshot("wlan0", 10, 20, 1.0),
            gateway_finder=lambda: None,
            pinger=lambda gateway, interface: pings.append((gateway, interface)) or [],
        )
        self.assertEqual(report["status"], "NO_ACTIVE_WIFI_GATEWAY")
        self.assertEqual(report["ping"]["packets_sent"], 0)
        self.assertEqual(pings, [])
        self.assertIsNone(next_snapshot)

    def test_sample_reports_ten_local_pings_and_passive_traffic(self) -> None:
        current = wifi_ping_watch.CounterSnapshot("wlan0", 751000, 127000, 101.0)
        report, next_snapshot = wifi_ping_watch.collect_sample(
            wifi_ping_watch.CounterSnapshot("wlan0", 1000, 2000, 100.0),
            gateway_finder=lambda: ("wlan0", "192.168.1.1"),
            counter_reader=lambda _: current,
            pinger=lambda gateway, interface: [1.0, 2.0],
        )
        self.assertEqual(report["status"], "DEGRADED")
        self.assertEqual(report["ping"]["packets_sent"], 10)
        self.assertEqual(report["ping"]["packets_received"], 2)
        self.assertEqual(report["throughput"]["rx_mbps"], 6.0)
        self.assertFalse(report["policy"]["external_probe"])
        self.assertFalse(report["policy"]["bandwidth_shaping"])
        self.assertEqual(next_snapshot, current)

    def test_report_is_written_with_private_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "wifi_ping_watch.json"
            with patch.object(wifi_ping_watch, "REPORT", report_path):
                result = wifi_ping_watch.write_report({"status": "test"})
            self.assertEqual(result, report_path)
            self.assertEqual(stat.S_IMODE(report_path.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main(verbosity=2)
