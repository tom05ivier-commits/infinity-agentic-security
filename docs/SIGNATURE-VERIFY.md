<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
-->

# Verifikator surat tanda tangan

`security/signature_verifier.py` memeriksa surat tanda tangan IT Agenty secara
**read-only**. Alat ini tidak mengisi kolom, tidak menempelkan tanda tangan,
tidak mengubah berkas, dan tidak membaca kredensial. Keluarannya berupa status
boolean dan alasan; nilai tanda tangan atau kredensial tidak pernah ditampilkan.

## Pemakaian

```bash
make signature-verify        # surat Tom05 bersih (default)
make signature-verify-all    # semua surat yang dikenal
make signature-verify-test   # 15 kasus uji

python3 security/signature_verifier.py verify
python3 security/signature_verifier.py verify surat-kuasa-tandatangan.md
python3 security/signature_verifier.py verify --strict path/surat.md
python3 security/signature_verifier.py all
python3 security/signature_verifier.py selftest
```

`--strict` mengembalikan kode keluar 1 bila verdict bukan `BERLAKU`. Tanpa
`--strict`, kode 0 berarti pemeriksaan selesai, bukan berarti surat sah.

## Verdict

| Verdict | Arti |
|---|---|
| `BERLAKU` | Header lisensi benar, ada penanda tangan, bukan draf, tanpa placeholder, penanda seimbang, tanggal konsisten, berlaku maks. 01-01-1970, bebas pola kredensial. |
| `BELUM_BERLAKU` | Masih berlabel draf/BELUM BERLAKU, ada placeholder, atau belum ada penanda tangan. |
| `TIDAK_VALID` | Penanda rusak, tanda tangan pemilik ditempatkan di kolom penerima, tanggal bertentangan, masa berlaku lewat 2027, header hilang, atau terdeteksi pola kredensial. |
| `TIDAK_ADA` | Berkas tidak ditemukan. |

## Aturan yang ditegakkan

- Tanda tangan Tom05 terpisah dan tidak setara dengan tanda tangan pemilik.
- Penanda peran `(__signature__)` boleh dipakai penerima, tetapi tanda tangan pemilik
  tidak boleh disalin ke kolom mekanisme/penerima.
- Placeholder yang belum diisi membuat surat belum berlaku.
- Semua pemeriksaan memakai `security.privacy.has_signature` dan
  `security.privacy.scan_secrets`; hanya hitungan yang dilaporkan.

## Batas

Ini bukan otoritas baru, bukan tanda tangan digital, dan bukan pengganti
`surat-kuasa-tandatangan.md` maupun `security_cli.py verify`. Gate teknis tidak
mengubah status lisensi yang masih menunggu tanda tangan pemilik.
