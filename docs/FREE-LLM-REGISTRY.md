<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# Registri free LLM API di supervisor

Sumber: `https://github.com/topics/free-llm-api` (diambil 28 November 2026).
Katalog: `config/free_llm_apis.json` — **80 repositori** dan **22 definisi
penyedia**. Layanan: `free-llm-registry` pada `127.0.0.1:8788`, terdaftar di
`system/services.json` dan dipetakan di `system/infinity_connectivity.py`.

## Yang terpasang

1. **Katalog + monitor read-only.** `system/free_llm_registry.py` menyajikan
   `/health`, `/summary`, `/verify`, `/catalog`, `/providers`, `/repos`, dan
   `/probe`. Probe TCP hanya terjadi bila dipanggil eksplisit
   (`?confirm=1` lewat HTTP, atau `probe` lewat CLI) dan tidak mengirim byte
   apa pun. Hasil probe: `system/reports/free_llm_probe.json`.
2. **Penyedia model terdaftar.** `system/model_connectivity.py` memasukkan
   semua penyedia di bawah `penyedia_eksternal` dengan status
   `TERDAFTAR_TIDAK_AKTIF`. Hanya nama environment variabel kunci yang
   disimpan. Tidak ada kunci yang dibaca, tidak ada provider yang diaktifkan,
   konfigurasi OpenCode/tom05 tidak diubah.
3. **Klon sumber pihak ketiga.** `scripts/clone_free_llm_sources.sh` mengklon
   dangkal ke-80 repo ke `free-llm-sources/` (414 MB, 80/80 berhasil).
   Lisensi setiap repo tetap berlaku; direktori ini di-`.gitignore` dan tidak
   pernah masuk rilis `publish/`. Kode di sini tidak dijalankan.

## Perintah

```bash
tom05 --free-llm                 # ringkasan
tom05 --free-llm verify          # cek katalog tanpa jaringan
tom05 --free-llm providers       # daftar penyedia + nama env kunci
tom05 --free-llm probe           # uji TCP penyedia atas permintaan
make free-llm free-llm-verify free-llm-test
bash scripts/clone_free_llm_sources.sh
python3 scripts/quarantine_free_llm_sources.py
```

## DLP

Klon dipindai dengan `security.privacy.scan_secrets`. Dari 12.575 berkas,
**437 berkas** memuat pola kredensial; semuanya dipindahkan ke
`security/quarantine/free-llm/` (mode 0600) dan diganti penanda tanpa nilai.
Laporan `system/reports/free_llm_dlp.json` hanya memuat path relatif dan
jenis temuan — tidak pernah nilai kunci. Klon ulang harus diikuti karantina
ulang.

## Batas

- Ini adalah katalog dan definisi, **bukan** jaminan bahwa layanan gratis
  masih aktif atau legal untuk pemakaian tertentu. Verifikasi tetap menjadi
  tanggung jawab pemilik.
- `scraping_kunci`, `kredensial_disimpan`, dan `akses_keluar_aktif` semuanya
  `false` di katalog. Kategori `external-network-action` tetap ditolak oleh
  auto-approval.
- Tidak ada kunci hasil klon yang boleh dipakai. Kunci diisi sendiri oleh
  pemilik lewat variabel environment yang tercantum per penyedia.
- Suatu provider baru aktif hanya dengan izin tertulis dan konfigurasi
  eksplisit pemilik; bukan oleh layanan ini.
