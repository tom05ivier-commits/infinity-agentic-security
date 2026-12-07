<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# Spek Dewa — padanan lokal IT Agenty

Ini adalah **padanan orisinal**, bukan pemasangan plugin DSH pihak ketiga dan
bukan salinan kode siapa pun. Tidak ada unduhan, tidak ada API key, tidak ada
koneksi keluar (kecuali probe `127.0.0.1:8772/health`), dan tidak ada server
atau port baru. Karena tidak membuka layanan, komponen ini tidak perlu
didaftarkan lewat `./run_system.sh service-add`.

## Alasan pembuatan

Spesifikasi "Spek Dewa" yang beredar mengandalkan plugin seperti
`dsh-opencode-zen-free`, `dsh-model-fallback`, `dsh-opencode-go-router`,
`dsh-effort-auto-toggle`, dan `opencode-cache-keepalive`. Plugin-plugin itu
**tidak tersedia** di workspace ini:

- `./dsh` adalah harness lokal IT Agenty dengan 7 perintah (`doctor`, `models`,
  `bridge`, `capabilities`, `parity`, `chat`, `session`) — tanpa subkomando
  `plugin`.
- Katalog lokal hanya menyebut satu plugin referensi, `dsh-opencode-connect`,
  dengan status `REFERENSI_SAJA_TIDAK_DIPASANG`.
- `~/.dsh/profiles/desktop/cordis.patch.yml` tidak ada.
- `security/external_authorizations/` tidak ada, sehingga kategori
  `external-network-action` ditolak otomatis. Mengunduh plugin dari GitHub
  memerlukan surat izin tertulis pemilik untuk domain persis.

Padanan ini mengambil **maksud** dari setiap lapisan dan merealisasikannya
dengan data yang sudah kita punya.

## Enam lapisan

| Lapisan | Status lokal | Efek aktual | Sumber data |
|---|---|---|---|
| Jembatan lokal/anonym | AKTIF | ya | `config/tom05-models.json` → `capabilities.dsh_cli` |
| Rantai cadangan model | AKTIF | ya | `config/hy4-free-models.json` (model aktif) |
| Prediksi rute | TERDEKLARASI | tidak | `config/spek_dewa.json` |
| Penjadwalan upaya | TERDEKLARASI | tidak | `variants` model katalog |
| Pemanasan cache | TERDEKLARASI | tidak | `config/spek_dewa.json` + katalog |
| Proses & sumber daya | REKOMENDASI | tidak | `config/spek_dewa.json` |

Lapisan ber-`efek_aktual: false` **hanya mendeklarasikan parameter**. Modul ini
tidak menyuntik header `x-opencode-session`, tidak mengubah effort sungguhan,
tidak memutar ulang permintaan untuk warming, dan tidak mengubah
systemd/cgroup. Menganjakannya memerlukan plugin upstream yang tidak boleh
diunduh tanpa izin.

Penjajaran cache: jeda warming default 240.000 ms, margin 60.000 ms, sehingga
ambang rute efektif `max(3.600.000, 300.000)` = 3.600.000 ms — selalu lebih
besar dari jeda pemanasan.

## Pemakaian

```bash
./spek-dewa profile    # lihat profil deklaratif
./spek-dewa doctor     # cek prasyarat lokal (boolean, tanpa rahasia)
./spek-dewa plan       # rencana enam lapisan dari data workspace
./spek-dewa install    # pasang: tulis laporan ke system/reports/spek_dewa.json
./spek-dewa status     # baca hasil pemasangan terakhir
make spek-dewa         # doctor + status
make spek-dewa-test    # pengujian
```

Laporan pemasangan ditulis atomik dan berisi metadata saja: tidak ada kunci,
tidak ada token, tidak ada nilai kredensial.

## Batasan

- Bukan enhanced/hardened OpenCode Go; tidak mengubah provider upstream.
- Tidak menjamin ketersediaan kuota gratis pihak ketiga.
- Tidak memasang, menjalankan, atau mengunduh plugin pihak ketiga apa pun.
- Tidak mengubah `opencode.json`, `system/services.json`, atau cgroup.
- Jika pemilik memberikan surat izin bertanda tangan untuk domain persis dan
  kategori `external-network-action`, plugin asli baru dapat dipertimbangkan
  lewat jalur resmi.

Lisensi: `Tom05ivier-commits-1.0`, pemilik Tomi vier. Kode pihak ketiga tetap
tunduk pada lisensinya masing-masing.
