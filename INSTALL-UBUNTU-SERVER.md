# Install CloudMind di Ubuntu Server (VM Proxmox)

Panduan dari VM kosong sampai dashboard bisa dibuka dari PC lab lain.
Target: Ubuntu Server 22.04/24.04 LTS, IP LAN statis, akses hanya dari LAN lab.

> Kredensial hanya diisi di file `.env` di server. Jangan pernah commit `.env`,
> token bot, atau API key ke GitHub. Gunakan token bot dan API key BARU —
> kredensial lama dari arsip awal dianggap sudah bocor.

## 1. Paket sistem

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip unzip git
```

Opsional: `nginx` (kalau mau dashboard di port 80 tanpa `:5000`) dan
`ffmpeg` (hanya untuk fitur simpan audio media sosial; demo inti tidak perlu).

## 2. User dan folder aplikasi

```bash
sudo useradd --system --home /opt/cloudmind --shell /usr/sbin/nologin cloudmind
sudo mkdir -p /opt/cloudmind
```

Pindahkan isi project ke `/opt/cloudmind` (pilih salah satu):

- Dari ZIP: `sudo unzip CloudMind-lab.zip -d /tmp/cm && sudo cp -a /tmp/cm/CloudMind/. /opt/cloudmind/`
  (sesuaikan kalau ZIP mengekstrak langsung tanpa subfolder `CloudMind/`)
- Dari repo privat GitHub: clone memakai akun/deploy key milikmu sendiri,
  lalu salin isinya ke `/opt/cloudmind`.

```bash
sudo chown -R cloudmind:cloudmind /opt/cloudmind
```

## 3. Virtual environment + dependensi

```bash
cd /opt/cloudmind
sudo -u cloudmind python3 -m venv venv
sudo -u cloudmind venv/bin/pip install --upgrade pip
sudo -u cloudmind venv/bin/pip install -r requirements.txt gunicorn
```

`gunicorn` sengaja di luar `requirements.txt`: web di server dijalankan mode
produksi lewat gunicorn, bukan `python web/app.py` (itu mode debug Flask).

## 4. Konfigurasi `.env`

```bash
sudo -u cloudmind cp .env.example .env
sudo -u cloudmind nano .env
sudo chmod 600 .env
```

Isi keenamnya:

| Variabel | Isi |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token bot BARU dari BotFather |
| `NINE_ROUTER_API_KEY` | API key 9Router khusus CloudMind (bukan key lama/default) |
| `NINE_ROUTER_BASE_URL` | URL **Tunnel** dari dashboard 9Router, diakhiri `/v1` (bukan `localhost`) |
| `NINE_ROUTER_MODEL` | Nama model yang aktif di 9Router |
| `ALLOWED_USER_IDS` | User ID Telegram admin (bot menolak jalan kalau kosong) |
| `CLOUDMIND_ADMIN_NPMS` | NPM yang otomatis jadi admin saat mendaftar |

Catatan: PC/jendela yang menjalankan 9Router + Tunnel harus tetap menyala
selama AI dipakai. Kalau mati, AI tidak menjawab, tapi storage/web/bot tetap jalan.

## 5. Layanan systemd

Web tidak memuat `.env` sendiri, jadi `EnvironmentFile` di bawah ini wajib —
tanpa itu `CLOUDMIND_ADMIN_NPMS` dan konfigurasi AI tidak terbaca web.

`/etc/systemd/system/cloudmind-web.service`:

```ini
[Unit]
Description=CloudMind Web
After=network.target

[Service]
User=cloudmind
WorkingDirectory=/opt/cloudmind
EnvironmentFile=/opt/cloudmind/.env
ExecStart=/opt/cloudmind/venv/bin/gunicorn --workers 2 --bind 0.0.0.0:5000 web.app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

`/etc/systemd/system/cloudmind-bot.service`:

```ini
[Unit]
Description=CloudMind Telegram Bot
After=network.target cloudmind-web.service

[Service]
User=cloudmind
WorkingDirectory=/opt/cloudmind
EnvironmentFile=/opt/cloudmind/.env
ExecStart=/opt/cloudmind/venv/bin/python bot/main.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Aktifkan:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cloudmind-web cloudmind-bot
systemctl status cloudmind-web cloudmind-bot
```

## 6. Firewall (LAN lab saja)

Ganti `192.168.1.0/24` dengan subnet LAN lab yang sebenarnya:

```bash
sudo ufw allow from 192.168.1.0/24 to any port 5000 proto tcp
sudo ufw enable
```

VM tetap butuh internet **keluar** untuk API Telegram dan endpoint Tunnel
9Router. Storage, akun, dan web-nya sendiri 100% lokal.

## 7. Verifikasi

```bash
curl -I http://localhost:5000/landing
sudo journalctl -u cloudmind-web -u cloudmind-bot -n 50 --no-pager
```

Lalu dari PC lab lain buka `http://<IP-statis-VM>:5000` dan uji berurutan:
daftar NPM → upload ZIP → tanya AI Assistant → logout/login lagi →
download ZIP → buat kode tautan Telegram → `/tautkan <kode>` ke bot →
file yang sama terlihat dari bot.

## 8. Backup dan update

- Yang wajib dibackup: folder `data/` (database + file pengguna) dan `.env`
  (simpan terpisah, jangan ikut repo).
- Update kode: salin versi baru ke `/opt/cloudmind` tanpa menimpa `data/`
  dan `.env`, lalu `sudo systemctl restart cloudmind-web cloudmind-bot`.

## Masalah umum

- **Bot langsung berhenti** → `.env` belum lengkap (`ALLOWED_USER_IDS`,
  token, atau API key kosong). Cek `journalctl -u cloudmind-bot`.
- **AI menjawab belum dikonfigurasi / gagal** → API key kosong, URL Tunnel
  berubah, atau PC sumber 9Router mati.
- **Dashboard tidak bisa dibuka dari PC lain** → IP VM berubah (pakai IP
  statis), ufw belum mengizinkan subnet lab, atau layanan web belum jalan.
- **NPM admin tidak jadi admin** → `CLOUDMIND_ADMIN_NPMS` belum terisi saat
  akun itu mendaftar; isi dulu, restart web, baru daftar.
