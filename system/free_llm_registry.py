# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Katalog & registri penyedia free LLM API untuk supervisor IT Agenty.

Sumber data: ``config/free_llm_apis.json`` (topic GitHub ``free-llm-api``).
Layanan ini **hanya** membaca katalog, merangkum, memverifikasi, dan—atas
permintaan eksplisit—menguji keterjangkauan TCP host penyedia. Ia tidak
membaca kredensial, tidak mengirim kunci, tidak mengikuti tautan, tidak
menjalankan kode dari repositori pihak ketiga, dan tidak mengubah konfigurasi
provider mana pun. Semua provider berstatus tidak aktif sampai pemilik
mengisi kunci sendiri dan memberikan izin tertulis terpisah.
"""

from __future__ import annotations

import argparse
import json
import re
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CATALOG = ROOT / "config" / "free_llm_apis.json"
REPORT = ROOT / "system" / "reports" / "free_llm_probe.json"
LICENSE = "Tom05ivier-commits-1.0"
OWNER = "Tomi vier"
SERVICE = "free-llm-registry"

SECRET = re.compile(
    r"sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}"
    r"|ghp_[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9_-]{16,}"
)


def load_catalog() -> dict[str, Any]:
    """Baca katalog. Tidak menyentuh kredensial atau repositori klon."""
    with CATALOG.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("katalog bukan objek JSON")
    return data


def summary() -> dict[str, Any]:
    data = load_catalog()
    repos = data.get("repositori", [])
    providers = data.get("providers", [])
    return {
        "status": "ok",
        "service": SERVICE,
        "license": LICENSE,
        "owner": OWNER,
        "sumber": data.get("sumber"),
        "diambil": data.get("diambil"),
        "total_repo": len(repos),
        "total_provider": len(providers),
        "provider_aktif": sum(1 for p in providers if p.get("aktif") is True),
        "repo_risiko_kunci": sum(1 for r in repos if r.get("risiko_kunci")),
        "repo_dieksekusi": sum(1 for r in repos if r.get("eksekusi")),
        "kebijakan": data.get("kebijakan", {}),
    }


def verify() -> dict[str, Any]:
    """Periksa integritas katalog tanpa menghubungi jaringan."""
    issues: list[str] = []
    data = load_catalog()
    text = CATALOG.read_text(encoding="utf-8")
    found = SECRET.findall(text)
    if found:
        issues.append(f"katalog memuat {len(found)} pola kredensial")
    if data.get("license") != LICENSE or data.get("owner") != OWNER:
        issues.append("header lisensi/pemilik katalog tidak sesuai")
    repos = data.get("repositori", [])
    providers = data.get("providers", [])
    names = [r.get("nama") for r in repos]
    if len(names) != len(set(names)):
        issues.append("nama repositori duplikat")
    for r in repos:
        if not all(r.get(k) for k in ("nama", "url", "clone_url", "lisensi")):
            issues.append(f"repositori tidak lengkap: {r.get('nama')}")
        if r.get("eksekusi") is not False:
            issues.append(f"repositori bukan referensi-bebas: {r.get('nama')}")
    pids = [p.get("id") for p in providers]
    if len(pids) != len(set(pids)):
        issues.append("id provider duplikat")
    for p in providers:
        if not all(p.get(k) for k in ("id", "nama", "base_url", "auth_env", "docs")):
            issues.append(f"provider tidak lengkap: {p.get('id')}")
        if p.get("aktif") is not False or p.get("kunci") != "tidak_disimpan":
            issues.append(f"provider tidak dalam keadaan aman: {p.get('id')}")
        if not urlparse(p.get("base_url", "")).hostname:
            issues.append(f"base_url provider invalid: {p.get('id')}")
    if len(repos) != data.get("total_repo"):
        issues.append("total_repo tidak cocok dengan isi katalog")
    return {
        "status": "PASS" if not issues else "FAIL",
        "service": SERVICE,
        "repositori": len(repos),
        "provider": len(providers),
        "pola_kredensial": len(found),
        "masalah": issues,
    }


def probe(timeout: float = 2.0) -> dict[str, Any]:
    """Uji TCP host penyedia. Tidak mengirim byte apa pun, tanpa kredensial."""
    result: dict[str, Any] = {
        "status": "ok",
        "service": SERVICE,
        "mode": "tcp-connect-saja",
        "data_dikirim": False,
        "kredensial_dibaca": False,
        "timeout_detik": timeout,
        "hasil": [],
    }
    for p in load_catalog().get("providers", []):
        parsed = urlparse(p.get("base_url", ""))
        host = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        reachable = False
        error = None
        if host and "{account_id}" not in host:
            try:
                with socket.create_connection((host, port), timeout=timeout):
                    reachable = True
            except (OSError, ValueError) as exc:
                error = type(exc).__name__
        else:
            error = "host_bervariasi_per_akun"
        result["hasil"].append({
            "id": p.get("id"), "host": host, "port": port,
            "terjangkau": reachable, "galat": error,
            "aktif": p.get("aktif"), "auth_env": p.get("auth_env"),
        })
    result["terjangkau"] = sum(1 for r in result["hasil"] if r["terjangkau"])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return result


class Handler(BaseHTTPRequestHandler):
    server_version = "AgentyFreeLLM/1.0"

    def _send(self, code: int, payload: dict[str, Any] | list[Any]) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/health":
            self._send(200, {"status": "ok", "service": SERVICE,
                             "license": LICENSE, "owner": OWNER})
        elif path == "/":
            self._send(200, summary())
        elif path == "/summary":
            self._send(200, summary())
        elif path == "/verify":
            out = verify()
            self._send(200 if out["status"] == "PASS" else 500, out)
        elif path == "/catalog":
            self._send(200, load_catalog())
        elif path == "/providers":
            self._send(200, load_catalog().get("providers", []))
        elif path == "/repos":
            self._send(200, load_catalog().get("repositori", []))
        elif path == "/probe":
            # Probe jaringan hanya terjadi bila diminta eksplisit.
            if "confirm=1" not in urlparse(self.path).query:
                self._send(428, {"error": "tambahkan ?confirm=1 untuk probe jaringan"})
                return
            self._send(200, probe())
        else:
            self._send(404, {"error": "tidak ditemukan", "path": path})


def serve(port: int = 8788) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="summary",
                        choices=("summary", "catalog", "providers", "repos",
                                 "verify", "probe", "serve"))
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args()
    if args.command == "summary":
        out: Any = summary()
    elif args.command == "catalog":
        out = load_catalog()
    elif args.command == "providers":
        out = load_catalog().get("providers", [])
    elif args.command == "repos":
        out = load_catalog().get("repositori", [])
    elif args.command == "verify":
        out = verify()
    elif args.command == "probe":
        out = probe(args.timeout)
    else:
        serve(args.port)
        return 0
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out.get("status", "PASS") != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
