# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Pengujian layanan penyimpanan web lokal IT Agenty."""

from __future__ import annotations

import base64
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from system import online_storage as storage  # noqa: E402


class OnlineStorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(prefix="agenty-online-storage-")
        cls.root = Path(cls.tmp.name) / "online"
        cls.patch = mock.patch.object(storage, "STORAGE", cls.root)
        cls.patch.start()
        cls.server = storage.build_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:" + str(cls.server.server_address[1])

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.patch.stop()
        cls.tmp.cleanup()

    def _get(self, path: str) -> tuple[int, bytes]:
        with urllib.request.urlopen(self.base + path, timeout=5) as response:
            return response.status, response.read()

    def _get_json(self, path: str) -> tuple[int, dict]:
        code, raw = self._get(path)
        return code, json.loads(raw.decode("utf-8"))

    def _post(self, path: str, data: dict) -> tuple[int, dict]:
        request = urllib.request.Request(
            self.base + path,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def test_health_pages_and_capabilities(self) -> None:
        code, data = self._get_json("/health")
        self.assertEqual(code, 200)
        self.assertEqual(data["service"], "online-storage")
        for path in ("/", "/app.js", "/styles.css"):
            code, raw = self._get(path)
            self.assertEqual(code, 200)
            self.assertGreater(len(raw), 100)
        _, caps = self._get_json("/capabilities")
        self.assertTrue(caps["loopback_only"])
        self.assertFalse(caps["external_network"])
        self.assertFalse(caps["credentials_read"])

    def test_safe_path_rejects_traversal(self) -> None:
        for bad in ("../luar.txt", "/etc/passwd", "a\\..\\b", "a\x00b", "   "):
            with self.assertRaises(ValueError):
                storage.safe_path(bad, self.root)
        good = storage.safe_path("folder/berkas.txt", self.root)
        self.assertTrue(str(good).startswith(str(self.root.resolve())))

    def test_upload_list_download_delete(self) -> None:
        content = b"Halo IT Agenty"
        encoded = base64.b64encode(content).decode("ascii")
        code, data = self._post("/api/upload", {
            "path": "berkas-uji.txt", "content_base64": encoded,
        })
        self.assertEqual(code, 201)
        self.assertEqual(data["file"]["size"], len(content))

        _, listing = self._get_json("/api/list")
        names = [item["name"] for item in listing["entries"]]
        self.assertIn("berkas-uji.txt", names)

        code, raw = self._get(
            "/api/download?path=" + urllib.parse.quote("berkas-uji.txt")
        )
        self.assertEqual(code, 200)
        self.assertEqual(raw, content)

        _, deleted = self._post("/api/delete", {"path": "berkas-uji.txt"})
        self.assertTrue(deleted["deleted"]["removed"])
        _, listing = self._get_json("/api/list")
        self.assertNotIn(
            "berkas-uji.txt", [item["name"] for item in listing["entries"]]
        )

    def test_nested_folder_and_recursive_delete(self) -> None:
        code, _ = self._post("/api/mkdir", {"path": "arsip/2026"})
        self.assertEqual(code, 201)
        encoded = base64.b64encode(b"data").decode("ascii")
        self._post("/api/upload", {
            "path": "arsip/2026/catatan.txt", "content_base64": encoded,
        })
        _, listing = self._get_json(
            "/api/list?path=" + urllib.parse.quote("arsip/2026")
        )
        self.assertEqual(
            [item["name"] for item in listing["entries"]], ["catatan.txt"]
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post("/api/delete", {"path": "arsip"})
        self.assertEqual(ctx.exception.code, 400)
        _, deleted = self._post("/api/delete", {
            "path": "arsip", "recursive": True,
        })
        self.assertTrue(deleted["deleted"]["removed"])

    def test_api_rejects_traversal_and_root_delete(self) -> None:
        encoded = base64.b64encode(b"x").decode("ascii")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post("/api/upload", {
                "path": "../luar.txt", "content_base64": encoded,
            })
        self.assertEqual(ctx.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post("/api/delete", {"path": ""})
        self.assertEqual(ctx.exception.code, 400)
        self.assertFalse((self.root.parent / "luar.txt").exists())

    def test_invalid_base64_rejected(self) -> None:
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post("/api/upload", {
                "path": "bos.txt", "content_base64": "!!!bukan-base64!!!",
            })
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
