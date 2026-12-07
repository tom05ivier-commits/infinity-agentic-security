# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Pengujian padanan lokal 'Spek Dewa' (tanpa unduhan dan tanpa jaringan keluar)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import spek_dewa as sd  # noqa: E402


class SpekDewaTests(unittest.TestCase):
    def test_profile_valid_and_original(self) -> None:
        data = sd.profile()
        self.assertEqual(data["status"], "ADA")
        profil = data["profil"]
        self.assertFalse(profil["plugin_pihak_ketiga"])
        self.assertFalse(profil["koneksi_keluar"])
        self.assertFalse(profil["kunci_dibaca"])
        self.assertFalse(profil["server_baru"])

    def test_profile_has_no_external_url_or_key(self) -> None:
        teks = sd.PROFILE.read_text(encoding="utf-8")
        self.assertNotIn("https://", teks)
        self.assertNotIn("apiKey", teks)
        self.assertNotIn("dsh plugin add", teks)
        for url in json.loads(teks)["lapisan"]["jembatan"]["provider"],:
            self.assertTrue(url.startswith("http://127.0.0.1:"))

    def test_doctor_checks(self) -> None:
        data = sd.doctor()
        self.assertIn(data["status"], ("PASS", "DEGRADED"))
        for kunci in (
            "profil", "katalog_gratis", "konektivitas_model",
            "konektivitas_infinity", "penyedia_loopback", "mcp_ringan",
        ):
            self.assertIn(kunci, data["checks"])
        self.assertFalse(data["konteks"]["plugin_pihak_ketiga"])
        self.assertEqual(data["license"], "Tom05ivier-commits-1.0")

    def test_plan_layers_and_fallback(self) -> None:
        data = sd.plan()
        self.assertEqual(data["status"], "RENCANA")
        self.assertEqual([x["id"] for x in data["lapisan"]], list(sd.LAPISAN))
        jembatan, fallback, routing, effort, warming, proses = data["lapisan"]
        utama = jembatan["parameter"]["model_utama"]
        urutan = fallback["parameter"]["urutan"]
        self.assertTrue(urutan)
        self.assertLessEqual(len(urutan), 3)
        self.assertNotIn(utama, [x["id"] for x in urutan])
        self.assertEqual(routing["parameter"]["cacheHitThresholdPct"], 25)
        self.assertTrue(warming["parameter"]["selaras"])
        self.assertEqual(proses["parameter"]["OPENCODE_IDLE_TIMEOUT_MS"], 600000)
        self.assertTrue(set(effort["parameter"]["pemetaan"].values())
                        <= set(effort["parameter"]["tersedia"]))
        self.assertFalse(routing["efek_aktual"])
        self.assertFalse(effort["efek_aktual"])
        self.assertFalse(warming["efek_aktual"])
        self.assertFalse(proses["efek_aktual"])

    def test_install_and_status(self) -> None:
        hasil = sd.install()
        self.assertIn(hasil["status"], ("TERPASANG", "DEGRADED"))
        self.assertEqual(len(hasil["lapisan"]), 6)
        self.assertTrue(sd.REPORT.exists())
        self.assertFalse(sd.REPORT.with_suffix(".json.tmp").exists())
        status = sd.status()
        self.assertEqual(status["status"], hasil["status"])
        self.assertEqual(status["lapisan"], list(sd.LAPISAN))
        self.assertFalse(status["batasan"]["koneksi_keluar"])

    def test_main_exit_codes(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as keluar:
            kode = sd.main(["doctor"])
        self.assertEqual(kode, 0)
        self.assertIn("PASS", keluar.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sd.main(["status"]), 0)


if __name__ == "__main__":
    unittest.main()
