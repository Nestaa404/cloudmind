# CloudMind Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         CloudMind System                                    │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        Telegram Users                                       │
│                    (@cloudmind_storage_bot)                                 │
└────────────────────────┬────────────────────────────────────────────────────┘
                         │
                  Upload/Command
                         │
                         ▼
          ┌──────────────────────────────────┐
          │   Telegram Bot (Python)          │
          │  - Message Handler               │
          │  - File Handler                  │
          │  - Command Handler               │
          │  - Persistent Keyboard           │
          │  - Token Generation              │
          └────────┬──────────────┬──────────┘
                   │              │
         ┌─────────▼───────┐ ┌──▼─────────────┐
         │   Storage       │ │   AI Client    │
         │   Manager       │ │  (9router API) │
         │                 │ │                │
         │ - File System   │ │ - Chat         │
         │ - SQLite DB     │ │ - File Analyze │
         │ - Quota Check   │ │ - Classification│
         └─────────┬───────┘ └──┬─────────────┘
                   │            │
          ┌────────▼────────────▼────────────┐
          │     SQLite Database              │
          │  - users table                   │
          │  - files table                   │
          │  - login_tokens table            │
          │  - user_settings table           │
          └──────────────────────────────────┘
                         │
                         ▼
          ┌──────────────────────────────────┐
          │   Web Interface (Flask)          │
          │  - Login (PIN/Token)             │
          │  - File Explorer                 │
          │  - Admin Panel                   │
          │  - API Endpoints                 │
          │  - Dark Mode UI                  │
          └──────────────────────────────────┘
                         │
                  HTTPS Tunnel
                  (Cloudflare)
                         │
                         ▼
              ┌───────────────────────┐
              │   Public Domain       │
              │   cloudmind.my.id     │
              └───────────────────────┘
                         │
              ┌──────────┴──────────┐
              │   Google Drive      │
              │   Sync (Desktop)    │
              │   G:\My Drive\      │
              └─────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        9router (Local)                                      │
│                    http://localhost:20128                                   │
│                    Model: CloudMind / uta                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. File Upload Flow

```
User Upload File
    │
    ▼
Bot Handler (get file_id)
    │
    ▼
Download file → temp path
    │
    ▼
Determine file_type (photo/video/doc/audio)
    │
    ├─→ Validate user quota
    │   └─→ Exceed → Error
    │
    ▼
Organize path: G:\My Drive\CloudMind\users\<user_id>\<type>\<YYYY-MM-DD>\
    │
    ▼
Save to storage
    │
    ▼
Send file to AI for analysis
    │
    ▼
Extract metadata (category, tags, description)
    │
    ▼
Insert metadata → SQLite
    │
    ├─→ filename
    ├─→ file_type (photo/video/document/audio)
    ├─→ file_size
    ├─→ user_id
    ├─→ upload_date
    ├─→ relative_path
    ├─→ category
    ├─→ tags (comma-separated)
    ├─→ ai_analysis
    └─→ caption
    │
    ▼
Send confirmation to user with save/discard buttons
```

### 2. AI Analysis Flow

```
File Upload or /analyze Command
    │
    ▼
Extract file info (type, path, caption)
    │
    ▼
Build prompt for CloudMind
    │
    ▼
Send to 9router: POST /v1/chat/completions
    │
    ├─→ System prompt: "You are CloudMind AI assistant..."
    ├─→ User prompt: "Analyze this file..."
    └─→ Format: JSON
    │
    ▼
Parse response
    │
    ├─→ category (photo/video/doc/audio)
    ├─→ tags (array)
    ├─→ description
    ├─→ safe_content (boolean)
    └─→ suspicious (boolean)
    │
    ▼
Update SQLite metadata
    │
    ▼
Send analysis to user
    │
    ▼
User confirms save/discard
```

### 3. Social Media Download Flow

```
User sends TikTok/Instagram/YouTube/Twitter/Facebook link
    │
    ▼
Bot detects platform
    │
    ├─→ TikTok (yt-dlp)
    ├─→ Instagram (yt-dlp)
    ├─→ YouTube (yt-dlp)
    ├─→ Twitter (yt-dlp)
    └─→ Facebook (yt-dlp)
    │
    ▼
Download with progress indicator
    │
    ▼
Save to temp folder
    │
    ▼
Send file to user with save/discard buttons
    │
    ▼
Save to storage (if confirmed)
```

### 4. Web Login Flow (Token)

```
User sends /weblogin in Telegram
    │
    ▼
Bot generates unique token
    │
    ├─→ UUID v4
    ├─→ expires_at: now + 5 minutes
    └─→ consumed: false
    │
    ▼
Insert token → SQLite login_tokens table
    │
    ▼
Send link to user: https://cloudmind.my.id/login?token=xxxxx
    │
    ▼
User clicks link in browser
    │
    ▼
Flask validates token
    │
    ├─→ Check expiry
    ├─→ Check consumed
    └─→ Check user exists
    │
    ▼
Set session cookie
    │
    ▼
Mark token as consumed
    │
    ▼
Redirect to /dashboard
    │
    ▼
User logged in
```

## Component Stack

| Layer | Component | Technology |
|-------|-----------|-----------|
| **Interface** | Telegram Bot | python-telegram-bot (v21) |
| **Web** | Web Server | Flask (Python) |
| **Storage** | File Manager | OS file system |
| **Metadata** | Database | SQLite 3 |
| **AI** | AI Client | 9router API (OpenAI-compatible) |
| **Model** | LLM | CloudMind / uta (via 9router) |
| **Tunnel** | Public Access | Cloudflare Tunnel (cloudflared) |
| **Sync** | Cloud Sync | Google Drive Desktop |

