# Patch Akun Lokal NPM + Password — CloudMind

Patch ini menyesuaikan CloudMind untuk deployment di jaringan lokal lab (Proxmox),
tanpa mengubah fitur inti sesuai judul: **Personal Cloud Storage dengan AI Assistant,
akses via Telegram Bot dan Web Interface.**

## Yang berubah

1. **Pendaftaran lokal baru** — halaman `/register`: mahasiswa mendaftar dengan
   **NPM + nama lengkap + password**. Akun langsung aktif. Satu NPM hanya bisa
   didaftarkan satu kali.
2. **Login utama diganti** — halaman `/login` sekarang memakai **NPM + password**.
   Password disimpan sebagai hash PBKDF2 (tidak disimpan sebagai teks asli).
3. **Login token bot tetap ada** — form token sekali pakai dari bot Telegram
   dipindah ke bagian "Masuk dengan token bot Telegram (akun lama)" di halaman login.
   Bot Telegram dan fitur AI Assistant tidak diubah sama sekali.
4. **Folder penyimpanan per akun lokal memakai NPM** sebagai kunci folder
   (`data/cloudmind_storage/users/<NPM>/`), jadi file mahasiswa dapat dibuka dari
   komputer lab mana pun dengan akun yang sama.
5. **Migrasi database otomatis** — database lama (skema Telegram) tetap dipakai:
   tabel `users` dibangun ulang aman saat pertama jalan, data user bot lama utuh,
   kolom `npm` + `password_hash` ditambahkan.
6. **Perbaikan bug path penyimpanan** — base path storage sekarang absolut
   (sebelumnya relatif, membuat unduhan gagal bila aplikasi dijalankan dari
   folder berbeda).
7. **Konfigurasi AI untuk Proxmox** — di `.env`, `NINE_ROUTER_BASE_URL` diisi URL
   **Tunnel** dari dashboard 9Router Proxy + API key khusus. 9Router tidak perlu
   dipasang di server Proxmox.

## Konfigurasi `.env` yang relevan

```env
NINE_ROUTER_BASE_URL=https://<alamat-tunnel-kamu>/v1
NINE_ROUTER_API_KEY=<key khusus CloudMind>
NINE_ROUTER_MODEL=<model yang dipakai>
CLOUDMIND_ADMIN_NPMS=<NPM kamu>   # NPM ini otomatis jadi admin saat mendaftar
```

## Yang sudah diuji (lokal, 2026-12-09)

- Daftar akun A (NPM) → 302 langsung masuk dashboard, nama + NPM tampil.
- Upload file ZIP project → muncul di daftar file & statistik.
- Daftar dengan NPM yang sama → ditolak (409).
- Login password salah → ditolak (401).
- Akun B tidak melihat file akun A (isolasi per pengguna).
- Login ulang dari sesi baru (simulasi PC lab lain) → file akun A tetap terlihat,
  unduhan berhasil dan isinya utuh.
- Migrasi dari database skema lama → user bot lama utuh, akun lokal bisa dibuat.

## Landing page perkenalan

- Halaman publik di `/landing` (tanpa login): menjelaskan masalah yang
  diselesaikan (file tertinggal di PC lab, flashdisk, sulit lanjut di rumah),
  tiga pilar sesuai judul terdaftar, cara kerja 4 langkah, dan sasaran
  pengguna. Dari halaman login ada tautan "Apa itu CloudMind?".

## AI Assistant di dashboard web

- Panel **AI Assistant** ada di dashboard web (sebelumnya AI hanya ada di bot
  Telegram). User bisa bertanya soal file miliknya dengan bahasa biasa.
- Endpoint `POST /api/ai/chat` memakai client 9Router yang sama dengan bot
  (base URL + API key + model dari `.env`), lengkap dengan tools file:
  daftar file, cari file, dan unduh (ditampilkan sebagai tombol unduh di chat).
  Penghapusan file dari chat sengaja tidak dijalankan demi keamanan.
- Bila API key belum diisi atau endpoint AI tidak terjangkau, panel menampilkan
  pesan ramah dan seluruh fungsi storage tetap berjalan normal.
- Teruji lokal dengan endpoint AI tiruan: AI meminta daftar file, server
  menjalankannya ke storage user yang sedang login, dan AI menyusun jawabannya.

## Tautan Telegram (akses dari rumah) — versi minimal

- Di dashboard ada kartu **"Akses dari Rumah via Telegram"**: tombol
  **Tautkan Telegram** menghasilkan kode sekali pakai (berlaku 15 menit).
- Mahasiswa mengirim `/tautkan <kode>` ke bot CloudMind. Setelah tertaut, bot dan
  web membaca folder penyimpanan yang sama (kunci folder = NPM):
  file yang diunggah di lab terlihat di bot, file yang dikirim ke bot dari rumah
  muncul di web. Arahnya dua jalan (lab <-> rumah).
- Tautan bisa dilepas dari dashboard (**Lepas Tautan**).
- Bila Telegram sudah terdaftar sebagai akun bot lama yang kosong, akun lama itu
  digabungkan otomatis; bila akun bot lama memiliki file, penggabungan ditolak dan
  perlu dibantu admin (supaya tidak ada file yang hilang).

## Batasan yang disadari

- Sistem belum memverifikasi kepemilikan NPM (di luar verifikasi daftar hadir oleh
  admin). Verifikasi resmi = pengembangan lanjutan (SSO MyClass).
- Sistem project & versi per mata kuliah = pengembangan lanjutan; untuk sekarang
  backup project dilakukan sebagai file ZIP di penyimpanan pribadi.
- Fitur simpan dari tautan media sosial di bot belum diarahkan ke folder NPM
  (masih jalur lama); jalur utama kirim file dokumen/foto/video sudah diarahkan.
