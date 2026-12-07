<!--
  SPDX-License-Identifier: Tom05ivier-commits-1.0
  Copyright (c) 2026 Tomi vier
  Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
-->

# Konektor OpenCode rekan (Termux / Poxet)

Fitur ini menghubungkan workspace ke dua instansi OpenCode: yang berjalan di
Android/Termux dan yang berjalan di Linux `poxet`. Sumber kebenaran alamat ada
di `config/opencode-peers.json`, dipetakan pula ke `config/tom05-connections.json`
dan `system/services.json` (layanan `monitor`, tidak dijalankan supervisor).

Tidak ada kredensial yang disimpan di registri. Token hanya dibaca dari
`OPENCODE_PEER_TOKEN` atau `OPENCODE_SERVER_PASSWORD` di environment saat relay,
TTL maksimal 300 detik, dan audit ditulis ke
`security/reports/opencode_peers.jsonl` tanpa nilai token.

## Perintah

```bash
python3 system/opencode_peer.py list
python3 system/opencode_peer.py probe
python3 system/opencode_peer.py add poxet <HOST> <PORT> --note "alamat asli"
python3 system/opencode_peer.py remove poxet
python3 system/opencode_peer.py relay termux "status sistem" --authorize --ttl 60
python3 system/opencode_peer.py chat poxet "status sistem" --authorize
```

Status yang ditemukan otomatis: `termux` di `127.0.0.1:42971` (OpenCode serve di
perangkat ini). `poxet` masih berupa placeholder `poxet.local:4096` karena alamat
aslinya belum diberikan.

## Menyiapkan instansi rekan

Di Termux/Android:

```bash
opencode serve --hostname 0.0.0.0 --port 4096
```

Di Linux poxet:

```bash
opencode serve --hostname 0.0.0.0 --port 4096
hostname -I
curl http://localhost:4096/api/health
```

Bila poxet berada di belakang NAT, gunakan tunnel, misalnya
`cloudflared tunnel --url http://localhost:4096`, lalu daftarkan URL/host hasilnya
dengan `add`. Probe memakai `/` karena `/api/health` menolak permintaan tanpa
autentikasi; HTTP 401/403 dilaporkan sebagai `auth_diperlukan`, bukan mati.

## Relai chat

Registri `config/chat_dispatch.json` memuat tiga responder baru:
`peer-opencode-status` (read-only), `peer-termux`, dan `peer-poxet`. Dua responder
relai sengaja tidak mengirim apa pun sampai pemilik menetapkan
`AGENTY_PEER_RELAY=1` dan menyediakan token di environment. Kirim manual dengan
`relay ... --authorize` tetap memerlukan token yang sama.

Setiap perubahan `system/services.json` wajib diikuti
`python3 chip/server_chip_gen.py`.
