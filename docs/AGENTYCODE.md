<!-- SPDX-License-Identifier: Tom05ivier-commits-1.0 -->
<!-- Copyright (c) 2026 Tomi vier -->

# agentycode — OpenCode versi IT Agenty

`agentycode` adalah **distribusi orisinal** IT Agenty: lapisan CLI yang memakai
data workspace kita, provider loopback tom05, model `opencode/hy4-flash-free`,
dan extension `it-agent-agenty`. Ini **bukan** salinan source OpenCode dan
**tidak** mengubah lisensi pihak ketiga (`opencode-src/` tetap tunduk pada
lisensi aslinya).

## Pakai

```bash
./agentycode --version
./agentycode doctor
./agentycode status
./agentycode models
./agentycode chat "Ringkas status sistem IT Agenty"
./agentycode lab firewall
./agentycode serve --port 8786
./agentycode update
```

`chat` hanya ke `http://127.0.0.1:8772/v1`; alamat non-loopback ditolak.
`serve` memakai `AGENTY_OPENCODE_PORT` (bukan `PORT`) lewat
`scripts/opencode_serve.sh`. `update` selalu `--no-push` agar tidak ada
publikasi eksternal tanpa izin.

## Batas

- Tidak membaca/menampilkan kredensial; keluaran disaring
  `security.privacy.redact`.
- Tidak mendaftarkan server baru — `serve` memakai layanan yang sudah ada di
  `system/services.json`.
- Perintah `lab` mengikuti aturan extension: target loopback/lab, token bila
  diperlukan, audit, dan tanpa eksfiltrasi.

Pemilik: Tomi vier — lisensi Tom05ivier-commits-1.0.
