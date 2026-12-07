#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Ping the default IPv4 gateway on a Wi-Fi interface exactly ten times."""

from __future__ import annotations

import argparse
import socket
import struct
import sys
import time
from pathlib import Path
from typing import Callable

ROUTE_FILE = Path("/proc/net/route")
SYS_CLASS_NET = Path("/sys/class/net")
PING_COUNT = 10
PING_INTERVAL = 1.0
PING_TIMEOUT = 1.0
ICMP_ECHO_REQUEST = 8
ICMP_ECHO_REPLY = 0


def _is_wifi_interface(name: str, sys_class_net: Path = SYS_CLASS_NET) -> bool:
    interface = sys_class_net / name
    return (
        name.lower().startswith(("wl", "wlan", "wifi"))
        or (interface / "wireless").exists()
        or (interface / "phy80211").exists()
    )


def find_default_wifi_gateway(
    route_file: Path = ROUTE_FILE,
    sys_class_net: Path = SYS_CLASS_NET,
) -> tuple[str, str] | None:
    """Return (interface, gateway IPv4) only for an active Wi-Fi default route."""
    try:
        rows = route_file.read_text(encoding="ascii").splitlines()[1:]
    except OSError as exc:
        raise RuntimeError(f"cannot read IPv4 routes: {exc}") from exc

    for row in rows:
        fields = row.split()
        if len(fields) < 8 or fields[1] != "00000000" or fields[7] != "00000000":
            continue
        try:
            flags = int(fields[3], 16)
            gateway_value = int(fields[2], 16)
            gateway = socket.inet_ntoa(struct.pack("<I", gateway_value))
        except (ValueError, OSError, struct.error):
            continue
        interface = fields[0]
        if flags & 0x1 and gateway_value and _is_wifi_interface(interface, sys_class_net):
            return interface, gateway
    return None


def _checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\0"
    words = struct.unpack(f"!{len(data) // 2}H", data)
    total = sum(words)
    total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def _echo_request(identifier: int, sequence: int) -> bytes:
    payload = struct.pack("!d", time.monotonic()) + b"wifi-ping"
    header = struct.pack(
        "!BBHHH", ICMP_ECHO_REQUEST, 0, 0, identifier, sequence
    )
    checksum = _checksum(header + payload)
    return struct.pack(
        "!BBHHH", ICMP_ECHO_REQUEST, 0, checksum, identifier, sequence
    ) + payload


def _is_echo_reply(packet: bytes, sequence: int) -> bool:
    offset = 0
    if packet and packet[0] >> 4 == 4:
        offset = (packet[0] & 0x0F) * 4
    if len(packet) < offset + 8:
        return False
    kind, code, _, _, received_sequence = struct.unpack_from(
        "!BBHHH", packet, offset
    )
    return kind == ICMP_ECHO_REPLY and code == 0 and received_sequence == sequence


def ping_gateway(
    gateway: str,
    interface: str,
    *,
    socket_factory: Callable[..., socket.socket] = socket.socket,
    sleeper: Callable[[float], None] = time.sleep,
) -> list[float]:
    """Send exactly ten ICMP requests to the local Wi-Fi gateway."""
    del interface  # Included in the CLI output; routing is selected by the OS.
    try:
        sock = socket_factory(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_ICMP)
    except OSError:
        sock = socket_factory(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)

    results: list[float] = []
    identifier = (id(sock) ^ int(time.monotonic() * 1_000_000)) & 0xFFFF
    try:
        for sequence in range(1, PING_COUNT + 1):
            started = time.monotonic()
            try:
                sock.sendto(_echo_request(identifier, sequence), (gateway, 0))
                deadline = started + PING_TIMEOUT
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        print(f"Request timeout for icmp_seq {sequence}")
                        break
                    sock.settimeout(remaining)
                    try:
                        packet, _ = sock.recvfrom(2048)
                    except socket.timeout:
                        print(f"Request timeout for icmp_seq {sequence}")
                        break
                    if _is_echo_reply(packet, sequence):
                        elapsed_ms = (time.monotonic() - started) * 1000
                        results.append(elapsed_ms)
                        print(
                            f"Reply from {gateway}: icmp_seq={sequence} "
                            f"time={elapsed_ms:.2f} ms"
                        )
                        break
            except OSError as exc:
                raise RuntimeError(f"ICMP ping failed: {exc}") from exc

            if sequence < PING_COUNT:
                pause = PING_INTERVAL - (time.monotonic() - started)
                if pause > 0:
                    sleeper(pause)
    finally:
        sock.close()
    return results


def run() -> int:
    try:
        target = find_default_wifi_gateway()
    except RuntimeError as exc:
        print(f"wifi-ping: {exc}", file=sys.stderr)
        return 2
    if target is None:
        print(
            "wifi-ping: no active Wi-Fi default gateway detected; no packets sent",
            file=sys.stderr,
        )
        return 2

    interface, gateway = target
    print(f"PING {gateway} via {interface}: {PING_COUNT} packets")
    try:
        results = ping_gateway(gateway, interface)
    except RuntimeError as exc:
        print(f"wifi-ping: {exc}", file=sys.stderr)
        return 2

    received = len(results)
    loss = (PING_COUNT - received) * 100 / PING_COUNT
    print(
        f"--- {gateway} ping statistics ---\n"
        f"{PING_COUNT} transmitted, {received} received, {loss:.0f}% packet loss"
    )
    if results:
        print(
            f"rtt min/avg/max = {min(results):.2f}/"
            f"{sum(results) / received:.2f}/{max(results):.2f} ms"
        )
    return 0 if received else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ping the active Wi-Fi gateway exactly ten times."
    )
    parser.parse_args(argv)
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
