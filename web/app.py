import os
import sys
import sqlite3
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_file, session, redirect, url_for
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.manager import StorageManager
from storage.database import DatabaseManager

app = Flask(__name__, template_folder='templates', static_folder='static')

# Load or generate persistent secret key
secret_key_file = Path(__file__).parent / '.secret_key'
if secret_key_file.exists():
    with open(secret_key_file, 'rb') as f:
        app.secret_key = f.read()
else:
    app.secret_key = os.urandom(24)
    with open(secret_key_file, 'wb') as f:
        f.write(app.secret_key)

app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

storage = StorageManager()
db = DatabaseManager()


def resolve_user(account_key):
    """User dari kunci sesi: cocokkan telegram_id dulu, lalu NPM."""
    user = db.get_user(account_key)
    if user:
        return user
    return db.get_user_by_npm(str(account_key))


def scan_user_storage_realtime(user_id: int) -> dict:
    """Scan user storage from filesystem (realtime)"""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    stats = {
        'total_files': 0,
        'total_size_mb': 0,
        'by_type': {}
    }
    
    type_map = {
        'images': 'photo',
        'videos': 'video',
        'documents': 'document',
        'audio': 'audio'
    }
    
    if user_storage.exists():
        for folder_name, type_key in type_map.items():
            type_path = user_storage / folder_name
            if type_path.exists():
                file_count = 0
                total_size = 0
                
                for file in type_path.rglob('*'):
                    if file.is_file():
                        file_count += 1
                        total_size += file.stat().st_size
                
                if file_count > 0:
                    size_mb = total_size / (1024 * 1024)
                    stats['by_type'][type_key] = {
                        'count': file_count,
                        'size_mb': round(size_mb, 2)
                    }
                    stats['total_files'] += file_count
                    stats['total_size_mb'] += size_mb
    
    stats['total_size_mb'] = round(stats['total_size_mb'], 2)
    return stats

def get_file_by_id_realtime(user_id: int, file_id: int) -> dict:
    """Find file by ID from filesystem scan"""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    type_map = {
        'images': 'photo',
        'videos': 'video',
        'documents': 'document',
        'audio': 'audio'
    }
    
    if not user_storage.exists():
        return None
    
    for folder_name, type_key in type_map.items():
        type_path = user_storage / folder_name
        if type_path.exists():
            for file_path in type_path.rglob('*'):
                if file_path.is_file():
                    rel_path = str(file_path.relative_to(user_storage))
                    computed_id = (user_id << 16) ^ (hash(rel_path) & 0x7FFFFFFF)
                    
                    if computed_id == file_id:
                        stat = file_path.stat()
                        date_str = file_path.parent.name if file_path.parent.name.count('-') == 2 else None
                        return {
                            'id': file_id,
                            'filename': file_path.name,
                            'type': type_key,
                            'size_mb': stat.st_size / (1024 * 1024),
                            'date': date_str,
                            'path': str(file_path)
                        }
    
    return None


@app.route('/landing')
def landing():
    """Halaman perkenalan publik CloudMind."""
    return render_template('landing.html')


