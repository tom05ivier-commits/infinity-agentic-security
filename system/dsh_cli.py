# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Harness DeepSeek lokal (padanan DSH) untuk model gratis OpenCode.

Ini adalah padanan orisinal IT Agenty, bukan klien resmi DeepSeek Harness dan
bukan pemasangan plugin pihak ketiga. Tidak ada API key, tidak ada koneksi
keluar, tidak ada server/port baru, dan tidak ada kredensial yang dibaca.
Permintaan hanya dikirim ke provider loopback ``127.0.0.1:8772/v1`` dengan
model ``opencode/deepseek-v4.1-flash-free`` (alias/proxy pihak ketiga).
Konteks percakapan hanya disimpan di memori untuk satu proses, lalu dibuang.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROVIDER = "http://127.0.0.1:8772/v1"
MODEL = "opencode/deepseek-v4.1-flash-free"
CATALOG = ROOT / "config" / "tom05-models.json"
FREE_CATALOG = ROOT / "config" / "hy4-free-models.json"
PROVIDER_CATALOG = ROOT / "config" / "tom05-provider-models.json"

MAX_TURNS = 8
MAX_PROMPT = 4000

# Plugin komunitas nyata yang menjadi referensi panduan. Tidak dipasang,
# tidak dijalankan, dan tidak diunduh oleh modul ini.
PLUGIN_REFERENSI = {
    "nama": "dsh-opencode-connect",
    "versi": "0.1.0",
    "lisensi": "MIT",
    "sumber": "https://github.com/sanser9/dsh-opencode-connect",
    "status": "REFERENSI_SAJA_TIDAK_DIPASANG",
}


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _safe(text: str) -> str:
    from security.privacy import redact

    return redact(text)


def _free(entry: dict[str, Any]) -> bool:
    return bool(entry.get("ctl")) and entry.get("declared_only") is True


def doctor() -> dict[str, Any]:
    """Periksa deklarasi, parity, dan provider lokal tanpa kredensial."""
    from system.model_parity import check_declared

    local = next(
        (m for m in _read(CATALOG).get("models", []) if m.get("id") == MODEL), {}
    )
    free = next(
        (m for m in _read(FREE_CATALOG).get("models", []) if m.get("id") == MODEL), {}
    )
    proxied = any(
        m.get("id") == MODEL for m in _read(PROVIDER_CATALOG).get("models", [])
    )
    parity = check_declared(MODEL)
    try:
        with urllib.request.urlopen(PROVIDER + "/health", timeout=2) as response:
            provider_ok = getattr(response, "status", 200) == 200
    except Exception:  # noqa: BLE001
        provider_ok = False
    checks = {
        "katalog": bool(local) and local.get("status") == "active",
        "gratis": free.get("status") == "active" and _free(local),
        "proxied": proxied,
        "parity": parity["status"] == "SAMA",
        "provider_lokal": provider_ok,
    }
    return {
        "status": "PASS" if all(checks.values()) else "DEGRADED",
        "harness": "./dsh",
        "model": MODEL,
        "provider": PROVIDER,
        "checks": checks,
        "api_key_dibutuhkan": False,
        "koneksi_keluar": False,
        "server_baru": False,
        "kredensial_dibaca": False,
        "plugin_pihak_ketiga": PLUGIN_REFERENSI,
        "catatan": "Alias/proxy pihak ketiga; bukan model terlatih baru tom05.",
        "license": "Tom05ivier-commits-1.0",
    }


def models() -> dict[str, Any]:
    """Daftar model gratis yang dikenal, dengan label gaya DSH ``· Free``."""
    hasil: list[dict[str, Any]] = []
    for item in _read(FREE_CATALOG).get("models", []):
        mid = str(item.get("id", ""))
        if not mid or item.get("status") != "active":
            continue
        nama = str(item.get("name", mid))
        hasil.append({
            "id": mid,
            "nama": nama,
            "label": f"{nama} · Free",
            "variants": list(item.get("variants", [])),
        })
    ids = {item["id"] for item in hasil}
    if MODEL not in ids:
        hasil.insert(0, {"id": MODEL, "nama": "DeepSeek V4.1 Flash Free",
                         "label": "DeepSeek V4.1 Flash Free · Free", "variants": []})
    return {
        "model": hasil,
        "default": MODEL,
        "jumlah": len(hasil),
        "sumber": "config/hy4-free-models.json (katalog gratis yang sudah ada)",
        "catatan": "Tidak menambah model baru; nama adalah alias/proxy pihak ketiga.",
    }


