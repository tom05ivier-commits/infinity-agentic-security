# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.1 — lihat file LICENSE di root proyek.
"""Pengujian workspace seluler orisinal dan snapshot sesi persisten."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import chat_dispatch  # noqa: E402
from system import mobile_workspace as mw  # noqa: E402
from system import session_daemon as sd  # noqa: E402


class PathGuardTests(unittest.TestCase):
    def test_path_relatif_diterima(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "catatan.txt").write_text("halo", encoding="utf-8")
            self.assertEqual(mw.safe_path("catatan.txt", base).name, "catatan.txt")

    def test_traversal_ditolak(self) -> None:
        with self.assertRaises(ValueError):
            mw.safe_path("../rahasia.txt")
        with self.assertRaises(ValueError):
            mw.safe_path("/etc/passwd")

    def test_direktori_terlarang_ditolak(self) -> None:
        for path in ("credentials/.env", ".git/config", "kunci.pem", ".env"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                mw.safe_path(path)

    def test_symlink_ditolak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base.parent / "luar.txt"
            target.write_text("rahasia", encoding="utf-8")
            link = base / "taut.txt"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("symlink tidak didukung")
            with self.assertRaises(ValueError):
                mw.safe_path("taut.txt", base)


class FileTests(unittest.TestCase):
    def test_daftar_file_menyembunyikan_tersembunyi(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "terlihat.md").write_text("isi", encoding="utf-8")
            (base / ".tersembunyi").write_text("isi", encoding="utf-8")
            (base / "credentials").mkdir()
            result = mw.list_files(".", base)
            names = [item["name"] for item in result["entries"]]
            self.assertIn("terlihat.md", names)
            self.assertNotIn(".tersembunyi", names)
            self.assertNotIn("credentials", names)

    def test_baca_file_disaring_privasi(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "catatan.md").write_text(
                "hubungi email di orang@example.com", encoding="utf-8"
            )
            result = mw.read_file("catatan.md", base)
            self.assertEqual(result["status"], "OK")
            self.assertNotIn("orang@example.com", result["content"])

    def test_biner_ditolak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "gambar.bin").write_bytes(b"\x00\x01\x02")
            with self.assertRaises(ValueError):
                mw.read_file("gambar.bin", base)


class SnapshotTests(unittest.TestCase):
    def test_swarm_memisahkan_responder_eksternal(self) -> None:
        registry = {
            "responders": [
                {"name": "cli-sistem", "kind": "cli", "description": "lokal"},
                {"name": "peer-termux", "kind": "cli", "description": "eksternal"},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "config").mkdir()
            (base / "config" / "chat_dispatch.json").write_text(
                json.dumps(registry), encoding="utf-8"
            )
            result = mw.swarm_snapshot(base)
            self.assertEqual(result["total"], 2)
            all_items = [i for group in result["groups"].values() for i in group]
            self.assertTrue(next(i["external"] for i in all_items if i["name"] == "peer-termux"))

    def test_safe_targets_menyaring_peer(self) -> None:
        registry = {
            "responders": [
                {"name": "cli-sistem"}, {"name": "peer-termux"}, {"name": "agen-computer"}
            ]
        }
        self.assertEqual(mw.safe_targets(["peer-termux", "agen-computer"], registry),
                         ["agen-computer"])
        self.assertEqual(mw.safe_targets(["tidak-ada"], registry), ["cli-sistem"])

    def test_service_snapshot_menggabungkan_probe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "system").mkdir()
            (base / "system" / "services.json").write_text(json.dumps({"services": [
                {"name": "web", "kind": "http", "port": 8787, "health": "/"},
                {"name": "monitor", "kind": "monitor", "port": 14713},
                {"name": "proses", "kind": "process"},
            ]}), encoding="utf-8")
            (base / "system" / "reports").mkdir()
            (base / "system" / "reports" / "service_watch.json").write_text(
                json.dumps({"services": [{"name": "web", "status": "UP"}]}), encoding="utf-8")
            result = mw.service_snapshot(base)
            self.assertEqual(result["total"], 3)
            web = next(item for item in result["ports"] if item["name"] == "web")
            self.assertEqual(web["probe"], "UP")
            self.assertEqual(len(result["ports"]), 2)

    def test_report_allowlist(self) -> None:
        with self.assertRaises(ValueError):
            mw.report_snapshot("credentials")
        self.assertIn("service-watch", mw.REPORTS)

    def test_status_loopback(self) -> None:
        result = mw.workspace_status()
        self.assertTrue(result["loopback_only"])
        self.assertEqual(result["license"], mw.LICENSE)

    def test_dokter_lulus(self) -> None:
        result = mw.doctor()
        self.assertEqual(result["status"], "OK", result["checks"])


class TaskTests(unittest.TestCase):
    def test_pengiriman_melewati_antrean_bukan_shell(self) -> None:
        with mock.patch.object(chat_dispatch, "send",
                               return_value={"status": "TERKIRIM", "id": "chat-1"}) as send:
            result = mw.submit_task({"message": "status sistem", "targets": ["cli-sistem"]})
        self.assertEqual(result["status"], "TERKIRIM")
        self.assertEqual(send.call_args.args[1], ["cli-sistem"])

    def test_pesan_bukan_teks_ditolak(self) -> None:
        with self.assertRaises(ValueError):
            mw.submit_task({"message": 42})


class SessionTests(unittest.TestCase):
    def test_snapshot_sesi_berisi_status_tanpa_kredensial(self) -> None:
        payload = sd.snapshot()
        self.assertEqual(payload["schema"], "agenty-mobile-sessions/1")
        self.assertTrue(payload["survives_disconnect"])
        self.assertFalse(
            any(key in payload for key in ("token", "password", "secret", "api_key"))
        )

    def test_laporan_tersimpan_atomik(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "mobile_sessions.json"
            with mock.patch.object(sd, "REPORT", report):
                path = sd.write_report({"status": "OK"})
            self.assertEqual(path, report)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["status"], "OK")


if __name__ == "__main__":
    unittest.main()
