#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Tes pemasangan yt create, gflow, dan flow CLI (tanpa jaringan/akun Google)."""

import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path("/root/workspace")


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=20)


class CLITest(unittest.TestCase):
    def test_bins_installed(self):
        for argv in (("yt", "--list"), ("gflow", "--version"), ("flow", "version")):
            self.assertEqual(run(*argv).returncode, 0)

    def test_yt_presets(self):
        result = run("yt", "create", "--list")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["destination"], str(ROOT / "youtube-shorts" / "tomi-vier"))
        self.assertIn("shorts-02", data["presets"])
        self.assertIn("shorts-06", data["presets"])

    def test_yt_dry_run(self):
        result = run("yt", "create", "shorts-06", "--dry-run")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        item = data["results"][0]
        self.assertTrue(item["dry_run"])
        self.assertTrue(item["command"][1].endswith("make_youtube_short_06.py"))

    def test_cleanup_dry_run(self):
        result = run("yt", "cleanup", "--dry-run")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "DRY_RUN")
        self.assertEqual(data["destination"], str(ROOT / "youtube-shorts" / "tomi-vier"))

    def test_docs(self):
        self.assertTrue((ROOT / "docs" / "YT-CREATE-FLOW-CLI.md").is_file())


if __name__ == "__main__":
    unittest.main()
