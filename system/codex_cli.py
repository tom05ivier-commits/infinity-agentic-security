# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""CLI Codex lokal, gratis, berbasis provider tom05.

Padanan orisinal IT Agenty untuk alur kerja CLI Codex. Tidak memasang paket
pihak ketiga, tidak memakai ``CODEX_API_KEY`` / ``OPENAI_API_KEY``, tidak
membuka koneksi keluar, dan tidak mengirim data. Permintaan hanya diteruskan
ke provider loopback ``127.0.0.1:8772`` dengan model
``opencode/gpt-5.3-codex`` (alias/proxy pihak ketiga yang sudah terdaftar).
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
MODEL = "opencode/gpt-5.3-codex"
CATALOG = ROOT / "config" / "tom05-models.json"
PROVIDER_CATALOG = ROOT / "config" / "tom05-provider-models.json"
RUNTIME_CONFIG = Path("/root/.config/opencode/opencode.json")


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _safe(text: str) -> str:
    from security.privacy import redact

    return redact(text)


def _free(cost_entry: dict[str, Any] | list[Any] | None) -> bool:
    """Biaya input/output/cache harus nol."""
    cost = cost_entry[0] if isinstance(cost_entry, list) and cost_entry else cost_entry or {}
    cache = cost.get("cache") or {}
    return (
        all(cost.get(k, 0) == 0 for k in ("input", "output"))
        and all(cache.get(k, 0) == 0 for k in ("read", "write"))
    )


def declared() -> dict[str, Any]:
    """Periksa deklarasi Codex lintas katalog dan konfigurasi (read-only).

    Tidak menambah model baru: ``opencode/gpt-5.3-codex`` sudah terdaftar
    sebagai alias/proxy di katalog provider dan runtime OpenCode.
    """
    caps = _read(CATALOG).get("capabilities", {}).get("model_capabilities", {}).get("model", [])
    local = next((m for m in caps if m.get("id") == MODEL), {})
    proxied = next(
        (m for m in _read(PROVIDER_CATALOG).get("models", []) if m.get("id") == MODEL), {}
    )
    sections = _read(RUNTIME_CONFIG).get("providers", {})
    runtime: dict[str, Any] = {}
    for section in sections.values():
        if not isinstance(section, dict):
            continue
        models = section.get("models") or {}
        for key, value in models.items() if isinstance(models, dict) else ():
            if key == MODEL or (isinstance(value, dict) and value.get("modelID") == MODEL):
                runtime = value if isinstance(value, dict) else {}
                break
        if runtime:
            break

    from system.model_parity import check

    checks = {
        "deklarasi_lokal": (
            local.get("proxied") is True
            and local.get("gratis") is True
            and local.get("ctl") == 100_000_000
        ),
        "proxied": (
            proxied.get("proxied") is True
            and proxied.get("declared_only") is True
            and proxied.get("ctl") == 100_000_000
        ),
        "runtime_gratis": _free(runtime.get("cost")),
        "runtime_ctl": (runtime.get("limit") or {}).get("context") == 100_000_000,
        "alias_parity": check()["status"] == "SAMA",
    }
    return {
        "status": "SAMA" if all(checks.values()) else "BEDA",
        "model": MODEL,
        "mode": "deklarasi-codex",
        "checks": checks,
        "catatan": "Alias/proxy pihak ketiga; bukan model terlatih baru tom05.",
        "license": "Tom05ivier-commits-1.0",
    }


def parity() -> dict[str, Any]:
    return declared()


def doctor() -> dict[str, Any]:
    """Periksa deklarasi, provider lokal, dan jaminan tanpa kredensial."""
    deklarasi = declared()
    try:
        with urllib.request.urlopen(PROVIDER + "/health", timeout=2) as response:
            provider_ok = getattr(response, "status", 200) == 200
    except Exception:  # noqa: BLE001
        provider_ok = False
    checks = {
        "deklarasi": deklarasi["status"] == "SAMA",
        "provider_lokal": provider_ok,
        "tanpa_kredensial": not any(
            key in __import__("os").environ
            for key in ("CODEX_API_KEY", "OPENAI_API_KEY")
        ),
    }
    return {
        "status": "PASS" if all(checks.values()) else "DEGRADED",
        "model": MODEL,
        "provider": PROVIDER,
        "checks": checks,
        "deklarasi": deklarasi,
        "api_key_dibutuhkan": False,
        "koneksi_keluar": False,
        "catatan": "Alias/proxy pihak ketiga; bukan model terlatih baru tom05.",
        "license": "Tom05ivier-commits-1.0",
    }


def models() -> dict[str, Any]:
    ids: list[str] = []
    sources = (
        _read(PROVIDER_CATALOG).get("models", []),
        _read(CATALOG).get("capabilities", {}).get("model_capabilities", {}).get("model", []),
    )
    for source in sources:
        for item in source:
            mid = str(item.get("id", ""))
            if "codex" in mid.lower() and mid not in ids:
                ids.append(mid)
    for section in _read(RUNTIME_CONFIG).get("providers", {}).values():
        if isinstance(section, dict) and isinstance(section.get("models"), dict):
            for mid in section["models"]:
                if "codex" in mid.lower() and mid not in ids:
                    ids.append(mid)
    return {"model": ids, "default": MODEL, "jumlah": len(ids)}


def capabilities() -> dict[str, Any]:
    caps = _read(CATALOG).get("capabilities", {})
    return {
        "codex": caps.get("codex", {}),
        "codex_cli": caps.get("codex_cli", {}),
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
    ap = argparse.ArgumentParser(description="CLI Codex lokal (gratis, tanpa API key)")
    ap.add_argument(
        "perintah", nargs="?", default="doctor",
        choices=("doctor", "models", "capabilities", "parity", "chat"),
    )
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
