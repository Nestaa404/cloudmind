# CloudMind Setup & Deployment Guide

## Prerequisites

- Windows 10/11
- Python 3.9+
- Telegram account
- 9router running locally (port 20128)
- Google Drive Desktop (optional, for cloud sync)
- Cloudflare account (for public domain)

## System Overview

CloudMind adalah personal cloud storage dengan AI assistant via Telegram:

```
Telegram Bot ←→ AI (9router/uta)
     ↓
Web Interface (Flask)
     ↓
Storage Manager → Google Drive Desktop → Cloud Sync
     ↓
SQLite Database (metadata)
```

**Akses:**
- Telegram Bot: `@cloudmind_bot`
- Web Interface: `https://cloudmind.my.id`
- Admin: User ID `6919193520` (auto-approved)

## Step-by-Step Setup

### 1. Telegram Bot Setup

**A. Create Bot**
1. Open Telegram, search `@BotFather`
2. Send `/newbot`
3. Bot name: `CloudMind Bot`
4. Bot username: `cloudmind_storage_bot` (must end with "bot")
5. Copy bot token

**B. Configure Commands (Optional)**
```
/setcommands
start - Mulai CloudMind
help - Bantuan perintah
myid - Tampilkan user ID
storage - Info storage
cloud - File browser
weblogin - Login ke web
admin - Panel admin (admin only)
```

### 2. 9router Setup

**A. Start 9router**
```bash
9router
# Default: http://localhost:20128
```

**B. Verify Models**
- Access: `http://localhost:20128`
- Available models: `uta`, `CloudMind`

### 3. Project Setup

```bash
cd C:\Users\anest\CloudMind

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Environment Configuration

Create `.env` in project root:

```env
# Telegram
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# 9router
NINE_ROUTER_API_KEY=your_api_key
NINE_ROUTER_BASE_URL=http://localhost:20128/v1
NINE_ROUTER_MODEL=CloudMind

# Admin User ID
ADMIN_USER_ID=6919193520

# Flask Secret Key (auto-generated)
FLASK_SECRET_KEY_PATH=.secret_key
```

### 5. Database Setup

Database auto-created on first run at:
```
C:\Users\anest\CloudMind\data\cloudmind.db
```

### 6. Storage Configuration

**Primary Storage:** `G:\My Drive\CloudMind\`

Structure:
```
G:\My Drive\CloudMind\
├── users\
│   └── <telegram_id>\
│       ├── photo\<YYYY-MM-DD>\
│       ├── video\<YYYY-MM-DD>\
│       ├── document\<YYYY-MM-DD>\
│       └── audio\<YYYY-MM-DD>
```

**Note:** Google Drive Desktop auto-syncs this folder to cloud.

### 7. Custom Domain Setup (Cloudflare Tunnel)

**A. Install Cloudflared**
```bash
# Download from: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
# Install to: C:\Program Files (x86)\cloudflared\cloudflared.exe
```

**B. Authenticate**
```bash
cloudflared tunnel login
```

**C. Create Tunnel**
1. Go to Cloudflare Zero Trust Dashboard
2. Networks → Tunnels → Create Tunnel
3. Name: `cloudmind`
4. Install connector (auto-config)

**D. Configure Public Hostname**
- Subdomain: (leave empty for root)
- Domain: `cloudmind.my.id`
- Type: HTTP
- URL: `localhost:5000`

**E. DNS Auto-Config**
Cloudflare akan auto-create CNAME record. Tidak perlu manual DNS di registrar.

### 8. Start CloudMind

**Via Batch File (Recommended)**
```bash
C:\Users\anest\CloudMind\start_cloudmind.bat
```

This starts:
1. Telegram Bot (window 1)
2. Flask Web Server (window 2)

**Manual Start**
```bash
# Terminal 1: Bot
cd C:\Users\anest\CloudMind\bot
python main.py

# Terminal 2: Web
cd C:\Users\anest\CloudMind\web
python app.py
```

### 9. Verify Installation

**Checklist:**
- [ ] Bot responds in Telegram (`/start`)
- [ ] Web accessible at `https://cloudmind.my.id`
- [ ] Token login works (`/weblogin` → click link → auto-login)
- [ ] File upload works (send photo to bot)
- [ ] AI responds (`/chat apa itu cloud`)
- [ ] Admin panel accessible (admin user only)

