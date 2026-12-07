# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Tes konektor peer OpenCode (Termux/Poxet)."""

from __future__ import annotations

import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from system import opencode_peer as peer  # noqa: E402


class TestOpenCodePeer(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.config = base / "opencode-peers.json"
        self.audit = base / "opencode_peers.jsonl"
        self.config.write_text(
            json.dumps({
                "license": "Tom05ivier-commits-1.0",
                "defaults": {"health": "/", "timeout_seconds": 1},
                "peers": [
                    {"name": "termux", "host": "127.0.0.1", "port": 42971,
                     "url": "http://127.0.0.1:42971", "health": "/"},
                ],
            }),
            encoding="utf-8",
        )
        self.patches = [
            mock.patch.object(peer, "CONFIG", self.config),
            mock.patch.object(peer, "AUDIT", self.audit),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def args(self, **kwargs: object) -> argparse.Namespace:
        return argparse.Namespace(**kwargs)

    def test_registry_has_no_credentials(self) -> None:
        text = (peer.ROOT / "config" / "opencode-peers.json").read_text(encoding="utf-8")
        self.assertIn("Tom05ivier-commits-1.0", text)
        self.assertIn("Copyright (c) 2026 Tomi vier", text)
        self.assertNotIn('"password"', text.lower())
        self.assertNotIn('"token"', text.lower())
        data = json.loads(text)
        names = {item["name"] for item in data["peers"]}
        self.assertEqual({"termux", "poxet", "data"}, names)

    def test_add_and_remove(self) -> None:
        result = peer.cmd_add(self.args(
            name="poxet", host="192.168.1.9", port=4096, kind="linux",
            health="/", note="alamat asli",
        ))
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["peer"]["url"], "http://192.168.1.9:4096")
        removed = peer.cmd_remove(self.args(name="poxet"))
        self.assertEqual(removed["aksi"], "dihapus")
        self.assertEqual(len(peer.load()["peers"]), 1)

    def test_add_rejects_userinfo_and_bad_port(self) -> None:
        with self.assertRaises(ValueError):
            peer.cmd_add(self.args(
                name="poxet", host="user:pass@host", port=4096, kind="linux",
                health="/", note="",
            ))
        with self.assertRaises(ValueError):
            peer.cmd_add(self.args(
                name="poxet", host="host", port=70000, kind="linux",
                health="/", note="",
            ))

    def test_probe_reports_auth_required_without_token(self) -> None:
        with mock.patch.object(peer, "_tcp", return_value=True), \
             mock.patch.object(peer, "_http", return_value=(401, "{}")):
            result = peer.cmd_probe(self.args(name="termux"))
        entry = result["peer"]["termux"]
        self.assertEqual(result["terhubung"], ["termux"])
        self.assertTrue(entry["auth_diperlukan"])
        self.assertTrue(entry["terhubung"])

    def test_relay_requires_explicit_authorize(self) -> None:
        result = peer.cmd_relay(self.args(
            name="termux", message="uji", authorize=False, ttl=60,
        ))
        self.assertEqual(result["status"], "DILEWATI")

    def test_relay_responder_gate(self) -> None:
        with mock.patch.dict("os.environ", {"AGENTY_CHAT_TASK": "x",
                                            "OPENCODE_PEER_TOKEN": "rahasia"}):
            result = peer.cmd_relay(self.args(
                name="termux", message="uji", authorize=True, ttl=60,
            ))
        self.assertEqual(result["status"], "DILEWATI")
        self.assertIn("AGENTY_PEER_RELAY", result["reason"])

    def test_relay_rejects_long_ttl(self) -> None:
        with self.assertRaises(ValueError):
            peer.cmd_relay(self.args(
                name="termux", message="uji", authorize=True, ttl=301,
            ))

    def test_relay_sends_and_audits_without_token(self) -> None:
        with mock.patch.dict("os.environ", {"OPENCODE_PEER_TOKEN": "rahasia"}, clear=True), \
             mock.patch.object(peer, "_http", side_effect=[
                 (200, '{"id":"sesi-1"}'), (200, "{}"),
             ]) as http:
            result = peer.cmd_relay(self.args(
                name="termux", message="status", authorize=True, ttl=60,
            ))
        self.assertEqual(result["status"], "TERKIRIM")
        self.assertEqual(http.call_count, 2)
        audit = self.audit.read_text(encoding="utf-8")
        self.assertIn("TERKIRIM", audit)
        self.assertNotIn("rahasia", audit)


if __name__ == "__main__":
    unittest.main()
