<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
-->

# yt create, gflow, dan flow CLI

Tiga perintah yang terpasang di workspace ini. Semua berjalan lokal; tidak ada yang
mengunggah ke YouTube atau mengakses akun Google secara otomatis.

## 1. `yt create` — generator Shorts lokal IT Agenty

Sumber: karya IT Agenty sendiri (`system/yt_create_cli.py`), lisensi `Tom05ivier-commits-1.0`.
Bukan klien YouTube. Pembungkus ini menjalankan generator yang sudah ada dan hanya menulis ke
`/root/workspace/youtube-shorts/tomi-vier` (tujuan artefak yang sudah dipilih pengguna).

```bash
yt create --list                 # daftar preset
yt create shorts-02 --dry-run    # lihat perintah tanpa merender
yt create shorts-02              # pempek Palembang, 40 detik
yt create shorts-06              # tempoyak ikan patin, 60 detik
yt create all                    # keduanya
yt cleanup --dry-run             # lihat MP4 yang akan dihapus
yt cleanup                       # hapus salinan lokal setelah dibagikan
```

Aturan workspace: setelah video dibagikan ke pengguna atau aplikasi YouTube, salinan MP4 lokal
dihapus. Naskah, poster, dan bukti (nama, ukuran, hash bila tersedia) tetap disimpan di manifest.

Biner: `/usr/local/bin/yt` dan `./yt` di root workspace. Keluaran JSON: preset, judul, path,
ukuran, dan hasil `ffprobe`. Tidak menerima `--destination` agar artefak tidak keluar dari
direktori tujuan.

## 2. `gflow` — CLI Google Flow (Imagen/Veo)

Sumber: `hurara210/google-flow-cli`, MIT License. Klon dangkal:
`tools/github-tools/google-flow-cli`. Terpasang lewat `pip install --user --break-system-packages -e ...`,
biner di `/root/.local/bin/gflow` dan `/usr/local/bin/gflow`. Versi 0.1.0.

Perintah yang benar-benar tersedia di versi terpasang: `auth`, `whoami`, `generate-image`,
`generate-video`, `extend-video`, `long-video`, `caption`, `fetch`, `raw`, `sniff`, `close`.
README hulu menyebut `list`, `download`, `collections`, dan `rpc-ids`, tetapi perintah itu
**tidak ada** di kode rilis ini — jangan mengandalkannya.

**Batasan penting:** `gflow auth` melakukan login browser dan/atau mengambil cookie Google.
Aturan workspace `AGENTS.md` melarang ekstraksi kredensial, jadi perintah itu **tidak saya jalankan**
dan tidak akan saya jalankan tanpa otorisasi tertulis baru. Endpoint RPC juga perlu ditemukan
lewat `gflow sniff`/`raw`; tanpa itu `generate-*` tidak akan berfungsi. Jadi pemasangan ini
hanya menyediakan alat, bukan akses akun Google Flow.

## 3. `flow` — Flow CLI (blockchain Flow)

Sumber: `onflow/flow-cli`, Apache License 2.0, rilis v2.19.0. Biner prebuilt
`flow-cli-v2.19.0-linux-arm64.tar.gz` diunduh dari rilis GitHub, diverifikasi dengan
`checksums.txt` (`sha256sum -c`: OK), lalu dipasang sebagai `/usr/local/bin/flow`.
Tidak ada Go toolchain di perangkat ini, jadi pemasangan memakai biner resmi.

Perintah dasar: `flow version`, `flow init`, `flow dev`, `flow test`, `flow deploy`, dan
`flow accounts`. Ini alat pengembang kontrak Cadence, **tidak** berkaitan dengan video atau YouTube.

## Catatan lisensi

Lisensi MIT dan Apache-2.0 pihak ketiga tetap berlaku; `Tom05ivier-commits-1.0` hanya untuk
karya IT Agenty. Tidak ada lisensi, paywall, atau pembatas pihak ketiga yang dihapus.
