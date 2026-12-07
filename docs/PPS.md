<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# PPS Proxy Pool — instalasi sumber pihak ketiga

Sumber: `https://github.com/BytesNomad/pps`, commit
`0a5ac3a6e8a0dbc0db719eccd404dcec1c390c07`. Repo hulu berlisensi
**GPL-3.0** dan lisensinya dipertahankan penuh di `third-party/pps/LICENSE`.
Karya integrasi IT Agenty memakai `Tom05ivier-commits-1.0`.

## Status

- Mode: `SOURCE_ONLY` — cermin sumber, bukan server yang berjalan.
- 69 file teks terpasang di `third-party/pps/`.
- Empat biner hulu tidak disalin: `assets/GeoLite2-City.mmdb`,
  `assets/proxy.jpg`, `docs/fast.png`, `docs/speedtest.png`.
- Tidak ada crawler, server, atau koneksi keluar yang dijalankan otomatis.
- Tidak ada kredensial yang dibaca atau disimpan.
- Tidak didaftarkan sebagai layanan supervisor karena tidak membuka server.

## CLI

```bash
./pps-cli doctor
./pps-cli status
./pps-cli manifest
./pps-cli license
./tom05 --pps doctor
```

`doctor` memeriksa manifest, jumlah file, keberadaan teks GPL-3.0,
dan jaminan `tanpa_server`, `tanpa_jaringan`, `tanpa_kredensial`.

## Batasan

Go dan PostgreSQL tidak tersedia di workspace ini, sehingga PPS belum bisa
di-build atau dijalankan di sini. Konfigurasi hulu memuat pprof pada
`0.0.0.0:6060` dan contoh `POSTGRES_PASSWORD`; keduanya tidak boleh dipakai
apa adanya di lingkungan produksi. Menjalankan crawler/sumber eksternal
membutuhkan keputusan dan izin terpisah sesuai aturan proyek.

## Pengujian

```bash
python3 -m unittest system.tests.test_pps_cli -v
make pps-cli
make pps-cli-test
```
