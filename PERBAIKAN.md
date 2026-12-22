# CloudMind — Catatan Perbaikan (2 Desember 2026)

Versi ini adalah salinan project CloudMind dari `CloudMind.rar`, dengan fokus
perbaikan di web dashboard (`web/`). Kode bot Telegram, storage, dan database
**tidak diubah perilakunya** — semua API di `web/app.py` tetap sama persis,
jadi cara menjalankan project tidak berubah.

---

## 1. Yang paling mendesak: kredensial asli bocor di dalam project

Ini bukan soal UI, tapi ini kekurangan paling berbahaya yang ditemukan:

- `.env.example` isinya **token bot Telegram asli dan API key 9Router asli**,
  bukan contoh placeholder. File "example" justru file yang paling sering
  dibagikan orang.
- Token yang sama juga tertulis di `docs/NASKAH_PRESENTASI.md`.
- Arsip RAR yang dibagikan juga memuat `.env` asli, `web/.secret_key`,
  database pengguna (`data/cloudmind.db`), dan file-file pengguna.

**Sudah diperbaiki di versi ini:** semua token diganti placeholder,
`.env` / `.secret_key` / database / file pengguna **tidak ikut** dalam paket,
dan `.gitignore` ditambah `web/.secret_key`, `bot/data/`, `*.rar`, `*.zip`.

**Yang harus kamu lakukan sendiri (tidak bisa diwakilkan):**
1. Revoke token bot lewat @BotFather (`/revoke`), buat token baru.
   Token lama sudah tersebar lewat link Drive dan harus dianggap bocor.
2. Ganti API key 9Router dari dashboard-nya.
3. Isi token baru hanya di `.env` lokal (salin dari `.env.example` baru).
4. Kalau membagikan project lagi, bagikan versi bersih ini — jangan RAR
   folder project yang sedang dipakai (di dalamnya selalu ada `.env`).

---

## 2. UI/UX — kenapa dulu terlihat "AI slop", dan sekarang jadi apa

Tanda-tanda slop di versi lama:

- Tema generik: hitam `#0f0f0f` + biru `#3b82f6`, gradien di tombol dan
  progress bar, sudut 12–16px, bayangan glow di mana-mana.
- Logo hasil generate AI (awan + otak + sirkuit + panah Telegram + gradien
  neon, 197 KB) dipakai sebagai identitas utama.
- Ikon emoji untuk semua hal (folder, file, tombol hapus cuma ikon tempat
  sampah tanpa label).
- Campur bahasa: halaman `lang="id"` tapi isinya Inggris
  ("All Files", "Loading files...", "My Cloud").
- `style.css` berisi **dua tema utuh yang ditumpuk** (±2.000 baris): tema
  gelap, lalu di bawahnya tema terang yang menimpa dengan variabel yang
  tidak pernah didefinisikan (`--bg-white`, `--primary-400`, `--danger-50`,
  dst.) dan sintaks rusak `var(rgba(59, 130, 246, 0.1)0)`. Hasilnya tampilan
  tidak konsisten dan sebagian gaya tidak berlaku.

Arah desain — **tema produk cloud storage** (patokan: Drive/Dropbox/OneDrive,
file manager yang memang dirancang untuk mengelola file):

> Catatan revisi 2 Des 2026: putaran pertama sempat memakai gaya editorial
> kertas & tinta — gaya itu cocok untuk portfolio, tapi salah tempat untuk
> aplikasi file, jadi diganti total dengan tema produk di bawah ini.

- Palet: putih `#ffffff` dan abu terang `#f8f9fa`, teks `#1f1f1f` / `#444746`,
  garis halus `#e1e3e1`, satu aksen biru `#0b57d0` dipakai seperlunya
  (tombol utama, keadaan aktif, fokus). Tanpa gradien, tanpa glow.
- Sidebar putih dengan item navigasi berbentuk pil — item aktif berlatar
  biru muda `#c2e7ff`, pola yang sama seperti Drive.
- Kolom pencarian berbentuk pil berlatar abu, membulat penuh, dengan ikon
  kaca pembesar SVG; saat fokus berubah putih dengan bayangan halus.
- Ikon jenis file adalah ikon SVG asli dengan warna per jenis dan latar
  lembut: gambar ungu, video merah, dokumen biru, audio hijau, folder
  kuning — bukan emoji, bukan lencana teks.
- Daftar file berupa tabel/list rapat bergaris bawah tipis, header kolom
  kecil, baris menyala abu saat hover dan biru muda saat dipilih.
- Statistik ditampilkan sebagai chip pil di bagian bawah; meter
  penyimpanan berupa garis tipis 4px, bukan bar tebal bergradien.
- Logo AI neon dibuang dari UI; identitasnya ikon awan SVG putih di atas
  kotak biru membulat + wordmark "CloudMind".
