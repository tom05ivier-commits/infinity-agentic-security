# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Konektor instansi OpenCode rekan (Termux/Android, Poxet/Linux).

Registripeer hanya berisi alamat, bukan kredensial. Probe bersifat read-only
dan tidak mengirim token. Relay chat memerlukan ``--authorize`` eksplisit dan
token dari environment; TTL dibatasi maksimal 300 detik. Token tidak pernah
dicetak, disimpan, atau dimasukkan ke chat/log.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CONFIG = ROOT / "config" / "opencode-peers.json"
AUDIT = ROOT / "security" / "reports" / "opencode_peers.jsonl"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
TOKEN_ENV = ("OPENCODE_PEER_TOKEN", "OPENCODE_SERVER_PASSWORD")
MAX_TTL = 300
MAX_MESSAGE = 4000

try:
    from security.privacy import redact  # noqa: E402
except Exception:  # pragma: no cover - fallback bila modul privasi tidak ada
    def redact(text: str) -> str:  # type: ignore[misc]
        return text


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load() -> dict[str, Any]:
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not isinstance(data.get("peers"), list):
        raise RuntimeError("Registri peer OpenCode tidak valid")
    return data


def save(data: dict[str, Any]) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    temp = CONFIG.with_name(f".{CONFIG.name}.{uuid.uuid4().hex[:8]}.tmp")
    temp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(temp, CONFIG)


def _peer(data: dict[str, Any], name: str) -> dict[str, Any]:
    for item in data["peers"]:
        if item.get("name") == name:
            return item
    raise ValueError(f"Peer tidak ditemukan: {name}")


