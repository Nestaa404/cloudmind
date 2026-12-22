# CloudMind API Documentation

## Overview

CloudMind punya tiga layer API:

1. **Telegram Bot** - User interaction via chat & files
2. **Web API** - REST endpoints untuk file & admin
3. **AI Assistant** - 9router OpenAI-compatible API

## Telegram Bot Commands

### User Commands

| Command | Output |
|---------|--------|
| `/start` | Welcome, cek status user (pending/approved) |
| `/help` | List semua command |
| `/myid` | Tampilkan Telegram user ID |
| `/storage` | Storage stats (used/quota) |
| `/cloud` | File browser inline preview |
| `/chat <text>` | Chat dengan AI |
| `/weblogin` | Generate token login ke web |
| `/setpin <code>` | Set 6-digit PIN untuk web login |

### File Upload (All Types Supported)

Send file ke bot → bot analyze dengan AI → confirm buttons (Save/Discard)

**Types:**
- Photo: jpg, jpeg, png, gif, bmp, webp
- Video: mp4, mov, mkv, webm, avi
- Document: pdf, doc, docx, txt, rtf, html
- Audio: mp3, wav, ogg, m4a, flac

**Flow:**
1. User send file
2. Bot download & extract metadata
3. Send ke AI untuk analyze
4. Show analysis + Save/Discard buttons
5. Save → storage + DB metadata
6. Discard → delete temp file

### Social Media Download

Send link dari: TikTok, Instagram, YouTube, Twitter, Facebook

Bot download dengan progress indicator → show file → confirm save/discard

**Status:**
- Instagram: ✅ Working
- YouTube: ✅ Working
- Twitter: ✅ Working
- Facebook: ✅ Working
- TikTok: ⚠️ Broken (API changes)

### Admin Commands

| Command | Function |
|---------|----------|
| `/admin` | Open admin panel (admin only) |

## Web API Endpoints

**Base URL:** `https://cloudmind.my.id`

### Authentication

#### 1. Token Login

**Request:**
```
POST /login-token
Content-Type: application/json

{
  "token": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

**Response (200):**
```json
{
  "success": true,
  "user_id": 123456789,
  "message": "Login successful"
}
```

**Response (400/401):**
```json
{
  "success": false,
  "error": "Token invalid/expired/consumed"
}
```

**Notes:**
- Token generated via `/weblogin` command
- Expiry: 5 minutes
- Single-use only
- Session cookie set after successful login

#### 2. PIN Login

**Request:**
```
POST /login
Content-Type: application/json

{
  "telegram_id": 123456789,
  "pin": "654321"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Login successful"
}
```

**Notes:**
- PIN hashed SHA256
- Session cookie set
- If PIN not set → error

### File API

#### Get File List

**Request:**
```
GET /api/files?type=photo&page=1&limit=20
```

**Query Params:**
- `type`: photo|video|document|audio|all (default: all)
- `page`: page number (default: 1)
- `limit`: items per page (default: 20)
- `search`: search filename

**Response (200):**
```json
{
  "success": true,
  "files": [
    {
      "id": "file_id_hash",
      "filename": "image.jpg",
      "original_filename": "my_photo.jpg",
      "file_type": "photo",
      "file_size": 2048576,
      "upload_date": "2026-10-20T14:30:00Z",
      "category": "landscape",
      "tags": ["mountain", "sunset"],
      "caption": "Beautiful sunset",
      "download_url": "/api/files/file_id/download"
    }
  ],
  "total": 156,
  "page": 1,
  "total_pages": 8
}
```

#### Download File

**Request:**
```
GET /api/files/<file_id>/download
```

**Response:**
- 200: File content (binary)
- 404: File not found
- 403: Not authorized

#### Delete File

**Request:**
```
DELETE /api/files/<file_id>
Content-Type: application/json

{}
```

**Response (200):**
```json
{
  "success": true,
  "message": "File deleted"
}
```

#### Bulk Delete

**Request:**
```
POST /api/files/bulk-delete
Content-Type: application/json

{
  "file_ids": ["id1", "id2", "id3"]
}
```

**Response (200):**
```json
{
  "success": true,
  "deleted": 3,
  "message": "3 files deleted"
}
```

#### Upload File

**Request:**
```
POST /api/files/upload
Content-Type: multipart/form-data

