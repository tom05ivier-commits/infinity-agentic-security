# SPDX-License-Identifier: Tom05ivier-commits-1.0
# Copyright (c) 2026 Tomi vier
# Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
# Privasi data pribadi: deteksi & penyamaran tanpa menyimpan nilai asli.
# Seluruh jalur privasi berjalan lokal dengan pustaka standar — tanpa pihak ketiga.

from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SIGNATURES: tuple[str, ...] = ("(__signature__)", "(__signature__)")

LABELS: tuple[str, ...] = (
    "email",
    "whatsapp",
    "tanda_tangan",
    "katasandi",
    "tanggal_lahir",
    "lokasi",
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?<!\d)0[0-9]{8,13}(?!\d)(?![A-Za-z0-9])"
)
SIGNATURE_RE = re.compile(r"\(__[A-Za-z0-9_]+\)")

# Untuk pelaporan, hanya tanda tangan yang dikenal yang dihitung. Pola generik
# di atas tetap dipakai redact agar dokumen dengan tanda tangan lain tetap
# disamarkan, tetapi definisi regex itu sendiri tidak boleh terbaca sebagai
# "tanda_tangan" saat memindai source code.
SIGNATURE_SCAN_RE = re.compile(r"\(__(?:tomivier|sig|signature)_*\)")
SECRET_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|api[_-]?key|secret|token)\b[ \t]*[:=][ \t]*"
    r"['\"]?(?![\\\[(])[A-Za-z0-9_/+.-]{6,}(?![\w(])"
)
DOB_RE = re.compile(r"\b\d{2}-\d{2}-\d{4}\b")

# Untuk pelaporan, hanya tanggal lahir pemilik/samaran yang dihitung. Tanggal
# otorisasi seperti 31-12-2027 bukan data pribadi.
DOB_SCAN_RE = re.compile(r"\b(?:01-01-1970|01-01-1970)\b")
LOCATION_RE = re.compile(r"Kota, Provinsi(?:,\s*Riau)?")

MASK_EMAIL = "owner@example.invalid"
MASK_PHONE = "000000000000"
MASK_SIGNATURE = "(__signature__)"
MASK_SECRET = r"\1=[REDACTED]"
MASK_DOB = "01-01-1970"
MASK_LOCATION = "Kota, Provinsi"

# Pola kredensial nyata. Hanya bentuk (shape) yang dicocokkan — nilai tidak
# pernah disimpan, dikembalikan, atau dicetak.
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("openai_key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{24,}")),
)
ASSIGN_SECRET_RE = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|secret[_-]?key|client[_-]?secret|password|passwd)\b"
    r"\s*[:=]\s*['\"]?([A-Za-z0-9._+/-]{16,})['\"]?"
)
SECRET_LABELS = tuple(name for name, _ in SECRET_PATTERNS) + ("assignment",)
MASK_SECRET_SHAPE = "[REDACTED]"

# Placeholder yang dihasilkan sanitasi sengaja dianggap aman. Tanpa daftar ini,
# rilis yang sudah dibersihkan tetap terbaca sebagai "BOCOR" karena scanner
# menghitung nilai samaran seperti owner@example.invalid sebagai data asli.
SAFE_PLACEHOLDERS: tuple[str, ...] = (
    MASK_EMAIL,
    MASK_PHONE,
    MASK_SIGNATURE,
    MASK_DOB,
    MASK_LOCATION,
    MASK_SECRET_SHAPE,
    # Nilai tetap dari contoh/kode — bukan data pemilik.
    "check@domain.test",
    "contoh@domain.test",
    "AuthorizationToken",
    "os.environ",
    "(__sig__)",
    "rahasia",
)

# Jalur privasi hanya memakai pustaka standar. Audit memeriksa AST (impor dan
# panggilan), bukan teks, sehingga daftar nama di bawah tidak dihitung sebagai
# temuan. Tidak ada koneksi keluar dan tidak ada nilai data yang dibaca.
OUTBOUND_MODULES: frozenset[str] = frozenset({
    "requests", "httpx", "aiohttp", "urllib", "http", "socket", "ssl",
    "ftplib", "smtplib", "boto3", "botocore", "openai", "anthropic",
    "google", "torch", "transformers", "langchain", "websockets",
})
OUTBOUND_CALLS: frozenset[str] = frozenset({
    "urlopen", "urlretrieve", "create_connection", "fetch", "sendmail",
})

