# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Pengujian CLI Codex lokal (tanpa API key dan tanpa jaringan keluar)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import codex_cli as ccli  # noqa: E402


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self._data


class CodexCliTests(unittest.TestCase):
    def test_doctor_shape_and_no_key(self) -> None:
        data = ccli.doctor()
        self.assertIn(data["status"], ("PASS", "DEGRADED"))
        self.assertEqual(data["model"], ccli.MODEL)
        self.assertFalse(data["api_key_dibutuhkan"])
        self.assertFalse(data["koneksi_keluar"])
        self.assertEqual(data["license"], "Tom05ivier-commits-1.0")

    def test_parity_is_sama(self) -> None:
        result = ccli.parity()
        self.assertEqual(result["status"], "SAMA")
        self.assertTrue(all(result["checks"].values()))

    def test_models_include_codex_ids(self) -> None:
        data = ccli.models()
        self.assertEqual(data["default"], ccli.MODEL)
        self.assertIn(ccli.MODEL, data["model"])
        self.assertTrue(all("codex" in m.lower() for m in data["model"]))

    def test_capabilities_mapping(self) -> None:
        data = ccli.capabilities()
        self.assertEqual(data["codex"]["sumber"], ccli.MODEL)
        self.assertEqual(data["codex"]["target"], "opencode/hy4-flash-free")
        self.assertEqual(data["pemetaan"]["id"], ccli.MODEL)
        self.assertTrue(data["bukan_model_baru"])
        cap = json.loads(
            (ROOT / "config" / "tom05-models.json").read_text(encoding="utf-8")
        )["capabilities"]["codex_cli"]
        self.assertEqual(cap["cli"], "./codex-cli")
        self.assertEqual(cap["model"], ccli.MODEL)
        self.assertFalse(cap["api_key"])
        self.assertFalse(cap["external_network"])

    def test_empty_prompt_rejected_offline(self) -> None:
        with mock.patch("urllib.request.urlopen") as opened:
            result = ccli.chat("   ")
        self.assertEqual(result["status"], "GAGAL")
        opened.assert_not_called()

    def test_chat_output_is_redacted(self) -> None:
        payload = {
            "choices": [{
                "message": {"content": "kunci sk-placeholder-abcdef1234567890abcd"}
            }]
        }
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
            result = ccli.chat("halo")
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["model"], ccli.MODEL)
        self.assertNotIn("sk-placeholder-abcdef1234567890abcd", result["jawaban"])

    def test_wrapper_and_help(self) -> None:
        wrapper = ROOT / "codex-cli"
        self.assertTrue(wrapper.exists())
        head = wrapper.read_text(encoding="utf-8")[:200]
        self.assertIn("SPDX-License-Identifier: Tom05ivier-commits-1.0", head)
        done = subprocess.run(
            [str(wrapper), "--help"], capture_output=True, text=True, timeout=30
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("doctor", done.stdout)
        self.assertIn("chat", done.stdout)

    def test_tom05_flag_forwards(self) -> None:
        done = subprocess.run(
            [str(ROOT / "tom05"), "--codex", "models"],
            capture_output=True, text=True, timeout=30, cwd=str(ROOT),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["default"], ccli.MODEL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
