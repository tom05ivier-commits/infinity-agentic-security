# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Uji CLI agentycode — tanpa koneksi keluar dan tanpa kredensial."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "tools" / "agentycode.py"


def load_module():
    spec = importlib.util.spec_from_file_location("agentycode", MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError("modul agentycode tidak dapat dimuat")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AgentyCodeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()
        cls.parser = cls.mod.build_parser()

    def test_version(self):
        out = self.mod.cmd_version(self.parser.parse_args(["--version"]))
        self.assertIn("IT Agenty OpenCode", out)
        self.assertIn("opencode/hy4-flash-free", out)

    def test_parser_commands(self):
        for argv in (
            ["chat", "halo"], ["models"], ["status"], ["doctor"],
            ["serve", "--port", "8786"], ["lab", "firewall"], ["update"],
        ):
            args = self.parser.parse_args(argv)
            self.assertTrue(hasattr(args, "func") or args.version, argv)

    def test_loopback_only(self):
        self.assertIsNone(self.mod._loopback_only("http://127.0.0.1:8772"))
        self.assertIsNone(self.mod._loopback_only("http://localhost:8772"))
        with self.assertRaises(ValueError):
            self.mod._loopback_only("https://api.example.com")

    def test_lab_no_token_commands(self):
        for name in ("help", "firewall", "domain", "payload"):
            args = self.parser.parse_args(["lab", name])
            out = self.mod.cmd_lab(args)
            self.assertTrue(out.strip(), name)
            self.assertNotIn("sk-", out)

    def test_redaction(self):
        out = self.mod.redact("key=sk-abcdefghijklmnop")
        self.assertNotIn("sk-", out)
        self.assertIn("[REDACTED]", out)

    def test_files_exist(self):
        self.assertTrue((ROOT / "agentycode").is_file())
        self.assertTrue((ROOT / "docs" / "AGENTYCODE.md").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
