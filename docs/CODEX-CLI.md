<!-- SPDX-License-Identifier: Tom05ivier-commits-1.0 -->
<!-- Copyright (c) 2026 Tomi vier -->

# CLI Codex lokal (gratis, tanpa API key)

`./codex-cli` adalah padanan orisinal IT Agenty untuk alur kerja CLI Codex.
Ia **tidak** memasang paket npm/PyPI/Cargo pihak ketiga, **tidak** membaca
`CODEX_API_KEY` / `OPENAI_API_KEY`, dan **tidak** membuka koneksi keluar.
Permintaan dikirim hanya ke provider loopback `http://127.0.0.1:8772/v1`
dengan model `opencode/gpt-5.3-codex` (alias/proxy pihak ketiga yang sudah
terdaftar di katalog tom05 dan konfigurasi OpenCode).

## Pasang

```bash
chmod +x ./codex-cli           # sudah executable di workspace
./codex-cli doctor             # cek deklarasi, provider lokal, kredensial
tom05 --codex doctor            # lewat CLI kanonik tom05
```

Tidak ada instalasi global dan tidak ada kredensial yang perlu diisi.

## Perintah

```bash
./codex-cli doctor             # status + pemeriksaan tanpa kredensial
./codex-cli models             # semua identifier Codex yang dikenal
./codex-cli capabilities       # pemetaan kemampuan Codex -> hy4 flash free
./codex-cli parity             # parity deklarasi alias/proxy (read-only)
./codex-cli chat "pertanyaan"  # jawaban lewat provider lokal, disaring privasi
echo "pertanyaan" | ./codex-cli chat
make codex-cli codex-cli-test
```

Keluaran selalu JSON. Status `BEDA`/`GAGAL` menghasilkan kode keluar 1;
`DEGRADED` pada `doctor` juga menghasilkan kode 1 bila provider loopback
belum berjalan (jalankan `./run_always.sh`).

## Perbaikan dan batas

- Prompt kosong ditolak sebelum jaringan dipanggil.
- Setiap jawaban disaring dengan `security.privacy.redact`.
- Tidak ada kunci yang dicetak, disimpan, atau dikirim; tidak ada telemetri.
- `parity` memeriksa deklarasi lintas `config/tom05-models.json`,
  `config/tom05-provider-models.json`, dan `opencode.json` tanpa menambah
  model baru atau mengubah katalog.
- Model tetap alias/proxy pihak ketiga, bukan model terlatih baru tom05.
- Opsi eksternal (paket npm/PyPI/Cargo resmi) sengaja tidak dipasang:
  semuanya memerlukan unduhan dan/atau API key pihak ketiga, yang termasuk
  `external-network-action` dan ditolak tanpa izin tertulis. Katalog
  referensinya tetap ada di `config/free_llm_apis.json` dan
  `free-llm-sources/` untuk riset, bukan untuk dijalankan.
