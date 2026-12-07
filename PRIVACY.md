<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# Kebijakan Privasi Data Pribadi

Sistem ini **tidak menyimpan nilai sensitif dalam kode atau artefak publik**.
Data pribadi hanya ada di dokumen otorisasi lokal dan pengelola kredensial.

## Prinsip: tanpa campur tangan pihak ketiga

Seluruh deteksi, penyamaran, audit, dan sanitasi privasi dijalankan **di
workspace ini saja** oleh `security/privacy.py` dengan pustaka standar Python
(`ast`, `os`, `re`, `pathlib`). Tidak ada layanan redaksi eksternal, SDK cloud,
API pihak ketiga, atau pengiriman data keluar. Kode yang di-clone dari pihak
ketiga tetap tunduk pada lisensi aslinya dan tidak dipakai untuk memproses data
pribadi pemilik.

Aturan yang mengikat:

- Sumber kebenaran tunggal: `/root/workspace`. Jalur audit di luar workspace
  ditolak (`di_workspace: false` → status `PIHAK_KETIGA`).
- Jalur privasi hanya boleh mengimpor pustaka standar. Audit AST menolak impor
  jaringan/SDK (`requests`, `httpx`, `urllib`, `http`, `socket`, `boto3`,
  `openai`, `anthropic`, `google`, `torch`, `transformers`, `langchain`, dst.)
  dan panggilan keluar (`urlopen`, `fetch`, `create_connection`, `sendmail`).
- Audit hanya melaporkan **nama modul, path, hitungan, dan ukuran**. Isi data
  tidak dibaca, kredensial tidak dicetak, nilai tidak pernah disertakan.
- Akses pihak ketiga tidak pernah otomatis; hanya persetujuan tertulis baru
  yang ditandatangani manual pemilik. Kategori `data-theft`, `unlimited-auth`,
  `third-party-license-removal`, dan `external-network-action` tetap ditolak,
  dengan batas aksi teknis maksimal 300 detik dan jejak audit.

Ini batas etis dan keputusan pemilik, bukan sekadar keterampilan teknis;
lihat `surat-persetujuan-otomatis.md` dan `security/permission_automation.py`.

## Data yang dilindungi

| Label | Perlakuan |
|---|---|
| Email | Disamarkan menjadi `owner@example.invalid` |
| WhatsApp/telepon | Disamarkan menjadi `000000000000` |
| Tanda tangan digital | Disamarkan menjadi `(__signature__)` |
| Kata sandi/token | Ditolak & diganti `[REDACTED]`; tidak pernah dicetak |
| Tanggal lahir | Disamarkan menjadi `01-01-1970` |
| Lokasi | Disamarkan menjadi `Kota, Provinsi` |

## Sumber data kita (lokal)

Registri `local-data/manifest.json` dan `local-data/MANIFEST.md` memetakan
data lokal tanpa nilai sensitif. `local_only_audit()` menghitung ulang
keberadaan dan ukuran direktori berikut dari workspace:

| Path | Isi |
|---|---|
| `local-data/` | registri & dokumentasi data lokal |
| `inbox/` | dokumen masuk, termasuk berkas untuk tanda tangan |
| `dataset/data/` | rekord dataset instruksi→jawaban (berlabel, `trained: false`) |
| `system/reports/` | laporan skor, konektivitas, dan status sistem |
| `security/reports/` | laporan DLP, integritas, kampanye, dan izin |
| `credentials/` | kredensial lokal (hanya mode/struktur yang diperiksa) |

Audit tidak membaca isi foto/dokumen di `inbox/`, tidak menyentuh `quarantine/`,
`logs/`, `reports/` di dalam direktori data, atau berkas biner.

## Modul

`security/privacy.py` menyediakan:

- `scan(text)` — hitung kemunculan per label **tanpa mengembalikan nilai**.
- `scan_secrets(text)` — hitung kredensial per bentuk (GitHub, OpenAI, Bearer,
  penugasan `api_key=...`) tanpa nilai.
- `redact(text)` / `safe_output(text)` — samarkan PII **dan** kredensial sebelum
  teks masuk log, chat, atau laporan.
- `sanitize_tree(root)` — sanitasi generik seluruh file teks.
- `verify_tree(root)` — audit paparan: path relatif, label, dan jumlah saja;
  berkas `.env` asli tidak dibaca, hanya mode izinnya dicek (0644 → temuan).
- `local_only_audit(root, module)` — audit AST jalur privasi dan pemetaan
  sumber data lokal; status `LOKAL` hanya bila modul bebas impor/panggilan
  keluar **dan** root berada di workspace. Opsi `module` dipakai pengujian.
- `release_ready(root)` — status `SIAP` hanya bila privasi aman, audit `LOKAL`,
  kredensial ber-mode 0600, dan `credentials/.env` masuk `.gitignore`.

Karena pola bersifat generik (regex), skrip rilis **tidak perlu menanamkan**
nilai asli email, telepon, tanda tangan, atau kata sandi.

Perlindungan kunci API dari `api-key.sh` melengkapi ini: kunci disimpan di
`credentials/.env` (0600), tidak pernah dicetak/diaudit, hanya sidik jari
SHA-256. Lihat `docs/API-KEYGEN.md`.

## Integrasi

- `prepare_github.sh` memanggil `privacy.py sanitize` sebelum commit publik.
- `security/blue/dlp.py` menyamarkan `evidence` temuan.
- `data_delivery.py` menyamarkan payload sebelum menulis file.
- `chat_dispatch.py`, `mobile_workspace.py`, `deepseek_cli.py`, dan
  `codex_cli.py` menyaring teks dengan `security.privacy.redact`.
- CLI: `python3 security/security_cli.py privacy scan|secrets|redact|sanitize|verify|release|lokal PATH`.
- Rilis: `python3 security/privacy.py release publish/infinity-agentic-security`
  harus berstatus `SIAP` sebelum push.

## Bukti audit memakai data kita

Diperbarui 2026-12-03 dari laporan lokal (bukan pihak ketiga):

| Pemeriksaan | Hasil |
|---|---|
| `privacy lokal` | `LOKAL` — impor/panggilan keluar kosong; root `/root/workspace` |
| `privacy verify local-data` | `AMAN`, 2 berkas, nol temuan |
| `privacy release publish/infinity-agentic-security` | `SIAP`, 623 berkas, nol PII, nol kredensial |
| `security/reports/verification.json` | `COMPLIANT`, 11/11 pemeriksaan |
| `security/reports/security_score.json` | kontrol "privasi rilis publik" lulus |

Angka mengikuti data yang ada; jalankan ulang `make privacy-report` untuk
mensinkronkan bukti. Laporan mesin: `security/reports/privacy_local_audit.json`.
Rincian regresi: `security/tests/test_perfect_privacy.py` (11 kasus).

## Aturan

1. Jangan pernah menempelkan kata sandi/token di chat, log, README, atau file proyek.
2. Token GitHub tetap di `~/.copilot/config.json` dan dibaca hanya saat diperlukan.
3. Surat izin asli tetap lokal; rilis publik memakai templat sanitasi.
4. Perubahan privasi wajib memakai modul kita sendiri, tanpa layanan pihak ketiga.
5. Setiap pelanggaran privasi adalah alasan untuk membatalkan rilis.

Verifikasi: `grep` di `publish/` untuk nilai sensitif harus menghasilkan "tidak ada".