@app.route('/')
def index():
    """Dashboard utama"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    user = resolve_user(user_id)
    stats = scan_user_storage_realtime(user_id)
    
    return render_template('index.html', stats=stats, user=user, link_code=request.args.get('kode'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login lokal dengan NPM + password"""
    if request.method == 'POST':
        npm = request.form.get('npm', '').strip()
        password = request.form.get('password', '')

        if not npm.isdigit() or not (8 <= len(npm) <= 15):
            return render_template('login.html', error='NPM harus berupa angka 8-15 digit'), 400

        user = db.get_user_by_npm(npm)
        if not user:
            return render_template('login.html', error='NPM belum terdaftar. Silakan daftar terlebih dahulu.'), 401
        if not user.get('is_approved', False) or not user.get('is_active', True):
            return render_template('login.html', error='Akun dinonaktifkan. Hubungi admin.'), 403
        if not db.verify_local_password(npm, password):
            return render_template('login.html', error='NPM atau password salah'), 401

        session['user_id'] = int(npm)
        session.permanent = True
        return redirect(url_for('index'))

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Pendaftaran akun lokal: NPM + nama + password. Langsung aktif."""
    if request.method == 'POST':
        npm = request.form.get('npm', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not npm.isdigit() or not (8 <= len(npm) <= 15):
            return render_template('register.html', error='NPM harus berupa angka 8-15 digit'), 400
        if len(full_name) < 3:
            return render_template('register.html', error='Nama lengkap wajib diisi'), 400
        if len(password) < 8:
            return render_template('register.html', error='Password minimal 8 karakter'), 400
        if password != confirm:
            return render_template('register.html', error='Konfirmasi password tidak sama'), 400
        if db.get_user_by_npm(npm):
            return render_template('register.html', error='NPM sudah terdaftar. Silakan masuk.'), 409

        admin_npms = [x.strip() for x in os.getenv('CLOUDMIND_ADMIN_NPMS', '').split(',')]
        role = 'admin' if npm in admin_npms else 'user'
        user = db.register_local_user(npm, full_name, password, role=role)
        if not user:
            return render_template('register.html', error='Pendaftaran gagal, coba lagi.'), 500

        session['user_id'] = int(npm)
        session.permanent = True
        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/telegram/link-code', methods=['POST'])
def telegram_link_code():
    """Buat kode sekali pakai untuk menautkan akun Telegram ke akun lokal ini."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = resolve_user(session['user_id'])
    if not user:
        return redirect(url_for('login'))
    if user.get('telegram_id'):
        return redirect(url_for('index'))
    code = db.create_telegram_link_code(user['id'])
    return redirect(url_for('index', kode=code))


