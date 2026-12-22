# CloudMind - Personal Cloud Storage dengan AI Assistant via Telegram

Project untuk mata kuliah Cloud Computing.

## Deskripsi

CloudMind adalah sistem personal cloud storage yang memungkinkan pengguna untuk menyimpan, mengorganisir, dan mengelola file melalui bot Telegram dengan bantuan AI Assistant.

## Fitur

- 📤 Upload file via Telegram (foto, video, dokumen)
- 📁 Auto-organize berdasarkan tipe dan tanggal
- 🤖 AI Assistant untuk klasifikasi dan analisis file
- 💾 Database metadata untuk pencarian
- 🔒 Private bot dengan whitelist user ID

## Teknologi

- **Backend**: Python 3.9+
- **Bot**: python-telegram-bot
- **AI**: uta via 9router API
- **Database**: SQLite
- **Storage**: Local filesystem

## Instalasi

1. Clone/download project ini
2. Copy `.env.example` ke `.env`
3. Isi credential di `.env`:
   ```
   TELEGRAM_BOT_TOKEN=<dari @BotFather>
   NINE_ROUTER_API_KEY=<dari dashboard 9router>
   ALLOWED_USER_IDS=<user ID Telegram kamu>
   ```
4. Run:
   ```bash
   python main.py
   ```
5. Pilih option 4 untuk full setup & run

## Struktur Project

```
CloudMind/
├── boyt/                 # Telegram bot code
│   └── main.p         # Bot handler
├── ai/                  # AI integration
│   └── kiro_client.py  # 9router API client
├── storage/             # File management
│   ├── manager.py      # Storage operations
│   └── database.py     # Metadata DB
├── data/                # File storage
├── config/              # Configuration
├── docs/                # Documentation
├── main.py             # Entry point
├── requirements.txt    # Dependencies
└── .env                # Credentials (jangan commit!)
```

## Penggunaan Bot

Command Telegram:
- `/start` - Mulai bot
- `/help` - Bantuan
- `/myid` - Tampilkan user ID
- `/storage` - Info storage

Kirim file (foto/video/dokumen) untuk disimpan dan dianalisis.

## Anggota Kelompok

- Anesta Sotia Kurniawansyah (2409020280)

## Dosen Pengampu

Mata Kuliah: Cloud Computing

## Lisensi

Educational project untuk tugas kuliah.
