<!-- SPDX-License-Identifier: Tom05ivier-commits-1.0 -->
<!-- Copyright (c) 2026 Tomi vier -->

# TEMPLAT — Surat izin pemeriksaan domain eksternal (BELUM BERLAKU)

Ini **templat**, bukan otorisasi. Jangan menyalin berkas ini langsung ke
`security/external_authorizations/` — ia sengaja tidak memuat frasa pemicu
agar tidak dapat membuka gerbang pemeriksaan.

Untuk mengaktifkan, pemilik (Tomi vier) harus:

1. Menulis surat izin baru dengan nama domain yang spesifik, bukan placeholder.
2. Menyatakan secara eksplisit izin untuk kategori yang tercantum di
   `extensions/it-agent-agenty/README.md` bagian `external_check.py`.
3. Menandatangani dan menyimpannya sebagai
   `security/external_authorizations/<rujukan>.md`.

Batas yang tetap berlaku: maks. 300 detik, read-only (status/header), tanpa
kredensial, tanpa isi halaman, tanpa koneksi ke host lain, dan dapat dicabut
kapan saja. Templat ini tidak mengubah `LICENSE` v1.1 atau surat izin lain.
