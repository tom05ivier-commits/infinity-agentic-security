# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.1 — lihat file LICENSE di root proyek.
"""Pengujian verifikator surat tanda tangan (read-only, tanpa penandatanganan)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security import signature_verifier as sv  # noqa: E402

VALID_LETTER = """<!--
SPDX-License-Identifier: Tom05ivier-commits-1.0
Copyright (c) 2026 Tomi vier
-->

# SURAT KUASA UJI

| Pemberi kuasa | Penerima |
| --- | --- |
| Tomi vier | Tom05 |

Tanda tangan: (__signature__)
Berlaku sampai 31 Desember 2027
"""


class KnownLettersTests(unittest.TestCase):
    def test_surat_induk_berlaku(self) -> None:
        result = sv.verify_named("induk")
        self.assertEqual(result["verdict"], "BERLAKU", result["reasons"])
        self.assertTrue(result["signature_present"])

    def test_draf_tom05_tidak_valid(self) -> None:
        result = sv.verify_named("tom05-draf")
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertTrue(any("placeholder" in r for r in result["reasons"]))

    def test_surat_bersih_belum_berlaku(self) -> None:
        result = sv.verify_named("tom05-bersih")
        self.assertEqual(result["verdict"], "BELUM_BERLAKU")
        self.assertFalse(result["signature_present"])

    def test_verifikasi_semua_surat(self) -> None:
        result = sv.verify_all()
        self.assertEqual(len(result["letters"]), len(sv.LETTERS))
        # Dua draf tidak valid: draf kuasa Tom05 dan draf tanda tangan manajer hy4.
        self.assertEqual(result["ringkasan"]["tidak_valid"], 2)

    def test_selftest_lulus(self) -> None:
        self.assertEqual(sv.selftest()["status"], "LULUS")


class RuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, text: str) -> Path:
        path = Path(self.tmp.name) / "surat.md"
        path.write_text(text, encoding="utf-8")
        return path

    def test_surat_valid_minimal(self) -> None:
        result = sv.verify_file(self.write(VALID_LETTER))
        self.assertEqual(result["verdict"], "BERLAKU", result["reasons"])

    def test_tanpa_tanda_tangan_belum_berlaku(self) -> None:
        text = VALID_LETTER.replace("(__signature__)", "")
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "BELUM_BERLAKU")

    def test_penanda_rusak_ditolak(self) -> None:
        text = VALID_LETTER.replace("(__signature__)", "(__tomivier|")
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertIn("marker_well_formed", [k for k, v in result["checks"].items() if not v])

    def test_tanda_tangan_pemilik_di_kolom_terlarang_ditolak(self) -> None:
        text = VALID_LETTER + "\n| Mekanisme tanda tangan | (__signature__) |\n"
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertFalse(result["checks"]["no_owner_marker_in_forbidden_field"])

    def test_placeholder_membuat_belum_berlaku(self) -> None:
        text = VALID_LETTER + "\nNomor: [DIISI PEMILIK — manual]\n"
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "BELUM_BERLAKU")

    def test_tanggal_tidak_konsisten_ditolak(self) -> None:
        text = VALID_LETTER + "\nTanggal: 25-11-2026 dan 24-11-2026\n"
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertFalse(result["checks"]["dates_consistent"])

    def test_masa_berlaku_2028_ditolak(self) -> None:
        text = VALID_LETTER.replace("31 Desember 2027", "31 Desember 2028")
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertFalse(result["checks"]["expiry_within_limit"])

    def test_kredensial_ditolak_tanpa_menampilkan_nilai(self) -> None:
        secret = "abcdefghijklmnop1234"
        text = VALID_LETTER + f'\napi_key = "{secret}"\n'
        result = sv.verify_file(self.write(text))
        self.assertEqual(result["verdict"], "TIDAK_VALID")
        self.assertNotIn(secret, json.dumps(result))

    def test_berkas_tidak_ada(self) -> None:
        result = sv.verify_file(Path(self.tmp.name) / "tidak-ada.md")
        self.assertEqual(result["verdict"], "TIDAK_ADA")

    def test_verifikasi_tidak_mengubah_berkas(self) -> None:
        path = self.write(VALID_LETTER)
        before = (path.read_bytes(), path.stat().st_mtime_ns)
        sv.verify_file(path)
        self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)


if __name__ == "__main__":
    unittest.main()