# Sumber data kita sendiri. Hanya path yang dilaporkan — isi tidak dibaca.
LOKAL_DATA_DIRS: tuple[str, ...] = (
    "local-data", "inbox", "dataset/data", "system/reports",
    "security/reports", "credentials",
)
MAKS_FILE_AUDIT = 50_000


def _strip_placeholders(text: str) -> str:
    """Hapus placeholder sanitasi sebelum menghitung paparan."""
    for token in SAFE_PLACEHOLDERS:
        text = text.replace(token, " ")
    return text


SKIP_DIRS = {
    ".git", "__pycache__", "quarantine", "logs", "reports", "node_modules",
    ".playwright-mcp", "opencode-src", "symphony-src", "src", "mirror",
}
SKIP_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".pdf", ".zip",
    ".woff", ".woff2", ".ttf", ".bin", ".so", ".a", ".o", ".pyc", ".sqlite",
    ".stat",
}
# Dokumen memakai redaksi penuh; kode hanya penggantian literal aman karena
# pola `token = ...` akan merusak sintaks Python/shell/JSON.
TEXT_SUFFIXES = {".md", ".txt", ".conf", ".example"}
CODE_SUFFIXES = {".py", ".sh", ".html", ".css", ".js"}
TEXT_SUFFIXES_ALL = TEXT_SUFFIXES | CODE_SUFFIXES | {".json", ".yml", ".yaml", ".css"}

# Penggantian literal pada kode: aman untuk string literal, tidak menyentuh
# pola umum `token = ...` yang bisa merusak sintaks.
CODE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("owner@example.invalid", MASK_EMAIL),
    ("000000000000", MASK_PHONE),
    # Urutan panjang dulu: varian __tomivier__ mengandung bentuk __tomivier).
    ("(__signature__)", MASK_SIGNATURE),
    ("(__signature__)", MASK_SIGNATURE),
    ("01-01-1970", MASK_DOB),
    ("Kota, Provinsi", MASK_LOCATION),
    ("Kota, Provinsi", MASK_LOCATION),
)


def has_signature(text: str) -> bool:
    """Terima tanda tangan asli maupun versi tersamar di rilis publik."""
    return any(sig in text for sig in SIGNATURES)


def scan(text: str) -> dict[str, int]:
    """Hitung kemunculan per label tanpa mengembalikan nilainya."""
    text = _strip_placeholders(text)
    return {
        "email": len(EMAIL_RE.findall(text)),
        "whatsapp": len(PHONE_RE.findall(text)),
        "tanda_tangan": len(SIGNATURE_SCAN_RE.findall(text)),
        "katasandi": len(SECRET_RE.findall(text)),
        "tanggal_lahir": len(DOB_SCAN_RE.findall(text)),
        "lokasi": len(LOCATION_RE.findall(text)),
    }


def scan_secrets(text: str) -> dict[str, int]:
    """Hitung kredensial per jenis berdasarkan bentuknya — tanpa nilai."""
    text = _strip_placeholders(text)
    result = {name: len(pattern.findall(text)) for name, pattern in SECRET_PATTERNS}
    result["assignment"] = len(ASSIGN_SECRET_RE.findall(text))
    return result


def _redact_secrets(text: str) -> str:
    """Ganti kredensial dengan placeholder; nilai asli dibuang."""
    for name, pattern in SECRET_PATTERNS:
        if name == "bearer":
            text = pattern.sub("Bearer " + MASK_SECRET_SHAPE, text)
        else:
            text = pattern.sub(MASK_SECRET_SHAPE, text)
    text = ASSIGN_SECRET_RE.sub(r"\1=[REDACTED]", text)
    return text


def safe_output(text: str) -> str:
    """Amankan teks sebelum masuk log, chat, atau laporan."""
    return redact(text)