file: <binary>
caption: "Optional caption"
```

**Response (200):**
```json
{
  "success": true,
  "file_id": "hash_id",
  "filename": "image.jpg",
  "file_size": 2048576
}
```

#### Storage Stats

**Request:**
```
GET /api/stats
```

**Response (200):**
```json
{
  "user_id": 123456789,
  "storage_used_mb": 512.5,
  "storage_quota_mb": 1024,
  "storage_percent": 50,
  "file_count": 156,
  "breakdown": {
    "photo": {"count": 80, "size_mb": 250},
    "video": {"count": 15, "size_mb": 200},
    "document": {"count": 45, "size_mb": 50},
    "audio": {"count": 16, "size_mb": 12.5}
  }
}
```

### Admin API (Admin Only)

#### Get Users

**Request:**
```
GET /api/admin/users?status=all&page=1
```

**Query Params:**
- `status`: pending|approved|rejected|all
- `page`: page number

**Response (200):**
```json
{
  "success": true,
  "users": [
    {
      "user_id": 123456789,
      "username": "john_doe",
      "full_name": "John Doe",
      "status": "pending",
      "is_admin": false,
      "storage_quota_mb": 1024,
      "storage_used_mb": 256,
      "created_at": "2026-10-10T10:00:00Z",
      "approved_at": null
    }
  ],
  "total": 45
}
```

#### Approve User

**Request:**
```
POST /api/admin/users/<user_id>/approve
```

**Response (200):**
```json
{
  "success": true,
  "message": "User approved"
}
```

#### Delete User

**Request:**
```
DELETE /api/admin/users/<user_id>
```

**Response (200):**
```json
{
  "success": true,
  "message": "User deleted",
  "files_deleted": 42
}
```

#### Set Storage Quota

**Request:**
```
PUT /api/admin/users/<user_id>/quota
Content-Type: application/json

{
  "quota_mb": 2048
}
```

**Response (200):**
```json
{
  "success": true,
  "new_quota": 2048
}
```

#### Get Statistics

**Request:**
```
GET /api/admin/stats
```

**Response (200):**
```json
{
  "total_users": 45,
  "active_users": 38,
  "pending_approvals": 7,
  "total_files": 2345,
  "total_storage_mb": 5678,
  "total_quota_mb": 10240,
  "breakdown": {
    "photo": {"count": 1200, "size_mb": 3000},
    "video": {"count": 300, "size_mb": 2000},
    "document": {"count": 700, "size_mb": 500},
    "audio": {"count": 145, "size_mb": 178}
  }
}
```

## File Structure

```
G:\My Drive\CloudMind\
└── users\
    └── <telegram_id>\
        ├── photo\<YYYY-MM-DD>\
        │   ├── img_a1b2c3d4.jpg
        │   └── img_e5f6g7h8.png
        ├── video\<YYYY-MM-DD>\
        │   └── vid_i9j0k1l2.mp4
        ├── document\<YYYY-MM-DD>\
        │   ├── doc_m3n4o5p6.pdf
        │   └── doc_q7r8s9t0.docx
        └── audio\<YYYY-MM-DD>\
            └── aud_u1v2w3x4.mp3
```

**File ID Formula:**
```python
file_id = (user_id << 16) ^ (hash(relative_path) & 0x7FFFFFFF)
```

**Storage Path Convention:**
```
relative_path: photo/2026-10-20/img_hash.jpg
full_path: G:\My Drive\CloudMind\users\123456789\photo\2026-10-20\img_hash.jpg
```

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

## AI Features

### 1. File Analysis

**Request:**
```python
ai.analyze_file_with_caption(file_path, file_type, caption)
```

**Returns:**
```json
{
  "category": "landscape",
  "tags": ["mountain", "sunset", "nature"],
  "description": "Beautiful mountain landscape at sunset",
  "safe_content": true,
  "suspicious": false
}
```

### 2. Image Analysis

**Request:**
```python
ai.image_analysis(image_path)
```

**Returns:**
```json
{
  "description": "A person smiling at the camera",
  "objects": ["person", "face", "background"],
  "quality": "high"
}
```

### 3. Chat Assistant

**Request:**
```python
ai.chat(prompt, system_prompt=None, history=[])
```

**Returns:**
```
[AI response text]
```

**Features:**
- Conversation history per user
- Tool support (file search, storage info)
- Context-aware responses

## Error Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad request (invalid params) |
| 401 | Unauthorized (not logged in) |
| 403 | Forbidden (not authorized) |
| 404 | Not found |
| 413 | File too large |
| 500 | Server error |

**Error Response:**
```json
{
  "success": false,
  "error": "Error message",
  "code": "ERROR_CODE"
}
```

## Rate Limiting

- API: No hard limit (per-user quota check)
- File upload: Max 100MB per file
- Storage quota: Per-user (default 1GB)
- Token expiry: 5 minutes

## Configuration

**Telegram Bot:**
- Token: `.env` TELEGRAM_BOT_TOKEN
- Admin ID: `.env` ADMIN_USER_ID (default: 6919193520)

**9router:**
- Base URL: `http://localhost:20128/v1`
- Model: `CloudMind` or `uta`
- Timeout: 60 seconds

**Web Server:**
- Host: `0.0.0.0`
- Port: `5000`
- Debug: `False` (production)

**Cloudflare Tunnel:**
- Domain: `cloudmind.my.id`
- Route: `localhost:5000`
- Status: Check Tunnel dashboard
