<!-- SPDX-License-Identifier: Tom05ivier-commits-1.0 -->
<!-- Copyright (c) 2026 Tomi vier -->

# CLI DeepSeek lokal (gratis, tanpa API key)

`./deepseek-cli` adalah padanan orisinal IT Agenty untuk CLI DeepSeek. Ia
**tidak** memasang paket npm/PyPI pihak ketiga, **tidak** membaca
`DEEPSEEK_API_KEY`, dan **tidak** membuka koneksi keluar. Permintaan dikirim
hanya ke provider loopback `http://127.0.0.1:8772/v1` dengan model
`opencode/deepseek-v4.1-flash-free` (alias/proxy pihak ketiga yang sudah
terdaftar di katalog tom05).

## Pasang

```bash
chmod +x ./deepseek-cli           # sudah executable di workspace
./deepseek-cli doctor             # cek katalog, parity, provider lokal
tom05 --deepseek doctor           # lewat CLI kanonik tom05
```

Tidak ada instalasi global dan tidak ada kredensial yang perlu diisi.

## Perintah

```bash
./deepseek-cli doctor             # status + pemeriksaan tanpa kredensial
./deepseek-cli models             # semua identifier DeepSeek yang dikenal
./deepseek-cli capabilities       # pemetaan kemampuan DeepSeek → hy4 flash free
./deepseek-cli parity             # parity deklarasi model
./deepseek-cli chat "pertanyaan"  # jawaban lewat provider lokal, disaring privasi
echo "pertanyaan" | ./deepseek-cli chat
make deepseek-cli deepseek-cli-test
```

Keluaran selalu JSON. Status `DEGRADED`/`GAGAL` menghasilkan kode keluar 1.

## Perbaikan dan batas

- Prompt kosong ditolak sebelum jaringan dipanggil.
- Setiap jawaban disaring dengan `security.privacy.redact`.
- Tidak ada kunci yang dicetak, disimpan, atau dikirim; tidak ada telemetri.
- Model tetap alias/proxy pihak ketiga, bukan model terlatih baru tom05.
- Opsi eksternal (`@google/deepseek-cli`, harness, PyPI, CodeWhale) sengaja
  tidak dipasang: semuanya memerlukan unduhan dan/atau API key pihak ketiga,
  yang termasuk `external-network-action` dan ditolak tanpa izin tertulis.
  Katalog referensinya tetap ada di `config/free_llm_apis.json` dan
  `free-llm-sources/` untuk riset, bukan untuk dijalankan.