def bridge() -> dict[str, Any]:
    """Laporan deklaratif alur harness → provider lokal → model gratis."""
    return {
        "status": "DEKLARATIF",
        "alur": [
            "./dsh (harness lokal)",
            "provider loopback 127.0.0.1:8772/v1",
            f"model gratis {MODEL}",
            "respons JSON dari provider lokal",
            "keluaran disaring security.privacy.redact",
        ],
        "provider": PROVIDER,
        "model": MODEL,
        "shim": {
            "status": "TIDAK_DIJALANKAN",
            "alasan": "Tidak membuka server/port baru; provider loopback sudah terdaftar.",
        },
        "server_baru": False,
        "koneksi_keluar": False,
        "kredensial_dibaca": False,
        "integrasi_resmi": False,
        "plugin_pihak_ketiga": PLUGIN_REFERENSI,
        "catatan": "Ketebalan gratis OpenCode dapat berubah; ini bukan jaminan upstream.",
        "license": "Tom05ivier-commits-1.0",
    }


def capabilities() -> dict[str, Any]:
    caps = _read(CATALOG).get("capabilities", {})
    return {
        "dsh": caps.get("dsh_cli", {}),
        "sumber": caps.get("deepseek", {}),
        "alias": "tom05/tom05-flash-free",
        "bukan_model_baru": True,
    }


def parity() -> dict[str, Any]:
    from system.model_parity import check_declared

    return check_declared(MODEL)


class Harness:
    """Sesi percakapan multi-giliran di memori, tanpa penyimpanan ke disk."""

    def __init__(self, model: str = MODEL, max_turns: int = MAX_TURNS) -> None:
        self.model = model
        self.max_turns = max(1, int(max_turns))
        self.messages: list[dict[str, str]] = []
        self.giliran = 0

    def turn(self, prompt: str) -> dict[str, Any]:
        text = (prompt or "").strip()
        if not text:
            return {"status": "GAGAL", "alasan": "prompt kosong"}
        if len(text) > MAX_PROMPT:
            return {"status": "GAGAL", "alasan": "prompt terlalu panjang"}
        self.messages.append({"role": "user", "content": text})
        body = json.dumps(
            {"model": self.model, "messages": self.messages}, ensure_ascii=False
        ).encode("utf-8")
        request = urllib.request.Request(
            PROVIDER + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            self.messages.pop()
            return {
                "status": "GAGAL",
                "alasan": type(exc).__name__,
                "provider": PROVIDER,
            }
        choices = payload.get("choices") or [{}]
        content = _safe(str((choices[0].get("message") or {}).get("content", "")))
        self.messages.append({"role": "assistant", "content": content})
        self.giliran += 1
        if self.giliran > self.max_turns:
            self.messages = self.messages[-2 * self.max_turns :]
        return {
            "status": "OK",
            "model": self.model,
            "giliran": self.giliran,
            "jawaban": content,
            "panjang_konteks": len(self.messages),
            "catatan": "Konteks hanya di memori; keluaran disaring security.privacy.redact.",
        }


def chat(prompt: str, model: str = MODEL) -> dict[str, Any]:
    """Satu giliran harness (sesi baru dibuat untuk setiap panggilan)."""
    return Harness(model=model).turn(prompt)


def session(prompts: list[str]) -> dict[str, Any]:
    """Jalankan beberapa giliran dalam satu sesi memori."""
    bersih = [str(p).strip() for p in prompts if str(p).strip()]
    if not bersih:
        return {"status": "GAGAL", "alasan": "daftar prompt kosong"}
    harness = Harness()
    hasil = [harness.turn(p) for p in bersih]
    gagal = [item for item in hasil if item["status"] != "OK"]
    return {
        "status": "GAGAL" if gagal else "OK",
        "giliran": harness.giliran,
        "jumlah": len(bersih),
        "hasil": hasil,
        "catatan": "Sesi tidak disimpan ke disk dan tidak memakai kredensial.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Harness DeepSeek lokal (gratis, tanpa API key, tanpa server baru)"
    )
    ap.add_argument(
        "perintah", nargs="?", default="doctor",
        choices=("doctor", "models", "bridge", "capabilities", "parity", "chat", "session"),
    )
    ap.add_argument("prompt", nargs="*", help="prompt untuk chat atau session")
    args = ap.parse_args(argv)

    if args.perintah == "doctor":
        data = doctor()
    elif args.perintah == "models":
        data = models()
    elif args.perintah == "bridge":
        data = bridge()
    elif args.perintah == "capabilities":
        data = capabilities()
    elif args.perintah == "parity":
        data = parity()
    elif args.perintah == "chat":
        teks = " ".join(args.prompt).strip() or sys.stdin.read().strip()
        data = chat(teks)
    else:
        prompts = [p for p in args.prompt if p.strip()]
        if not prompts:
            prompts = [line.strip() for line in sys.stdin if line.strip()]
        data = session(prompts)

    print(json.dumps(data, indent=2, ensure_ascii=False))
    status = data.get("status")
    if status in ("BEDA", "GAGAL"):
        return 1
    if status == "DEGRADED" and args.perintah == "doctor":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
