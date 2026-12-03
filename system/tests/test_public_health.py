# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Probe health publik: supervisor/service-watch tanpa kredensial, sisanya tetap auth."""

from __future__ import annotations

import base64
import json
import threading
import unittest
from pathlib import Path
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from system import public_server


class TestPublicHealth(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._user = public_server.USER
        cls._password = public_server.PASSWORD
        public_server.USER = "probe-user"
        public_server.PASSWORD = "probe-pass"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), public_server.Handler)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        public_server.USER = cls._user
        public_server.PASSWORD = cls._password

    def _get(self, path: str, auth: str | None = None) -> tuple[int, bytes]:
        headers = {"Authorization": auth} if auth else {}
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", headers=headers
        )
        try:
            with urllib.request.urlopen(request, timeout=2) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    def test_health_tanpa_auth(self) -> None:
        status, body = self._get("/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["status"], "OK")
        self.assertEqual(payload["mode"], "public")
        self.assertFalse(payload["authenticated"])
        self.assertNotIn("user", payload)

    def test_beranda_tetap_butuh_auth(self) -> None:
        status, _ = self._get("/")
        self.assertEqual(status, 401)

    def test_beranda_dengan_auth(self) -> None:
        token = base64.b64encode(b"probe-user:probe-pass").decode("ascii")
        status, _ = self._get("/", f"Basic {token}")
        self.assertEqual(status, 200)

    def test_api_health_tetap_butuh_auth(self) -> None:
        status, _ = self._get("/api/health")
        self.assertEqual(status, 401)

    def test_registry_memakai_health_baru(self) -> None:
        registry = json.loads(
            (Path(__file__).resolve().parents[2] / "system" / "services.json")
            .read_text(encoding="utf-8")
        )
        public_services = [s for s in registry["services"] if s["name"] == "public"]
        self.assertEqual(len(public_services), 1)
        self.assertEqual(public_services[0]["health"], "/health")
        self.assertEqual(public_services[0]["port"], public_server.DEFAULT_PORT)


if __name__ == "__main__":
    unittest.main()
