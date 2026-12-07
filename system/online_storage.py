# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Layanan penyimpanan web lokal (personal cloud drive) IT Agenty.

Layanan ini berjalan hanya di loopback dan menyimpan berkas di
``storage/online/`` di dalam workspace. Ia menyediakan antarmuka browser
sederhana untuk menjejak direktori, mengunggah, mengunduh, membuat folder,
dan menghapus berkas.

Batasan keamanan yang ditegakkan:
- semua jalur divalidasi dan dibatasi di dalam akar penyimpanan (anti
  path traversal, termasuk symlink yang keluar dari akar);
- ukuran unggahan dibatasi;
- tidak ada permintaan jaringan keluar, tidak ada kredensial yang dibaca;
- pesan kesalahan disaring lewat ``security.privacy.redact``;
- log akses HTTP dimatikan agar nama berkas tidak masuk ke log.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import shutil
import signal
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security.privacy import redact  # noqa: E402

STORAGE = ROOT / "storage" / "online"
SITE = ROOT / "site" / "online-storage"
LICENSE = "Tom05ivier-commits-1.0"
OWNER = "Tomi vier"
SERVICE = "online-storage"

MAX_UPLOAD = 32 * 1024 * 1024  # 32 MiB berkas akhir
MAX_BODY = 64 * 1024 * 1024   # base64 membengkak ~4/3 dari ukuran asli
MAX_DOWNLOAD = 64 * 1024 * 1024


def ensure_root(root: Path = STORAGE) -> Path:
    """Pastikan akar penyimpanan ada dan kembalikan path absolutnya."""
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def safe_path(rel: str, root: Path = STORAGE) -> Path:
    """Ubah jalur relatif menjadi Path di dalam akar, atau lempar ValueError.

    Menolak jalur absolut, komponen ``..``, null byte, backslash, dan symlink
    yang resolving-nya keluar dari akar penyimpanan.
    """
    if not isinstance(rel, str):
        raise ValueError("path harus berupa teks")
    cleaned = rel.strip().replace("\\", "/")
    if "\x00" in cleaned:
        raise ValueError("karakter null tidak diizinkan")
    if not cleaned:
        # String kosong persis berarti akar penyimpanan (dipakai /api/list).
        # Spasi saja tetap ditolak agar jalur samar tidak diterima.
        if rel == "":
            return root.resolve()
        raise ValueError("path kosong atau mengandung karakter terlarang")
    if cleaned.startswith("/"):
        raise ValueError("path absolut tidak diizinkan")
    parts = [part for part in cleaned.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise ValueError("path di luar akar penyimpanan")
    base = root.resolve()
    target = base.joinpath(*parts).resolve()
    if target != base and base not in target.parents:
        raise ValueError("path di luar akar penyimpanan")
    return target


def relative(target: Path, root: Path = STORAGE) -> str:
    """Jalur relatif dari akar; string kosong bila target di luar akar."""
    try:
        return str(target.resolve().relative_to(root.resolve()))
    except (ValueError, OSError):
        return ""


def list_entries(root: Path = STORAGE, rel: str = "") -> list[dict[str, Any]]:
    """Daftar isi direktori, hanya entri yang masih berada di dalam akar."""
    base = ensure_root(root)
    target = safe_path(rel or "", base)
    if not target.is_dir():
        raise ValueError("bukan direktori")
    entries: list[dict[str, Any]] = []
    for item in sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
        resolved = item.resolve()
        if resolved != base and base not in resolved.parents:
            continue  # symlink yang menuju keluar akar diabaikan
        info: dict[str, Any] = {
            "name": item.name,
            "path": relative(item, base),
            "type": "dir" if item.is_dir() else "file",
        }
        try:
            stat = item.stat()
            info["size"] = stat.st_size if item.is_file() else 0
            info["modified"] = datetime.fromtimestamp(
                stat.st_mtime, timezone.utc
            ).isoformat()
        except OSError:
            info["size"] = 0
            info["modified"] = ""
        entries.append(info)
    return entries


def read_file(root: Path = STORAGE, rel: str = "") -> bytes:
    """Baca berkas dari dalam akar penyimpanan."""
    target = safe_path(rel, root)
    if not target.is_file():
        raise ValueError("bukan berkas")
    size = target.stat().st_size
    if size > MAX_DOWNLOAD:
        raise ValueError("berkas terlalu besar untuk diunduh")
    return target.read_bytes()


def write_file(root: Path = STORAGE, rel: str = "", data: bytes = b"") -> dict[str, Any]:
    """Tulis berkas di dalam akar; direktori induk dibuat otomatis."""
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("isi berkas harus biner")
    if len(data) > MAX_UPLOAD:
        raise ValueError("unggahan melebihi batas 32 MiB")
    target = safe_path(rel, root)
    if target.is_dir():
        raise ValueError("target adalah direktori")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bytes(data))
    return {"path": relative(target, root), "size": len(data)}