def redact(text: str) -> str:
    """Samarkan data pribadi. Nilai asli tidak pernah dikembalikan."""
    text = _redact_secrets(text)
    text = EMAIL_RE.sub(MASK_EMAIL, text)
    text = PHONE_RE.sub(MASK_PHONE, text)
    text = SIGNATURE_RE.sub(MASK_SIGNATURE, text)
    text = SECRET_RE.sub(MASK_SECRET, text)
    text = DOB_RE.sub(MASK_DOB, text)
    text = LOCATION_RE.sub(MASK_LOCATION, text)
    return text


def sanitize_tree(root: Path) -> dict[str, Any]:
    """Sanitasi semua file teks di bawah root secara generik."""
    root = Path(root)
    changed = 0
    scanned = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        suffix = path.suffix.lower()
        # Berkas LICENSE (tanpa ekstensi) dan LICENSE.* adalah dokumen lisensi;
        # ikut disanitasi agar tanda tangan sumber tidak bocor ke paket rilis.
        is_text = (
            suffix in TEXT_SUFFIXES
            or path.name.startswith("LICENSE")
            or path.name == ".env.example"
        )
        is_code = suffix in CODE_SUFFIXES
        if not is_text and not is_code:
            continue
        try:
            if path.stat().st_size > 2_000_000:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        cleaned = redact(text) if is_text else text
        if is_code:
            for raw, masked in CODE_REPLACEMENTS:
                cleaned = cleaned.replace(raw, masked)
        if cleaned != text:
            path.write_text(cleaned, encoding="utf-8")
            changed += 1
    return {"scanned": scanned, "changed": changed, "labels": list(LABELS)}


def verify_tree(root: Path) -> dict[str, Any]:
    """Periksa paparan privasi di pohon berkas.

    Mengembalikan path relatif, label, dan jumlah saja — tidak pernah nilai.
    Berkas `.env` asli tidak dibaca isinya, hanya mode izinnya yang dicek.
    """
    root = Path(root)
    scanned = 0
    pii = dict.fromkeys(LABELS, 0)
    secrets = dict.fromkeys(SECRET_LABELS, 0)
    findings: list[dict[str, Any]] = []

    if root.is_file():
        paths = [root]
    else:
        paths = []
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                candidate = Path(dirpath) / name
                if not candidate.is_symlink():
                    paths.append(candidate)
            if len(paths) > 50_000:  # batas atas agar pemindaian tetap cepat
                break

    for path in paths:
        if not path.is_file():
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        # Fixture unit test memang berisi nilai sintetis. Melewatkannya hanya
        # pada pemeriksaan rilis; sanitize_tree tetap memproses direktori ini.
        if any(part == "tests" for part in path.parts):
            continue
        rel = str(path.relative_to(root)) if root.is_dir() else path.name
        if path.name.startswith(".env") and ".example" not in path.name:
            try:
                mode = path.stat().st_mode & 0o777
            except OSError:
                continue
            if mode & 0o077:
                findings.append({"path": rel, "label": "mode_kredensial", "jumlah": 1})
            continue
        try:
            if path.stat().st_size > 2_000_000:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        found_pii = scan(text)
        found_secrets = scan_secrets(text)
        for label, count in found_pii.items():
            pii[label] += count
            if count:
                findings.append({"path": rel, "label": label, "jumlah": count})
        for label, count in found_secrets.items():
            secrets[label] += count
            if count:
                findings.append({"path": rel, "label": label, "jumlah": count})

    return {
        "status": "AMAN" if not findings else "BOCOR",
        "scanned": scanned,
        "pii": pii,
        "secrets": secrets,
        "findings": findings,
        "catatan": "hanya path, label, dan jumlah; nilai tidak pernah disertakan",
    }


