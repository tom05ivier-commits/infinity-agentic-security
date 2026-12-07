# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
#  Diagnostik Copilot CLI; memastikan konfigurasi model hy4 sudah dilepas.

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = Path("/root/.copilot/providers.json")
SETTINGS = Path("/root/.copilot/settings.json")
INSTRUCTIONS = ROOT / ".github" / "copilot-instructions.md"
HY4_MODEL = "opencode-hy4/hy4-flash-free"
# Metadata native Copilot CLI (versi & model) dibaca dari berkas lokal.
# Memanggil `copilot version` / `copilot config model` memicu update-check
# jaringan yang lambat (~5-9 detik) dan dapat melewati timeout saat beban tes.
NATIVE_VERSION_GLOB = (
    "/usr/local/lib/nodejs/*/lib/node_modules/@github/copilot/"
    "node_modules/@github/copilot-linux-*/package.json"
)


def _local_cli_version() -> str:
    """Versi CLI dari metadata paket native lokal (cepat, tanpa jaringan)."""
    try:
        packages = sorted(Path("/").glob(NATIVE_VERSION_GLOB.lstrip("/")))
        for package in packages:
            version = json.loads(package.read_text(encoding="utf-8")).get("version")
            if version:
                return f"GitHub Copilot CLI {version}"
    except (OSError, json.JSONDecodeError):
        pass
    return ""


def _cli_version() -> str:
    """Versi CLI: sumber lokal dulu, fallback ke biner dengan timeout pendek."""
    version = _local_cli_version()
    if version:
        return version
    if not shutil.which("copilot"):
        return ""
    try:
        completed = subprocess.run(
            ["copilot", "version"], capture_output=True, text=True, timeout=5
        )
    except (subprocess.SubprocessError, OSError):
        return ""
    lines = (completed.stdout or completed.stderr).strip().splitlines()
    return lines[0] if lines else ""


def _cli_help() -> str:
    """Model terkonfigurasi: settings.json lokal dulu, fallback ke CLI."""
    try:
        model = json.loads(SETTINGS.read_text(encoding="utf-8")).get("model")
        if model:
            return str(model).strip()
    except (OSError, json.JSONDecodeError):
        pass
    if not shutil.which("copilot"):
        return ""
    try:
        completed = subprocess.run(
            ["copilot", "config", "model"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (subprocess.SubprocessError, OSError):
        return ""
    return completed.stdout.strip()


def diagnose(smoke: bool = False) -> dict[str, Any]:
    """Kumpulkan status semua komponen Copilot CLI."""
    checks: dict[str, Any] = {}

    checks["cli_version"] = _cli_version()
    checks["cli_available"] = bool(checks["cli_version"])

    checks["configured_model"] = _cli_help()
    checks["model_ok"] = HY4_MODEL not in checks["configured_model"]

    checks["custom_provider_absent"] = True
    if PROVIDERS.exists():
        try:
            data = json.loads(PROVIDERS.read_text(encoding="utf-8"))
            checks["custom_provider_absent"] = not (
                any(p.get("name") == "opencode-hy4" for p in data.get("providers", []))
                or any(
                    m.get("id") == "hy4-flash-free"
                    and m.get("provider") == "opencode-hy4"
                    for m in data.get("models", [])
                )
            )
        except json.JSONDecodeError:
            checks["custom_provider_absent"] = False

    checks["instructions_ok"] = (
        INSTRUCTIONS.exists()
        and "Tom05ivier-commits-1.0" in INSTRUCTIONS.read_text(encoding="utf-8")
    )
    if smoke:
        try:
            result = subprocess.run(
                [str(ROOT / "run_copilot.sh"), "-p", "Balas hanya: OK"],
                capture_output=True,
                text=True,
                timeout=180,
                cwd=str(ROOT),
            )
            combined = result.stdout + result.stderr
            checks["smoke_ok"] = result.returncode == 0 and "OK" in combined
            checks["smoke_exit"] = result.returncode
        except subprocess.SubprocessError as exc:
            checks["smoke_ok"] = False
            checks["smoke_exit"] = str(exc)

    core = ("cli_available", "model_ok", "custom_provider_absent", "instructions_ok")
    checks["status"] = "OK" if all(checks.get(key) for key in core) else "DEGRADED"
    if smoke:
        checks["status"] = "OK" if checks["status"] == "OK" and checks.get("smoke_ok") else "DEGRADED"
    return checks


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Doctor Copilot CLI")
    parser.add_argument("--smoke", action="store_true", help="jalankan prompt uji")
    args = parser.parse_args()
    print(json.dumps(diagnose(args.smoke), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