- Halaman login mengikuti gaya masuk produk: kartu putih membulat besar
  di latar abu terang, ikon awan di tengah, tab PIN/Token berbentuk pil.
- Semua teks antarmuka Bahasa Indonesia dan konsisten:
  "File Saya", "Cari di CloudMind", "Unggah File",
  "Gambar / Video / Dokumen / Audio".
- Halaman login tidak lagi punya CSS inline sendiri (±600 baris duplikat);
  login dan dashboard memakai satu `style.css` yang sama.

File yang ditulis ulang total: `web/static/style.css` (satu tema),
`web/templates/index.html`, `web/templates/login.html`.

---

## 3. Bug fungsional yang ikut diperbaiki (di `web/static/script.js`)

1. **Upload selalu crash di tengah.** Modal progres di HTML memakai ID
   `progress-fill`, tapi JavaScript mencari `progress-bar-fill` dari modal
   kedua yang ia buat sendiri. Sekarang JS memakai modal yang ada di HTML.
2. **Statistik dokumen selalu 0.** `loadStats()` tidak pernah mengisi
   `#stat-documents`. Sekarang semua statistik terisi, termasuk audio baru
   (`#stat-audio`) dan persen penyimpanan (`#storage-percent`, sebelumnya
   tidak pernah diperbarui juga).
3. **File di atas 20 "hilang".** API membatasi 20 file per halaman dan UI
   tidak pernah meminta halaman berikutnya. Sekarang UI mengambil semua
   halaman.
4. **Pencarian tidak bekerja di halaman utama.** Dulu mencari dari rak
   "Semua File" hanya menggambar ulang folder. Sekarang pencarian menembak
   API dan menampilkan hasil file langsung.
5. **Tombol aksi hilang di HP.** CSS lama menyembunyikan semua kolom mulai
   kolom ketiga di layar kecil — termasuk tombol Unduh/Hapus. Sekarang yang
   disembunyikan hanya kolom Jenis dan Tanggal; tombol selalu tampil, dan
   kolom pencarian tidak lagi hilang di HP.
6. **Tombol "Upload" duplikat** yang disuntikkan JavaScript 100 ms setelah
   halaman dimuat (di samping tombol Refresh) dihapus.
7. Sidebar mobile sekarang punya backdrop yang bisa diketuk untuk menutup,
   bukan pseudo-element yang menempel aneh di sidebar.

## 4. Aksesibilitas & detail kecil

- Semua tombol ikon sekarang punya `aria-label`; meter penyimpanan memakai
  `role="progressbar"`; tab login memakai `role="tablist/tab"`.
- Keadaan fokus terlihat jelas (`:focus-visible` garis aksen), area unggah
  bisa dioperasikan dengan keyboard (Enter/Spasi), dan ada dukungan
  `prefers-reduced-motion`.
- Input PIN memakai `inputmode="numeric"` dan autocomplete yang benar,
  pesan error login memakai `role="alert"`.
- Konfirmasi hapus dan semua alert sekarang Bahasa Indonesia, tanpa emoji.

## 5. Yang sengaja tidak diubah / belum dikerjakan

- `web/app.py` tidak diubah sama sekali — termasuk `debug=True` dan
  `host='0.0.0.0'` saat menjalankan langsung. Untuk pemakaian di luar
  jaringan lokal, matikan debug dulu.
- Backend `/api/files` memakai tanggal modifikasi file (mtime), bukan
  tanggal folder — itu perilaku lama, tidak diubah di putaran ini.
- Logo lama (`logo.jpg`) tidak ikut dibuang dari arsip aslimu, hanya tidak
  lagi dipakai di UI dan tidak disertakan di paket bersih ini (kecuali
  presentasi `.pptx` dan `bin/ffmpeg*.exe` juga tidak disertakan supaya
  paket ringan — ambil dari arsip aslimu bila perlu).
- Nama anggota kelompok di README masih placeholder "[Isi nama anggota
  kelompok]" — isi sebelum dikumpulkan.

## 6. Cara menjalankan versi ini

```bash
copy .env.example .env   # lalu isi token BARU hasil revoke
pip install -r requirements.txt
python web/app.py        # dashboard di http://localhost:5000
```

## 7. Verifikasi yang sudah dilakukan

- Login PIN (user uji + file contoh): halaman login 200, POST login 302 ke
  dashboard, `/api/stats` dan `/api/files` mengembalikan data yang benar.
- `script.js` lolos cek sintaks; tidak ada lagi referensi ke ID modal lama.
- Tidak ada `linear-gradient` dan tidak ada token asli tersisa di paket ini
  (sudah dipindai).
- Screenshot visual belum sempat diambil di lingkungan pengujian ini —
  buka `/login` sekali di PC-mu untuk melihat hasil akhirnya.