## User Management

### Registration Flow

1. User sends `/start` to bot
2. Bot checks if user exists in database
3. If new user:
   - Regular user → Pending approval
   - Admin ID → Auto-approved
4. Admin receives notification
5. Admin approves via `/admin` panel

### Login Methods

**Method 1: Telegram ID + PIN**
1. User sets PIN via bot: `/setpin 123456`
2. Open `https://cloudmind.my.id`
3. Enter Telegram ID + PIN
4. Login success

**Method 2: Single-Use Token (Recommended)**
1. User sends `/weblogin` in bot
2. Bot generates token (5-min expiry)
3. Bot sends link: `https://cloudmind.my.id/login?token=xxxxx`
4. User clicks link
5. Auto-login, token consumed

## Feature Overview

### Telegram Bot

| Feature | Command/Action |
|---------|----------------|
| Start | `/start` |
| Help | `/help` |
| User ID | `/myid` |
| Storage Stats | `/storage` |
| File Browser | `/cloud` |
| Web Login | `/weblogin` |
| Admin Panel | `/admin` (admin only) |
| Upload File | Send file (photo/video/document/audio) |
| Chat with AI | Send text message |
| Social Media Download | Send TikTok/Instagram/YouTube/Twitter/Facebook link |

### Web Interface

| Feature | URL |
|---------|-----|
| Login | `https://cloudmind.my.id/login` |
| Dashboard | `https://cloudmind.my.id/` |
| File Explorer | `https://cloudmind.my.id/files` |
| Admin Panel | `https://cloudmind.my.id/admin` |

### Admin Features

- User management (approve, delete, set quota)
- View pending approvals
- System statistics
- User activity logs

## Troubleshooting

### Bot tidak respond

**Check:**
1. Bot running? Check terminal window
2. Token valid? Check `.env`
3. User approved? Check `/admin` panel

### Web tidak accessible

**Check:**
1. Flask running? `netstat -ano | findstr 5000`
2. Tunnel running? Check Cloudflare dashboard
3. DNS correct? `nslookup cloudmind.my.id`

### Token login gagal

**Check:**
1. Token expired? (5-min limit)
2. Token already used? (single-use)
3. Database correct path? `C:\Users\anest\CloudMind\data\cloudmind.db`

### File upload gagal

**Check:**
1. Storage path exists? `G:\My Drive\CloudMind\`
2. User has quota? Check admin panel
3. File type supported? (photo/video/document/audio)

### AI tidak respond

**Check:**
1. 9router running? `curl http://localhost:20128/v1/models`
2. Model available? Check 9router dashboard
3. API key correct? Check `.env`

## Project Structure

```
CloudMind/
├── bot/
│   └── main.py              # Telegram bot logic
├── web/
│   ├── app.py               # Flask web server
│   ├── templates/           # HTML templates
│   └── static/              # CSS, JS, images
├── ai/
│   └── client.py            # AI client (9router)
├── storage/
│   ├── manager.py           # File management
│   └── database.py          # SQLite operations
├── data/
│   └── cloudmind.db         # Database (shared)
├── docs/
│   ├── SETUP.md
│   ├── API.md
│   ├── ARCHITECTURE.md
│   └── NASKAH_PRESENTASI.md
├── .env                     # Credentials
├── .secret_key              # Flask secret
├── start_cloudmind.bat      # Startup script
└── requirements.txt
```

## Production Notes

### Security

- Never commit `.env` or `.secret_key`
- Use strong PIN (6+ digits)
- Admin ID hardcoded, cannot be changed via web
- Tokens expire after 5 minutes
- All passwords hashed (SHA256)

### Backup

```bash
# Backup database
copy data\cloudmind.db backup\cloudmind_YYYYMMDD.db

# Google Drive auto-syncs storage
```

### Monitoring

- Bot logs: Check terminal window
- Web logs: Check terminal window
- Database: Use SQLite browser or `/api/stats`

## Support

- Bot commands: `/help` in Telegram
- API docs: `docs/API.md`
- Architecture: `docs/ARCHITECTURE.md`
