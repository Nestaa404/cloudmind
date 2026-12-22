# Tes Deploy CloudMind di PC Windows (sebelum Proxmox)

Urutan ini untuk mencoba paket `CloudMind-lab.zip` di PC kamu sendiri.
Bot dan web adalah dua proses terpisah — masing-masing jalan di terminal sendiri.

## 1. Ekstrak

Ekstrak ZIP sampai dapat folder `CloudMind`. Boleh di mana saja, misalnya
`C:\Users\anest\CloudMind-lab\CloudMind`. Jangan menimpa folder CloudMind lama
yang sedang dipakai, supaya versi lama tetap aman.

## 2. Pasang dependency (sekali saja)

Buka terminal (PowerShell/CMD) di dalam folder `CloudMind`:

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Buat file .env

Salin `.env.example` menjadi `.env`, lalu isi:

```env
TELEGRAM_BOT_TOKEN=<token bot BARU dari BotFather>
NINE_ROUTER_API_KEY=<API key khusus CloudMind dari dashboard 9Router>
NINE_ROUTER_BASE_URL=<URL "Tunnel" dari dashboard 9Router Proxy>
NINE_ROUTER_MODEL=<model yang aktif di 9Router kamu>
ALLOWED_USER_IDS=<ID Telegram kamu>
CLOUDMIND_ADMIN_NPMS=2409020280
```

Catatan:
- Bot **tidak mau jalan** kalau `ALLOWED_USER_IDS` kosong.
- AI (web & bot) butuh aplikasi 9Router menyala + Tunnel aktif di PC ini.
- Jangan pakai token/key lama yang pernah ada di arsip bocor.

## 4. Jalankan (dua terminal)

Terminal 1 — bot (venv aktif, di folder `CloudMind`):

```bat
python bot\main.py
```

Terminal 2 — web (venv aktif, di folder `CloudMind`):

```bat
python web\app.py
```

Buka **http://localhost:5000** di browser.

File `start_cloudmind.bat` bawaan hanya berfungsi bila folder project persis di
`C:\Users\anest\CloudMind` — untuk folder lain, pakai cara dua terminal di atas.

## 5. Urutan tes

1. **Daftar** dengan NPM kamu → harus langsung masuk dashboard dan berperan admin.
2. **Upload** satu file ZIP project → muncul di daftar file & statistik.
3. **AI Assistant** di dashboard: tanya "file apa saja yang saya punya?"
   → AI menjawab dari storage kamu (pastikan 9Router + Tunnel menyala).
4. **Tautkan Telegram**: klik "Tautkan Telegram" → kirim `/tautkan <kode>` ke bot.
   - Untuk akun Telegram yang belum pernah memakai bot, kirim `/tautkan` SEBELUM `/start`.
   - Akun Telegram admin lama yang sudah punya file akan DITOLAK penggabungannya —
     itu pengaman bekerja; untuk tes tautan, pakai akun Telegram kedua.
5. **Tes dari perangkat lain** (HP/PC lain di WiFi yang sama):
   buka `http://<IP-PC>:5000` (IP PC dari perintah `ipconfig`).
   Bila Windows Firewall bertanya, izinkan untuk jaringan Private.
   Login dengan akun yang sama → file yang tadi di-upload harus terlihat.
   Ini simulasi pindah lab.

## 6. Berhenti

`Ctrl+C` di kedua terminal.

## Masalah umum

- **Port 5000 sudah dipakai** → CloudMind versi lama masih jalan; matikan dulu.
- **Bot langsung berhenti** → cek `.env`: token, `ALLOWED_USER_IDS`, API key wajib terisi.
- **AI menjawab "belum dikonfigurasi"** → `NINE_ROUTER_API_KEY` kosong di `.env`,
  atau Tunnel 9Router belum aktif.
- **Halaman tidak berubah setelah ganti file** → restart web, lalu `Ctrl+Shift+R`.
