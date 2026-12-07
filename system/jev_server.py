# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Server read-only untuk model deklaratif opencode/jev-1.13-free.

Melayani status, capability, parity, catalog, dan runtime-check tanpa
kredensial, tanpa koneksi keluar, dan tanpa klaim model terlatih baru.
"""

from __future__ import annotations

import json
import platform
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
MODEL_ID = "opencode/jev-1.13-free"
STARTED = time.time()
VERSION = "1.1.0"


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _catalogs() -> dict[str, dict]:
    return {
        "tom05_models": _load_json(ROOT / "config/tom05-models.json"),
        "provider_models": _load_json(ROOT / "config/tom05-provider-models.json"),
        "hy4_free_models": _load_json(ROOT / "config/hy4-free-models.json"),
    }


def model_info() -> dict:
    cats = _catalogs()
    catalog = cats["tom05_models"]
    provider = cats["provider_models"]
    hy4 = cats["hy4_free_models"]
    model = next((m for m in catalog.get("models", []) if m.get("id") == MODEL_ID), {})
    prov = next((m for m in provider.get("models", []) if m.get("id") == MODEL_ID), {})
    hy4m = next((m for m in hy4.get("models", []) if m.get("id") == MODEL_ID), {})
    caps = catalog.get("capabilities", {}).get("jev", {})
    mc = catalog.get("capabilities", {}).get("model_capabilities", {})
    in_mc = any(m.get("id") == MODEL_ID for m in mc.get("model", []))
    return {
        "status": "ok",
        "service": "jev-1.13-free",
        "version": VERSION,
        "model": MODEL_ID,
        "name": model.get("name", "Jev 1.13 Free"),
        "profile": model.get("profile", "spek-dewa"),
        "declared_only": bool(model.get("declared_only", True)),
        "proxied": bool(prov.get("proxied", True)),
        "ctl": model.get("ctl", prov.get("ctl")),
        "limit": prov.get("limit", {"context": 100000000, "input": 100000000}),
        "variants": model.get("variants", []),
        "capabilities": caps.get("kemampuan", model.get("capabilities", [])),
        "batas": caps.get("batas", []),
        "catatan": caps.get("catatan", model.get("note", "")),
        "parity_target": caps.get("target", "opencode/hy4-flash-free"),
        "presence": {
            "tom05_models": bool(model),
            "provider_models": bool(prov),
            "hy4_free_models": bool(hy4m),
            "model_capabilities": in_mc,
            "capability_block": bool(caps),
        },
        "license": "Tom05ivier-commits-1.0",
    }


def parity_info() -> dict:
    try:
        from system.model_parity import check_declared

        report = check_declared(MODEL_ID)
        return {
            "status": report.get("status"),
            "model": report.get("model", MODEL_ID),
            "checks": report.get("checks", {}),
            "catatan": report.get("catatan"),
            "license": report.get("license", "Tom05ivier-commits-1.0"),
        }
    except Exception as exc:
        return {"status": "ERROR", "model": MODEL_ID, "error": type(exc).__name__}


def runtime_info() -> dict:
    paths = [
        Path("/root/.config/opencode/opencode.json"),
        ROOT / "opencode.json",
        ROOT / "config/opencode-localhost.json",
    ]
    found = []
    for p in paths:
        if not p.exists():
            continue
        d = _load_json(p)
        tom05_models = (((d.get("providers") or {}).get("tom05") or {}).get("models") or {})
        found.append({
            "path": str(p),
            "has_jev": MODEL_ID in tom05_models,
            "tom05_model_count": len(tom05_models) if isinstance(tom05_models, dict) else 0,
        })
    return {"model": MODEL_ID, "runtime_configs": found}


def catalog_info() -> dict:
    cats = _catalogs()
    model = next((m for m in cats["tom05_models"].get("models", []) if m.get("id") == MODEL_ID), {})
    prov = next((m for m in cats["provider_models"].get("models", []) if m.get("id") == MODEL_ID), {})
    hy4m = next((m for m in cats["hy4_free_models"].get("models", []) if m.get("id") == MODEL_ID), {})
    return {
        "model": MODEL_ID,
        "tom05_models": model,
        "provider_models": prov,
        "hy4_free_models": hy4m,
    }


def status_info() -> dict:
    info = model_info()
    parity = parity_info()
    presence_ok = all(info["presence"].values())
    parity_ok = parity.get("status") == "SAMA" and all(parity.get("checks", {}).values())
    return {
        "status": "ok" if presence_ok and parity_ok else "degraded",
        "service": "jev-1.13-free",
        "version": VERSION,
        "model": MODEL_ID,
        "uptime_seconds": int(time.time() - STARTED),
        "presence_ok": presence_ok,
        "parity_ok": parity_ok,
        "presence": info["presence"],
        "parity": parity.get("status"),
        "ctl": info["ctl"],
        "profile": info["profile"],
        "declared_only": info["declared_only"],
        "license": "Tom05ivier-commits-1.0",
    }


ENDPOINTS = ["/", "/health", "/status", "/info", "/capabilities", "/parity", "/catalog", "/runtime", "/version", "/endpoints"]


class Handler(BaseHTTPRequestHandler):
    server_version = f"jev-1.13-free/{VERSION}"

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        routes: dict[str, Any] = {
            "/": lambda: {"status": "ok", "model": MODEL_ID, "service": "jev-1.13-free", "version": VERSION},
            "/health": lambda: {"status": "ok", "model": MODEL_ID, "service": "jev-1.13-free", "version": VERSION},
            "/version": lambda: {"service": "jev-1.13-free", "version": VERSION, "model": MODEL_ID, "python": platform.python_version()},
            "/endpoints": lambda: {"model": MODEL_ID, "endpoints": ENDPOINTS},
            "/status": status_info,
            "/info": model_info,
            "/capabilities": lambda: {"model": MODEL_ID, "capabilities": model_info()["capabilities"], "batas": model_info()["batas"], "declared_only": True},
            "/parity": parity_info,
            "/catalog": catalog_info,
            "/runtime": runtime_info,
        }
        handler = routes.get(path)
        if handler is None:
            self._send(404, {"error": "not_found", "paths": ENDPOINTS})
            return
        try:
            self._send(200, handler())
        except Exception as exc:
            self._send(500, {"error": "internal_error", "type": type(exc).__name__})

    def log_message(self, fmt: str, *args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"[jev-1.13-free] listening on http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
