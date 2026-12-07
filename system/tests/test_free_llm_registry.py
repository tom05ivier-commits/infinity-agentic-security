# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Uji registri free LLM API: katalog, kebijakan, dan integrasi supervisor."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
import sys  # noqa: E402

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import free_llm_registry as reg  # noqa: E402


class FreeLLMRegistryTests(unittest.TestCase):
    def setUp(self):
        self.data = reg.load_catalog()

    def test_katalog_lengkap(self):
        self.assertEqual(self.data["total_repo"], len(self.data["repositori"]))
        self.assertGreaterEqual(len(self.data["repositori"]), 80)
        self.assertGreaterEqual(len(self.data["providers"]), 20)

    def test_verifikasi_lulus(self):
        result = reg.verify()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["pola_kredensial"], 0)
        self.assertEqual(result["masalah"], [])

    def test_tidak_ada_kredensial_di_katalog(self):
        text = reg.CATALOG.read_text(encoding="utf-8")
        self.assertFalse(reg.SECRET.search(text))

    def test_repositori_hanya_referensi(self):
        for repo in self.data["repositori"]:
            self.assertTrue(repo["nama"])
            self.assertTrue(repo["clone_url"].startswith("https://"))
            self.assertTrue(repo["lisensi"])
            self.assertFalse(repo["eksekusi"])

    def test_provider_tidak_aktif(self):
        for provider in self.data["providers"]:
            self.assertFalse(provider["aktif"])
            self.assertEqual(provider["kunci"], "tidak_disimpan")
            self.assertTrue(provider["auth_env"].isupper())

    def test_kebijakan_aman(self):
        policy = self.data["kebijakan"]
        self.assertFalse(policy["scraping_kunci"])
        self.assertFalse(policy["kredensial_disimpan"])
        self.assertFalse(policy["akses_keluar_aktif"])

    def test_ringkasan(self):
        out = reg.summary()
        self.assertEqual(out["service"], "free-llm-registry")
        self.assertEqual(out["total_repo"], 80)
        self.assertEqual(out["provider_aktif"], 0)

    def test_probe_tanpa_kirim_data(self):
        class Socket:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        with mock.patch.object(reg.socket, "create_connection", return_value=Socket()) as conn:
            out = reg.probe(timeout=0.01)
        self.assertEqual(out["mode"], "tcp-connect-saja")
        self.assertFalse(out["data_dikirim"])
        self.assertFalse(out["kredensial_dibaca"])
        self.assertEqual(conn.call_count, len(out["hasil"]))
        for call in conn.call_args_list:
            self.assertIsInstance(call.args[0][1], int)
        self.assertTrue(reg.REPORT.is_file())

    def test_terdaftar_di_supervisor(self):
        registry = json.loads((ROOT / "system" / "services.json").read_text(encoding="utf-8"))
        entry = next(s for s in registry["services"] if s["name"] == "free-llm-registry")
        self.assertEqual(entry["kind"], "http")
        self.assertEqual(entry["port"], 8788)
        self.assertEqual(entry["health"], "/health")

    def test_terhubung_di_infinity(self):
        text = (ROOT / "system" / "infinity_connectivity.py").read_text(encoding="utf-8")
        self.assertIn('"name": "free-llm-registry"', text)
        self.assertIn('"service": "free-llm-registry"', text)

    def test_flag_tom05(self):
        text = (ROOT / "tom05").read_text(encoding="utf-8")
        self.assertIn("--free-llm)", text)
        self.assertIn("system/free_llm_registry.py", text)

    def test_sumber_klon_terabaikan_oleh_git(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("/free-llm-sources/", text)

    def test_terdaftar_sebagai_penyedia_model(self):
        from system.model_connectivity import free_llm_providers

        providers = free_llm_providers()
        self.assertEqual(len(providers), len(self.data["providers"]))
        for item in providers:
            self.assertEqual(item["status"], "TERDAFTAR_TIDAK_AKTIF")
            self.assertFalse(item["aktif"])
            self.assertTrue(item["auth_env"].isupper())

    def test_karantina_dlp_tanpa_nilai(self):
        report = json.loads((ROOT / "system" / "reports" / "free_llm_dlp.json").read_text(
            encoding="utf-8"))
        self.assertEqual(report["status"], "TERKARANTINA")
        self.assertGreater(report["jumlah"], 0)
        self.assertNotIn("nilai", report)
        for item in report["file"]:
            self.assertTrue(item["path"].startswith("free-llm-sources/"))


if __name__ == "__main__":
    unittest.main()
