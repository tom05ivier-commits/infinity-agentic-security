#!/usr/bin/env bash
# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits-1.0 — lihat file LICENSE di root proyek.
#
# Klon dangkal semua repositori publik dari topic GitHub `free-llm-api`
# yang tercatat di config/free_llm_apis.json. Sumber adalah pihak ketiga:
# lisensi asli tetap berlaku, kode tidak pernah dijalankan, dan hasil klon
# tidak dirilis. Skrip ini tidak membaca kredensial dan tidak mengirim data.

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 - "$ROOT/config/free_llm_apis.json" \
  "$ROOT/free-llm-sources" "$ROOT/system/reports/free_llm_clone.json" <<'PY'
import concurrent.futures
import json
import pathlib
import shutil
import subprocess
import sys

catalog_path, dest, out = map(pathlib.Path, sys.argv[1:])
data = json.loads(catalog_path.read_text(encoding="utf-8"))
repos = data.get("repositori", [])
dest.mkdir(parents=True, exist_ok=True)


def clone(repo):
    slug = repo["nama"].replace("/", "__")
    target = dest / slug
    if (target / ".git").is_dir():
        return slug, True, "sudah_ada"
    url = repo["clone_url"]
    for extra in (["--filter=blob:none"], []):
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        cmd = ["git", "clone", "--depth", "1", "--single-branch", "--quiet",
               *extra, url, str(target)]
        try:
            done = subprocess.run(cmd, capture_output=True, timeout=300)
            if done.returncode == 0 and (target / ".git").is_dir():
                return slug, True, "baru"
        except (OSError, subprocess.TimeoutExpired):
            pass
    shutil.rmtree(target, ignore_errors=True)
    return slug, False, "gagal"


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(clone, repos))

cloned = sorted(path.name for path in dest.iterdir() if (path / ".git").is_dir())
failed = [slug for slug, ok, _ in results if not ok]
report = {
    "status": "ok" if not failed else "sebagian",
    "sumber": "config/free_llm_apis.json",
    "berhasil": len(cloned),
    "gagal": len(failed),
    "daftar_gagal": failed,
    "catatan": "Referensi pihak ketiga. Lisensi asli tetap berlaku; kode tidak dijalankan dan tidak dirilis.",
}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
PY
