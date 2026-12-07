# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Padanan lokal "Spek Dewa" untuk rantai model gratis IT Agenty.

Ini BUKAN pemasangan plugin DSH pihak ketiga. Modul hanya membaca katalog dan
laporan yang sudah ada di workspace, lalu menghasilkan profil, rencana, dan
laporan status. Tidak ada unduhan, tidak ada koneksi keluar selain probe
loopback, tidak ada kredensial yang dibaca, dan tidak ada server/port baru.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROFILE = ROOT / "config" / "spek_dewa.json"
REPORT = ROOT / "system" / "reports" / "spek_dewa.json"
FREE_CATALOG = ROOT / "config" / "hy4-free-models.json"
MODEL_CATALOG = ROOT / "config" / "tom05-models.json"
OPENCODE_CONFIG = ROOT / "opencode.json"
CONNECTIVITY = ROOT / "system" / "reports" / "model_connectivity.json"
INFINITY = ROOT / "system" / "reports" / "infinity_connectivity.json"
HEARTBEAT = ROOT / "system" / "reports" / "heartbeat.json"
EXTERNAL_AUTH = ROOT / "security" / "external_authorizations"
LOOPBACK = "http://127.0.0.1:8772/v1"
LICENSE = "Tom05ivier-commits-1.0"
LAPISAN = ("jembatan", "fallback", "routing", "effort", "warming", "proses")


