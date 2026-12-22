# Naskah Presentasi CloudMind
**Personal Cloud Storage dengan AI Assistant via Telegram**

Mata Kuliah: Cloud Computing  
Tanggal: 26 Oktober 2026

---

## SLIDE 1: JUDUL & ANGGOTA

**CloudMind**  
*Personal Cloud Storage dengan AI Assistant via Telegram*

**Anggota Kelompok:**
- [Nama Anggota 1]
- [Nama Anggota 2]
- [Nama Anggota 3]

**Dosen Pengampu:**  
[Nama Dosen]

**Live Demo:**  
https://cloudmind.my.id

---

## SLIDE 2: LATAR BELAKANG

**Pembukaan:**

Selamat [pagi/siang/sore], Bapak/Ibu dosen dan teman-teman. Kami akan mempresentasikan proyek kami: **CloudMind - Personal Cloud Storage dengan AI Assistant via Telegram**.

**Permasalahan:**

Di era digital, kita hadapi masalah penyimpanan file:

1. **File tersebar** - HP, laptop, email, berbagai cloud service
2. **Sulit mencari file lama** - harus ingat nama atau scroll berjam-jam
3. **Kapasitas cloud gratis terbatas** - Google Drive 15GB, Dropbox 2GB
4. **Interface web ribet** - buka browser, login, navigasi folder
5. **Tidak ada asisten pintar** - tidak bisa tanya "cari foto pantai bulan lalu"

**Solusi CloudMind:**

Menggabungkan **cloud storage Google Drive**, **AI assistant 9router/uta**, dan **antarmuka Telegram yang familiar** - semua dalam satu bot.

---

## SLIDE 3: APA ITU CLOUDMIND?

CloudMind adalah personal cloud storage via Telegram bot dengan AI. User bisa:

- 📤 **Upload file** - foto, video, dokumen langsung dari Telegram
- 🤖 **Chat dengan AI** - tanya tentang file, analisis, info umum
- 🔍 **Cari file natural language** - "cari foto liburan Agustus"
- 💾 **Storage Google Drive** - sync otomatis ke cloud
- 🌐 **Web interface** - browse file via browser (cloudmind.my.id)
- 🎬 **Social media download** - YouTube, Instagram, Twitter, Facebook
- 👥 **Multi-user** - admin approval, quota per user
- 🔒 **Secure login** - token 5 menit atau PIN 6 digit

Semua dilakukan tanpa keluar dari Telegram.

---

## SLIDE 4: ARSITEKTUR SISTEM

**Diagram:**

```
┌──────────────────────────────────────────────────────────┐
│                    Telegram Users                        │
│                (@cloudmind_storage_bot)                  │
└─────────────────────┬────────────────────────────────────┘
                      │
           Upload/Command/Chat
                      │
                      ▼
       ┌──────────────────────────────────┐
       │   Telegram Bot (Python)          │
       │  - File Handler                  │
       │  - Command Handler               │
       │  - AI Chat Assistant             │
       │  - Token Generator               │
       └────┬──────────────┬──────────────┘
            │              │
    ┌───────▼─────┐   ┌───▼─────────────┐
    │  Storage    │   │   AI Client     │
    │  Manager    │   │  (9router API)  │
    │             │   │                 │
    │ - File I/O  │   │ - Chat          │
    │ - SQLite DB │   │ - File Analyze  │
    │ - Quota     │   │ - Tool Calls    │
    └───────┬─────┘   └───┬─────────────┘
            │             │
   ┌────────▼─────────────▼──────────┐
   │     SQLite Database              │
   │  - users                         │
   │  - files                         │
   │  - login_tokens                  │
   └──────────────────────────────────┘
            │
            ▼
   ┌──────────────────────────────────┐
   │   Web Interface (Flask)          │
   │  - Token/PIN Login               │
   │  - File Explorer (Win11 style)   │
   │  - Admin Panel                   │
   │  - Dark Mode UI                  │
   └──────────────────────────────────┘
            │
     Cloudflare Tunnel
            │
            ▼
   ┌──────────────────────────────────┐
   │   Public Domain                  │
   │   https://cloudmind.my.id        │
   └──────────────────────────────────┘
            │
            ▼
   ┌──────────────────────────────────┐
   │   Google Drive Desktop           │
   │   G:\My Drive\CloudMind          │
   │   Auto-sync ke cloud             │
   └──────────────────────────────────┘
```

---

## SLIDE 5: INTEGRASI GOOGLE DRIVE DESKTOP

