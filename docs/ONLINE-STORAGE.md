<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# Penyimpanan Online (lokal)

Layanan `online-storage` adalah **penyimpanan web lokal** (personal cloud drive)
IT Agenty. Ia menyajikan antarmuka browser di `http://127.0.0.1:8789/` dan
menyimpan berkas di `storage/online/` di dalam workspace.

Ini **bukan** integrasi cloud eksternal. Tidak ada koneksi jaringan keluar,
tidak ada kredensial yang dibaca atau dikirim, dan tidak ada data yang
diekstraksi. Menghubungkan ke Google Drive/Dropbox/S3 memerlukan kredensial
serta izin `external-network-action` tertulis dari pemilik, sehingga tidak
dilakukan di sini.

## Menjalankan

Layanan terdaftar di `system/services.json` sebagai `online-storage` (kind
`http`, port `8789`, health `/health`). Supervisor menjalankannya otomatis
lewat hot-reload registry; tidak perlu restart manual.

```bash
./run_system.sh status                    # lihat status layanan
python3 system/online_storage.py          # jalankan langsung untuk uji
```

Cek dan uji:

```bash
make online-storage-status   # health layanan (read-only)
make online-storage-test     # 6 kasus uji, termasuk traversasi & unggah
```

## API

| Metode | Endpoint | Fungsi |
|---|---|---|
| GET | `/health` | Status layanan |
| GET | `/` | Antarmuka browser |
| GET | `/api/list?path=` | Daftar isi direktori |
| GET | `/api/download?path=` | Unduh berkas |
| GET | `/capabilities` | Manifes kemampuan (read-only) |
| POST | `/api/upload` | Unggah (`{"path","content_base64"}`) |
| POST | `/api/mkdir` | Buat folder (`{"path"}`) |
| POST | `/api/delete` | Hapus (`{"path","recursive"}`) |

## Pembatasan keamanan

- Semua jalur divalidasi terhadap akar `storage/online/`: jalur absolut,
  komponen `..`, null byte, backslash, dan symlink yang keluar dari akar
  ditolak.
- Ukuran unggahan maksimal 32 MiB; ukuran permintaan maksimal 64 MiB; unduhan
  maksimal 64 MiB.
- Akar penyimpanan tidak bisa dihapus; direktori berisi hanya dihapus dengan
  `recursive: true` yang eksplisit.
- Pesan kesalahan disaring lewat `security.privacy.redact`; log akses HTTP
  dimatikan agar nama berkas tidak tercatat.
- Hanya mendengar di `127.0.0.1` secara default (variabel `AGENTY_BIND_HOST`
  tidak dipakai agar tidak membuka akses di luar loopback tanpa sengaja).

Data di `storage/online/` bersifat runtime dan sengaja tidak dimasukkan ke
repositori (lihat `.gitignore`). Lisensi pihak ketiga tetap berlaku untuk
berkas apa pun yang pengguna simpan di sini.
