# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Regresi instalasi PPS proxy pool: sumber lokal, lisensi asli, tanpa aksi luar."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import pps_cli  # noqa: E402


class PpsCliTests(unittest.TestCase):
    def test_doctor_pass(self) -> None:
        result = pps_cli.doctor()
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["ringkasan"]["external_network"])
        self.assertFalse(result["ringkasan"]["credentials"])

    def test_license_gpl_preserved(self) -> None:
        result = pps_cli.license_info()
        self.assertEqual(result["lisensi"], "GPL-3.0")
        self.assertTrue(result["teks_lengkap"])
        self.assertNotEqual(result["lisensi"], "Tom05ivier-commits-1.0")

    def test_source_count(self) -> None:
        result = pps_cli.manifest()
        self.assertGreaterEqual(result["file_terpasang"], result["file_diharapkan"])
        self.assertEqual(result["file_terpasang"], 69)

    def test_not_registered_as_server(self) -> None:
        result = pps_cli.status()
        self.assertEqual(result["terdaftar_di_supervisor"], [])
        self.assertIsNone(result["supervisor_service"])

    def test_capabilities_shape(self) -> None:
        result = pps_cli.capabilities()
        self.assertTrue(result["bukan_model"])
        entry = result["pps_proxy_pool"]
        self.assertEqual(entry["cli"], "./pps-cli")
        self.assertEqual(entry["tom05_flag"], "tom05 --pps")
        self.assertFalse(entry["external_network"])

    def test_wrapper_is_offline(self) -> None:
        wrapper = ROOT / "pps-cli"
        head = wrapper.read_text(encoding="utf-8")[:400]
        self.assertIn("SPDX-License-Identifier: Tom05ivier-commits-1.0", head)
        done = subprocess.run(
            [str(wrapper), "doctor"], capture_output=True, text=True,
            timeout=30, cwd=str(ROOT),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["status"], "PASS")

    def test_catalog_declares_pps(self) -> None:
        data = json.loads((ROOT / "config" / "tom05-models.json").read_text())
        entry = data["capabilities"]["pps_proxy_pool"]
        self.assertEqual(entry["cli"], "./pps-cli")
        self.assertEqual(entry["license"], "GPL-3.0")
        self.assertFalse(entry["external_network"])
        self.assertFalse(entry["credentials"])

    def test_tom05_flag(self) -> None:
        done = subprocess.run(
            [str(ROOT / "tom05"), "--pps", "doctor"],
            capture_output=True, text=True, timeout=30, cwd=str(ROOT),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["status"], "PASS")
        self.assertIn("--pps", subprocess.run(
            [str(ROOT / "tom05"), "--help"], capture_output=True, text=True,
            timeout=30, cwd=str(ROOT),
        ).stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