**Apa itu Google Drive Desktop?**

Aplikasi resmi Google untuk sync folder lokal ke Google Drive cloud.

**Setup:**

1. Install Google Drive Desktop
2. Sign in dengan akun Google
3. Pilih folder sync: `G:\My Drive\CloudMind`
4. Auto-sync dua arah (local ↔ cloud)

**Keuntungan:**

- ✅ **Official Google app** - stabil, reliable
- ✅ **Auto-sync realtime** - perubahan langsung tersinkronisasi
- ✅ **Unlimited storage** - tergantung quota Google Workspace
- ✅ **Backup otomatis** - file aman di cloud
- ✅ **Multi-device** - akses dari mana saja
- ✅ **No setup ribet** - tidak perlu rclone atau API config

**Struktur Storage:**

```
G:\My Drive\CloudMind\
└── users\
    └── <telegram_id>\
        ├── photo\<YYYY-MM-DD>\
        │   └── img_hash.jpg
        ├── video\<YYYY-MM-DD>\
        │   └── vid_hash.mp4
        ├── document\<YYYY-MM-DD>\
        │   └── doc_hash.pdf
        └── audio\<YYYY-MM-DD>\
            └── aud_hash.mp3
```

Setiap user punya folder sendiri, file organize by tipe dan tanggal.

---

## SLIDE 6: INTEGRASI AI VIA 9ROUTER

**Apa itu 9router?**

9router adalah **local AI router** yang route request ke berbagai LLM provider dengan satu API endpoint (OpenAI-compatible).

**Kenapa 9router?**

- 🔄 **Single API** - satu interface untuk semua model
- 🏠 **Local running** - privacy terjaga, no data ke third party
- ⚡ **Fast** - latency rendah karena local
- 🔧 **Flexible** - switch model tanpa ubah code

**Model CloudMind/uta:**

Model multimodal yang bisa:
- Memahami teks dan gambar
- Generate response dalam Bahasa Indonesia
- Function calling (tool use) untuk operasi file

**Setup:**

```bash
# Start 9router
9router
# Running on http://localhost:20128

# Configure .env
NINE_ROUTER_API_KEY=your_key
NINE_ROUTER_BASE_URL=http://localhost:20128/v1
NINE_ROUTER_MODEL=CloudMind
```

**Tool Calling:**

AI bisa panggil function untuk operasi:
1. **list_files** - tampilkan daftar file
2. **search_files** - cari file by keyword
3. **get_storage_info** - info quota user
4. **download_file** - kirim file ke Telegram

Contoh:
```
User: "cari foto sunset"
AI: [call search_files("sunset")]
Bot: "🔍 Ketemu 3 foto sunset: ..."
```

---

## SLIDE 7: FITUR-FITUR CLOUDMIND

**1. File Upload & AI Analysis**
- Send file ke bot → AI analyze → confirm save/discard
- Support: photo, video, document, audio
- Auto-organize by user/type/date
- Metadata extraction & tagging

**2. AI Chat Assistant**
- Chat natural language dengan uta
- Tanya tentang file: "apa isi folder foto hari ini?"
- Operasi file: "kirim dokumen laporan.pdf"
- Pertanyaan umum: "apa itu cloud computing?"

