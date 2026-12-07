# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Tests for the Wi-Fi gateway ping CLI."""

from __future__ import annotations

import contextlib
import io
import socket
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import wifi_ping_cli


class WifiPingCliTests(unittest.TestCase):
    def test_selects_only_active_wifi_default_route(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "wlan0" / "wireless").mkdir(parents=True)
            route = root / "route"
            route.write_text(
                "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
                "eth0 00000000 0101A8C0 0003 0 0 10 00000000 0 0 0\n"
                "wlan0 00000000 0101A8C0 0001 0 0 20 00000000 0 0 0\n",
                encoding="ascii",
            )
            self.assertEqual(
                wifi_ping_cli.find_default_wifi_gateway(route, root),
                ("wlan0", "192.168.1.1"),
            )

    def test_no_wifi_route_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            route = Path(temporary) / "route"
            route.write_text(
                "Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
                "eth0 00000000 0101A8C0 0001 0 0 10 00000000\n",
                encoding="ascii",
            )
            self.assertIsNone(
                wifi_ping_cli.find_default_wifi_gateway(route, Path(temporary))
            )

    def test_sends_exactly_ten_echo_requests(self) -> None:
        class FakeSocket:
            def __init__(self, *_: object) -> None:
                self.sequence = 0
                self.sent: list[bytes] = []

            def sendto(self, packet: bytes, _: tuple[str, int]) -> None:
                self.sent.append(packet)
                self.sequence = struct.unpack_from("!H", packet, 6)[0]

            def settimeout(self, _: float) -> None:
                pass

            def recvfrom(self, _: int) -> tuple[bytes, tuple[str, int]]:
                reply = struct.pack("!BBHHH", 0, 0, 0, 1, self.sequence)
                return reply, ("192.168.1.1", 0)

            def close(self) -> None:
                pass

        fake = FakeSocket()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            results = wifi_ping_cli.ping_gateway(
                "192.168.1.1",
                "wlan0",
                socket_factory=lambda *_: fake,
                sleeper=lambda _: None,
            )
        self.assertEqual(len(fake.sent), 10)
        self.assertEqual(len(results), 10)
        self.assertEqual(output.getvalue().count("Reply from"), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
