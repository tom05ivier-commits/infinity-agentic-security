# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""CLI DeepSeek lokal, gratis, berbasis provider tom05.

Tidak memakai DeepSeek API Key, tidak membuka koneksi keluar, dan tidak
mengirim data. Permintaan diteruskan ke provider loopback 127.0.0.1:8772
dengan model ``opencode/deepseek-v4.1-flash-free`` (alias/proxy pihak ketiga).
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


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _safe(text: str) -> str:
    from security.privacy import redact

    return redact(text)


def doctor() -> dict[str, Any]:
    """Periksa katalog, deklarasi, parity, dan provider lokal."""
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
        "model": MODEL,
        "provider": PROVIDER,
        "checks": checks,
        "api_key_dibutuhkan": False,
        "koneksi_keluar": False,
        "catatan": "Alias/proxy pihak ketiga; bukan model terlatih baru tom05.",
        "license": "Tom05ivier-commits-1.0",
    }


def _free(entry: dict[str, Any]) -> bool:
    return bool(entry.get("ctl")) and entry.get("declared_only") is True


def models() -> dict[str, Any]:
    ids: list[str] = []
    for path in (CATALOG, FREE_CATALOG, PROVIDER_CATALOG):
        for item in _read(path).get("models", []):
            mid = str(item.get("id", ""))
            if "deepseek" in mid.lower() and mid not in ids:
                ids.append(mid)
    return {"model": ids, "default": MODEL, "jumlah": len(ids)}


def capabilities() -> dict[str, Any]:
    caps = _read(CATALOG).get("capabilities", {})
    return {
        "deepseek": caps.get("deepseek", {}),
        "pemetaan": next(
            (
                item
                for item in caps.get("model_capabilities", {}).get("model", [])
                if item.get("id") == MODEL
            ),
            {},
        ),
        "alias": "tom05/tom05-flash-free",
        "bukan_model_baru": True,
    }


def parity() -> dict[str, Any]:
    from system.model_parity import check_declared

    return check_declared(MODEL)


def chat(prompt: str, model: str = MODEL) -> dict[str, Any]:
    """Kirim prompt ke provider loopback; keluaran disaring, tanpa kredensial."""
    text = (prompt or "").strip()
    if not text:
        return {"status": "GAGAL", "alasan": "prompt kosong"}
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": text}]},
        ensure_ascii=False,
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
        return {"status": "GAGAL", "alasan": type(exc).__name__, "provider": PROVIDER}
    choices = payload.get("choices") or [{}]
    content = (choices[0].get("message") or {}).get("content", "")
    return {
        "status": "OK",
        "model": model,
        "jawaban": _safe(str(content)),
        "catatan": "Disaring lewat security.privacy.redact; tidak ada kunci yang dibaca.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CLI DeepSeek lokal (gratis, tanpa API key)")
    ap.add_argument("perintah", nargs="?", default="doctor",
                    choices=("doctor", "models", "capabilities", "parity", "chat"))
    ap.add_argument("prompt", nargs="*", help="prompt untuk perintah chat")
    args = ap.parse_args(argv)

    if args.perintah == "doctor":
        data = doctor()
    elif args.perintah == "models":
        data = models()
    elif args.perintah == "capabilities":
        data = capabilities()
    elif args.perintah == "parity":
        data = parity()
    else:
        user_input = " ".join(args.prompt).strip()
        if not user_input:
            user_input = sys.stdin.read().strip()
        data = chat(user_input)

    print(json.dumps(data, indent=2, ensure_ascii=False))
    status = data.get("status")
    if status in ("BEDA", "GAGAL"):
        return 1
    if status == "DEGRADED" and args.perintah == "doctor":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
