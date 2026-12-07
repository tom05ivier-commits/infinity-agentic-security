<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
-->

# Mobile Workspace — padanan seluler orisinal

`system/mobile_workspace.py` + `site/workspace/` adalah panel seluler milik IT
Agenty untuk mesin workspace. Dia mengambil **gagasan** dari kategori produk
"workspace AI di ponsel", tetapi **bukan** TerminaLLM: tidak ada kode, aset,
nama, logo, screenshot, atau branding pihak ketiga yang dipakai. Lisensi
pihak ketiga tidak dihapus atau diubah.

## Apa yang dibuat

| Fungsi | Padanan di workspace | Batas |
|---|---|---|
| Terminal | Kirim pesan ke antrean `system/chat_dispatch.py`, lihat output laporan JSON | Bukan PTY/SSH; tanpa shell interpolation |
| Changes | `git status --porcelain` + `git diff --stat` lokal | Read-only |
| Files | Penjelajah `system/mobile_workspace.py` dengan path guard | Read-only, tanpa symlink, tanpa `credentials/` |
| Browse | Daftar port HTTP/monitor dari `system/services.json` + watchdog | Daftar untuk port-forward SSH; bukan proxy publik |
| Swarm | Responder dari `config/chat_dispatch.json` dikelompokkan per `kind` | Responder `peer-*` tidak bisa dipicu dari panel |
| Sesi tidak drop | `system/session_daemon.py` menulis `system/reports/mobile_sessions.json` | Berkas antrean + heartbeat, bukan koneksi persisten buatan |
| Pemberitahuan | Notifikasi browser saat tugas masuk antrean | Izin browser; tidak memakai kredensial perangkat |

## Yang sengaja TIDAK dibuat

- Tidak ada SSH, Termina-TCP, SFTP tulis, port-forward keluar, atau PTY.
- Tidak ada OAuth, token, vault kredensial, TOTP, atau biometrik.
- Tidak ada aksi ofensif, `external-network-action`, atau izin tanpa batas.
- Tidak ada peniruan nama/branding TerminaLLM; itu proprietary © 2026 TerminaLLM.
- Tidak ada kode dari repo pihak ketiga yang disalin ke sini.

## Menjalankan

```bash
python3 system/mobile_workspace.py doctor   # cek prasyarat
python3 system/mobile_workspace.py once     # status ringkas JSON
python3 system/mobile_workspace.py serve    # http://127.0.0.1:8787/

python3 system/session_daemon.py once       # tulis snapshot sesi sekali jalan
python3 system/session_daemon.py loop       # watchdog ringan (layanan supervisor)
```

Layanan terdaftar lewat aturan proyek:

```bash
./run_system.sh service-add --name mobile-workspace --kind http --port 8787 \
  --health /api/health --cmd python3 system/mobile_workspace.py serve --port 8787
./run_system.sh service-add --name mobile-sessions --kind process \
  --cmd python3 system/session_daemon.py loop
python3 chip/server_chip_gen.py
```

Supervisor melakukan hot-reload registry sehingga layanan langsung hidup.
Generator RTL dijalankan ulang agar verifikasi server tetap lengkap.

Target Makefile: `make mobile-workspace`, `make mobile-workspace-test`,
`make mobile-workspace-doctor`, `make mobile-sessions`.

## Endpoint

| Metode | Rute | Fungsi |
|---|---|---|
| GET | `/` | Antarmuka seluler (5 tab) |
| GET | `/api/health` | Kesehatan layanan |
| GET | `/api/status` | Ringkasan layanan, heartbeat, sesi |
| GET | `/api/files?path=` | Daftar isi direktori |
| GET | `/api/file?path=` | Pratinjau teks tersaring (maks. 64 KiB) |
| GET | `/api/changes` | Status git |
| GET | `/api/ports` | Port dari registry + watchdog |
| GET | `/api/swarm` | Responder antrean chat |
| GET | `/api/sessions` | Snapshot sesi persisten |
| GET | `/api/report?name=` | Laporan JSON dari allowlist |
| POST | `/api/task` | Kirim pesan ke antrean responder |

Server bind **hanya loopback**, tidak mengirim header CORS, membatasi ukuran
body 8 KiB, dan menyaring semua teks dengan `security.privacy.redact`.

## Pengujian

```bash
make mobile-workspace-test   # unittest, path guard, privasi, target, sesi
python3 -m unittest system.tests.test_mobile_workspace -v
make infinity-connectivity   # komponen ikut terpetakan lewat registry
```

Setelah mengubah `AGENTS.md`, `system/services.json`, atau berkas di bawah
`site/`/`system/`, segarkan cermin rilis lokal dengan `./prepare_github.sh`
(tanpa push) agar `make share-check` tetap `TERHUBUNG` dan skor tom05 tidak
turun. Perubahan registry juga wajib diikuti `python3 chip/server_chip_gen.py`.

Status akhir tetap read-only dan tidak mengubah keputusan lisensi pemilik.
