# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
"""Deteksi & karantina paparan kredensial pada klon sumber pihak ketiga.

Modul ini tidak mengekstraksi, tidak menampilkan, tidak mengirim, dan tidak
memakai nilai kredensial. Yang disimpan hanya path relatif dan hitungan.
File bermasalah dipindahkan ke ``security/quarantine/free-llm`` dengan nama
berbasis hash dan mode 0600; di tempat asal ditinggalkan penanda tanpa nilai.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from security.privacy import scan_secrets  # noqa: E402


def _load_high_patterns() -> list[tuple[str, object]]:
    """Pakai pola HIGH yang sama dengan `tools/secret_scan.py` (CI gate)."""
    spec = importlib.util.spec_from_file_location(
        "agenty_secret_scan", ROOT / "tools" / "secret_scan.py"
    )
    if spec is None or spec.loader is None:
        return []
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(getattr(module, "HIGH", []))


HIGH_PATTERNS = _load_high_patterns()

SOURCE = ROOT / "free-llm-sources"
QUARANTINE = ROOT / "security" / "quarantine" / "free-llm"
REPORT = ROOT / "system" / "reports" / "free_llm_dlp.json"


def main() -> int:
    moved: list[dict[str, object]] = []
    scanned = 0
    QUARANTINE.mkdir(parents=True, exist_ok=True)
    if SOURCE.is_dir():
        for path in sorted(SOURCE.rglob("*")):
            if not path.is_file() or path.is_symlink() or ".git" in path.parts:
                continue
            if path.name == "README.md" and path.parent == SOURCE:
                continue
            if path.stat().st_size > 2_000_000:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            scanned += 1
            hits = {k: v for k, v in scan_secrets(text).items() if v}
            for label, pattern in HIGH_PATTERNS:
                if pattern.search(text):
                    hits[label] = hits.get(label, 0) + 1
            if not hits:
                continue
            rel = path.relative_to(ROOT).as_posix()
            digest = hashlib.sha256(rel.encode("utf-8")).hexdigest()[:20]
            target = QUARANTINE / digest
            path.replace(target)
            target.chmod(0o600)
            marker = ROOT / rel
            marker.write_text(
                "# Terkarantina oleh DLP IT Agenty. Nilai tidak disimpan di sini.\n",
                encoding="utf-8",
            )
            moved.append({"path": rel, "karantina": digest, "jenis": sorted(hits)})
    report = {
        "status": "BERSIH" if not moved else "TERKARANTINA",
        "dipindai": scanned,
        "jumlah": len(moved),
        "catatan": "Hanya path dan hitungan. Nilai kredensial tidak dicatat, ditampilkan, atau dipakai.",
        "file": moved,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: report[k] for k in ("status", "dipindai", "jumlah")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
