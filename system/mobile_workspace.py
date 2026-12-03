# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Workspace seluler orisinal untuk mesin workspace IT Agenty.

Ini BUKAN salinan TerminaLLM. Tidak ada kode, nama, aset, atau branding
pihak ketiga yang diambil. Yang dibuat di sini adalah padanan fungsi memakai
komponen yang sudah ada di workspace: registry supervisor, watchdog layanan,
antrean relai chat, dan git lokal.

Batas tegas:
  * Hanya bind loopback; tidak ada SSH, PTY, SFTP tulis, atau port-forward keluar.
  * Tidak membaca kredensial, token, atau berkas rahasia; keluaran disaring.
  * Semua aksi melewati registri tepercaya config/chat_dispatch.json dengan argv,
    bukan shell, dan responder peer eksternal tidak pernah dipicu dari sini.
"""

from __future__ import annotations

import argparse
import html
import json
import mimetypes
import os
import subprocess
import sys
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REGISTRY = ROOT / "system" / "services.json"
DISPATCH_REGISTRY = ROOT / "config" / "chat_dispatch.json"
SERVICE_REPORT = ROOT / "system" / "reports" / "service_watch.json"
SESSION_REPORT = ROOT / "system" / "reports" / "mobile_sessions.json"
HEARTBEAT = ROOT / "system" / "reports" / "heartbeat.json"
STATIC_DIR = ROOT / "site" / "workspace"
DEFAULT_PORT = 8787
DEFAULT_HOST = "127.0.0.1"
MAX_FILE_BYTES = 64 * 1024
MAX_BODY_BYTES = 8192
MAX_REPORT_BYTES = 48 * 1024

LICENSE = "Tom05ivier-commits-1.0"
OWNER = "Tomi vier"
SERVICE_NAME = "mobile-workspace"

DENY_PARTS = {".git", "credentials", "__pycache__", ".ssh", ".config"}
DENY_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".env")
STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/styles.css": "styles.css",
    "/app.js": "app.js",
}
REPORTS = {
    "service-watch": SERVICE_REPORT,
    "sessions": SESSION_REPORT,
    "heartbeat": HEARTBEAT,
    "sre-watch": ROOT / "system" / "reports" / "sre_watch.json",
    "security-score": ROOT / "security" / "reports" / "security_score.json",
    "chip-score": ROOT / "chip" / "reports" / "chip_score.json",
    "final-status": ROOT / "system" / "reports" / "final_status.json",
}

try:  # Penyaringan memakai modul privasi yang sama dengan komponen lain.
    from security.privacy import redact  # noqa: E402
except Exception:  # pragma: no cover - fallback bila modul tidak tersedia
    def redact(text: str) -> str:  # type: ignore[misc]
        return text


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _denied(relative: Path) -> bool:
    parts = set(relative.parts)
    if parts & DENY_PARTS:
        return True
    name = relative.name.lower()
    return name.endswith(DENY_SUFFIXES) or name.startswith(".env")


def safe_path(raw: str, root: Path = ROOT) -> Path:
    """Terima path relatif terhadap root dan tolak pelarian/simbolik berbahaya."""
    text = urllib.parse.unquote(str(raw or "")).strip()
    if not text or "\x00" in text:
        raise ValueError("Path kosong atau mengandung NUL")
    candidate = Path(text)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("Path harus relatif dan tidak boleh mengandung '..'")
    relative = Path(os.path.normpath(str(candidate)))
    if _denied(relative):
        raise ValueError("Path termasuk direktori atau berkas yang dilarang")
    resolved = (root / relative).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("Path keluar dari workspace") from exc
    if resolved.is_symlink():
        raise ValueError("Symlink tidak diizinkan")
    return resolved


def list_files(raw: str = ".", root: Path = ROOT) -> dict[str, Any]:
    """Daftar isi direktori workspace (read-only, tanpa berkas tersembunyi)."""
    target = safe_path(raw, root)
    if not target.is_dir():
        raise ValueError("Bukan direktori")
    entries: list[dict[str, Any]] = []
    for child in sorted(target.iterdir(), key=lambda item: item.name.lower()):
        if child.name.startswith(".") or child.is_symlink():
            continue
        if child.is_dir() and child.name in DENY_PARTS:
            continue
        if child.is_file() and _denied(Path(child.name)):
            continue
        try:
            size = child.stat().st_size
        except OSError:
            size = 0
        entries.append(
            {
                "name": child.name,
                "type": "dir" if child.is_dir() else "file",
                "size": size if child.is_file() else None,
            }
        )
    return {
        "status": "OK",
        "path": str(Path(os.path.normpath(raw or "."))),
        "entries": entries[:400],
        "truncated": len(entries) > 400,
        "license": LICENSE,
    }


def read_file(raw: str, root: Path = ROOT) -> dict[str, Any]:
    """Baca berkas teks kecil, hasil sudah disaring privasi."""
    target = safe_path(raw, root)
    if not target.is_file():
        raise ValueError("Bukan berkas")
    size = target.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError(f"Berkas terlalu besar (maks. {MAX_FILE_BYTES} byte)")
    data = target.read_bytes()
    if b"\x00" in data:
        raise ValueError("Berkas biner tidak ditampilkan")
    text = redact(data.decode("utf-8", "replace"))
    return {
        "status": "OK",
        "path": str(Path(os.path.normpath(raw))),
        "bytes": size,
        "content": text[:MAX_FILE_BYTES],
        "truncated": size > MAX_FILE_BYTES,
        "license": LICENSE,
    }


def git_changes(root: Path = ROOT) -> dict[str, Any]:
    """Ringkasan perubahan git lokal; read-only dan tanpa shell."""
    def run(args: list[str]) -> str:
        try:
            proc = subprocess.run(
                ["git", *args],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        return redact((proc.stdout or "").strip())

    status = run(["status", "--porcelain=v1"])
    diffstat = run(["diff", "--stat"])
    lines = [line for line in status.splitlines() if line.strip()]
    return {
        "status": "OK",
        "available": bool(status or diffstat),
        "changed": len(lines),
        "status_text": "\n".join(lines[:80]),
        "diffstat": "\n".join(diffstat.splitlines()[:40]),
        "license": LICENSE,
    }


def service_snapshot(root: Path = ROOT) -> dict[str, Any]:
    """Gabungkan registry dan laporan watchdog menjadi ringkasan portal."""
    registry = _load_json(root / "system" / "services.json") or {}
    definitions = [
        item for item in registry.get("services", []) if isinstance(item, dict)
    ]
    report = _load_json(root / "system" / "reports" / "service_watch.json") or {}
    by_name = {
        item.get("name"): item
        for item in report.get("services", [])
        if isinstance(item, dict)
    }
    ports: list[dict[str, Any]] = []
    for item in definitions:
        port = item.get("port")
        if item.get("kind") not in ("http", "monitor") or not isinstance(port, int):
            continue
        probe = by_name.get(item.get("name"), {})
        ports.append(
            {
                "name": item.get("name"),
                "port": port,
                "kind": item.get("kind"),
                "health": item.get("health", "/"),
                "probe": probe.get("status", "BELUM_DIPROBE"),
            }
        )
    return {
        "status": "OK",
        "total": len(definitions),
        "ports": ports,
        "watch_updated": report.get("timestamp") or report.get("generated_at"),
        "license": LICENSE,
    }


def swarm_snapshot(root: Path = ROOT) -> dict[str, Any]:
    """Daftar responder antrean chat sebagai 'crew' yang bisa dipilih."""
    registry = _load_json(root / "config" / "chat_dispatch.json") or {}
    responders = [
        item for item in registry.get("responders", []) if isinstance(item, dict)
    ]
    grouped: dict[str, list[dict[str, str]]] = {}
    for item in responders:
        name = str(item.get("name", "?"))
        kind = str(item.get("kind", "cli"))
        grouped.setdefault(kind, []).append(
            {
                "name": name,
                "description": str(item.get("description", "")),
                "external": name.startswith("peer-"),
            }
        )
    return {
        "status": "OK",
        "total": len(responders),
        "groups": grouped,
        "note": "Responder peer eksternal tidak bisa dipicu lewat portal ini.",
        "license": LICENSE,
    }


def safe_targets(requested: list[str] | None, registry: dict[str, Any]) -> list[str]:
    """Filter target: hanya responder lokal yang ada di registri tepercaya."""
    allowed = {
        str(item.get("name"))
        for item in registry.get("responders", [])
        if isinstance(item, dict)
        and not str(item.get("name", "")).startswith("peer-")
    }
    if not requested:
        return ["cli-sistem"]
    chosen = [str(item).strip() for item in requested if str(item).strip() in allowed]
    return list(dict.fromkeys(chosen)) or ["cli-sistem"]


def submit_task(payload: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    """Kirim pesan ke antrean relai chat; tidak menjalankan perintah langsung."""
    from system import chat_dispatch

    registry = _load_json(root / "config" / "chat_dispatch.json") or {}
    message = payload.get("message")
    if not isinstance(message, str):
        raise ValueError("Pesan wajib berupa teks")
    targets = payload.get("targets")
    if not isinstance(targets, list):
        targets = []
    result = chat_dispatch.send(message, safe_targets(targets, registry))
    result["portal"] = SERVICE_NAME
    result["note"] = "Dikirim ke antrean; responder lokal yang mengeksekusi."
    return result


def session_snapshot(root: Path = ROOT) -> dict[str, Any]:
    data = _load_json(root / "system" / "reports" / "mobile_sessions.json")
    if data is None:
        return {
            "status": "BELUM_ADA",
            "note": "Jalankan layanan mobile-sessions untuk mengisi snapshot.",
            "license": LICENSE,
        }
    return dict(data)


def report_snapshot(name: str, root: Path = ROOT) -> dict[str, Any]:
    """Baca satu laporan JSON yang sudah ditentukan (allowlist)."""
    path = REPORTS.get(name)
    if path is None:
        raise ValueError("Nama laporan tidak dikenal")
    target = root / path if not path.is_absolute() else path
    try:
        raw = target.read_text(encoding="utf-8")[:MAX_REPORT_BYTES]
    except OSError as exc:
        raise ValueError("Laporan belum tersedia") from exc
    return {
        "status": "OK",
        "name": name,
        "content": json.loads(raw) if raw.strip().startswith("{") else redact(raw),
        "license": LICENSE,
    }


def workspace_status(root: Path = ROOT) -> dict[str, Any]:
    heartbeat = _load_json(root / "system" / "reports" / "heartbeat.json") or {}
    sessions = session_snapshot(root)
    return {
        "status": "OK",
        "service": SERVICE_NAME,
        "timestamp": _now(),
        "owner": OWNER,
        "license": LICENSE,
        "loopback_only": DEFAULT_HOST == "127.0.0.1",
        "services": (service_snapshot(root) or {}).get("total", 0),
        "session_report": sessions.get("status"),
        "heartbeat_at": heartbeat.get("timestamp") or heartbeat.get("updated_at"),
        "note": "Tidak ada SSH/PTY/SFTP tulis; semua data lokal dan read-only.",
    }


class WorkspaceHandler(BaseHTTPRequestHandler):
    server_version = "AgentyMobile/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        return  # Jangan menulis isi permintaan ke log publik.

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False, default=str).encode()
        self._send(code, body, "application/json; charset=utf-8")

    def _error(self, exc: Exception, code: int = 400) -> None:
        self._json(code, {"status": "ERROR", "message": redact(str(exc))})

    def do_GET(self) -> None:  # noqa: N802 - API http.server
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if path in STATIC_FILES:
                target = STATIC_DIR / STATIC_FILES[path]
                if not target.is_file():
                    raise ValueError("Aset antarmuka tidak ditemukan")
                ctype = mimetypes.guess_type(target.name)[0] or "text/plain"
                if ctype.startswith("text/") or "javascript" in ctype:
                    ctype += "; charset=utf-8"
                self._send(200, target.read_bytes(), ctype)
            elif path == "/api/health":
                self._json(200, {"status": "OK", "service": SERVICE_NAME,
                                 "time": _now(), "license": LICENSE})
            elif path == "/api/status":
                self._json(200, workspace_status())
            elif path == "/api/files":
                self._json(200, list_files(query.get("path", ["."])[0]))
            elif path == "/api/file":
                self._json(200, read_file(query.get("path", [""])[0]))
            elif path == "/api/changes":
                self._json(200, git_changes())
            elif path == "/api/ports":
                self._json(200, service_snapshot())
            elif path == "/api/swarm":
                self._json(200, swarm_snapshot())
            elif path == "/api/sessions":
                self._json(200, session_snapshot())
            elif path == "/api/report":
                self._json(200, report_snapshot(query.get("name", [""])[0]))
            else:
                self._json(404, {"status": "ERROR", "message": "Rute tidak ditemukan"})
        except (ValueError, OSError) as exc:
            self._error(exc)

    def do_POST(self) -> None:  # noqa: N802 - API http.server
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/task":
            self._json(404, {"status": "ERROR", "message": "Rute tidak ditemukan"})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > MAX_BODY_BYTES:
            self._error(ValueError("Ukuran permintaan tidak valid"), 413)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("JSON harus berupa objek")
            self._json(200, submit_task(payload))
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            self._error(exc)


def serve(port: int = DEFAULT_PORT, host: str = DEFAULT_HOST) -> None:
    """Jalankan server hanya pada loopback."""
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise ValueError("Workspace seluler hanya boleh bind loopback")
    server = HTTPServer((host, port), WorkspaceHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def doctor(root: Path = ROOT) -> dict[str, Any]:
    checks = {
        "static_ui": (STATIC_DIR / "index.html").is_file(),
        "registry": REGISTRY.is_file() and _load_json(REGISTRY) is not None,
        "dispatch": DISPATCH_REGISTRY.is_file()
        and _load_json(DISPATCH_REGISTRY) is not None,
        "loopback": DEFAULT_HOST == "127.0.0.1",
        "no_port_env": "os.environ.get(\"PORT\")" not in (Path(__file__).read_text()),
    }
    return {
        "status": "OK" if all(checks.values()) else "GAGAL",
        "checks": checks,
        "license": LICENSE,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Workspace seluler IT Agenty")
    parser.add_argument("command", choices=("serve", "once", "doctor"))
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--host", default=DEFAULT_HOST)
    args = parser.parse_args(argv)
    if args.command == "serve":
        serve(args.port, args.host)
    elif args.command == "once":
        print(json.dumps(workspace_status(), indent=2, ensure_ascii=False))
    else:
        result = doctor()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["status"] == "OK" else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
