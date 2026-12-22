import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path

# Use absolute path so all processes share same DB regardless of working directory
DB_PATH = str(Path(__file__).parent.parent / "data" / "cloudmind.db")

class DatabaseManager:
    """Manage file metadata database"""
    
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        Path(db_path).parent.mkdir(exist_ok=True)
        self.init_db()
    
    def init_db(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                registered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                role TEXT DEFAULT 'user',
                is_approved BOOLEAN DEFAULT 0,
                web_pin_hash TEXT
            )
        ''')
        
        # Add columns jika belum ada (untuk migration)
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN role TEXT DEFAULT "user"')
        except:
            pass
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN is_approved BOOLEAN DEFAULT 0')
        except:
            pass
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN web_pin_hash TEXT')
        except:
            pass
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN storage_quota_mb INTEGER DEFAULT 1024')
        except:
            pass
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN npm TEXT')
        except:
            pass
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN password_hash TEXT')
        except:
            pass

        # Migrasi DB lama: telegram_id dulu NOT NULL, akun lokal butuh NULL.
        # Bangun ulang tabel users bila constraint itu masih ada.
        try:
            info = cursor.execute("PRAGMA table_info(users)").fetchall()
            tg = [r for r in info if r[1] == 'telegram_id']
            if tg and tg[0][3] == 1:
                old_cols = [r[1] for r in info]
                new_cols = ['id', 'telegram_id', 'username', 'first_name', 'last_name',
                            'registered_date', 'is_active', 'role', 'is_approved',
                            'web_pin_hash', 'storage_quota_mb', 'npm', 'password_hash']
                keep = [c for c in new_cols if c in old_cols]
                cursor.execute('ALTER TABLE users RENAME TO users_old_mig')
                cursor.execute('''
                    CREATE TABLE users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        telegram_id INTEGER UNIQUE,
                        username TEXT,
                        first_name TEXT,
                        last_name TEXT,
                        registered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_active BOOLEAN DEFAULT 1,
                        role TEXT DEFAULT 'user',
                        is_approved BOOLEAN DEFAULT 0,
                        web_pin_hash TEXT,
                        storage_quota_mb INTEGER DEFAULT 1024,
                        npm TEXT UNIQUE,
                        password_hash TEXT
                    )
                ''')
                cursor.execute(
                    f"INSERT INTO users ({', '.join(keep)}) SELECT {', '.join(keep)} FROM users_old_mig")
                cursor.execute('DROP TABLE users_old_mig')
        except Exception as e:
            print(f"migrasi users dilewati: {e}")
        try:
            cursor.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_users_npm ON users(npm) WHERE npm IS NOT NULL')
        except Exception:
            pass
        
        # Files table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                user_id INTEGER,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                category TEXT,
                tags TEXT,
                ai_analysis TEXT,
                caption TEXT
            )
        ''')
        
        # Tabel kode tautan Telegram (akun lokal <-> Telegram)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS telegram_link_codes (
                code TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                used BOOLEAN DEFAULT 0
            )
        ''')

        # Login tokens table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS login_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT UNIQUE NOT NULL,
                telegram_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                used BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def register_user(self, telegram_id: int, username: str = None, 
                      first_name: str = None, last_name: str = None, 
                      role: str = 'user', is_approved: bool = None) -> int:
        """Register atau update user. Default is_approved=0 (pending)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Jika is_approved None, set 0 (pending). Admin langsung approved.
        if is_approved is None:
            is_approved = 1 if telegram_id == 6919193520 else 0
        
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name, last_name, role, is_approved)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(telegram_id) 
            DO UPDATE SET username=?, first_name=?, last_name=?, role=?, is_approved=?
        ''', (telegram_id, username, first_name, last_name, role, is_approved,
              username, first_name, last_name, role, is_approved))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return user_id
    
    def get_user(self, telegram_id: int) -> dict:
        """Get user by telegram ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, telegram_id, username, first_name, last_name, registered_date, role, is_approved, web_pin_hash, storage_quota_mb, npm
            FROM users WHERE telegram_id = ?
        ''', (telegram_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row[0],
                'telegram_id': row[1],
                'username': row[2],
                'first_name': row[3],
                'last_name': row[4],
                'registered_date': row[5],
                'role': row[6] or 'user',
                'is_approved': bool(row[7]),
                'web_pin_hash': row[8],
                'storage_quota_mb': row[9] or 1024,
                'npm': row[10]
            }
        return None
    
    def get_all_users(self) -> list:
        """Get all registered users"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, telegram_id, username, first_name, last_name, registered_date, role, is_approved, storage_quota_mb
            FROM users ORDER BY registered_date DESC
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        users = []
        for row in rows:
            users.append({
                'id': row[0],
                'telegram_id': row[1],
                'username': row[2],
                'first_name': row[3],
                'last_name': row[4],
                'registered_date': row[5],
                'role': row[6] or 'user',
                'is_approved': bool(row[7]),
                'storage_quota_mb': row[8] or 1024
            })
        
        return users

    # ---------- Akun lokal: NPM + password ----------
    @staticmethod
    def _hash_password(password: str) -> str:
        import os as _os
        salt = _os.urandom(16)
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 200_000)
        return f"pbkdf2$200000${salt.hex()}${digest.hex()}"

    @staticmethod
    def _verify_password(password: str, stored: str) -> bool:
        try:
            _algo, iters, salt_hex, digest_hex = stored.split('$')
            digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), int(iters))
            return digest.hex() == digest_hex
        except Exception:
            return False

    def register_local_user(self, npm: str, full_name: str, password: str, role: str = 'user') -> dict:
        """Daftar akun lokal baru (NPM + password). Langsung aktif."""
        if self.get_user_by_npm(npm):
            return None
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name, role, is_approved, is_active, npm, password_hash)
            VALUES (NULL, NULL, ?, ?, 1, 1, ?, ?)
        ''', (full_name, role, npm, self._hash_password(password)))
        conn.commit()
        conn.close()
        return self.get_user_by_npm(npm)

    def get_user_by_npm(self, npm: str) -> dict:
        """Ambil user berdasarkan NPM (akun lokal)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, telegram_id, username, first_name, last_name, registered_date, role, is_approved, web_pin_hash, storage_quota_mb, npm, password_hash, is_active
            FROM users WHERE npm = ?
        ''', (str(npm),))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'id': row[0], 'telegram_id': row[1], 'username': row[2],
                'first_name': row[3], 'last_name': row[4], 'registered_date': row[5],
                'role': row[6] or 'user', 'is_approved': bool(row[7]),
                'web_pin_hash': row[8], 'storage_quota_mb': row[9] or 1024,
                'npm': row[10], 'password_hash': row[11], 'is_active': bool(row[12])
            }
        return None

    def verify_local_password(self, npm: str, password: str) -> bool:
        user = self.get_user_by_npm(npm)
        if not user or not user.get('password_hash'):
            return False
        return self._verify_password(password, user['password_hash'])

    # ---------- Tautan akun lokal <-> Telegram ----------
    def create_telegram_link_code(self, user_db_id: int, ttl_minutes: int = 15) -> str:
        """Buat kode tautan sekali pakai untuk user lokal. Berlaku singkat."""
        import secrets
        from datetime import timedelta
        code = secrets.token_hex(3).upper()
        expires = (datetime.now() + timedelta(minutes=ttl_minutes)).strftime('%Y-%m-%d %H:%M:%S')
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM telegram_link_codes WHERE user_id = ? AND used = 0', (user_db_id,))
        cursor.execute(
            'INSERT INTO telegram_link_codes (code, user_id, expires_at) VALUES (?, ?, ?)',
            (code, user_db_id, expires))
        conn.commit()
        conn.close()
        return code

    def link_telegram_account(self, code: str, telegram_id: int,
                              username: str = None, first_name: str = None) -> tuple:
        """Tautkan Telegram ke akun lokal pemilik kode. Return (sukses, pesan)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'SELECT user_id, expires_at, used FROM telegram_link_codes WHERE code = ?',
            (code.strip().upper(),))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False, 'Kode tidak ditemukan. Minta kode baru dari dashboard web.'
        user_db_id, expires_at, used = row
        if used:
            conn.close()
            return False, 'Kode sudah pernah dipakai. Minta kode baru dari dashboard web.'
        if datetime.now() > datetime.strptime(expires_at, '%Y-%m-%d %H:%M:%S'):
            conn.close()
            return False, 'Kode sudah kedaluwarsa. Minta kode baru dari dashboard web.'

        cursor.execute('SELECT id, npm FROM users WHERE id = ?', (user_db_id,))
        target = cursor.fetchone()
        if not target:
            conn.close()
            return False, 'Akun pemilik kode tidak ditemukan.'

        # Telegram ini sudah menempel di akun lain?
        cursor.execute('SELECT id, npm, password_hash FROM users WHERE telegram_id = ?', (telegram_id,))
        existing = cursor.fetchone()
        if existing and existing[0] != user_db_id:
            # Akun bot lama tanpa file boleh digabung (barisnya dihapus).
            from pathlib import Path as _P
            folder = _P(self.db_path).parent / 'cloudmind_storage' / 'users' / str(telegram_id)
            has_files = folder.exists() and any(f.is_file() for f in folder.rglob('*'))
            if existing[1] is None and existing[2] is None and not has_files:
                cursor.execute('DELETE FROM users WHERE id = ?', (existing[0],))
            else:
                conn.close()
                return False, 'Telegram ini sudah terdaftar di akun lain. Hubungi admin untuk penggabungan akun.'

        cursor.execute('UPDATE users SET telegram_id = ?, username = COALESCE(?, username), first_name = COALESCE(first_name, ?) WHERE id = ?',
                       (telegram_id, username, first_name, user_db_id))
        cursor.execute('UPDATE telegram_link_codes SET used = 1 WHERE code = ?', (code.strip().upper(),))
        conn.commit()
        conn.close()
        return True, 'Akun Telegram berhasil ditautkan.'

    def unlink_telegram(self, user_db_id: int) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET telegram_id = NULL WHERE id = ?', (user_db_id,))
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed

    def set_approval(self, telegram_id: int, approved: bool) -> bool:
        """Setujui atau tolak user. Penolakan menonaktifkan akun."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET is_approved = ?, is_active = ? WHERE telegram_id = ?',
            (int(approved), int(approved), telegram_id)
        )
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed
    
    def set_web_pin(self, telegram_id: int, pin: str) -> bool:
        """Set PIN web untuk user. PIN di-hash dengan SHA256."""
        pin_hash = hashlib.sha256(pin.encode()).hexdigest()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET web_pin_hash = ? WHERE telegram_id = ?',
            (pin_hash, telegram_id)
        )
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed
    
    def verify_web_pin(self, telegram_id: int, pin: str) -> bool:
        """Verifikasi PIN web user."""
        user = self.get_user(telegram_id)
        if not user or not user.get('web_pin_hash'):
            return False
        pin_hash = hashlib.sha256(pin.encode()).hexdigest()
        return pin_hash == user['web_pin_hash']
    
    def add_file(self, filename: str, original_filename: str, file_type: str, 
                 file_path: str, file_size: int, user_id: int, 
                 category: str = None, tags: str = None, 
                 ai_analysis: str = None, caption: str = None) -> int:
        """Tambah file ke database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO files (filename, original_filename, file_type, file_path, 
                             file_size, user_id, category, tags, ai_analysis, caption)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (filename, original_filename, file_type, file_path, file_size, 
              user_id, category, tags, ai_analysis, caption))
        
        file_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return file_id
    
    def save_file(self, user_id: int, telegram_file_id: str, file_name: str, 
                  file_type: str, file_path: str, file_size: int, caption: str = None):
        """Save file (alias for add_file, compatible with bot calls)"""
        return self.add_file(
            filename=file_name,
            original_filename=file_name,
            file_type=file_type,
            file_path=file_path,
            file_size=file_size,
            user_id=user_id,
            caption=caption
        )
    
    def search_files(self, query: str = None, file_type: str = None, 
                     user_id: int = None, limit: int = 10) -> list:
        """Search files"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        sql = "SELECT * FROM files WHERE 1=1"
        params = []
        
        if query:
            sql += " AND (filename LIKE ? OR tags LIKE ? OR ai_analysis LIKE ?)"
            params.extend([f"%{query}%", f"%{query}%", f"%{query}%"])
        
        if file_type:
            sql += " AND file_type = ?"
            params.append(file_type)
        
        if user_id:
            sql += " AND user_id = ?"
            params.append(user_id)
        
        sql += " ORDER BY upload_date DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(sql, params)
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def set_storage_quota(self, telegram_id: int, quota_mb: int) -> bool:
        """Set storage quota untuk user (MB)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET storage_quota_mb = ? WHERE telegram_id = ?',
            (quota_mb, telegram_id)
        )
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed
    
    def delete_user(self, telegram_id: int) -> bool:
        """Hapus user dan semua filenya"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Ambil user_id terlebih dahulu
        cursor.execute('SELECT id FROM users WHERE telegram_id = ?', (telegram_id,))
        result = cursor.fetchone()
        if not result:
            conn.close()
            return False
        
        user_id = result[0]
        
        # Hapus semua file user
        cursor.execute('DELETE FROM files WHERE user_id = ?', (user_id,))
        
        # Hapus user
        cursor.execute('DELETE FROM users WHERE telegram_id = ?', (telegram_id,))
        
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed
    
    def toggle_user_active(self, telegram_id: int, active: bool) -> bool:
        """Enable/disable user account"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET is_active = ? WHERE telegram_id = ?',
            (int(active), telegram_id)
        )
        changed = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return changed
    
    def get_stats(self, user_id: int = None) -> dict:
        """Get storage statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute("SELECT COUNT(*), SUM(file_size) FROM files WHERE user_id = ?", (user_id,))
        else:
            cursor.execute("SELECT COUNT(*), SUM(file_size) FROM files")
        
        count, total_size = cursor.fetchone()
        total_size = total_size or 0
        
        conn.close()
        
        return {
            "total_files": count,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }
    
    def create_login_token(self, telegram_id: int) -> str:
        """Generate single-use login token, return token string"""
        import uuid
        from datetime import datetime, timedelta
        
        token = str(uuid.uuid4())
        expires_at = datetime.now() + timedelta(minutes=5)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS login_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token TEXT UNIQUE NOT NULL,
                telegram_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                used BOOLEAN DEFAULT 0
            )
        ''')
        
        # Delete old unused tokens for this user (cleanup)
        cursor.execute(
            'DELETE FROM login_tokens WHERE telegram_id = ? AND used = 0',
            (telegram_id,)
        )
        
        # Insert new token
        cursor.execute('''
            INSERT INTO login_tokens (token, telegram_id, expires_at)
            VALUES (?, ?, ?)
        ''', (token, telegram_id, expires_at))
        
        conn.commit()
        conn.close()
        
        return token
    
    def validate_login_token(self, token: str) -> dict:
        """Validate token, return user info if valid, None if invalid"""
        from datetime import datetime
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT lt.telegram_id, lt.expires_at, lt.used, u.first_name, u.username, u.is_approved
            FROM login_tokens lt
            LEFT JOIN users u ON lt.telegram_id = u.telegram_id
            WHERE lt.token = ?
        ''', (token,))
        
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        telegram_id, expires_at, used, first_name, username, is_approved = row
        
        # Check if already used
        if used:
            conn.close()
            return None
        
        # Check if expired
        expires_datetime = datetime.fromisoformat(expires_at)
        if datetime.now() > expires_datetime:
            # Delete expired token
            cursor.execute('DELETE FROM login_tokens WHERE token = ?', (token,))
            conn.commit()
            conn.close()
            return None
        
        # Mark as used (single-use)
        cursor.execute('UPDATE login_tokens SET used = 1 WHERE token = ?', (token,))
        conn.commit()
        conn.close()
        
        return {
            'telegram_id': telegram_id,
            'first_name': first_name,
            'username': username,
            'is_approved': is_approved
        }
    
    def cleanup_expired_tokens(self):
        """Remove expired tokens from database"""
        from datetime import datetime
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            'DELETE FROM login_tokens WHERE expires_at < ? OR used = 1',
            (datetime.now(),)
        )
        
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        
        return deleted