def make_dir(root: Path = STORAGE, rel: str = "") -> dict[str, Any]:
    """Buat direktori (bersama induknya) di dalam akar."""
    target = safe_path(rel, root)
    target.mkdir(parents=True, exist_ok=True)
    return {"path": relative(target, root)}


def delete_entry(
    root: Path = STORAGE, rel: str = "", recursive: bool = False
) -> dict[str, Any]:
    """Hapus berkas atau direktori kosong di dalam akar.

    Direktori berisi hanya dihapus bila ``recursive=True`` dinyatakan eksplisit.
    Akar penyimpanan tidak pernah bisa dihapus.
    """
    base = ensure_root(root)
    target = safe_path(rel, base)
    if target == base:
        raise ValueError("akar penyimpanan tidak dapat dihapus")
    if target.is_dir():
        if not recursive and any(target.iterdir()):
            raise ValueError("direktori tidak kosong; gunakan recursive")
        shutil.rmtree(target) if recursive else target.rmdir()
    elif target.is_file() or target.is_symlink():
        target.unlink()
    else:
        raise ValueError("entri tidak ditemukan")
    return {"path": relative(target, base), "removed": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "AgentyOnlineStorage/1.0"

    def _send(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _fail(self, exc: Exception, code: int = 400) -> None:
        self._send(code, {"status": "GAGAL", "error": redact(str(exc))})

    def _static(self, name: str) -> None:
        path = SITE / name
        if not path.is_file():
            self._send(404, {"error": "tidak ditemukan", "path": name})
            return
        body = path.read_bytes()
        ctype = (
            "text/html; charset=utf-8" if name.endswith(".html")
            else "text/javascript; charset=utf-8" if name.endswith(".js")
            else "text/css; charset=utf-8"
        )
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            raise ValueError("Content-Length tidak valid")
        if length <= 0:
            return {}
        if length > MAX_BODY:
            raise ValueError("permintaan terlalu besar")
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ValueError("badan permintaan bukan JSON")
        if not isinstance(data, dict):
            raise ValueError("badan permintaan harus objek")
        return data

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        rel = unquote(query.get("path", [""])[0])
        try:
            if path == "/health":
                self._send(200, {
                    "status": "ok", "service": SERVICE,
                    "license": LICENSE, "owner": OWNER,
                })
            elif path in ("/", "/index.html"):
                self._static("index.html")
            elif path == "/app.js":
                self._static("app.js")
            elif path == "/styles.css":
                self._static("styles.css")
            elif path == "/api/list":
                self._send(200, {"path": rel, "entries": list_entries(STORAGE, rel)})
            elif path == "/api/download":
                data = read_file(STORAGE, rel)
                name = Path(rel).name.replace('"', "") or "download"
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.send_header(
                    "Content-Disposition", f'attachment; filename="{name}"'
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(data)
            elif path == "/capabilities":
                self._send(200, {
                    "service": SERVICE,
                    "root": relative(STORAGE, ROOT) or "storage/online",
                    "loopback_only": True,
                    "external_network": False,
                    "credentials_read": False,
                    "max_upload_bytes": MAX_UPLOAD,
                    "endpoints": [
                        "/health", "/", "/api/list", "/api/download", "/capabilities",
                    ],
                    "mutations": [
                        "POST /api/upload", "POST /api/mkdir", "POST /api/delete",
                    ],
                    "license": LICENSE, "owner": OWNER,
                })
            else:
                self._send(404, {"error": "tidak ditemukan", "path": path})
        except (ValueError, OSError) as exc:
            self._fail(exc)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/")
        try:
            body = self._body()
            if path == "/api/upload":
                rel = str(body.get("path", ""))
                encoded = str(body.get("content_base64", ""))
                try:
                    data = base64.b64decode(encoded, validate=True)
                except (binascii.Error, ValueError):
                    raise ValueError("content_base64 tidak valid")
                self._send(201, {"status": "OK", "file": write_file(STORAGE, rel, data)})
            elif path == "/api/mkdir":
                result = make_dir(STORAGE, str(body.get("path", "")))
                self._send(201, {"status": "OK", "directory": result})
            elif path == "/api/delete":
                result = delete_entry(
                    STORAGE,
                    str(body.get("path", "")),
                    recursive=bool(body.get("recursive", False)),
                )
                self._send(200, {"status": "OK", "deleted": result})
            else:
                self._send(404, {"error": "tidak ditemukan", "path": path})
        except (ValueError, OSError) as exc:
            self._fail(exc)

    def log_message(self, fmt: str, *args: Any) -> None:
        return  # nama berkas tidak ditulis ke log


def build_server(host: str, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Penyimpanan web lokal IT Agenty")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8789)
    args = parser.parse_args(argv)
    ensure_root()
    server = build_server(args.host, args.port)

    def stop(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