def _tcp(host: str, port: int, timeout: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _http(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    timeout: int = 5,
) -> tuple[int | None, str]:
    headers = {"User-Agent": "tom05-opencode-peer/1"}
    body: bytes | None = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        raw = f"opencode:{token}".encode("utf-8")
        headers["Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read(8192).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(4096).decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001 - hasil probe dilaporkan, bukan dilempar
        return None, f"{type(exc).__name__}: {exc}"


def _audit(entry: dict[str, Any]) -> None:
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def cmd_list(args: argparse.Namespace) -> dict[str, Any]:
    data = load()
    return {
        "status": "OK",
        "jumlah": len(data["peers"]),
        "peer": data["peers"],
        "catatan": "Tidak ada kredensial dalam registri.",
    }


def cmd_add(args: argparse.Namespace) -> dict[str, Any]:
    if not NAME_RE.match(args.name):
        raise ValueError("Nama peer harus huruf kecil/angka, 1-32 karakter")
    if not 1 <= args.port <= 65535:
        raise ValueError("Port harus 1-65535")
    parsed = urllib.parse.urlsplit(args.host)
    if parsed.scheme or parsed.username or "@" in args.host:
        raise ValueError("Host tidak boleh memuat skema atau userinfo/kredensial")
    data = load()
    entry = {
        "name": args.name,
        "kind": args.kind,
        "host": args.host,
        "port": args.port,
        "url": f"http://{args.host}:{args.port}",
        "health": args.health,
        "status": "terdaftar",
        "catatan": args.note or "Didaftarkan lewat opencode_peer.py add.",
    }
    replaced = any(item.get("name") == args.name for item in data["peers"])
    data["peers"] = [item for item in data["peers"] if item.get("name") != args.name]
    data["peers"].append(entry)
    save(data)
    return {"status": "OK", "aksi": "diperbarui" if replaced else "ditambah", "peer": entry}


def cmd_remove(args: argparse.Namespace) -> dict[str, Any]:
    data = load()
    _peer(data, args.name)
    data["peers"] = [item for item in data["peers"] if item.get("name") != args.name]
    save(data)
    return {"status": "OK", "aksi": "dihapus", "nama": args.name}


def cmd_probe(args: argparse.Namespace) -> dict[str, Any]:
    data = load()
    defaults = data.get("defaults", {})
    selected = [args.name] if args.name else [item["name"] for item in data["peers"]]
    results: dict[str, Any] = {}
    for name in selected:
        item = _peer(data, name)
        host = str(item["host"])
        port = int(item["port"])
        timeout = int(defaults.get("timeout_seconds", 5))
        tcp_ok = _tcp(host, port, timeout)
        url = str(item.get("url") or f"http://{host}:{port}")
        code, _ = _http(url + str(item.get("health") or defaults.get("health", "/")),
                        timeout=timeout)
        # 401/403 berarti server hidup tetapi memerlukan autentikasi; probe
        # sengaja tidak mengirim token apa pun.
        auth_required = code in (401, 403)
        reachable = tcp_ok and (code is not None)
        results[name] = {
            "host": host,
            "port": port,
            "tcp": tcp_ok,
            "http": code,
            "terhubung": reachable,
            "auth_diperlukan": auth_required,
        }
    connected = [name for name, value in results.items() if value["terhubung"]]
    return {
        "status": "OK",
        "terhubung": connected,
        "peer": results,
        "catatan": "Probe tanpa kredensial; 401/403 ditandai auth_diperlukan.",
    }


def cmd_relay(args: argparse.Namespace) -> dict[str, Any]:
    message = str(args.message).strip()
    if not message or len(message) > MAX_MESSAGE:
        raise ValueError(f"Pesan kosong atau terlalu panjang (maks. {MAX_MESSAGE})")
    if args.ttl < 1 or args.ttl > MAX_TTL:
        raise ValueError(f"TTL maksimal {MAX_TTL} detik")
    if not args.authorize:
        return {
            "status": "DILEWATI",
            "reason": "relay ke peer butuh --authorize eksplisit",
            "peer": args.name,
        }
    # bila dipanggil sebagai responder chat, pengiriman otomatis hanya aktif
    # setelah pemilik menetapkan AGENTY_PEER_RELAY=1 secara eksplisit.
    if os.environ.get("AGENTY_CHAT_TASK") and os.environ.get("AGENTY_PEER_RELAY") != "1":
        return {
            "status": "DILEWATI",
            "reason": "relai otomatis dinonaktifkan (AGENTY_PEER_RELAY=1)",
            "peer": args.name,
        }
    data = load()
    item = _peer(data, args.name)
    token_source = next((key for key in TOKEN_ENV if os.environ.get(key)), "")
    if not token_source:
        return {
            "status": "DILEWATI",
            "reason": "token tidak tersedia di environment",
            "peer": args.name,
        }
    token = os.environ[token_source]
    base = str(item.get("url") or f"http://{item['host']}:{item['port']}").rstrip("/")
    timeout = args.ttl
    code, raw = _http(base + "/session", method="POST", payload={}, token=token,
                      timeout=timeout)
    session_id = ""
    if code and 200 <= code < 300:
        try:
            session_id = str(json.loads(raw).get("id", ""))
        except (json.JSONDecodeError, AttributeError):
            session_id = ""
    if not session_id:
        outcome = {"status": "GAGAL", "peer": args.name, "http": code,
                   "detail": redact(raw)[:500]}
        _audit({"waktu": _now(), "aksi": "relay", "peer": args.name,
                "status": outcome["status"], "http": code,
                "token_sumber": token_source, "ttl": args.ttl})
        return outcome
    code, raw = _http(
        f"{base}/session/{urllib.parse.quote(session_id)}/message",
        method="POST",
        payload={"parts": [{"type": "text", "text": message}]},
        token=token,
        timeout=timeout,
    )
    outcome = {
        "status": "TERKIRIM" if code and 200 <= code < 300 else "GAGAL",
        "peer": args.name,
        "http": code,
        "pesan_karakter": len(message),
        "detail": redact(raw)[:500],
    }
    _audit({"waktu": _now(), "aksi": "relay", "peer": args.name,
            "status": outcome["status"], "http": code,
            "token_sumber": token_source, "ttl": args.ttl})
    return outcome


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Konektor peer OpenCode tom05")
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="Tampilkan registri peer (tanpa kredensial)")
    listing.set_defaults(func=cmd_list)

    add = sub.add_parser("add", help="Daftarkan/perbarui peer")
    add.add_argument("name")
    add.add_argument("host")
    add.add_argument("port", type=int)
    add.add_argument("--kind", default="linux")
    add.add_argument("--health", default="/")
    add.add_argument("--note", default="")
    add.set_defaults(func=cmd_add)

    remove = sub.add_parser("remove", help="Hapus peer")
    remove.add_argument("name")
    remove.set_defaults(func=cmd_remove)

    probe = sub.add_parser("probe", help="Cek keterhubungan peer (read-only)")
    probe.add_argument("name", nargs="?")
    probe.set_defaults(func=cmd_probe)

    for label in ("relay", "chat"):
        relay = sub.add_parser(label, help="Kirim pesan ke peer (butuh --authorize)")
        relay.add_argument("name")
        relay.add_argument("message")
        relay.add_argument("--authorize", action="store_true")
        relay.add_argument("--ttl", type=int, default=MAX_TTL)
        relay.set_defaults(func=cmd_relay)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except (ValueError, OSError, RuntimeError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "GAGAL", "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