@app.route('/telegram/unlink', methods=['POST'])
def telegram_unlink():
    """Lepas tautan Telegram dari akun lokal ini."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = resolve_user(session['user_id'])
    if user:
        db.unlink_telegram(user['id'])
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/login-token', methods=['POST'])
def login_token():
    """Login dengan token sekali pakai dari bot"""
    token = request.form.get('token', '').strip()
    
    if not token:
        return render_template('login.html', error='Token tidak boleh kosong'), 400
    
    # Validate token
    user_data = db.validate_login_token(token)
    
    if not user_data:
        return render_template('login.html', error='Token tidak valid, expired, atau sudah digunakan'), 401
    
    # Check approval
    if not user_data.get('is_approved', False):
        return render_template('login.html', error='Akun menunggu persetujuan admin'), 403
    
    # Login success
    session['user_id'] = user_data['telegram_id']
    session.permanent = True
    return redirect(url_for('index'))

# ---------- AI Assistant (web) ----------

def _collect_user_files(account_key):
    """Daftar file user dari filesystem (id sama seperti /api/files)."""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(account_key)
    type_map = {'images': 'photo', 'videos': 'video', 'documents': 'document', 'audio': 'audio'}
    files = []
    if user_storage.exists():
        for folder_name, type_key in type_map.items():
            type_path = user_storage / folder_name
            if type_path.exists():
                for file_path in type_path.rglob('*'):
                    if file_path.is_file():
                        rel_path = str(file_path.relative_to(user_storage))
                        files.append({
                            'id': (int(account_key) << 16) ^ (hash(rel_path) & 0x7FFFFFFF),
                            'filename': file_path.name,
                            'type': type_key,
                            'size_mb': round(file_path.stat().st_size / (1024 * 1024), 2),
                        })
    return files


def _ai_tool_result(name, args, account_key):
    """Jalankan tool file untuk AI web. Return (teks hasil, daftar aksi UI)."""
    files = _collect_user_files(account_key)
    actions = []
    if name == 'list_files':
        ftype = args.get('file_type', 'all')
        limit = int(args.get('limit', 10) or 10)
        chosen = [f for f in files if ftype == 'all' or f['type'] == ftype][:limit]
        if not chosen:
            return 'Tidak ada file pada kategori tersebut.', actions
        text = "\n".join(f"- {f['filename']} ({f['type']}, {f['size_mb']} MB, id {f['id']})" for f in chosen)
        return f"Ditemukan {len(chosen)} file:\n{text}", actions
    if name == 'search_files':
        query = (args.get('query') or '').lower()
        limit = int(args.get('limit', 10) or 10)
        chosen = [f for f in files if query in f['filename'].lower()][:limit]
        if not chosen:
            return f"Tidak ada file yang cocok dengan '{query}'.", actions
        text = "\n".join(f"- {f['filename']} ({f['type']}, {f['size_mb']} MB, id {f['id']})" for f in chosen)
        return f"Hasil pencarian '{query}':\n{text}", actions
    if name == 'download_file':
        target = next((f for f in files if f['id'] == args.get('file_id')), None)
        if not target:
            return 'File tidak ditemukan.', actions
        actions.append({'type': 'download', 'file_id': target['id'],
                        'filename': target['filename'],
                        'url': f"/api/files/{target['id']}/download"})
        return f"File {target['filename']} siap diunduh lewat tombol yang ditampilkan ke user.", actions
    if name == 'delete_file':
        return ('Penghapusan tidak dijalankan dari chat demi keamanan. '
                'Minta user menghapusnya dari daftar file.'), actions
    return 'Tool tidak dikenal.', actions


@app.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    """Chat AI Assistant untuk user web (9Router, OpenAI-compatible)."""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    account_key = session['user_id']
    user = resolve_user(account_key)
    message = (request.get_json(silent=True) or {}).get('message', '').strip()
    if not message:
        return jsonify({'error': 'Pesan kosong'}), 400
    if not os.getenv('NINE_ROUTER_API_KEY'):
        return jsonify({'error': 'AI Assistant belum dikonfigurasi di server.'}), 503
    try:
        from ai.kiro_client import KiroAI
        ai = KiroAI()
    except Exception:
        return jsonify({'error': 'AI Assistant belum dikonfigurasi di server.'}), 503

    nama = (user or {}).get('first_name') or 'pengguna'
    messages = [
        {'role': 'system', 'content': (
            'Kamu CloudMind, AI Assistant pada personal cloud storage. Jawab Bahasa Indonesia, singkat dan membantu. '
            'Kamu bisa melihat file milik user lewat tools yang tersedia. '
            f'User saat ini: {nama}.')},
        {'role': 'user', 'content': message},
    ]
    try:
        result = ai.chat_with_tools(messages)
        actions = []
        rounds = 0
        while result.get('tool_calls') and rounds < 2:
            rounds += 1
            assistant_msg = {'role': 'assistant', 'content': result.get('content') or None, 'tool_calls': []}
            tool_msgs = []
            for tc in result['tool_calls']:
                fn = tc['function']
                assistant_msg['tool_calls'].append({
                    'id': tc['id'], 'type': 'function',
                    'function': {'name': fn['name'], 'arguments': __import__('json').dumps(fn.get('arguments') or {})},
                })
                text, acts = _ai_tool_result(fn['name'], fn.get('arguments') or {}, account_key)
                actions.extend(acts)
                tool_msgs.append({'role': 'tool', 'tool_call_id': tc['id'], 'content': text})
            messages = messages + [assistant_msg] + tool_msgs
            result = ai.chat_with_tools(messages)
        return jsonify({'reply': result.get('content') or 'Baik.', 'actions': actions})
    except Exception:
        return jsonify({'error': 'AI Assistant sedang tidak terjangkau. Coba lagi nanti.'}), 502


@app.route('/api/files')
def get_files():
    """API: List files user dari filesystem realtime"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    page = request.args.get('page', 1, type=int)
    file_type = request.args.get('type', None)
    query = request.args.get('q', None)
    date = request.args.get('date', None)
    limit = 20
    offset = (page - 1) * limit
    
    try:
        base_path = Path(storage.get_base_path())
        user_storage = base_path / "users" / str(user_id)
        
        # Scan filesystem untuk semua files
        all_files = []
        type_map = {
            'images': 'photo',
            'videos': 'video',
            'documents': 'document',
            'audio': 'audio'
        }
        
        if user_storage.exists():
            for folder_name, type_key in type_map.items():
                type_path = user_storage / folder_name
                if type_path.exists():
                    for file_path in type_path.rglob('*'):
                        if file_path.is_file():
                            # Get file info
                            stat = file_path.stat()
                            filename = file_path.name
                            rel_path = str(file_path.relative_to(user_storage))
                            
                            # Check filters
                            if file_type and file_type != 'all' and type_key != file_type:
                                continue
                            
                            if query and query.lower() not in filename.lower():
                                continue
                            
                            file_date = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d')
                            if date and file_date != date:
                                continue
                            
                            all_files.append({
                                'id': (user_id << 16) ^ (hash(rel_path) & 0x7FFFFFFF),
                                'filename': filename,
                                'original_filename': filename,
                                'type': type_key,
                                'size_mb': round(stat.st_size / 1024 / 1024, 2),
                                'date': file_date,
                                'path': rel_path
                            })
        
        # Sort by date descending
        all_files.sort(key=lambda x: x['date'], reverse=True)
        
        # Pagination
        total = len(all_files)
        paginated = all_files[offset:offset + limit]
        
        return jsonify({
            'files': paginated,
            'total': total,
            'page': page,
            'has_more': offset + len(paginated) < total
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """API: Realtime storage stats from filesystem"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    
    try:
        base_path = Path(storage.get_base_path())
        user_storage = base_path / "users" / str(user_id)
        
        stats = {
            'total_files': 0,
            'total_size_mb': 0,
            'by_type': {}
        }
        
        type_map = {
            'images': 'photo',
            'videos': 'video',
            'documents': 'document',
            'audio': 'audio'
        }
        
        if user_storage.exists():
            for folder_name, type_key in type_map.items():
                type_path = user_storage / folder_name
                if type_path.exists():
                    file_count = 0
                    total_size = 0
                    
                    for file in type_path.rglob('*'):
                        if file.is_file():
                            file_count += 1
                            total_size += file.stat().st_size
                    
                    if file_count > 0:
                        size_mb = total_size / (1024 * 1024)
                        stats['by_type'][type_key] = {
                            'count': file_count,
                            'size_mb': round(size_mb, 2)
                        }
                        stats['total_files'] += file_count
                        stats['total_size_mb'] += size_mb
        
        stats['total_size_mb'] = round(stats['total_size_mb'], 2)
        
        # Get quota
        user = resolve_user(user_id)
        quota_mb = user.get('storage_quota_mb', 1024) if user else 1024
        
        return jsonify({
            'total_files': stats['total_files'],
            'total_size_mb': stats['total_size_mb'],
            'quota_mb': quota_mb,
            'usage_percent': round((stats['total_size_mb'] / quota_mb * 100), 1) if quota_mb > 0 else 0,
            'by_type': stats['by_type']
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/search')
def search_files():
    """API: Search files user"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    query = request.args.get('q', '')
    if not query or len(query) < 2:
        return jsonify({'error': 'Query minimal 2 karakter'}), 400
    
    try:
        results = db.search_files(query=query, user_id=user_id, limit=20)
        files = []
        for row in results:
            files.append({
                'id': row[0],
                'filename': row[2],
                'type': row[3],
                'size_mb': round(row[5] / 1024 / 1024, 2),
                'date': row[7][:10],
                'path': row[4]
            })
        return jsonify({'files': files})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/folders')
def get_folders():
    """API: Folder structure dengan jumlah file per folder"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    # Debug: log paths
    import logging
    logging.info(f"API /api/folders - user_id: {user_id}")
    logging.info(f"API /api/folders - base_path: {base_path}")
    logging.info(f"API /api/folders - user_storage exists: {user_storage.exists()}")
    
    if not user_storage.exists():
        return jsonify({'folders': {}})
    
    try:
        folders = {}
        
        # Iterasi tipe file - map database types to folder names
        type_map = {
            'photo': 'images',
            'video': 'videos', 
            'document': 'documents',
            'audio': 'audio'
        }
        
        for db_type, folder_name in type_map.items():
            type_path = user_storage / folder_name
            if not type_path.exists():
                continue
            
            folders[db_type] = []
            
            # Iterasi folder tanggal
            for date_folder in sorted(type_path.iterdir(), reverse=True):
                if date_folder.is_dir():
                    file_count = len(list(date_folder.glob('*')))
                    if file_count > 0:
                        total_size = sum(f.stat().st_size for f in date_folder.glob('*') if f.is_file())
                        folders[db_type].append({
                            'date': date_folder.name,
                            'count': file_count,
                            'size_mb': round(total_size / 1024 / 1024, 2)
                        })
        
        return jsonify({'folders': folders})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/by-type')
def files_by_type():
    """API: Files grouped by type (realtime scan)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    try:
        stats_data = scan_user_storage_realtime(user_id)
        
        # Convert to expected format
        stats = {
            'images': stats_data['by_type'].get('photo', {}).get('count', 0),
            'videos': stats_data['by_type'].get('video', {}).get('count', 0),
            'documents': stats_data['by_type'].get('document', {}).get('count', 0),
            'audio': stats_data['by_type'].get('audio', {}).get('count', 0),
        }
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/upload', methods=['POST'])
def upload_file():
    """Upload file dari web"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Nama file kosong'}), 400
    
    try:
        # Tentukan tipe file dari extension
        ext = Path(file.filename).suffix.lower()
        if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
            file_type = 'photo'
        elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
            file_type = 'video'
        elif ext in ['.mp3', '.wav', '.ogg', '.flac']:
            file_type = 'audio'
        else:
            file_type = 'document'
        
        # Simpan file
        filename = Path(file.filename).name
        destination = storage.get_storage_path(file_type, filename, user_id=user_id)
        file.save(str(destination))
        
        # Register ke database
        file_size = destination.stat().st_size
        db.add_file(
            filename=destination.name,
            original_filename=filename,
            file_type=file_type,
            file_path=str(destination),
            file_size=file_size,
            user_id=user_id,
            caption=request.form.get('caption', '')
        )
        
        return jsonify({
            'success': True,
            'message': f'File {filename} berhasil diupload',
            'file': {
                'filename': filename,
                'type': file_type,
                'size_mb': round(file_size / 1024 / 1024, 2)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/<int:file_id>/download')
def download_file(file_id):
    """Download file"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    try:
        file_info = get_file_by_id_realtime(user_id, file_id)
        
        if not file_info:
            return jsonify({'error': 'File tidak ditemukan'}), 404
        
        file_path = Path(file_info['path'])
        if file_path.is_file():
            return send_file(str(file_path), as_attachment=True, download_name=file_info['filename'])
        else:
            return jsonify({'error': 'File tidak ada'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/<int:file_id>', methods=['DELETE'])
def delete_file(file_id):
    """Hapus file fisik dari filesystem"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    
    try:
        file_info = get_file_by_id_realtime(user_id, file_id)
        
        if not file_info:
            return jsonify({'error': 'File tidak ditemukan'}), 404
        
        file_path = Path(file_info['path'])
        if file_path.is_file():
            os.remove(file_path)
            return jsonify({'success': True, 'message': f'File {file_info["filename"]} berhasil dihapus'})
        else:
            return jsonify({'error': 'File sudah tidak ada'}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
