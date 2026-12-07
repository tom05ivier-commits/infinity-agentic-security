# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Pengujian pemantau metadata inbox tanpa ekstraksi isi."""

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

from system import inbox_watch as iw  # noqa: E402


class InboxWatchTests(unittest.TestCase):
    def test_direktori_kosong(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(iw, "INBOX", Path(tmp)):
                report = iw.scan()
        self.assertEqual(report["status"], "KOSONG")
        self.assertEqual(report["jumlah_berkas"], 0)

    def test_metadata_saja_tanpa_isi(self) -> None:
        secret = "nama: Tomi vier, email: owner@example.invalid, 000000000000"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catatan-pribadi.txt"
            path.write_text(secret, encoding="utf-8")
            with mock.patch.object(iw, "INBOX", Path(tmp)):
                report = iw.scan()
        self.assertEqual(report["status"], "AKTIF")
        self.assertEqual(report["jumlah_berkas"], 1)
        entry = report["berkas"][0]
        self.assertEqual(set(entry), {"nama", "ukuran", "sha256"})
        self.assertEqual(len(entry["sha256"]), 16)
        dumped = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("owner@example.invalid", dumped)
        self.assertNotIn("000000000000", dumped)

    def test_symlink_dilewati(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "asli.txt"
            target.write_text("data", encoding="utf-8")
            (Path(tmp) / "tautan.txt").symlink_to(target)
            with mock.patch.object(iw, "INBOX", Path(tmp)):
                report = iw.scan()
        self.assertEqual(report["jumlah_berkas"], 1)
        self.assertEqual(report["berkas"][0]["nama"], "asli.txt")

    def test_berkas_besar_tanpa_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "besar.bin").write_bytes(b"x" * 64)
            with mock.patch.object(iw, "INBOX", Path(tmp)), mock.patch.object(
                iw, "MAX_HASH_BYTES", 8
            ):
                report = iw.scan()
        self.assertIsNone(report["berkas"][0]["sha256"])
        self.assertEqual(report["berkas"][0]["ukuran"], 64)

    def test_laporan_menegaskan_bukan_data_diri(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(iw, "INBOX", Path(tmp)):
                with tempfile.TemporaryDirectory() as out:
                    target = Path(out) / "laporan.json"
                    with mock.patch.object(iw, "REPORT", target):
                        iw.write_report(iw.scan())
                    data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(data["scope"], "metadata_only")
        self.assertFalse(data["identitas_owner"]["dari_inbox"])
        self.assertEqual(data["identitas_owner"]["sumber"], "AGENTS.md")
        self.assertFalse(data["batas"]["teks_diekstraksi"])
        self.assertFalse(data["batas"]["jaringan"])
        self.assertFalse(data["batas"]["data_pribadi_dikirim"])


if __name__ == "__main__":
    unittest.main()