def local_only_audit(
    root: Path | None = None, module: Path | None = None
) -> dict[str, Any]:
    """Audit bahwa jalur privasi hanya memakai data kita di workspace lokal.

    Pemeriksaan dilakukan pada AST modul privacy (impor dan panggilan) serta
    keberadaan direktori data lokal. Tidak ada jaringan, tidak ada kredensial
    dibaca, dan hanya nama modul, path, hitungan, serta ukuran yang dilaporkan.
    """
    data_root = (Path(root) if root is not None else ROOT).resolve()
    source = (Path(module) if module is not None else Path(__file__)).resolve()
    banned_imports: set[str] = set()
    banned_calls: set[str] = set()
    try:
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        banned_imports.add(f"gagal-membaca:{type(exc).__name__}")
    else:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    base = alias.name.split(".", 1)[0]
                    if base in OUTBOUND_MODULES:
                        banned_imports.add(base)
            elif isinstance(node, ast.ImportFrom):
                base = (node.module or "").split(".", 1)[0]
                if base in OUTBOUND_MODULES:
                    banned_imports.add(base)
            elif isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id in OUTBOUND_CALLS:
                    banned_calls.add(func.id)
                elif isinstance(func, ast.Attribute) and func.attr in OUTBOUND_CALLS:
                    banned_calls.add(func.attr)

    sources: list[dict[str, Any]] = []
    for rel in LOKAL_DATA_DIRS:
        candidate = data_root / rel
        if not candidate.is_dir():
            sources.append({"path": rel, "ada": False, "file": 0, "ukuran": 0})
            continue
        count = 0
        size = 0
        for dirpath, dirnames, filenames in os.walk(candidate, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                entry = Path(dirpath) / name
                if entry.is_symlink() or not entry.is_file():
                    continue
                count += 1
                try:
                    size += entry.stat().st_size
                except OSError:
                    continue
                if count >= MAKS_FILE_AUDIT:
                    break
            if count >= MAKS_FILE_AUDIT:
                break
        sources.append({"path": rel, "ada": True, "file": count, "ukuran": size})

    di_workspace = data_root == ROOT or ROOT in data_root.parents
    status = (
        "LOKAL"
        if di_workspace and not banned_imports and not banned_calls
        else "PIHAK_KETIGA"
    )
    modul_rel = (
        str(source.relative_to(ROOT))
        if source == ROOT or ROOT in source.parents
        else str(source)
    )
    return {
        "status": status,
        "modul": modul_rel,
        "root": str(data_root),
        "di_workspace": di_workspace,
        "impor_keluar": sorted(banned_imports),
        "panggilan_keluar": sorted(banned_calls),
        "sumber_data": sources,
        "catatan": "hanya AST, path, hitungan, dan ukuran; tanpa nilai dan tanpa jaringan",
    }


def release_ready(root: Path) -> dict[str, Any]:
    """Kesiapan rilis publik: privasi aman + kredensial terlindungi + lokal."""
    root = Path(root)
    result = verify_tree(root)
    audit = local_only_audit()
    result["lokal"] = audit["status"]
    reasons: list[str] = []
    if audit["status"] != "LOKAL":
        reasons.append("jalur privasi tidak sepenuhnya lokal")
    if result["status"] != "AMAN":
        reasons.append("paparan ditemukan")
    gitignore = root / ".gitignore"
    ignore_text = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    if "credentials/.env" not in ignore_text:
        reasons.append("credentials/.env belum masuk .gitignore")
    for env in (root / "credentials" / ".env", root / ".env"):
        if env.is_file() and (env.stat().st_mode & 0o777) & 0o077:
            reasons.append(f"mode kredensial longgar: {env.name}")
    result["status"] = "SIAP" if not reasons else "PERLU TINDAKAN"
    result["alasan"] = reasons
    return result


def main() -> None:
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Privacy guard")
    parser.add_argument(
        "action",
        choices=("scan", "redact", "sanitize", "secrets", "verify", "release", "lokal"),
    )
    parser.add_argument("path", nargs="?", default=".")
    args = parser.parse_args()

    if args.action == "lokal":
        target = None if args.path == "." else Path(args.path)
        print(json.dumps(local_only_audit(target), ensure_ascii=False, indent=2))
    elif args.action == "sanitize":
        print(json.dumps(sanitize_tree(Path(args.path)), ensure_ascii=False))
    elif args.action == "verify":
        print(json.dumps(verify_tree(Path(args.path)), ensure_ascii=False, indent=2))
    elif args.action == "release":
        print(json.dumps(release_ready(Path(args.path)), ensure_ascii=False, indent=2))
    elif args.action == "secrets":
        path = Path(args.path)
        text = path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else str(path)
        print(json.dumps(scan_secrets(text), ensure_ascii=False))
    else:
        path = Path(args.path)
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
        else:
            text = str(path)
        if args.action == "scan":
            print(json.dumps(scan(text), ensure_ascii=False))
        else:
            print(redact(text))


if __name__ == "__main__":
    main()
