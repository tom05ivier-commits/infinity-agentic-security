# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Pengujian harness DeepSeek lokal (tanpa API key dan tanpa jaringan keluar)."""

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

from system import dsh_cli as dsh  # noqa: E402


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self._data


class DshCliTests(unittest.TestCase):
    def test_doctor_shape_and_no_key(self) -> None:
        data = dsh.doctor()
        self.assertIn(data["status"], ("PASS", "DEGRADED"))
        self.assertEqual(data["harness"], "./dsh")
        self.assertEqual(data["model"], dsh.MODEL)
        self.assertFalse(data["api_key_dibutuhkan"])
        self.assertFalse(data["koneksi_keluar"])
        self.assertFalse(data["server_baru"])
        self.assertFalse(data["kredensial_dibaca"])
        self.assertEqual(data["license"], "Tom05ivier-commits-1.0")

    def test_models_have_free_label(self) -> None:
        data = dsh.models()
        self.assertEqual(data["default"], dsh.MODEL)
        self.assertGreaterEqual(data["jumlah"], 1)
        self.assertTrue(all(item["label"].endswith(" · Free") for item in data["model"]))
        self.assertIn(dsh.MODEL, {item["id"] for item in data["model"]})

    def test_bridge_is_declarative_and_starts_no_server(self) -> None:
        data = dsh.bridge()
        self.assertEqual(data["status"], "DEKLARATIF")
        self.assertFalse(data["server_baru"])
        self.assertFalse(data["koneksi_keluar"])
        self.assertEqual(data["shim"]["status"], "TIDAK_DIJALANKAN")
        self.assertFalse(data["integrasi_resmi"])
        self.assertEqual(data["plugin_pihak_ketiga"]["nama"], "dsh-opencode-connect")
        self.assertEqual(data["plugin_pihak_ketiga"]["status"],
                         "REFERENSI_SAJA_TIDAK_DIPASANG")

    def test_capabilities_mapping(self) -> None:
        data = dsh.capabilities()
        self.assertEqual(data["dsh"]["cli"], "./dsh")
        self.assertEqual(data["dsh"]["tom05_flag"], "tom05 --dsh")
        self.assertEqual(data["dsh"]["model"], dsh.MODEL)
        self.assertFalse(data["dsh"]["api_key"])
        self.assertFalse(data["dsh"]["external_network"])
        self.assertFalse(data["dsh"]["server_baru"])
        self.assertTrue(data["bukan_model_baru"])

    def test_parity_is_sama(self) -> None:
        self.assertEqual(dsh.parity()["status"], "SAMA")

    def test_empty_and_long_prompt_rejected_offline(self) -> None:
        with mock.patch("urllib.request.urlopen") as opened:
            self.assertEqual(dsh.chat("   ")["status"], "GAGAL")
            self.assertEqual(dsh.chat("x" * (dsh.MAX_PROMPT + 1))["status"], "GAGAL")
        opened.assert_not_called()

    def test_chat_output_is_redacted(self) -> None:
        payload = {
            "choices": [{"message": {"content": "kunci sk-abcdef1234567890abcd"}}]
        }
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
            result = dsh.chat("halo")
        self.assertEqual(result["status"], "OK")
        self.assertNotIn("sk-abcdef1234567890abcd", result["jawaban"])

    def test_session_keeps_context_in_memory(self) -> None:
        payload = {"choices": [{"message": {"content": "balasan"}}]}
        with mock.patch("urllib.request.urlopen",
                        return_value=FakeResponse(payload)) as opened:
            result = dsh.session(["satu", "dua"])
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["giliran"], 2)
        self.assertEqual(opened.call_count, 2)
        kedua = json.loads(opened.call_args_list[1].args[0].data.decode("utf-8"))
        # ChatML giliran kedua: user:satu, assistant:balasan, user:dua (3 pesan).
        self.assertEqual(len(kedua["messages"]), 3)
        self.assertEqual(kedua["messages"][0]["content"], "satu")
        self.assertEqual(kedua["messages"][1]["role"], "assistant")
        self.assertEqual(kedua["messages"][2]["content"], "dua")

    def test_wrapper_and_help(self) -> None:
        wrapper = ROOT / "dsh"
        self.assertTrue(wrapper.exists())
        head = wrapper.read_text(encoding="utf-8")[:200]
        self.assertIn("SPDX-License-Identifier: Tom05ivier-commits-1.0", head)
        done = subprocess.run(
            [str(wrapper), "--help"], capture_output=True, text=True, timeout=30
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("doctor", done.stdout)
        self.assertIn("session", done.stdout)

    def test_tom05_flag_forwards(self) -> None:
        done = subprocess.run(
            [str(ROOT / "tom05"), "--dsh", "models"],
            capture_output=True, text=True, timeout=30, cwd=str(ROOT),
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["default"], dsh.MODEL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
