<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
-->

# YouTube Skillbox di workspace IT Agenty

Sumber: `hackers-reality/youtube-skillbox`, MIT License, Copyright (c) 2026 hackers-reality.
Teks lisensi asli: `~/.config/opencode/skills/YOUTUBE-SKILLBOX-LICENSE` dan
`~/.config/opencode/skills/THIRD_PARTY_LICENSES/`. Lisensi MIT pihak ketiga tetap berlaku;
`Tom05ivier-commits-1.0` hanya untuk tulisan adaptasi IT Agenty.

## Pemasangan

- 14 skill aktif dipasang ke `~/.config/opencode/skills/` (installer upstream melewati `yt-audit` yang deprecated).
- Mesin bersama: `youtube/scripts/ytdata.py`.
- Dependensi runtime: `yt-dlp` 2026.11.23 (`pip install --user --break-system-packages -U yt-dlp`; PEP 668 di perangkat ini).
- Skill terdeteksi otomatis oleh OpenCode setelah sesi dimulai ulang.

## Perubahan lokal (2026-11-28)

1. `yt-script/hookscore.py`: sinonim Bahasa Indonesia ditambahkan ke `FILLER`, `YOU`, `STAKE`,
   `CURIOSITY`, dan pola angka (`detik`, `menit`, `ribu`, `jt`, `juta`). Bobot, band, dan perilaku
   Inggris tidak diubah. Sebelum perubahan, hook Indonesia yang wajar selalu `WEAK`; sesudahnya
   hook kanal @TomiVier mencapai `64` dan `58` (`WORKABLE`). Skor tetap heuristik, bukan ramalan.
2. `yt-script/hooks.json`: 29 pola pencocokan Bahasa Indonesia ditambahkan ke 18 dari 21 formula;
   21 formula asli tetap ada. Kunci `localization` ditambahkan.
3. `yt-comment`, `yt-package`, `yt-plan`, `yt-script`, `yt-seo`: jalur profil suara kini menerima
   `~/.config/opencode/skills/yt-guide/voice.md` selain jalur `~/.claude/youtube/voice.md` bawaan.
4. `yt-seo/SKILL.md`: blok duplikat pada bagian `compete`/`track` dibuang.
5. `~/.config/opencode/skills/yt-guide/AGENTY-NOTE.md`: aturan workspace (baca saja, tanpa kredensial,
   volume rendah, tujuan artefak absolut) dan profil kanal @TomiVier.
6. `yt-script/hookscore.py`: pembacaan `hooks.json` memakai `with open(...)`, menghilangkan
   `ResourceWarning` saat modul diimpor tes.
7. `system/tests/test_youtube_skillbox.py`: 4 tes lokal (21 formula, skor hook Indonesia, berkas
   aturan, manifest artefak).

## Aturan pemakaian di workspace

- Data YouTube yang diakses bersifat publik dan **read-only**. Tidak ada login, kredensial, token,
  atau unggahan otomatis. Kredensial dilarang masuk chat/log sesuai `AGENTS.md`.
- Nonaktifkan ekspansi jaringan bila tidak diperlukan; jangan menjalankan kampanye masal atau
  mengambil data pribadi penonton. YouTube dapat membatasi (HTTP 429) pada permintaan beruntun.
- Pembuatan akun Google/YouTube tidak otomatis: memerlukan identitas pemilik, verifikasi telepon,
  dan penerimaan ToS Google.
- Setiap berkas hasil kerja user-facing ditulis ke direktori tujuan absolut yang dipilih pengguna;
  lihat `yt-guide` "Artifact Destination Policy".
- Salinan lokal MP4 dihapus setelah video dibagikan ke pengguna atau aplikasi YouTube (`yt cleanup`).
  Naskah, poster, dan bukti ukuran/hash disimpan di manifest; MP4 yang belum dibagikan tidak dihapus.

## Profil kanal @TomiVier (read-only, 28 November 2026)

9 subscriber, 12 konten (2 video panjang, 10 Shorts), 0 postingan komunitas, deskripsi
"kuliner Nusantara Indonesia", tanpa tag. Tiga Shorts teratas: "Tanpa judul" 1.188 views/21 like
(10 detik), "#tutorial beri perintah ai" 1.148/22 like (52 detik), "kapal apa yang bisa di makan??
pempek Palembang jawaban nya." 738/14 like. Video panjang: 40 dan 9 views. Temuan: konten teknologi/AI
yang mendominasi tayangan, bukan kuliner seperti deskripsi kanal.

Paket Shorts turunan: `/root/workspace/youtube-shorts/tomi-vier/SHORTS-01.md` (perintah AI, memakai video tutorial 40 detik yang sudah ada) dan `SHORTS-02.md` + `shorts-02.mp4` (pempek Palembang asli, dirender ulang dari `system/make_youtube_short_02.py`, 40 detik, 1080x1920, H.264/AAC). Short 06: `SHORTS-06.md` berisi naskah voice over, storyboard 60 detik, dan 8 prompt T2V dari pemilik kanal; `shorts-06.mp4` (60 detik, 8 scene motion graphics 2D, H.264/AAC) dirender dari `system/make_youtube_short_06.py`. Prompt T2V fotorealistik disimpan apa adanya untuk generator eksternal. Manifest: `/root/workspace/youtube-shorts/tomi-vier/manifest.json`.

## Batasan

Skill ini bukan alat resmi YouTube/Google. Skor judul dan hook adalah heuristik teks, bukan prediksi
CTR/views. Thumbnail tidak dievaluasi bila hanya teks yang diberikan. Lisensi pihak ketiga tetap
berlaku; tidak ada pembatasan lisensi atau paywall yang dihapus.