**3. Web Interface**
- Login: Token 5-menit atau PIN 6-digit
- File explorer: Windows 11 style
- Upload progress: real-time percentage
- Multi-select: bulk delete, move, rename
- Dark theme: TipRouter style (#0f0f0f bg)
- Mobile responsive: hamburger menu

**4. Social Media Download**
- YouTube, Instagram, Twitter, Facebook (TikTok broken)
- Progress indicator saat download
- Confirm save/discard setelah download

**5. Multi-User & Admin Panel**
- User registration → pending → admin approve
- Admin ID 6919193520 auto-approved
- Set storage quota per user (default 1GB)
- User management: delete, toggle active
- Statistics: total files, storage, users

**6. Custom Domain (Cloudflare Tunnel)**
- Public access: https://cloudmind.my.id
- Cloudflare Tunnel routing
- DNS CNAME configured
- SSL/TLS encryption

---

## SLIDE 8: TEKNOLOGI YANG DIGUNAKAN

**Backend:**
- **Python 3.9+** - Programming language
- **python-telegram-bot 21.1** - Telegram Bot API
- **Flask 3.0** - Web framework
- **SQLite** - Database metadata
- **requests** - HTTP client

**AI & Cloud:**
- **uta/CloudMind model** - Multimodal LLM
- **9router** - Local AI router
- **Google Drive Desktop** - Cloud storage sync
- **Cloudflare Tunnel** - Public domain routing

**Media Processing:**
- **yt-dlp** - YouTube & social media downloader
- **Pillow 10.0** - Image processing

**Security:**
- **python-dotenv** - Environment variable
- **SHA256** - PIN hashing
- **Flask sessions** - Web authentication
- **UUID tokens** - Single-use login (5-min expiry)

**Frontend:**
- **HTML5 + CSS3** - Web UI
- **JavaScript (Vanilla)** - File explorer interactivity
- **Dark theme** - Custom CSS (#0f0f0f, #3b82f6 accent)

---

## SLIDE 9: FLOW FILE UPLOAD

**Diagram:**

```
User upload foto via Telegram
        ↓
Bot terima file & download temporary
        ↓
Extract metadata (size, type, date)
        ↓
User kirim caption? (opsional)
   ↓ Ya                ↓ No
AI analyze caption   Skip analyze
   ↓                   ↓
Show analysis    ──────→
        ↓
Tampilkan buttons: [💾 Simpan] [🗑️ Buang]
        ↓ User pilih Simpan
Organize path: G:\My Drive\CloudMind\users\{user_id}\photo\2026-10-26\
        ↓
Move file ke storage (Google Drive Desktop auto-sync)
        ↓
Insert metadata ke SQLite:
- filename, type, size, user_id
- upload_date, relative_path
- category, tags, ai_analysis, caption
        ↓
Confirm: "✅ File tersimpan (2.5 MB)"
        ↓
Delete temp file
```

**Keuntungan:**
- User control penuh (confirm sebelum save)
- AI analysis opsional (hemat resource)
- Metadata tersimpan untuk search cepat
- File fisik aman di Google Drive cloud

---

## SLIDE 10: FLOW AI CHAT WITH TOOLS

**Contoh Percakapan:**

```
User: "ada foto apa aja hari ini?"
        ↓
Bot: "🤖 CloudMind sedang menganalisis..."
        ↓
Request ke 9router API:
POST /v1/chat/completions
{
  "model": "CloudMind",
  "messages": [
    {"role": "system", "content": "Kamu CloudMind assistant..."},
    {"role": "user", "content": "ada foto apa aja hari ini?"}
  ],
  "tools": [
    {"type": "function", "function": {"name": "list_files", ...}},
    {"type": "function", "function": {"name": "search_files", ...}}
  ]
}
        ↓
uta model analyze → decide to call list_files
        ↓
Response dari 9router:
{
  "choices": [{
    "message": {
      "tool_calls": [{
        "function": {
          "name": "list_files",
          "arguments": {"file_type": "photo", "date": "today"}
        }
      }]
    }
  }]
}
        ↓
Bot execute list_files(file_type="photo", date="today")
        ↓
Query SQLite:
SELECT * FROM files
WHERE user_id=X AND file_type='photo' AND date(upload_date)=date('now')
        ↓
Return hasil: ["sunset.jpg", "family.jpg", "food.jpg"]
        ↓
Format response ke user:
"📂 Foto hari ini (3 file):
1. 🖼️ sunset.jpg (2.5 MB) - 14:30
2. 🖼️ family.jpg (3.1 MB) - 16:45
3. 🖼️ food.jpg (1.8 MB) - 19:20"
```

**Kelebihan:**
- Natural language interaction
- AI otomatis pilih fungsi yang tepat
- User tidak perlu ingat command syntax
- Extensible: tambah tool baru mudah

---

## SLIDE 11: DEMO SKENARIO

**Skenario 1: Upload & Analisis Foto**

1. User buka Telegram → chat @cloudmind_storage_bot
2. Kirim foto sunset dengan caption "ini foto apa?"
3. Bot: "🤖 Menganalisis gambar..."
4. Bot: "Foto landscape matahari terbenam dengan gradasi oranye-merah. Mood: tenang dan damai."
5. Bot tampilkan: [💾 Simpan] [🗑️ Buang]
6. User pilih "Simpan"
7. Bot: "✅ Tersimpan: photo/2026-10-26/sunset_abc123.jpg (2.5 MB)"

**Skenario 2: Web Token Login**

1. User ketik `/weblogin` di bot
2. Bot generate token (UUID, expire 5 menit)
3. Bot kirim link: "🌐 Klik untuk login: https://cloudmind.my.id/login?token=xxxxx"
4. User klik link di browser
5. Web auto-login, set session cookie
6. Redirect ke dashboard: file explorer, stats, upload

**Skenario 3: Chat & File Operations**

1. User: "ada dokumen apa aja?"
2. Bot: "📂 Dokumen kamu (3 file): laporan.pdf, tugas.docx, notes.txt"
3. User: "kirim laporan.pdf"
4. Bot: [AI call download_file("laporan.pdf")]
5. Bot: "📥 [file: laporan.pdf 1.2 MB]"

**Skenario 4: Social Media Download**

1. User paste: "https://youtube.com/watch?v=xxxxx download mp3"
2. Bot: "⏳ Mengunduh audio... 📊 45%"
3. Bot: "✅ Download selesai! song_title.mp3 (5.2 MB)"
4. Bot: [💾 Simpan] [🗑️ Buang]
5. User pilih simpan → file ke Google Drive

**Skenario 5: Admin Panel**

1. Admin ketik `/admin` di bot
2. Bot tampilkan inline menu:
   - 👥 User Management
   - 📊 Statistics
   - ⚙️ Settings
3. Admin pilih "User Management"
4. Bot show pending approvals
5. Admin approve user baru

---

## SLIDE 12: WEB INTERFACE

**File Explorer (Windows 11 Style):**

```
┌─────────────────────────────────────────────────────┐
│  ☁ CloudMind                    ⌕ Search  Profile  │
├──────────┬──────────────────────────────────────────┤
│ ☁ Cloud  │  Home > Photo > 2026-10-26             │
│          │                                          │
│ ▢ Photo  │  ☐ Name          Size      Date         │
│ ▶ Video  │  ├─────────────┬─────────┬──────────────┤
│ ■ Doc    │  ☐ sunset.jpg  │ 2.5 MB  │ 14:30       │
│ ♪ Audio  │  ☐ family.jpg  │ 3.1 MB  │ 16:45       │
│          │  ☐ food.jpg    │ 1.8 MB  │ 19:20       │
│ 📊 Stats │                                          │
│ ⚙ Admin  │  [Bulk Delete] [Move] [Download]        │
└──────────┴──────────────────────────────────────────┘
```

**Features:**
- **Sidebar:** Category filter (cloud, photo, video, doc, audio)
- **Toolbar:** Search bar, multi-select, bulk actions
- **Breadcrumb:** Navigate folders (Home > Photo > 2026-10-26)
- **List View:** Name, size, date, type
- **Pagination:** 20 items/page
- **Drag & Drop:** Upload files
- **Progress Popup:** Real-time upload percentage
- **Mobile Responsive:** Hamburger menu, simplified layout

**Dark Theme (TipRouter Style):**
- Background: `#0f0f0f` (deep black)
- Text: `#f0f0f0` (light gray)
- Accent: `#3b82f6` (blue)
- Borders: `#333333` / `#404040`
- Monochrome symbols: ☁ ▢ ■ ▬ ▶ ♪ ↑ ⌕

---

## SLIDE 13: KEUNGGULAN CLOUDMIND

**1. Interface Familiar**
- Tidak perlu install app baru
- Semua lewat Telegram yang sudah familiar
- Cross-platform: HP, tablet, PC, web browser

**2. Storage Google Drive**
- Unlimited tergantung quota Google Workspace
- Backup otomatis di cloud
- Multi-device access
- Official Google app (reliable)

**3. AI-Powered**
- Chat natural language
- File analysis otomatis
- Smart search & recommendations
- Tool calling untuk operasi

**4. Privacy & Security**
- Data di Google Drive pribadi
- AI processing local (9router)
- User isolation (folder terpisah)
- Token 5-menit single-use
- PIN SHA256 hashed
- Admin approval system

**5. Multi-Platform Access**
- Telegram bot (mobile/desktop)
- Web dashboard (browser)
- Custom domain (cloudmind.my.id)
- API-ready untuk integrasi

**6. Modern UI**
- Dark theme minimal
- Windows 11 file explorer style
- Drag & drop upload
- Real-time progress
- Mobile responsive

---

## SLIDE 14: PERBANDINGAN SOLUSI

| Fitur | CloudMind | Google Drive | Telegram Saved | Dropbox |
|-------|-----------|--------------|----------------|---------|
| Storage | Unlimited* | 15GB gratis | Unlimited | 2GB gratis |
| AI Assistant | ✅ uta | ❌ | ❌ | ❌ |
| Telegram Native | ✅ | ❌ | ✅ manual | ❌ |
| Auto Organize | ✅ | ❌ | ❌ | ❌ |
| Smart Search | ✅ AI | Basic | Basic | Basic |
| Social Media DL | ✅ | ❌ | ❌ | ❌ |
| Multi-User | ✅ | ✅ | Per account | ✅ |
| Privacy | ✅ Local AI | Cloud | Cloud | Cloud |
| Web Interface | ✅ Custom | ✅ | ❌ | ✅ |
| Custom Domain | ✅ | ❌ | ❌ | ❌ |
| Token Login | ✅ | ❌ | ❌ | ❌ |

**Kesimpulan:** CloudMind combine best of all - unlimited storage (Google Drive), familiar interface (Telegram), smart features (AI), privacy (local processing), dan modern web UI.

---

## SLIDE 15: IMPLEMENTASI CLOUD COMPUTING

**Konsep Cloud Computing yang Diterapkan:**

**1. Storage as a Service (STaaS)**
- Google Drive sebagai backend storage
- Unlimited scalability
- Pay-as-you-grow model
- Auto-sync multi-device

**2. Infrastructure as a Service (IaaS)**
- Google Drive Desktop → abstraction layer
- Transparent access ke cloud storage
- No need manage physical hardware

**3. Platform as a Service (PaaS)**
- 9router sebagai AI platform
- API-based access (OpenAI-compatible)
- Multi-model support
- Local deployment

**4. Software as a Service (SaaS)**
- CloudMind bot sebagai service
- Access via Telegram (no install)
- Web dashboard untuk management
- Custom domain (cloudmind.my.id)

**5. Karakteristik Cloud NIST:**
- ✅ **On-demand self-service** - User langsung pakai
- ✅ **Broad network access** - Via internet, any device
- ✅ **Resource pooling** - Multi-user shared infrastructure
- ✅ **Rapid elasticity** - Storage scale otomatis
- ✅ **Measured service** - Quota tracking, usage monitoring

**6. Deployment Model:**
- **Private Cloud** - User data di Google Drive pribadi
- **Hybrid Cloud** - Local AI + cloud storage

---

## SLIDE 16: ARSITEKTUR DEPLOYMENT

**Current Setup (Development):**

```
┌────────────────────────────────────────┐
│   Local PC (Windows 11)                │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  Telegram Bot (Python)           │ │
│  │  - python-telegram-bot           │ │
│  │  - Port: Telegram webhook        │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  9router (Local)                 │ │
│  │  - Port: 20128                   │ │
│  │  - Model: CloudMind/uta          │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  Web Server (Flask)              │ │
│  │  - Host: 0.0.0.0:5000            │ │
│  │  - Dark theme UI                 │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  Cloudflare Tunnel               │ │
│  │  - cloudflared                   │ │
│  │  - Route: localhost:5000         │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  Google Drive Desktop            │ │
│  │  - G:\My Drive\CloudMind         │ │
│  │  - Auto-sync to cloud            │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │  SQLite Database                 │ │
│  │  - C:\Users\...\data\*.db        │ │
│  └──────────────────────────────────┘ │
└────────────────────────────────────────┘
                    ↕
            Cloudflare Network
                    ↕
┌────────────────────────────────────────┐
│   Public Internet                      │
│   https://cloudmind.my.id              │
└────────────────────────────────────────┘
```

**Production Deployment (Future):**

```
┌──────────────────────┐
│   VPS Cloud Server   │
│   (Ubuntu 22.04)     │
│                      │
│  Docker Compose:     │
│  - cloudmind_bot     │
│  - web_dashboard     │
│  - 9router           │
│  - nginx (proxy)     │
│  - certbot (SSL)     │
└──────────────────────┘
         ↕
    Internet
         ↕
┌──────────────────────┐
│  Google Drive API    │
│  (Cloud Storage)     │
└──────────────────────┘
```

---

## SLIDE 17: STATISTIK PROJECT

**Code Statistics:**
- Total Lines: **~3,800 LOC**
- Python Files: **8 files**
- Main Components:
  - `bot/main.py`: ~1,800 lines (bot logic, all commands)
  - `web/app.py`: ~650 lines (Flask routes, API)
  - `ai/client.py`: ~400 lines (9router integration)
  - `storage/database.py`: ~450 lines (SQLite operations)
  - `storage/manager.py`: ~250 lines (file I/O)
  - `web/templates/`: 5 HTML files (login, dashboard, files, admin)
  - `web/static/`: CSS + JS (dark theme, file explorer)

**Dependencies:**
- **Core:** python-telegram-bot, Flask, requests, Pillow
- **Media:** yt-dlp
- **Security:** python-dotenv, hashlib
- **Database:** sqlite3 (built-in)

**Database:**
- 3 tables: users, files, login_tokens
- Support: multi-user, approval, quota, PIN, token login
- File ID formula: `(user_id << 16) ^ (hash(path) & 0x7FFFFFFF)`

**Features:**
- ✅ 10 user commands
- ✅ 5 admin commands
- ✅ 4 AI tool functions
- ✅ 15 web API endpoints
- ✅ Social media: 5 platforms (4 working, 1 broken)
- ✅ Custom domain via Cloudflare Tunnel
- ✅ Token login (5-min expiry, single-use)

---

## SLIDE 18: TANTANGAN & SOLUSI

**Tantangan 1: Latency AI Response**
- **Masalah:** uta model kadang lambat untuk vision analysis (5-10 detik)
- **Solusi:** 
  - Async processing (user bisa kirim command lain sambil tunggu)
  - Feedback "🤖 CloudMind sedang menganalisis..."
  - Timeout handling (30 detik max)

**Tantangan 2: Google Drive Desktop Sync**
- **Masalah:** File besar (video 500MB) sync lambat
- **Solusi:**
  - Confirm ke user setelah save lokal (tidak tunggu sync selesai)
  - Google Drive Desktop auto-retry kalau koneksi putus
  - Status sync di web dashboard

**Tantangan 3: Multi-User Concurrency**
- **Masalah:** Banyak user upload bersamaan → potential race condition
- **Solusi:**
  - User-specific folders (isolated)
  - SQLite transaction handling
  - File ID formula deterministik (no collision)

**Tantangan 4: Token Security**
- **Masalah:** Token bisa di-intercept atau bruteforce
- **Solusi:**
  - UUID v4 (128-bit random, collision minimal)
  - 5-minute expiry
  - Single-use (consumed after login)
  - HTTPS only (Cloudflare SSL)

**Tantangan 5: TikTok Download Broken**
- **Masalah:** TikTok API changes → yt-dlp extraction error
- **Solusi:**
  - Mark sebagai known limitation
  - Monitor yt-dlp updates
  - Fallback: user manual download

---

## SLIDE 19: ROADMAP & FUTURE DEVELOPMENT

**Phase 1: Current (✅ Done)**
- Telegram bot dengan semua command
- File upload & AI analysis
- Multi-user & admin approval
- Web dashboard dengan dark theme
- Custom domain (cloudmind.my.id)
- Token login (5-min single-use)
- Google Drive Desktop sync
- Social media download (4/5 platform)

**Phase 2: Short-term (1-2 bulan)**
- 🔄 File sharing antar user (generate share link)
- 🔄 OCR untuk dokumen (extract text dari PDF/image)
- 🔄 Advanced AI: auto-tagging, duplicate detection
- 🔄 Notification system (Telegram alert untuk file baru)
- 🔄 Fix TikTok download (tunggu yt-dlp update)

**Phase 3: Mid-term (3-6 bulan)**
- 🔄 Multiple cloud provider (OneDrive, Dropbox)
- 🔄 File versioning & rollback
- 🔄 Collaborative features (shared folders)
- 🔄 Public API dengan rate limiting
- 🔄 Desktop app (Electron/Tauri)

**Phase 4: Long-term (6-12 bulan)**
- 🔄 AI recommendations ("File serupa yang mungkin kamu cari")
- 🔄 Voice message transcription (Whisper model)
- 🔄 Video thumbnail generation (ffmpeg)
- 🔄 Enterprise: SSO, audit log, compliance
- 🔄 Monetization (premium storage, advanced AI)

---

## SLIDE 20: KESIMPULAN

**Apa yang Telah Kami Capai:**

CloudMind berhasil mengintegrasikan:
1. ✅ **Cloud storage** - Google Drive Desktop (auto-sync)
2. ✅ **AI assistant** - uta/CloudMind via 9router
3. ✅ **User interface** - Telegram bot + web dashboard
4. ✅ **Multi-user system** - approval, isolation, quota
5. ✅ **Public access** - Custom domain (cloudmind.my.id)
6. ✅ **Modern UI** - Dark theme, Windows 11 style

**Pembelajaran dari Project:**

- **Cloud computing principles** - STaaS, PaaS, SaaS
- **API integration** - Telegram, 9router, Google Drive
- **Security** - Token auth, PIN hashing, user isolation
- **Database design** - SQLite schema, file ID formula
- **Error handling** - Distributed system, async processing
- **UI/UX** - Dark theme, responsive design, accessibility

**Manfaat CloudMind:**

- 📱 Akses mudah via Telegram & web
- 💾 Storage unlimited (Google Drive)
- 🤖 Smart dengan AI assistant
- 🔒 Private & secure (local AI, isolated storage)
- 🌐 Public domain dengan SSL
- 👥 Multi-user dengan approval

**Kontribusi untuk Cloud Computing:**

CloudMind demonstrate **hybrid cloud architecture**:
- **Performance:** Local AI = low latency
- **Scalability:** Google Drive = unlimited storage
- **Privacy:** Data di Drive pribadi, AI local
- **Cost-effective:** 9router local = no AI API cost

---

## SLIDE 21: DEMO LIVE

**Persiapan:**

1. ✅ Bot running: `start_cloudmind.bat`
2. ✅ 9router: `http://localhost:20128`
3. ✅ Google Drive Desktop: `G:\My Drive\CloudMind` sync
4. ✅ Web: `https://cloudmind.my.id`

**Demo Sequence:**

**Part 1: Telegram Bot (3 menit)**
1. Buka Telegram → @cloudmind_storage_bot
2. `/start` → greeting & menu buttons
3. Upload foto → AI analysis → confirm save
4. `/storage` → tampilkan stats
5. Chat: "ada foto apa hari ini?" → AI response with tool call

**Part 2: Web Interface (3 menit)**
6. `/weblogin` → bot kirim link token
7. Klik link → auto-login ke cloudmind.my.id
8. Dashboard: stats, file count
9. File explorer: browse, search, pagination
10. Upload file via drag & drop → progress bar
11. Multi-select → bulk delete

**Part 3: Admin Panel (2 menit)**
12. `/admin` di Telegram → inline menu
13. User management: pending approvals
14. Statistics: total users, files, storage
15. Set quota untuk user

**Part 4: Social Media Download (2 menit)**
16. Paste YouTube link → bot download → progress
17. Confirm save → file ke storage

---

## SLIDE 22: Q&A

**Pertanyaan yang Mungkin Diajukan:**

**Q1: Kenapa pakai Google Drive Desktop, bukan API langsung?**
- **A:** Google Drive Desktop lebih simple, official app, reliable, auto-sync tanpa config ribet. Code tidak perlu handle OAuth, upload API, retry logic. Mount as local drive = transparent access.

**Q2: Apakah uta model bisa diganti ChatGPT?**
- **A:** Bisa! 9router support OpenAI provider. Tinggal ganti config `NINE_ROUTER_MODEL=gpt-4`. API interface sama (OpenAI-compatible), no code change.

**Q3: Bagaimana handle jika Google Drive Desktop crash?**
- **A:** File tetap tersimpan lokal di `G:\My Drive\CloudMind`. Restart Google Drive Desktop → auto-resume sync. Error handling: bot notify user kalau write fail.

**Q4: Apakah scalable untuk banyak user?**
- **A:** Current: good untuk 10-100 user (local 9router bottleneck). Scale: deploy ke VPS, 9router switch ke cloud AI (OpenAI/Anthropic), database upgrade PostgreSQL, load balancer.

**Q5: Bagaimana keamanan data?**
- **A:** 
  - Data encrypted by Google (at rest & in transit, AES-256)
  - PIN hashed SHA256 (no plain text)
  - User isolation (tidak bisa akses file lain)
  - Token single-use, 5-min expiry
  - HTTPS (Cloudflare SSL)
  - Bot token & API key di `.env` (not committed)

**Q6: Berapa cost untuk production?**
- **A:**
  - VPS: ~$5-10/month (DigitalOcean, Linode)
  - Google Workspace: $6/user/month (unlimited storage)
  - Cloudflare Tunnel: Free
  - Domain: ~$10/year
  - 9router cloud AI (optional): ~$20/month untuk 1M tokens
  - **Total: ~$100-200/year** (small team 5-10 user)

**Q7: Bagaimana performa AI dengan banyak request?**
- **A:** 9router local handle ~10 concurrent request. Scale: queue system, cache response untuk query berulang, switch ke cloud AI untuk peak traffic.

---

## SLIDE 23: TERIMA KASIH

**Thank You!**

CloudMind - Personal Cloud Storage dengan AI Assistant

**Live Demo:**  
🌐 https://cloudmind.my.id

**Project:**
- 📁 Repository: [GitHub jika ada]
- 📄 Documentation: `/docs` folder
- 🤖 Telegram: @cloudmind_storage_bot

**Contact:**
- Email: [email kelompok]
- Telegram: [username]

**Q&A Session**

*Silakan ajukan pertanyaan* 🙋‍♂️

---

## LAMPIRAN: TECHNICAL DETAILS

### Setup Commands

**1. Install Dependencies:**
```bash
cd C:\Users\anest\CloudMind
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**2. Setup Google Drive Desktop:**
```
1. Download Google Drive Desktop
2. Install & sign in
3. Configure sync: G:\My Drive\CloudMind
4. Verify folder accessible
```

**3. Configure Environment (.env):**
```env
# Telegram
TELEGRAM_BOT_TOKEN=<TOKEN_BOT_TELEGRAM>

# 9router
NINE_ROUTER_API_KEY=your_api_key
NINE_ROUTER_BASE_URL=http://localhost:20128/v1
NINE_ROUTER_MODEL=CloudMind

# Admin
ADMIN_USER_ID=6919193520

# Flask (auto-generated)
FLASK_SECRET_KEY_PATH=.secret_key
```

**4. Start System:**
```bash
# Via batch file (recommended)
start_cloudmind.bat

# Manual (2 terminals)
# Terminal 1: Bot
cd bot
python main.py

# Terminal 2: Web
cd web
python app.py
```

**5. Setup Cloudflare Tunnel:**
```bash
# Install cloudflared
# Download from cloudflare.com/products/tunnel

# Authenticate
cloudflared tunnel login

# Create tunnel via dashboard
# Configure public hostname:
# - Domain: cloudmind.my.id
# - Type: HTTP
# - URL: localhost:5000
```

### Database Schema

```sql
-- Users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT,
    status TEXT DEFAULT 'pending',
    is_admin BOOLEAN DEFAULT 0,
    storage_quota_mb INTEGER DEFAULT 1024,
    storage_used_mb INTEGER DEFAULT 0,
    pin_hash TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    approved_at TIMESTAMP,
    last_login TIMESTAMP
);

-- Files table
CREATE TABLE files (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    relative_path TEXT NOT NULL,
    category TEXT,
    tags TEXT,
    ai_analysis TEXT,
    caption TEXT,
    is_temp BOOLEAN DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Login tokens table
CREATE TABLE login_tokens (
    id INTEGER PRIMARY KEY,
    token TEXT UNIQUE NOT NULL,
    user_id INTEGER NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    consumed BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

### File ID Formula

```python
def generate_file_id(user_id: int, relative_path: str) -> int:
    """
    Generate consistent file ID dari user_id dan relative path.
    
    Formula: (user_id << 16) ^ (hash(relative_path) & 0x7FFFFFFF)
    
    - Bit shift 16 untuk user_id space
    - XOR dengan hash path (mask 31-bit untuk positive int)
    - Result: unique ID per user-file combination
    """
    path_hash = hash(relative_path) & 0x7FFFFFFF
    return (user_id << 16) ^ path_hash
```

### Web API Endpoints

```
# Authentication
POST /login-token              - Login via single-use token
POST /login                    - Login via Telegram ID + PIN
GET  /logout                   - Logout & clear session

# Files
GET  /api/files                - List files (paginated)
GET  /api/files/<id>/download  - Download file
POST /api/files/upload         - Upload file
DELETE /api/files/<id>         - Delete file
POST /api/files/bulk-delete    - Delete multiple files

# Stats
GET  /api/stats                - User storage statistics

# Admin (admin only)
GET  /api/admin/users          - List all users
POST /api/admin/users/<id>/approve  - Approve user
DELETE /api/admin/users/<id>   - Delete user
PUT  /api/admin/users/<id>/quota    - Set storage quota
GET  /api/admin/stats          - System statistics
```

### Monitoring & Logs

**Bot Logs:**
```bash
# View real-time logs
tail -f bot_window_output.log

# Error tracking
grep "ERROR" bot_window_output.log
```

**Web Logs:**
```bash
# Flask logs
tail -f web_window_output.log

# Access logs
grep "POST\|GET" web_window_output.log
```

**Database Query:**
```bash
# Open database
sqlite3 C:\Users\anest\CloudMind\data\cloudmind.db

# Check users
SELECT telegram_id, username, status, storage_used_mb FROM users;

# Check files
SELECT filename, file_type, file_size, upload_date FROM files LIMIT 10;

# Check tokens
SELECT token, user_id, expires_at, consumed FROM login_tokens WHERE consumed=0;
```

---

**END OF PRESENTATION**