## Database Schema

### users Table

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT,
    status TEXT DEFAULT 'pending',  -- pending/approved/rejected
    is_admin BOOLEAN DEFAULT 0,
    storage_quota_mb INTEGER DEFAULT 1024,
    storage_used_mb INTEGER DEFAULT 0,
    pin_hash TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    approved_at TIMESTAMP,
    last_login TIMESTAMP
)
```

### files Table

```sql
CREATE TABLE files (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,  -- photo/video/document/audio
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
)
```

### login_tokens Table

```sql
CREATE TABLE login_tokens (
    id INTEGER PRIMARY KEY,
    token TEXT UNIQUE NOT NULL,
    user_id INTEGER NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    consumed BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
```

### user_settings Table

```sql
CREATE TABLE user_settings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL,
    auto_approve BOOLEAN DEFAULT 1,
    notification_enabled BOOLEAN DEFAULT 1,
    default_category TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
```

## File ID Formula

```python
file_id = (user_id << 16) ^ (hash(relative_path) & 0x7FFFFFFF)
```

**Purpose:** Consistent ID across bot, web, and filesystem scan.

**Example:**
- User ID: 123456789
- Relative path: `photo/2026-10-20/image.jpg`
- File ID: `(123456789 << 16) ^ (hash("photo/2026-10-20/image.jpg") & 0x7FFFFFFF)`

## Security Architecture

```
User Request
    │
    ▼
Authentication Check
    │
    ├─→ Login Required
    │   ├─→ Telegram Bot: User approved?
    │   └─→ Web: Session valid?
    │
    ├─→ Authorization
    │   ├─→ Admin check (is_admin flag)
    │   └─→ Ownership check (user_id match)
    │
    └─→ Quota Check
        └─→ storage_used < storage_quota?
    │
    ▼
Allowed/Denied
```

### Security Features

- PIN hashing: SHA256
- Login tokens: UUID v4, 5-min expiry, single-use
- Admin ID: Hardcoded (6919193520)
- Token hashing: Not stored in DB, only token hash
- Session: Flask signed cookies

## Deployment Architecture

### Local Development

```
PC User (Windows 11)
  ├─ bot/main.py [running]
  ├─ web/app.py [running]
  ├─ data/cloudmind.db [SQLite]
  ├─ 9router [localhost:20128]
  ├─ Google Drive Desktop [sync G:\My Drive\CloudMind]
  └─ Cloudflare Tunnel [public access]
```

### Multi-Device Access

```
Primary Device (PC)
  ├─ CloudMind Bot (running)
  ├─ Local Storage (G:\My Drive\CloudMind)
  └─ Sync service (auto)

Secondary Device (Phone/Tablet)
  ├─ Same Telegram Bot
  ├─ Access via web interface
  ├─ Same storage (cloud sync)
  └─ Read/write access

Tertiary Access
  ├─ Any device with browser
  ├─ Login via Telegram token
  └─ Same data (via Google Drive)
```

## File Explorer UI (Web)

### Features

- **Sidebar:** Category filter (photo/video/doc/audio)
- **Toolbar:** Search, multi-select, bulk actions
- **Breadcrumb:** Navigate folders
- **List View:** Details (name, size, date, type)
- **Search:** Real-time filtering
- **Pagination:** 20 items/page
- **Drag & Drop:** Upload files
- **Multi-select:** Checkboxes, select all
- **Bulk Actions:** Delete, move, rename
- **Progress Popup:** Upload percentage

### Dark Theme Palette

- Background: `#0f0f0f`
- Text: `#f0f0f0`
- Accent: `#3b82f6`
- Borders: `#333333` / `#404040`
- Monochrome symbols: ☁ ▢ ■ ▬ ▶ ♪ ↑ ⌕

## Admin Panel

### Features

- User list (approve, delete, set quota)
- Pending approvals queue
- System statistics (files, storage)
- User activity logs
- Bulk operations
- Quota management

## Cloudflare Tunnel Configuration

### Setup

1. Install cloudflared
2. Authenticate: `cloudflared tunnel login`
3. Create tunnel in Cloudflare dashboard
4. Add public hostname: `cloudmind.my.id`
5. Route to `localhost:5000`

### Auto-Update

- Tunnel URL stored in `tunnel_url.txt` (legacy)
- Now: Direct DNS CNAME in Cloudflare
- Bot: `get_tunnel_url()` returns `https://cloudmind.my.id`

## Storage Manager

### File Organization

```
G:\My Drive\CloudMind\users\<user_id>\<type>\<YYYY-MM-DD>\

Example:
G:\My Drive\CloudMind\users\123456789\photo\2026-10-20\image.jpg
```

### File Types

| Type | Extensions |
|------|------------|
| photo | jpg, jpeg, png, gif, bmp, webp |
| video | mp4, mov, mkv, webm, avi |
| document | pdf, doc, docx, txt, rtf, html |
| audio | mp3, wav, ogg, m4a, flac |

### Quota System

- Default: 1024 MB (1 GB)
- Set via `/admin` panel
- Checked on upload
- Tracked in `storage_used_mb` column

## Future Enhancements

1. Real-time sync with mobile app
2. Advanced search with natural language
3. File sharing between users
4. Version control for files
5. Collaborative folders
6. AI-powered auto-tagging
7. Backup to multiple cloud providers