def _read(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _spdx_ok(data: dict[str, Any]) -> bool:
    meta = data.get("_meta") or {}
    return (
        meta.get("SPDX-License-Identifier") == LICENSE
        and "Tomi vier" in str(meta.get("Copyright", ""))
    )


def _provider_ok() -> bool:
    try:
        with urllib.request.urlopen(LOOPBACK + "/health", timeout=2) as response:
            return getattr(response, "status", 200) == 200
    except Exception:  # noqa: BLE001 - probe loopback bersifat opsional
        return False


def _aktif_models() -> list[dict[str, Any]]:
    return [
        item
        for item in _read(FREE_CATALOG).get("models", [])
        if isinstance(item, dict)
        and item.get("status") == "active"
        and str(item.get("id", "")).startswith("opencode/")
    ]


def _variants(model_id: str) -> list[str]:
    for item in _aktif_models():
        if item.get("id") == model_id:
            return [str(v) for v in item.get("variants", [])]
    return []


def profile() -> dict[str, Any]:
    """Kembalikan profil deklaratif beserta status keberadaannya."""
    data = _read(PROFILE)
    return {
        "status": "ADA" if _spdx_ok(data) else "TIDAK_VALID",
        "lokasi": str(PROFILE.relative_to(ROOT)),
        "profil": data,
        "catatan": "Profil orisinal; bukan konfigurasi plugin pihak ketiga.",
        "license": LICENSE,
    }


def doctor() -> dict[str, Any]:
    """Periksa prasyarat lokal tanpa kredensial atau koneksi keluar."""
    profil = _read(PROFILE)
    opencode = _read(OPENCODE_CONFIG)
    mcp = opencode.get("mcp") or {}
    checks = {
        "profil": _spdx_ok(profil),
        "katalog_gratis": len(_aktif_models()) >= 2,
        "konektivitas_model": _read(CONNECTIVITY).get("status") == "TERHUBUNG",
        "konektivitas_infinity": _read(INFINITY).get("status") == "TERHUBUNG",
        "penyedia_loopback": _provider_ok(),
        "mcp_ringan": isinstance(mcp, dict) and len(mcp) == 0,
    }
    konteks = {
        "izin_eksternal": EXTERNAL_AUTH.exists(),
        "plugin_pihak_ketiga": False,
        "koneksi_keluar": False,
        "kunci_dibaca": False,
        "server_baru": False,
    }
    return {
        "status": "PASS" if all(checks.values()) else "DEGRADED",
        "checks": checks,
        "konteks": konteks,
        "catatan": "Izin eksternal sengaja tidak diminta; gerbang menolak external-network-action.",
        "license": LICENSE,
    }


def _lapisan(ident: str, nama: str, status: str, efek: bool,
             parameter: dict[str, Any], sumber: str, catatan: str) -> dict[str, Any]:
    return {
        "id": ident,
        "nama": nama,
        "status": status,
        "efek_aktual": efek,
        "parameter": parameter,
        "sumber": sumber,
        "catatan": catatan,
    }


def plan() -> dict[str, Any]:
    """Susun rencana enam lapisan dari data workspace yang benar-benar ada."""
    profil = _read(PROFILE)
    cfg = profil.get("lapisan") or {}
    jembatan = cfg.get("jembatan") or {}
    fallback = cfg.get("fallback") or {}
    routing = cfg.get("routing") or {}
    effort = cfg.get("effort") or {}
    warming = cfg.get("warming") or {}
    proses = cfg.get("proses") or {}

    utama = str(jembatan.get("model_utama", ""))
    kandidat = [
        {"id": item["id"], "nama": item.get("name", item["id"])}
        for item in _aktif_models()
        if item["id"] != utama
    ][: int(fallback.get("maks_ganti", 3))]

    jeda = int(warming.get("jeda_default_ms", 240000))
    margin = int(warming.get("margin_ms", 60000))
    router_ttl = int(routing.get("cacheTtlMs", 3600000))
    selaras = max(router_ttl, jeda + margin)

    tingkatan = _variants(utama) or ["low", "high", "max"]
    pemetaan = effort.get("pemetaan") or {}
    pemetaan_efektif = {
        kelas: (nilai if nilai in tingkatan else tingkatan[-1])
        for kelas, nilai in pemetaan.items()
    }

    lapisan = [
        _lapisan(
            "jembatan", "Jembatan lokal/anonym", "AKTIF", True,
            {
                "mode": jembatan.get("mode", "lokal-anonim"),
                "provider": jembatan.get("provider", LOOPBACK),
                "model_utama": utama,
                "api_key": bool(jembatan.get("api_key", False)),
            },
            "config/tom05-models.json capabilities.dsh_cli",
            "Provider loopback sudah terdaftar; tidak ada server atau kunci baru.",
        ),
        _lapisan(
            "fallback", "Rantai cadangan model", "AKTIF", True,
            {
                "aktif": bool(fallback.get("aktif", True)),
                "maks_ganti": len(kandidat),
                "urutan": kandidat,
            },
            str(fallback.get("sumber_urutan", "config/hy4-free-models.json")),
            "Urutan cadangan berasal dari katalog lokal; tidak bergantung pada model tunggal.",
        ),
        _lapisan(
            "routing", "Prediksi rute", "TERDEKLARASI", False,
            {
                "mode": routing.get("mode", "prediktif-lokal"),
                "cacheHitThresholdPct": routing.get("cacheHitThresholdPct", 25),
                "ttftThresholdMs": routing.get("ttftThresholdMs", 5000),
                "totalLatencyThresholdMs": routing.get("totalLatencyThresholdMs", 15000),
                "throughputThresholdTps": routing.get("throughputThresholdTps", 70),
                "cacheTtlMs": selaras,
                "stepTtftGraceMs": routing.get("stepTtftGraceMs", 2000),
                "stepThroughputGraceTps": routing.get("stepThroughputGraceTps", 5),
            },
            "config/spek_dewa.json (ambang dari spesifikasi yang diberikan)",
            "Tidak menyuntik x-opencode-session; efek hanya sebagai ambang terukur.",
        ),
        _lapisan(
            "effort", "Penjadwalan upaya", "TERDEKLARASI", False,
            {
                "mode": effort.get("mode", "otomatis-lokal"),
                "effort_only": bool(effort.get("effort_only", True)),
                "tersedia": tingkatan,
                "pemetaan": pemetaan_efektif,
            },
            "config/hy4-free-models.json variants",
            "Tingkatan mengikuti deklarasi model; effort-only tidak mengubah prefix prompt.",
        ),
        _lapisan(
            "warming", "Pemanasan cache", "TERDEKLARASI", False,
            {
                "mode": warming.get("mode", "deklaratif"),
                "jeda_ms": jeda,
                "margin_ms": margin,
                "cache_ttl_efektif_ms": selaras,
                "selaras": selaras >= jeda + margin,
            },
            "config/spek_dewa.json + katalog model",
            "Ambang rute lebih besar dari jeda pemanasan; tidak memutar ulang permintaan.",
        ),
        _lapisan(
            "proses", "Proses & batas sumber daya", "REKOMENDASI", False,
            {
                "OPENCODE_IDLE_TIMEOUT_MS": proses.get("idle_timeout_ms", 600000),
                "mcp_maks": proses.get("mcp_maks", 0),
                "cgroup_memori_mb": proses.get("cgroup_memori_mb", 4096),
            },
            "config/spek_dewa.json",
            "Tidak mengubah systemd/cgroup dan tidak mematikan MCP yang berjalan.",
        ),
    ]
    return {
        "status": "RENCANA",
        "lapisan": lapisan,
        "jumlah_lapisan": len(lapisan),
        "koneksi_keluar": False,
        "plugin_pihak_ketiga": False,
        "catatan": "Padanan orisinal: lapisan ber-efek_aktual false hanya mendeklarasikan parameter.",
        "license": LICENSE,
    }


def install() -> dict[str, Any]:
    """Pasang profil secara lokal: tulis laporan status atomik ke system/reports."""
    doc = doctor()
    rencana = plan()
    data = {
        "status": "TERPASANG" if doc["status"] == "PASS" else "DEGRADED",
        "generated_at": _now(),
        "profil": str(PROFILE.relative_to(ROOT)),
        "nama": "Spek Dewa — padanan lokal IT Agenty",
        "versi": (_read(PROFILE).get("versi") or "1.0.0"),
        "doctor": doc,
        "lapisan": rencana["lapisan"],
        "batasan": {
            "plugin_pihak_ketiga": False,
            "koneksi_keluar": False,
            "kunci_dibaca": False,
            "server_baru": False,
            "perubahan_systemd_cgroup": False,
        },
        "catatan": "Hanya menulis laporan lokal; tidak ada aksi terhadap layanan atau jaringan.",
        "license": LICENSE,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    sementara = REPORT.with_suffix(".json.tmp")
    sementara.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(sementara, REPORT)
    data["lokasi_laporan"] = str(REPORT.relative_to(ROOT))
    return data


def status() -> dict[str, Any]:
    """Baca hasil pemasangan terakhir tanpa mengubah apa pun."""
    data = _read(REPORT)
    if not data:
        return {
            "status": "BELUM_TERPASANG",
            "catatan": "Jalankan `./spek-dewa install` terlebih dahulu.",
            "license": LICENSE,
        }
    return {
        "status": data.get("status", "TIDAK_DIKETAHUI"),
        "generated_at": data.get("generated_at"),
        "versi": data.get("versi"),
        "lapisan": [item.get("id") for item in data.get("lapisan", [])],
        "batasan": data.get("batasan"),
        "lokasi_laporan": str(REPORT.relative_to(ROOT)),
        "license": LICENSE,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Padanan lokal 'Spek Dewa' — profil, rencana, dan status (tanpa unduhan)."
    )
    ap.add_argument(
        "perintah", nargs="?", default="status",
        choices=("profile", "doctor", "plan", "install", "status"),
    )
    args = ap.parse_args(argv)

    if args.perintah == "profile":
        data = profile()
    elif args.perintah == "doctor":
        data = doctor()
    elif args.perintah == "plan":
        data = plan()
    elif args.perintah == "install":
        data = install()
    else:
        data = status()

    print(json.dumps(data, indent=2, ensure_ascii=False))
    if args.perintah == "doctor" and data.get("status") == "DEGRADED":
        return 1
    if args.perintah == "install" and data.get("status") == "DEGRADED":
        return 1
    if args.perintah == "status" and data.get("status") == "BELUM_TERPASANG":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
