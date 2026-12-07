#!/usr/bin/env python3
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
"""Tes adaptasi lokal YouTube Skillbox (bukan model neural, bukan aksi jaringan)."""

import importlib.util
import json
from pathlib import Path
import unittest

HOME = Path("/root/.config/opencode/skills")
WORKSPACE = Path("/root/workspace")
SKILL = HOME / "yt-script"


def load_hookscore():
    spec = importlib.util.spec_from_file_location("hookscore_local", SKILL / "hookscore.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class YouTubeSkillboxTest(unittest.TestCase):
    def test_formulas_and_localization(self):
        data = json.loads((SKILL / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["hooks"]), 21)
        self.assertIn("localization", data)
        patterns = sum(len(h["match"]) for h in data["hooks"])
        self.assertGreaterEqual(patterns, 70)

    def test_indonesian_hook_is_workable(self):
        hookscore = load_hookscore()
        _, verdict, _, _ = hookscore.score(
            "Kenapa short kamu bisa 1.188 views? Coba perintah AI ini sebelum kamu berhenti."
        )
        self.assertGreaterEqual(verdict, 55)

    def test_workspace_rules_present(self):
        self.assertTrue((HOME / "yt-guide" / "AGENTY-NOTE.md").is_file())
        self.assertTrue((WORKSPACE / "docs" / "YOUTUBE-SKILLBOX.md").is_file())

    def test_artifact_manifest(self):
        dest = WORKSPACE / "youtube-shorts" / "tomi-vier"
        manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["artifact_destination"], str(dest))
        self.assertEqual(manifest["artifact_policy"], "user_selected")
        self.assertTrue(manifest["artifacts_verified"])
        for artifact in manifest["artifacts"]:
            path = Path(artifact)
            self.assertTrue(path.is_file())
            self.assertEqual(path.parent, dest)


if __name__ == "__main__":
    unittest.main()
