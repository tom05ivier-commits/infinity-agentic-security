# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
"""Verifikator surat tanda tangan IT Agenty — read-only, tanpa penandatanganan.

Alat ini hanya memeriksa berkas. Ia tidak mengisi kolom, tidak menempelkan
tanda tangan, tidak mengubah berkas, dan tidak membaca kredensial. Keluaran
berupa status boolean dan daftar alasan; nilai tanda tangan/kredensial tidak
pernah ditampilkan.

Aturan yang ditegakkan:
  * Tanda tangan Tom05 terpisah dan tidak setara dengan tanda tangan pemilik.
  * Berkas berstatus DRAF/BELUM BERLAKU atau masih memuat placeholder tidak sah.
  * Penanda rusak, tanggal bertentangan, atau berlaku setelah 31-12-2027 ditolak.
  * Kredensial yang terdeteksi membuat berkas ditolak (hitungannya saja).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security.privacy import has_signature, scan_secrets  # noqa: E402

LETTERS: dict[str, str] = {
    "induk": "surat-kuasa-tandatangan.md",
    "izin-keamanan": "surat-izin-keamanan.md",
    "tom05-bersih": "surat-larangan-klon-tom05ivier-commits.siap-tanda-tangan.md",
    "tom05-draf": "DRAF-surat-kuasa-tandatangan-tom05.md",
    "operator-hy4": "surat-tandatangan-operator-hy4-flash-free.siap-tanda-tangan.md",
    "manajer-hy4": "surat-tandatangan-manajer-hy4.siap-tanda-tangan.md",
}
DEFAULT_LETTER = LETTERS["tom05-bersih"]
MAX_YEAR = 2027
PLACEHOLDER_RE = re.compile(r"\[(?:DIISI|TANGGAL|PENANDA|NAMA|KONTAK|JABATAN|1)\b")
RAW_MARKER_RE = re.compile(r"\(__[A-Za-z0-9_]+")
BALANCED_MARKER_RE = re.compile(r"\(__[A-Za-z0-9_]+\)")
DATE_RE = re.compile(r"\b\d{2}-\d{2}-20\d{2}\b")
FUTURE_YEAR_RE = re.compile(r"\b20(?:2[8-9]|[3-9]\d)\b")
FORBIDDEN_FIELD_RE = re.compile(
    r"Mekanisme tanda tangan|Penanda Tom05|Penerima kuasa", re.IGNORECASE
)


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def verify_file(path: Path) -> dict[str, Any]:
    """Periksa satu berkas tanpa menulis apa pun."""
    path = Path(path)
    if not path.is_file():
        return {
            "status": "OK",
            "path": _relative(path),
            "verdict": "TIDAK_ADA",
            "signature_present": False,
            "checks": {"file_exists": False},
            "reasons": ["berkas tidak ditemukan"],
            "note": "Verifikasi read-only; tidak ada tanda tangan yang dibuat.",
        }

    text = path.read_text(encoding="utf-8", errors="replace")
    head = "\n".join(text.splitlines()[:10])
    draft_banner = "BELUM BERLAKU" in text or "STATUS: DRAF" in text
    placeholders = bool(PLACEHOLDER_RE.search(text))
    malformed = len(RAW_MARKER_RE.findall(text)) != len(BALANCED_MARKER_RE.findall(text))
    # Hanya tanda tangan resmi pemilik yang dilarang di kolom penerima.
    # Penanda peran `(__hy4__)` memang dipakai penerima, jadi tidak termasuk.
    forbidden = any(
        FORBIDDEN_FIELD_RE.search(line)
        and ("(__signature__)" in line or "(__signature__)" in line)
        for line in text.splitlines()
    )
    dates = set(DATE_RE.findall(text))
    dates_consistent = len(dates) <= 1
    future = any(int(year) > MAX_YEAR for year in FUTURE_YEAR_RE.findall(text))
    secret_counts = scan_secrets(text)
    secrets_total = sum(int(value) for value in secret_counts.values())

    checks = {
        "file_exists": True,
        "spdx_header": "SPDX-License-Identifier:" in head
        and "Copyright (c) 2026 Tomi vier" in head,
        "signature_present": has_signature(text),
        "not_draft_or_placeholder": not (draft_banner or placeholders),
        "marker_well_formed": not malformed,
        "no_owner_marker_in_forbidden_field": not forbidden,
        "dates_consistent": dates_consistent,
        "expiry_within_limit": not future,
        "no_secrets": secrets_total == 0,
    }
    invalid_keys = (
        "spdx_header",
        "marker_well_formed",
        "no_owner_marker_in_forbidden_field",
        "dates_consistent",
        "expiry_within_limit",
        "no_secrets",
    )
    reasons: list[str] = []
    if draft_banner:
        reasons.append("bermasa status DRAF/BELUM BERLAKU")
    if placeholders:
        reasons.append("masih ada placeholder yang belum diisi")
    if not checks["signature_present"]:
        reasons.append("belum ada penanda tanda tangan")
    if malformed:
        reasons.append("penanda tanda tangan tidak seimbang/rusak")
    if forbidden:
        reasons.append("tanda tangan pemilik ditempatkan pada kolom yang dilarang")
    if not dates_consistent:
        reasons.append("tanggal penandatanganan tidak konsisten")
    if future:
        reasons.append(f"berlaku setelah {MAX_YEAR}")
    if secrets_total:
        reasons.append("terdapat pola kredensial (hitungannya saja yang dilaporkan)")

    if not checks["spdx_header"] or any(not checks[key] for key in invalid_keys[1:]):
        verdict = "TIDAK_VALID"
    elif draft_banner or placeholders or not checks["signature_present"]:
        verdict = "BELUM_BERLAKU"
    else:
        verdict = "BERLAKU"

    return {
        "status": "OK",
        "path": _relative(path),
        "verdict": verdict,
        "signature_present": checks["signature_present"],
        "checks": checks,
        "reasons": reasons,
        "secret_counts": secret_counts,
        "note": "Verifikasi read-only; tidak ada tanda tangan yang dibuat atau disalin.",
    }


def verify_named(name: str) -> dict[str, Any]:
    """Verifikasi salah satu berkas yang dikenal berdasarkan nama kunci."""
    if name not in LETTERS:
        raise ValueError(f"Nama surat tidak dikenal: {name}")
    return verify_file(ROOT / LETTERS[name])


def verify_all() -> dict[str, Any]:
    results = [verify_named(name) for name in LETTERS]
    return {
        "status": "OK",
        "letters": results,
        "ringkasan": {
            "berlaku": sum(1 for item in results if item["verdict"] == "BERLAKU"),
            "belum_berlaku": sum(
                1 for item in results if item["verdict"] == "BELUM_BERLAKU"
            ),
            "tidak_valid": sum(1 for item in results if item["verdict"] == "TIDAK_VALID"),
            "tidak_ada": sum(1 for item in results if item["verdict"] == "TIDAK_ADA"),
        },
        "note": "Verifikasi read-only atas berkas surat yang dikenal.",
    }


def selftest() -> dict[str, Any]:
    expected = {
        "induk": "BERLAKU",
        "tom05-draf": "TIDAK_VALID",
        "tom05-bersih": "BELUM_BERLAKU",
    }
    results = {name: verify_named(name)["verdict"] for name in expected}
    passed = all(results[name] == verdict for name, verdict in expected.items())
    return {
        "status": "LULUS" if passed else "GAGAL",
        "expected": expected,
        "actual": results,
        "note": "Tidak ada berkas yang diubah.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verifikator surat tanda tangan IT Agenty")
    parser.add_argument("command", choices=("verify", "all", "selftest"))
    parser.add_argument("path", nargs="?", help="Berkas untuk 'verify' (default: surat Tom05 bersih)")
    parser.add_argument("--strict", action="store_true",
                        help="Kode keluar 1 bila verdict bukan BERLAKU")
    args = parser.parse_args(argv)

    if args.command == "all":
        payload = verify_all()
        failed = args.strict and bool(
            payload["ringkasan"]["tidak_valid"] or payload["ringkasan"]["tidak_ada"]
        )
    elif args.command == "selftest":
        payload = selftest()
        failed = payload["status"] != "LULUS"
    else:
        target = Path(args.path) if args.path else ROOT / DEFAULT_LETTER
        payload = verify_file(target)
        failed = args.strict and payload["verdict"] != "BERLAKU"
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
