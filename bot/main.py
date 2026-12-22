import os
import logging
import sys
import sqlite3
import shutil
import uuid
from pathlib import Path
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

ADMIN_ID = 6919193520
MODERATOR_IDS = set()  # Tambahkan ID moderator di sini.

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.manager import StorageManager
from storage.database import DatabaseManager
from ai.kiro_client import KiroAI

load_dotenv()

# Logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Config
TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
ALLOWED_USER_IDS = list(map(int, os.getenv('ALLOWED_USER_IDS', '').split(','))) if os.getenv('ALLOWED_USER_IDS') else []

# Initialize services
storage = StorageManager()
db = DatabaseManager()
ai = KiroAI()

def storage_key_for(telegram_id: int) -> int:
    """Kunci folder storage untuk user Telegram ini.
    Akun lokal (NPM) yang tertaut memakai NPM-nya sebagai kunci folder,
    sama seperti sesi web — supaya bot dan web melihat file yang sama."""
    u = db.get_user(telegram_id)
    if u and u.get('npm'):
        return int(u['npm'])
    return telegram_id


def check_user(func):
    """Decorator untuk validasi user ID"""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        # Approval dikontrol dari database, bukan ALLOWED_USER_IDS.
        # User baru tetap boleh /start agar admin bisa approve.
        # Jika ada mekanisme approval, cek is_approved
        user = db.get_user(user_id)
        if user and not user.get('is_approved', True) and user_id != ADMIN_ID:
            await update.message.reply_text("⏳ Akun Anda sedang menunggu persetujuan admin.")
            return
        return await func(update, context)
    return wrapper

def admin_only(func):
    """Decorator khusus admin"""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id != ADMIN_ID:
            await update.message.reply_text("❌ Hanya admin yang bisa menggunakan perintah ini.")
            return
        return await func(update, context)
    return wrapper

def main_menu_keyboard(is_admin=False):
    """Menu tombol tetap di chat Telegram."""
    rows = [
        ["☁️ Cloud", "💾 Storage"],
        ["🔍 Cari File", "🔑 Atur PIN"],
        ["🧹 Reset AI", "🌐 Login Web"],
        ["❓ Bantuan"],
    ]
    if is_admin:
        rows.append(["🛠️ Admin", "👥 Users"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=True)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /start - register user"""
    user = update.effective_user
    
    # Cek apakah user sudah ada
    existing = db.get_user(user.id)
    if existing and existing.get('is_approved'):
        await update.message.reply_text(
            f"👋 Halo {user.first_name or 'Pengguna'}! Selamat datang kembali.\n\n"
            f"Pilih menu tombol di bawah untuk mulai.",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(user.id == ADMIN_ID)
        )
        return
    
    # Register user (otomatis approved jika admin)
    is_new = not existing
    role = 'admin' if user.id == ADMIN_ID else 'user'
    db.register_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        role=role,
        is_approved=(user.id == ADMIN_ID)
    )
    
    # Assign storage path per Telegram user ID
    storage.get_user_storage_path(user.id)
    
    if user.id == ADMIN_ID:
        await update.message.reply_text(
            "✅ Selamat datang, Admin! Akun Anda otomatis disetujui.\n\n"
            "Gunakan /admin untuk melihat pending registrations.",
            parse_mode="Markdown"
        )
        return
    
    # Notifikasi ke admin untuk user baru
    if is_new:
        keyboard = [
            [
                InlineKeyboardButton("✅ Setujui", callback_data=f"approve_{user.id}"),
                InlineKeyboardButton("❌ Tolak", callback_data=f"reject_{user.id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"🔔 *Registrasi Baru*\n\n"
                    f"👤 Nama: {user.first_name or '-'} {user.last_name or ''}\n"
                    f"📱 Username: @{user.username or '-'}\n"
                    f"🆔 ID: `{user.id}`\n\n"
                    f"Tindakan?"
                ),
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
        except Exception as e:
            logger.error(f"Gagal mengirim notifikasi ke admin: {e}")
    
    await update.message.reply_text(
        f"👋 Halo {user.first_name or 'Pengguna'}!\n\n"
        f"⏳ Akun Anda sedang menunggu persetujuan admin.\n"
        f"Anda akan diberitahu setelah disetujui.\n\n"
        f"🆔 User ID kamu: `{user.id}`",
        parse_mode="Markdown"
    )

@check_user
async def tautkan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /tautkan <kode> - tautkan Telegram ini ke akun web (NPM)."""
    if not context.args:
        await update.message.reply_text(
            "Gunakan: /tautkan <kode>\nKode didapat dari dashboard web CloudMind, tombol 'Tautkan Telegram'.")
        return
    user = update.effective_user
    ok, msg = db.link_telegram_account(context.args[0], user.id,
                                       username=user.username, first_name=user.first_name)
    if ok:
        await update.message.reply_text(
            "✅ " + msg + "\nSekarang file di akun web kamu bisa diakses dari bot ini: "
            "lihat /cloud, kirim file untuk menyimpan, atau unduh file dari cloud.")
    else:
        await update.message.reply_text("❌ " + msg)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /help"""
    await update.message.reply_text(
        "📚 Perintah CloudMind:\n\n"
        "/start - Mulai & register\n"
        "/help - Bantuan ini\n"
        "/myid - Tampilkan user ID kamu\n"
        "/setpin <6-digit-PIN> - Atur PIN login web\n"
        "/tautkan <kode> - Tautkan akun web (NPM) ke Telegram ini\n"
        "/storage - Info storage kamu\n"
        "/cloud - Preview folder dan isi cloud\n"
        "/search <keyword> - Cari file\n"
        "/clear - Reset percakapan AI\n\n"
        "🔧 Admin:\n"
        "/admin - Panel approve user\n"
        "/users - Daftar semua user\n\n"
        "📤 Upload file untuk disimpan & dianalisis\n"
        "💬 Chat langsung dengan AI CloudMind\n"
        "🤖 AI bisa mencari, mengirim, dan menghapus file kamu"
    )

def get_tunnel_url():
    """Return custom domain URL"""
    return "https://cloudmind.my.id"


@check_user
async def weblogin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate token login web sekali pakai"""
    user_id = update.effective_user.id
    
    # Generate token
    token = db.create_login_token(user_id)
    
    # Get web URL (tunnel jika tersedia, else local)
    web_url = get_tunnel_url()
    
    await update.message.reply_text(
        f"🔐 *Token Login Web*\n\n"
        f"Token: `{token}`\n\n"
        f"⏱️ Berlaku 5 menit\n"
        f"🔒 Sekali pakai\n\n"
        f"Buka: {web_url}/login?token={token}\n\n"
        f"⚠️ Jangan share token ke siapapun!",
        parse_mode='Markdown'
    )


def get_files_by_type_realtime(user_id: int, file_type: str = "all", limit: int = 10) -> list:
    """Scan filesystem untuk files berdasarkan type"""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    files = []
    type_map = {
        'images': 'photo',
        'videos': 'video',
        'documents': 'document',
        'audio': 'audio'
    }
    
    if not user_storage.exists():
        return files
    
    if file_type == "all":
        folders = type_map.keys()
    else:
        # Find folder for this type
        folders = [k for k, v in type_map.items() if v == file_type]
    
    for folder_name in folders:
        type_path = user_storage / folder_name
        if type_path.exists():
            for file_path in type_path.rglob('*'):
                if file_path.is_file() and len(files) < limit:
                    stat = file_path.stat()
                    rel_path = str(file_path.relative_to(user_storage))
                    # Create consistent ID: user_id + rel_path hash
                    file_id = (user_id << 16) ^ (hash(rel_path) & 0x7fffffff)
                    files.append({
                        'id': file_id,
                        'filename': file_path.name,
                        'type': type_map[folder_name],
                        'size': stat.st_size,
                        'path': str(file_path),
                        'rel_path': rel_path
                    })
    
    return files[:limit]


def get_file_by_id_realtime(user_id: int, file_id: int) -> dict:
    """Find file by ID via filesystem scan"""
    files = get_files_by_type_realtime(user_id, "all", 1000)
    return next((f for f in files if f['id'] == file_id), None)


def search_files_realtime(user_id: int, query: str, limit: int = 10) -> list:
    """Search filesystem untuk files berdasarkan query"""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    files = []
    type_map = {
        'images': 'photo',
        'videos': 'video',
        'documents': 'document',
        'audio': 'audio'
    }
    
    if not user_storage.exists():
        return files
    
    query_lower = query.lower()
    for folder_name, type_key in type_map.items():
        type_path = user_storage / folder_name
        if type_path.exists():
            for file_path in type_path.rglob('*'):
                if file_path.is_file() and len(files) < limit:
                    if query_lower in file_path.name.lower():
                        stat = file_path.stat()
                        rel_path = str(file_path.relative_to(user_storage))
                        file_id = (user_id << 16) ^ (hash(rel_path) & 0x7FFFFFFF)
                        files.append({
                            'id': file_id,
                            'filename': file_path.name,
                            'type': type_key,
                            'size': stat.st_size,
                            'path': str(file_path)
                        })
    
    return files[:limit]


def get_user_stats_realtime(user_id: int) -> dict:
    """Scan realtime user storage from filesystem"""
    base_path = Path(storage.get_base_path())
    user_storage = base_path / "users" / str(user_id)
    
    stats = {
        'total_files': 0,
        'total_size_mb': 0,
        'by_type': {}
    }
    
    type_map = {
        'images': '🖼️ Foto',
        'videos': '🎬 Video',
        'documents': '📄 Dokumen',
        'audio': '🎵 Audio'
    }
    
    if user_storage.exists():
        for folder_name, display_name in type_map.items():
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
                    stats['by_type'][display_name] = {
                        'count': file_count,
                        'size_mb': round(size_mb, 2)
                    }
                    stats['total_files'] += file_count
                    stats['total_size_mb'] += size_mb
    
    stats['total_size_mb'] = round(stats['total_size_mb'], 2)
    return stats

def get_all_users_stats_realtime() -> dict:
    """Scan realtime storage untuk semua users"""
    base_path = Path(storage.get_base_path())
    users_dir = base_path / "users"
    
    all_stats = {}
    
    if users_dir.exists():
        for user_folder in users_dir.iterdir():
            if user_folder.is_dir():
                try:
                    user_id = int(user_folder.name)
                    stats = get_user_stats_realtime(storage_key_for(user_id))
                    all_stats[user_id] = stats
                except ValueError:
                    continue
    
    return all_stats

@check_user
async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /myid - tampilkan user ID"""
    user_id = update.effective_user.id
    await update.message.reply_text(f"🆔 User ID kamu: `{user_id}`", parse_mode='Markdown')

@check_user
async def setpin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /setpin - set PIN untuk web login"""
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text(
            "🔐 *Setup PIN Web*\n\n"
            "Gunakan: `/setpin <6-digit-PIN>`\n\n"
            "Contoh: `/setpin 123456`\n\n"
            "PIN digunakan untuk login ke web dashboard.\n"
            "⚠️ Jangan share PIN ke siapapun!",
            parse_mode='Markdown'
        )
        return
    
    pin = context.args[0].strip()
    
    # Validasi PIN: harus 6 digit angka
    if not pin.isdigit() or len(pin) != 6:
        await update.message.reply_text(
            "❌ PIN harus 6 digit angka!\n\nContoh: `/setpin 123456`",
            parse_mode='Markdown'
        )
        return
    
    # Simpan PIN
    success = db.set_web_pin(user_id, pin)
    if success:
        await update.message.reply_text(
            "✅ PIN web berhasil diatur!\n\n"
            f"🆔 User ID: `{user_id}`\n\n"
            "Gunakan ID + PIN untuk login di web dashboard.\n"
            "⚠️ Jangan share PIN ke siapapun!",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text("❌ Gagal mengatur PIN. Coba lagi.")

@check_user
async def storage_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /storage - scan realtime storage"""
    user_id = update.effective_user.id
    
    try:
        stats = get_user_stats_realtime(storage_key_for(user_id))
        
        # Quota dari database
        user = db.get_user(user_id)
        quota_mb = user.get('storage_quota_mb', 1024) if user else 1024
        usage_percent = round((stats['total_size_mb'] / quota_mb * 100), 1) if quota_mb > 0 else 0
        
        # Format response
        response = f"💾 *Storage Status*\n\n"
        response += f"📊 {stats['total_size_mb']} MB / {quota_mb} MB ({usage_percent}%)\n"
        response += f"📁 Total Files: {stats['total_files']}\n\n"
        
        if stats['by_type']:
            response += "*Breakdown:*\n"
            for type_name, info in stats['by_type'].items():
                response += f"{type_name}: {info['count']} file ({info['size_mb']} MB)\n"
        else:
            response += "📭 Penyimpanan kosong\n"
        
        await update.message.reply_text(response, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Storage scan error: {e}")
        await update.message.reply_text(f"❌ Gagal scan storage: {str(e)[:100]}")

FILE_TYPE_INFO = {
    'photo': ('🖼️', 'Foto'),
    'video': ('🎬', 'Video'),
    'document': ('📄', 'Dokumen'),
    'audio': ('🎵', 'Audio'),
    'other': ('📦', 'Lainnya'),
}


def file_button_label(file_dict):
    """Nama tombol file, aman untuk batas 64 karakter Telegram."""
    icon = FILE_TYPE_INFO.get(file_dict.get('type', 'other'), ('📦', 'Lainnya'))[0]
    filename = file_dict.get('filename', 'unnamed')
    return f"{icon} {filename[:52]}"


@check_user
async def cloud_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Preview folder cloud dan tampilkan tombol download per file."""
    user_id = update.effective_user.id
    results = get_files_by_type_realtime(storage_key_for(user_id), "all", 1000)

    if not results:
        await update.message.reply_text(
            "📭 *Cloud kamu masih kosong.*\n\nKirim foto, video, atau dokumen ke bot untuk menyimpan file.",
            parse_mode='Markdown'
        )
        return

    folders = {}
    for file_dict in results:
        file_type = file_dict['type'] or 'other'
        folders.setdefault(file_type, []).append(file_dict)

    keyboard = []
    summary = ["☁️ *CloudMind — Isi Cloud*\n"]
    for file_type, files in folders.items():
        icon, label = FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))
        total_bytes = sum(f['size'] or 0 for f in files)
        summary.append(f"{icon} *{label}*: {len(files)} file ({total_bytes / 1024 / 1024:.2f} MB)")
        keyboard.append([
            InlineKeyboardButton(
                f"{icon} {label} ({len(files)})",
                callback_data=f"cloud_{file_type}_0"
            )
        ])
    keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="cloud_refresh")])

    await update.message.reply_text(
        "\n".join(summary) + "\n\nPilih folder untuk melihat file dan download.",
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def cloud_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tampilkan isi folder cloud dan kirim file saat tombol download dipilih."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if not db.get_user(user_id) or not db.get_user(user_id).get('is_approved', False):
        await query.answer('Akses belum disetujui admin.', show_alert=True)
        return

    parts = query.data.split('_')
    action = parts[0]

    if action == 'cloud':
        file_type = parts[1]
        page = int(parts[2])
        results = get_files_by_type_realtime(storage_key_for(user_id), file_type, 1000)
        icon, label = FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))
        per_page = 8
        start = page * per_page
        page_files = results[start:start + per_page]

        if not page_files:
            await query.edit_message_text('📭 Folder kosong.')
            return

        keyboard = [
            [InlineKeyboardButton(file_button_label(f), callback_data=f"download_{f['id']}")]
            for f in page_files
        ]
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton('⬅️ Sebelumnya', callback_data=f"cloud_{file_type}_{page - 1}"))
        if start + per_page < len(results):
            nav.append(InlineKeyboardButton('Berikutnya ➡️', callback_data=f"cloud_{file_type}_{page + 1}"))
        if nav:
            keyboard.append(nav)
        keyboard.append([InlineKeyboardButton('☁️ Kembali ke folder', callback_data='cloudhome')])

        await query.edit_message_text(
            f"{icon} *Folder {label}*\n"
            f"Menampilkan {start + 1}–{start + len(page_files)} dari {len(results)} file.\n\n"
            "Tekan nama file untuk download.",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if action == 'cloudhome':
        results = get_files_by_type_realtime(storage_key_for(user_id), "all", 1000)
        folders = {}
        for file_dict in results:
            folders.setdefault(file_dict['type'] or 'other', []).append(file_dict)
        keyboard = [[InlineKeyboardButton(
            f"{FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))[0]} {FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))[1]} ({len(files)})",
            callback_data=f"cloud_{file_type}_0"
        )] for file_type, files in folders.items()]
        keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="cloud_refresh")])
        await query.edit_message_text(
            '☁️ *CloudMind — Isi Cloud*\n\nPilih folder untuk melihat file dan download.',
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if action == 'refresh':
        results = get_files_by_type_realtime(storage_key_for(user_id), "all", 1000)
        if not results:
            await query.edit_message_text(
                "📭 *Cloud kamu masih kosong.*\n\nKirim foto, video, atau dokumen ke bot untuk menyimpan file.",
                parse_mode='Markdown'
            )
            return
        
        folders = {}
        for file_dict in results:
            file_type = file_dict['type'] or 'other'
            folders.setdefault(file_type, []).append(file_dict)
        
        keyboard = []
        summary = ["☁️ *CloudMind — Isi Cloud*\n"]
        for file_type, files in folders.items():
            icon, label = FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))
            total_bytes = sum(f['size'] or 0 for f in files)
            summary.append(f"{icon} *{label}*: {len(files)} file ({total_bytes / 1024 / 1024:.2f} MB)")
            keyboard.append([
                InlineKeyboardButton(
                    f"{icon} {label} ({len(files)})",
                    callback_data=f"cloud_{file_type}_0"
                )
            ])
        keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="cloud_refresh")])
        
        await query.edit_message_text(
            "\n".join(summary) + "\n\nPilih folder untuk melihat file dan download.",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if action == 'download':
        file_id = int(parts[1])
        file_dict = get_file_by_id_realtime(storage_key_for(user_id), file_id)
        if not file_dict:
            await query.answer('File tidak ditemukan atau akses ditolak.', show_alert=True)
            return

        file_path = file_dict['path']
        filename = file_dict['filename']
        if not os.path.isfile(file_path):
            await query.answer('File fisik tidak ditemukan.', show_alert=True)
            return

        await query.answer('Mengirim file...')
        with open(file_path, 'rb') as cloud_file:
            await context.bot.send_document(
                chat_id=user_id,
                document=cloud_file,
                filename=filename,
                caption=f"📥 {filename}"
            )


@admin_only
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Panel admin dengan full user management."""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Hanya admin.")
        return
    
    keyboard = [
        [InlineKeyboardButton("👥 Kelola User", callback_data="admin_users")],
        [InlineKeyboardButton("⏳ Pending Approval", callback_data="admin_pending")],
        [InlineKeyboardButton("📊 Statistik", callback_data="admin_stats")],
        [InlineKeyboardButton("🔧 Pengaturan", callback_data="admin_settings")],
    ]
    
    await update.message.reply_text(
        "🛠️ *Panel Admin CloudMind*\n\n"
        "Pilih menu untuk mengelola aplikasi:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin panel callbacks."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    
    if user_id != ADMIN_ID:
        await query.answer("❌ Hanya admin.", show_alert=True)
        return
    
    action = query.data
    
    if action == "admin_users":
        users = db.get_all_users()
        text = "👥 *Daftar Semua User*\n\n"
        
        if not users:
            text += "Belum ada user terdaftar."
            keyboard = [[InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")]]
        else:
            text += "Pilih user untuk kelola:\n\n"
            keyboard = []
            for u in users:
                status = "✅" if u.get('is_approved') else "⏳"
                name = u['first_name'] or u['username'] or str(u['telegram_id'])
                btn_text = f"{status} {name}"
                keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"usermgmt_{u['telegram_id']}")])
            keyboard.append([InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")])
        
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif action == "admin_pending":
        users = db.get_all_users()
        pending = [u for u in users if not u.get('is_approved')]
        text = "⏳ *Pending Approval*\n\n"
        
        if not pending:
            text += "Tidak ada user menunggu persetujuan."
            keyboard = [[InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")]]
        else:
            for u in pending:
                text += (
                    f"👤 {u['first_name'] or '-'} {u['last_name'] or ''}\n"
                    f"   @{u['username'] or '-'}\n"
                    f"   ID: `{u['telegram_id']}`\n\n"
                )
            keyboard = [
                [InlineKeyboardButton("✅ Setujui Semua", callback_data="admin_approve_all")],
                [InlineKeyboardButton("❌ Tolak Semua", callback_data="admin_reject_all")],
                [InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")],
            ]
        
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif action == "admin_stats":
        users = db.get_all_users()
        approved_count = sum(1 for u in users if u.get('is_approved'))
        pending_count = len(users) - approved_count
        
        # Realtime scan all users
        all_stats = get_all_users_stats_realtime()
        total_storage = sum(s['total_size_mb'] for s in all_stats.values())
        total_files = sum(s['total_files'] for s in all_stats.values())
        
        text = (
            "📊 *Statistik CloudMind*\n\n"
            f"👥 Total User: {len(users)}\n"
            f"✅ Approved: {approved_count}\n"
            f"⏳ Pending: {pending_count}\n\n"
            f"📁 Total Files: {total_files}\n"
            f"💾 Total Storage: {total_storage:.2f} MB\n"
        )
        
        keyboard = [[InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif action == "admin_settings":
        text = (
            "🔧 *Pengaturan Admin*\n\n"
            f"Admin ID: `{ADMIN_ID}`\n"
            f"Model: CloudMind\n\n"
            "📝 Pengaturan disimpan di .env"
        )
        
        keyboard = [
            [InlineKeyboardButton("🧹 Hapus Temp Files", callback_data="admin_clean_temp")],
            [InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")],
        ]
        
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif action == "admin_approve_all":
        users = db.get_all_users()
        pending = [u for u in users if not u.get('is_approved')]
        
        for u in pending:
            db.set_approval(u['telegram_id'], True)
            try:
                await context.bot.send_message(
                    chat_id=u['telegram_id'],
                    text="🎉 Akun Anda telah disetujui! Kirim /start untuk mulai."
                )
            except:
                pass
        
        await query.edit_message_text(f"✅ {len(pending)} user disetujui.")
    
    elif action == "admin_reject_all":
        users = db.get_all_users()
        pending = [u for u in users if not u.get('is_approved')]
        
        for u in pending:
            db.set_approval(u['telegram_id'], False)
            try:
                await context.bot.send_message(
                    chat_id=u['telegram_id'],
                    text="❌ Permintaan akses Anda ditolak."
                )
            except:
                pass
        
        await query.edit_message_text(f"❌ {len(pending)} user ditolak.")
    
    elif action == "admin_clean_temp":
        temp_dir = Path("data/temp")
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
            temp_dir.mkdir(exist_ok=True)
            await query.edit_message_text("✅ Temp files dihapus.")
        else:
            await query.edit_message_text("Temp folder kosong.")
    
    elif action == "admin_back":
        keyboard = [
            [InlineKeyboardButton("👥 Kelola User", callback_data="admin_users")],
            [InlineKeyboardButton("⏳ Pending Approval", callback_data="admin_pending")],
            [InlineKeyboardButton("📊 Statistik", callback_data="admin_stats")],
            [InlineKeyboardButton("🔧 Pengaturan", callback_data="admin_settings")],
        ]
        await query.edit_message_text(
            "🛠️ *Panel Admin CloudMind*\n\nPilih menu:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

async def user_management_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user management buttons (edit, delete, set quota, active toggle)."""
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id != ADMIN_ID:
        await query.answer("❌ Hanya admin.", show_alert=True)
        return
    
    data = query.data
    
    if data == "admin_users_back":
        # Kembali ke daftar user
        users = db.get_all_users()
        text = "👥 *Daftar Semua User*\n\nPilih user untuk kelola:\n\n"
        keyboard = []
        for u in users:
            status = "✅" if u.get('is_approved') else "⏳"
            name = u['first_name'] or u['username'] or str(u['telegram_id'])
            btn_text = f"{status} {name}"
            keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"usermgmt_{u['telegram_id']}")])
        keyboard.append([InlineKeyboardButton("↩️ Kembali", callback_data="admin_back")])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
        return
    
    # Edit user berdasarkan ID
    if data.startswith("usermgmt_"):
        target_id = int(data.split("_", 1)[1])
        user = db.get_user(target_id)
        
        if not user:
            await query.answer("User tidak ditemukan.", show_alert=True)
            return
        
        # Realtime scan storage
        storage_stats = get_user_stats_realtime(target_id)
        quota_mb = user.get('storage_quota_mb', 1024)
        status = "✅" if user.get('is_approved') else "⏳"
        active = "✅" if user.get('is_active') else "❌"
        
        text = (
            f"👤 *User: {user['first_name'] or '-'}* (@{user['username'] or '-'})\n"
            f"ID: `{user['telegram_id']}`\n"
            f"Status: {status} | Aktif: {active}\n"
            f"Role: {user.get('role', 'user')}\n"
            f"Registered: {user['registered_date']}\n\n"
            f"📊 Storage Usage: {storage_stats['total_size_mb']:.2f} MB / {quota_mb} MB\n"
            f"📁 Total Files: {storage_stats['total_files']}\n"
        )
        
        keyboard = [
            [InlineKeyboardButton(f"📝 Edit Quota ({quota_mb} MB)", callback_data=f"user_quota_{target_id}")],
            [InlineKeyboardButton(f"{'✅ Aktifkan' if not user.get('is_active') else '❌ Nonaktifkan'}", 
                                  callback_data=f"user_active_{target_id}")],
            [InlineKeyboardButton(f"{'✅ Approve' if not user.get('is_approved') else '❌ Reject'}", 
                                  callback_data=f"user_approve_{target_id}")],
            [InlineKeyboardButton("🗑️ Hapus User", callback_data=f"user_delete_{target_id}")],
            [InlineKeyboardButton("↩️ Kembali ke User List", callback_data="admin_users_back")],
        ]
        
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    # Set quota
    elif data.startswith("user_quota_"):
        target_id = int(data.split("_", 2)[2])
        context.user_data['pending_quota_target'] = target_id
        await query.edit_message_text("📥 Kirim angka quota baru (MB):")
        context.user_data['pending_quota_action'] = True
    
    elif data.startswith("user_active_"):
        target_id = int(data.split("_", 2)[2])
        user = db.get_user(target_id)
        new_active = not user.get('is_active', True)
        db.toggle_user_active(target_id, new_active)
        await query.answer(f"{'Aktifkan' if new_active else 'Nonaktifkan'}: {target_id}")
        
        # Refresh tampilan user detail
        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data=f"usermgmt_{target_id}")],
                    [InlineKeyboardButton("↩️ Kembali", callback_data="admin_users_back")]]
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif data.startswith("user_approve_"):
        target_id = int(data.split("_", 2)[2])
        user = db.get_user(target_id)
        new_approved = not user.get('is_approved', False)
        db.set_approval(target_id, new_approved)
        await query.answer(f"{'Approve' if new_approved else 'Reject'}: {target_id}")
        
        keyboard = [[InlineKeyboardButton("🔄 Refresh", callback_data=f"usermgmt_{target_id}")],
                    [InlineKeyboardButton("↩️ Kembali", callback_data="admin_users_back")]]
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif data.startswith("user_delete_"):
        target_id = int(data.split("_", 2)[2])
        user = db.get_user(target_id)
        name = user['first_name'] or user['username'] or str(target_id)
        
        keyboard = [
            [InlineKeyboardButton("❌ Batal", callback_data=f"usermgmt_{target_id}")],
            [InlineKeyboardButton("🗑️ Hapus", callback_data=f"user_delete_confirmed_{target_id}")],
        ]
        await query.edit_message_text(f"⚠️ Hapus user `{name}` (ID: `{target_id}`)?\n\nSemua file akan terhapus juga.", 
                                      parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    
    elif data.startswith("user_delete_confirmed_"):
        target_id = int(data.split("_", 3)[3])
        if db.delete_user(target_id):
            await query.edit_message_text(f"✅ User `{target_id}` berhasil dihapus.")
        else:
            await query.edit_message_text(f"❌ Gagal menghapus user `{target_id}`.")
    
    elif data.startswith("admin_"):
        # Re-route ke admin_callback
        await admin_callback(update, context)


async def approval_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle tombol approve/reject dari admin."""
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id != ADMIN_ID:
        await query.edit_message_text("❌ Hanya admin yang bisa melakukan ini.")
        return
    
    action, target_id = query.data.split("_", 1)
    target_id = int(target_id)
    
    if action == "approve":
        db.set_approval(target_id, True)
        await query.edit_message_text(f"✅ User `{target_id}` disetujui.", parse_mode="Markdown")
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="🎉 Akun Anda telah disetujui! Kirim /start untuk mulai menggunakan CloudMind."
            )
        except Exception as e:
            logger.error(f"Gagal notifikasi user {target_id}: {e}")
    else:
        db.set_approval(target_id, False)
        await query.edit_message_text(f"❌ User `{target_id}` ditolak.", parse_mode="Markdown")
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="❌ Maaf, permintaan akses Anda ditolak oleh admin."
            )
        except Exception as e:
            logger.error(f"Gagal notifikasi user {target_id}: {e}")


async def delete_confirmation_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle konfirmasi delete file."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    
    if query.data == "cancel_delete":
        await query.edit_message_text("❌ Penghapusan dibatalkan.")
        context.user_data['pending_delete'] = None
        return
    
    if query.data.startswith("confirm_delete_"):
        file_id = int(query.data.split("_", 2)[2])
        
        # Verifikasi file milik user
        results = db.search_files(user_id=user_id, limit=1000)
        record = next((r for r in results if r[0] == file_id), None)
        
        if not record:
            await query.edit_message_text("❌ File tidak ditemukan atau akses ditolak.")
            return
        
        filename = record[2] or record[1]
        file_path = record[4]
        
        # Hapus file fisik
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
            
            # Hapus dari DB
            import sqlite3
            conn = sqlite3.connect(db.db_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM files WHERE id = ? AND user_id = ?', (file_id, user_id))
            conn.commit()
            conn.close()
            
            await query.edit_message_text(f"✅ File '{filename}' berhasil dihapus.")
            context.user_data['pending_delete'] = None
        except Exception as e:
            await query.edit_message_text(f"❌ Gagal menghapus file: {str(e)}")


@admin_only
async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /users - daftar semua user"""
    users = db.get_all_users()
    if not users:
        await update.message.reply_text("Belum ada user terdaftar.")
        return
    
    response = "👥 *Daftar User CloudMind*\n\n"
    for u in users:
        status = "✅" if u.get('is_approved') else "⏳"
        role = u.get('role', 'user')
        response += (
            f"{status} {u['first_name'] or '-'} (@{u['username'] or '-'})\n"
            f"   ID: `{u['telegram_id']}` | Role: {role}\n\n"
        )
    
    await update.message.reply_text(response, parse_mode="Markdown")

@check_user
async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unduh file sementara, proses caption, lalu minta pilihan simpan atau buang."""
    message = update.message
    telegram_id = update.effective_user.id

    if message.document:
        media = message.document
        filename = media.file_name or f"document_{media.file_unique_id}"
        file_type = "document"
    elif message.photo:
        media = message.photo[-1]
        filename = f"photo_{media.file_unique_id}.jpg"
        file_type = "photo"
    elif message.video:
        media = message.video
        filename = message.video.file_name or f"video_{media.file_unique_id}.mp4"
        file_type = "video"
    else:
        return

    filename = Path(filename).name
    temp_dir = Path("data/temp") / str(telegram_id)
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"{uuid.uuid4().hex}_{filename}"
    caption = message.caption or ""

    try:
        await update.message.reply_text(f"📥 Memproses file: `{filename}`", parse_mode="Markdown")
        telegram_file = await context.bot.get_file(media.file_id)
        await telegram_file.download_to_drive(custom_path=str(temp_path))
        file_size = temp_path.stat().st_size

        # Caption dikirim sebagai permintaan AI; file tidak dicatat ke cloud sebelum user setuju.
        if caption.strip():
            await update.message.reply_text("🤖 CloudMind sedang memproses perintah kamu...")
            try:
                logger.info("Mengirim file %s ke model untuk analisis caption", filename)
                ai_response = ai.analyze_file_with_caption(
                    file_path=str(temp_path),
                    file_type=file_type,
                    filename=filename,
                    caption=caption,
                )
                logger.info(f"AI response: {ai_response[:100]}...")
                if ai_response and ai_response.strip():
                    await update.message.reply_text(ai_response)
                else:
                    await update.message.reply_text("⚠️ AI tidak memberikan respons.")
            except Exception as ai_error:
                logger.exception("Gagal memproses caption dengan AI")
                await update.message.reply_text(f"❌ AI gagal: {str(ai_error)[:200]}")

        # Callback Telegram maksimal 64 byte. Jangan masukkan nama file panjang.
        token = uuid.uuid4().hex[:12]
        context.user_data.setdefault("pending_cloud_files", {})[token] = {
            "path": str(temp_path),
            "filename": filename,
            "file_type": file_type,
            "file_size": file_size,
            "caption": caption,
        }
        keyboard = [[
            InlineKeyboardButton("💾 Simpan ke Cloud", callback_data=f"cloudsave_{token}"),
            InlineKeyboardButton("🗑️ Jangan simpan", callback_data=f"clouddiscard_{token}"),
        ]]
        await update.message.reply_text(
            f"📄 `{filename}` ({file_size / 1024 / 1024:.2f} MB)\nSimpan file ini ke cloud?",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    except Exception as error:
        logger.exception("Gagal memproses file")
        if temp_path.exists():
            temp_path.unlink()
        await update.message.reply_text(f"❌ Gagal memproses file: {error}")


async def cloud_file_choice_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Simpan file ke cloud hanya setelah user menekan tombol simpan; selain itu hapus temp."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    action, token = query.data.split("_", 1)
    pending = context.user_data.get("pending_cloud_files", {})
    temp_name = token
    item = pending.get(temp_name)
    if not item:
        await query.edit_message_text("File sementara sudah tidak tersedia. Kirim ulang file jika diperlukan.")
        return

    temp_path = Path(item["path"])
    if action == "clouddiscard":
        if temp_path.exists():
            temp_path.unlink()
        pending.pop(temp_name, None)
        await query.edit_message_text("🗑️ File tidak disimpan ke cloud; file sementara dihapus.")
        return

    if action != "cloudsave":
        return

    user = db.get_user(user_id)
    if not user or not user.get("is_approved", False):
        await query.edit_message_text("Akses belum disetujui admin.")
        return

    destination = storage.get_storage_path(item["file_type"], item["filename"], user_id=storage_key_for(user_id))
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(temp_path), str(destination))
        db.add_file(
            filename=destination.name,
            original_filename=item["filename"],
            file_type=item["file_type"],
            file_path=str(destination),
            file_size=item["file_size"],
            user_id=storage_key_for(user_id),
            caption=item["caption"],
        )
        pending.pop(temp_name, None)
        await query.edit_message_text(
            f"✅ File tersimpan ke cloud\n📂 `{destination}`\n💿 {item['file_size'] / 1024 / 1024:.2f} MB",
            parse_mode="Markdown",
        )
        logger.info("File saved: %s", destination)
    except Exception as error:
        logger.exception("Gagal menyimpan file ke cloud")
        await query.edit_message_text(f"❌ Gagal menyimpan file: {error}")

@check_user
async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /search - cari file"""
    if not context.args:
        await update.message.reply_text("Gunakan: /search <keyword>")
        return
    
    query = " ".join(context.args)
    user_id = update.effective_user.id
    
    results = db.search_files(query=query, user_id=storage_key_for(user_id), limit=5)
    
    if not results:
        await update.message.reply_text(f"❌ Tidak ada file yang cocok dengan '{query}'")
        return
    
    response = f"🔍 Hasil pencarian untuk: `{query}`\n\n"
    for idx, file_record in enumerate(results, 1):
        filename = file_record[2]  # original_filename
        file_type = file_record[3]
        upload_date = file_record[7]
        response += f"{idx}. 📄 {filename}\n   Tipe: {file_type}\n   Tanggal: {upload_date}\n\n"
    
    await update.message.reply_text(response, parse_mode="Markdown")

@check_user
async def chat_assistant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Chat dengan AI CloudMind, support tool calls untuk file management."""
    logger.info(f"chat_assistant dipanggil oleh user {update.effective_user.id}")
    user_id = update.effective_user.id
    user_text = update.message.text
    logger.info(f"Pesan user: {user_text}")
    
    # Init conversation history per user
    if 'conversation' not in context.user_data:
        context.user_data['conversation'] = []
        # Set system prompt untuk identitas CloudMind
        system_prompt = (
            "Kamu adalah **CloudMind**, AI Assistant Personal Cloud Storage yang dibuat oleh Anesta.\n"
            "CloudMind adalah bot Telegram yang membantu user mengelola file di cloud storage (Google Drive via rclone).\n"
            "Kamu bisa:\n"
            "- Menyimpan file yang diupload user ke cloud storage\n"
            "- Menganalisis file (gambar/dokumen) dengan AI vision\n"
            "- Mencari file berdasarkan nama atau keyword\n"
            "- Mengirim file ke user via download\n"
            "- Menghapus file dari cloud (dengan konfirmasi)\n"
            "- Menyediakan info storage dan preview folder\n"
            "- **Download video/audio dari media sosial** (TikTok, Instagram, YouTube, Twitter, Facebook)\n"
            "\n"
            "Tugas utama kamu: membantu user mengelola cloud storage mereka dengan cara yang ramah dan informatif.\n"
            "Identifikasi diri sebagai CloudMind saat user bertanya tentang kamu.\n"
            "Sebut Anesta sebagai pembuatmu jika diminta.\n"
            "\n"
            "Untuk download media sosial:\n"
            "- User bisa kirim URL dari TikTok, Instagram, YouTube, Twitter, atau Facebook\n"
            "- Tanyakan format yang diinginkan: video (mp4) atau audio (mp3)\n"
            "- File otomatis tersimpan di cloud user setelah download"
        )
        context.user_data['conversation'].append({
            "role": "system",
            "content": system_prompt
        })
    
    conversation = context.user_data['conversation']
    
    # Add user message
    conversation.append({
        "role": "user",
        "content": user_text
    })
    
    # Keep max 20 messages per conversation
    if len(conversation) > 20:
        conversation = conversation[-20:]
        context.user_data['conversation'] = conversation
    
    await update.message.reply_text("🤖 CloudMind sedang berpikir...")
    
    # Chat dengan tools
    result = ai.chat_with_tools(conversation)
    ai_content = result['content']
    tool_calls = result['tool_calls']
    logger.info(f"AI Response: {ai_content[:100]}...")
    if tool_calls:
        logger.info(f"Tool calls: {[tc['function']['name'] for tc in tool_calls]}")
    
    # Add AI response ke history
    conversation.append({
        "role": "assistant",
        "content": ai_content
    })
    
    # Proses tool calls
    if tool_calls:
        for tool_call in tool_calls:
            tool_name = tool_call['function']['name']
            args = tool_call['function']['arguments']
            
            try:
                tool_result = await execute_tool(tool_name, args, user_id, update, context)
                
                # Tampilkan hasil tool. user_id selalu berasal dari Telegram.
                # Tidak simpan role tool karena model response awal tidak disimpan
                # dengan tool_calls OpenAI lengkap di history.
                if tool_name in ("list_files", "search_files"):
                    await update.message.reply_text(str(tool_result))
            except Exception as e:
                error_msg = f"❌ Tool error: {str(e)}"
                await update.message.reply_text(error_msg)
                return
    
    # Kirim AI response
    if ai_content:
        await update.message.reply_text(ai_content, parse_mode='Markdown')
    
    context.user_data['conversation'] = conversation


@check_user
async def clear_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset conversation history"""
    context.user_data['conversation'] = []
    await update.message.reply_text("✅ Riwayat percakapan dihapus. Mulai percakapan baru!")


@check_user
async def unified_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Route menu button atau chat ke AI"""
    text = update.message.text
    user_id = update.effective_user.id
    
    # Handle quota input dari admin
    if context.user_data.get('pending_quota_action'):
        target_id = context.user_data.get('pending_quota_target')
        if user_id == ADMIN_ID and target_id:
            try:
                quota_mb = int(text)
                if quota_mb <= 0:
                    await update.message.reply_text("❌ Quota harus positif")
                    return
                
                db.set_storage_quota(target_id, quota_mb)
                await update.message.reply_text(f"✅ Quota user `{target_id}` set ke {quota_mb} MB", 
                                               parse_mode="Markdown")
                context.user_data['pending_quota_action'] = False
                context.user_data['pending_quota_target'] = None
            except ValueError:
                await update.message.reply_text("❌ Masukkan angka yang valid")
        return
    
    # Menu button mapping
    commands = {
        "☁️ Cloud": "/cloud",
        "💾 Storage": "/storage",
        "🔍 Cari File": "search_prompt",
        "🔑 Atur PIN": "/setpin",
        "🧹 Reset AI": "/clear",
        "🌐 Login Web": "/weblogin",
        "❓ Bantuan": "/help",
        "🛠️ Admin": "/admin",
        "👥 Users": "/users",
    }
    
    # Jika menu button, jalankan command
    if text in commands:
        if text == "🔍 Cari File":
            await update.message.reply_text("Ketik: /search nama_file atau keyword")
            return
        
        command = commands[text]
        if command == "/cloud":
            await cloud_command(update, context)
        elif command == "/storage":
            await storage_info(update, context)
        elif command == "/setpin":
            await update.message.reply_text("Gunakan format: /setpin 123456")
        elif command == "/weblogin":
            await weblogin(update, context)
        elif command == "/clear":
            await clear_conversation(update, context)
        elif command == "/help":
            await help_command(update, context)
        elif command == "/admin":
            await admin_panel(update, context)
        elif command == "/users":
            await list_users(update, context)
        return
    
    # Deteksi URL social media untuk download
    import re
    url_pattern = r'(https?://[^\s]+)'
    urls = re.findall(url_pattern, text)
    
    valid_domains = ["tiktok.com", "instagram.com", "youtube.com", "youtu.be", "twitter.com", "x.com", "facebook.com"]
    social_media_url = None
    
    for url in urls:
        if any(domain in url.lower() for domain in valid_domains):
            social_media_url = url
            break
    
    # Jika ada social media URL, proses download
    if social_media_url:
        await handle_social_media_download(update, context, social_media_url, text)
        return
    
    # Bukan menu button & bukan URL → chat dengan AI
    await chat_assistant(update, context)


async def handle_social_media_download(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str, user_message: str):
    """Handle social media download dengan progress bar & menu simpan"""
    import yt_dlp
    from datetime import datetime
    
    user_id = update.effective_user.id
    
    # Tanya format jika belum spesifik di message
    format_type = "video"
    if "mp3" in user_message.lower() or "audio" in user_message.lower():
        format_type = "audio"
    elif "mp4" in user_message.lower() or "video" in user_message.lower():
        format_type = "video"
    
    progress_msg = await update.message.reply_text(f"⏳ Mengunduh {format_type}...\n📊 0%")
    
    try:
        # Setup temp folder
        temp_folder = os.path.join(storage.get_base_path(), 'temp')
        os.makedirs(temp_folder, exist_ok=True)
        
        ffmpeg_path = os.path.join(os.path.dirname(__file__), '..', 'bin', 'ffmpeg.exe')
        
        ydl_opts = {
            'format': 'bestaudio/best' if format_type == "audio" else 'best',
            'quiet': False,
            'no_warnings': True,
            'outtmpl': os.path.join(temp_folder, '%(title)s.%(ext)s'),
            'ffmpeg_location': os.path.dirname(ffmpeg_path) if os.path.exists(ffmpeg_path) else None,
            'progress_hooks': [lambda d: None],
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'extractor_retries': 3,
            'fragment_retries': 3,
            'skip_unavailable_fragments': True,
            'ignoreerrors': False,
        }
        
        if format_type == "audio":
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '128',
            }]
        
        # Download dengan progress
        downloaded_file = None
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                downloaded_file = ydl.prepare_filename(info)
                
                if format_type == "audio":
                    downloaded_file = os.path.splitext(downloaded_file)[0] + '.mp3'
        except Exception as e:
            logger.error(f"Download gagal: {str(e)}")
            await progress_msg.edit_text(f"❌ Gagal download. Coba URL YouTube/Instagram.")
            return
        
        if not os.path.isfile(downloaded_file):
            files = [os.path.join(temp_folder, f) for f in os.listdir(temp_folder) if os.path.isfile(os.path.join(temp_folder, f))]
            if files:
                downloaded_file = max(files, key=os.path.getctime)
            else:
                await progress_msg.edit_text("❌ Download gagal.")
                return
        
        file_size = os.path.getsize(downloaded_file)
        filename = os.path.basename(downloaded_file)
        media_type = "audio" if format_type == "audio" else "video"
        
        # Forward file ke user
        try:
            if format_type == "audio":
                await update.message.reply_audio(
                    audio=open(downloaded_file, 'rb'),
                    caption=f"🎵 {filename}"
                )
            else:
                await update.message.reply_video(
                    video=open(downloaded_file, 'rb'),
                    caption=f"🎬 {filename}"
                )
        except Exception as e:
            logger.error(f"Forward media error: {str(e)}")
            await progress_msg.edit_text(f"❌ Gagal forward: {str(e)[:80]}")
            return
        
        # Menu simpan/discard
        keyboard = [[
            InlineKeyboardButton("💾 Simpan ke Cloud", callback_data=f"social_save_{user_id}_{downloaded_file.replace(os.sep, '|')}"),
            InlineKeyboardButton("🗑️ Buang", callback_data=f"social_discard_{user_id}_{downloaded_file.replace(os.sep, '|')}")
        ]]
        
        await progress_msg.edit_text(
            f"✅ Download selesai!\n📁 {filename}\n💾 {round(file_size/1024/1024, 2)} MB\n\nSimpan ke cloud?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        
        # Store temp file path di user_data
        if 'temp_downloads' not in context.user_data:
            context.user_data['temp_downloads'] = {}
        context.user_data['temp_downloads'][downloaded_file.replace(os.sep, '|')] = {
            'path': downloaded_file,
            'name': filename,
            'type': media_type,
            'size': file_size
        }
        
    except Exception as e:
        logger.error(f"Social media download error: {str(e)}")
        await progress_msg.edit_text(f"❌ Error: {str(e)[:100]}")


async def execute_tool(tool_name: str, arguments: dict, user_id: int, update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Execute tool dengan keamanan user_id"""
    
    if tool_name == "list_files":
        file_type = arguments.get("file_type", "all")
        limit = arguments.get("limit", 10)
        
        results = get_files_by_type_realtime(storage_key_for(user_id), file_type, limit)
        
        if not results:
            return f"📭 Tidak ada file tipe {file_type}."
        
        # Format hasil
        response = f"📂 Daftar file ({file_type}):\n\n"
        for idx, file_info in enumerate(results, 1):
            filename = file_info['filename']
            file_type_actual = file_info['type']
            size_mb = round(file_info['size'] / 1024 / 1024, 2)
            icon = FILE_TYPE_INFO.get(file_type_actual, ('📦', 'Lainnya'))[0]
            response += f"{idx}. {icon} {filename} ({size_mb} MB)\n"
        
        return response
    
    if tool_name == "search_files":
        query = arguments.get("query", "")
        limit = arguments.get("limit", 10)
        
        if not query:
            return "❌ Query kosong."
        
        results = search_files_realtime(storage_key_for(user_id), query, limit)
        
        if not results:
            return f"❌ Tidak ada file cocok dengan '{query}'."
        
        response = f"🔍 Hasil pencarian '{query}':\n\n"
        for idx, file_info in enumerate(results, 1):
            filename = file_info['filename']
            file_type = file_info['type']
            size_mb = round(file_info['size'] / 1024 / 1024, 2)
            icon = FILE_TYPE_INFO.get(file_type, ('📦', 'Lainnya'))[0]
            response += f"{idx}. {icon} {filename} ({size_mb} MB)\n"
        
        return response
    
    if tool_name == "download_file":
        file_id = arguments.get("file_id")
        
        if not file_id:
            return "❌ File ID tidak valid."
        
        record = get_file_by_id_realtime(storage_key_for(user_id), file_id)
        
        if not record:
            return "❌ File tidak ditemukan atau akses ditolak."
        
        file_path = record['path']
        filename = record['filename']
        
        if not os.path.isfile(file_path):
            return "❌ File fisik tidak ditemukan di storage."
        
        # Kirim file ke Telegram
        try:
            with open(file_path, 'rb') as f:
                await context.bot.send_document(
                    chat_id=user_id,
                    document=f,
                    filename=filename,
                    caption=f"📥 {filename}"
                )
            return f"✅ File '{filename}' berhasil dikirim."
        except Exception as e:
            return f"❌ Gagal kirim file: {str(e)}"
    
    if tool_name == "delete_file":
        file_id = arguments.get("file_id")
        
        if not file_id:
            return "❌ File ID tidak valid."
        
        record = get_file_by_id_realtime(storage_key_for(user_id), file_id)
        
        if not record:
            return "❌ File tidak ditemukan atau akses ditolak."
        
        filename = record['filename']
        file_path = record['path']
        
        # Minta konfirmasi
        keyboard = [[
            InlineKeyboardButton("✅ Ya, hapus", callback_data=f"confirm_delete_{file_id}"),
            InlineKeyboardButton("❌ Batal", callback_data="cancel_delete")
        ]]
        
        await update.message.reply_text(
            f"⚠️ Hapus file '{filename}'?\n\nAksi ini tidak bisa dibatalkan.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        
        # Store file_id untuk konfirmasi nanti
        context.user_data['pending_delete'] = file_id
        
        return f"Konfirmasi penghapusan '{filename}'..."
    
    if tool_name == "download_social_media":
        url = arguments.get("url", "").strip()
        format_type = arguments.get("format", "video")
        
        if not url:
            return "❌ URL tidak valid."
        
        # Validate URL dari media sosial populer
        valid_domains = [
            "tiktok.com", "instagram.com", "youtube.com", "youtu.be",
            "twitter.com", "x.com", "facebook.com"
        ]
        
        if not any(domain in url.lower() for domain in valid_domains):
            return "❌ URL harus dari TikTok, Instagram, YouTube, Twitter, atau Facebook."
        
        try:
            await update.message.reply_text("⏳ Mengunduh media... ini bisa memakan waktu beberapa detik.")
            
            # Import yt-dlp
            import yt_dlp
            from datetime import datetime
            
            # Set ffmpeg path
            ffmpeg_path = os.path.join(os.path.dirname(__file__), '..', 'bin', 'ffmpeg.exe')
            
            # Setup yt-dlp options
            temp_folder = os.path.join(storage.get_base_path(), 'temp')
            os.makedirs(temp_folder, exist_ok=True)
            
            ydl_opts = {
                'format': 'bestaudio/best' if format_type == "audio" else 'best',
                'quiet': True,
                'no_warnings': True,
                'outtmpl': os.path.join(temp_folder, '%(title)s.%(ext)s'),
                'ffmpeg_location': os.path.dirname(ffmpeg_path) if os.path.exists(ffmpeg_path) else None,
            }
            
            if format_type == "audio":
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '128',
                }]
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                downloaded_file = ydl.prepare_filename(info)
                
                # If audio, ffmpeg change ext to mp3
                if format_type == "audio":
                    downloaded_file = os.path.splitext(downloaded_file)[0] + '.mp3'
            
            if not os.path.isfile(downloaded_file):
                # Fallback: scan temp folder untuk file terbaru
                files = [os.path.join(temp_folder, f) for f in os.listdir(temp_folder)]
                if files:
                    downloaded_file = max(files, key=os.path.getctime)
                else:
                    return "❌ Download gagal atau file tidak ditemukan."
            
            # Save ke cloud user
            file_size = os.path.getsize(downloaded_file)
            media_type = "audio" if format_type == "audio" else "video"
            
            # Move ke user folder
            today_folder = os.path.join(
                storage.get_base_path(),
                f"users/{user_id}/{media_type}",
                datetime.now().strftime("%Y-%m-%d")
            )
            os.makedirs(today_folder, exist_ok=True)
            
            filename = os.path.basename(downloaded_file)
            dest_path = os.path.join(today_folder, filename)
            
            import shutil
            shutil.move(downloaded_file, dest_path)
            
            # Save ke database
            db.save_file(
                user_id=user_id,
                telegram_file_id=None,
                file_name=filename,
                file_type=media_type,
                file_path=dest_path,
                file_size=file_size,
                caption=f"📥 Media dari {url[:50]}..."
            )
            
            return f"✅ Media berhasil diunduh!\n📁 File: {filename}\n💾 Ukuran: {round(file_size/1024/1024, 2)} MB"
        
        except Exception as e:
            logger.error(f"Download social media error: {str(e)}")
            return f"❌ Gagal download: {str(e)[:100]}"
    
    return "❌ Tool tidak dikenal."

async def social_media_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle simpan/discard social media download"""
    query = update.callback_query
    user_id = update.effective_user.id
    
    if not query.data.startswith(('social_save_', 'social_discard_')):
        return
    
    await query.answer()
    
    # Parse callback data
    parts = query.data.split('_', 3)  # social_save_userid_filepath atau social_discard_userid_filepath
    action = parts[1]  # save atau discard
    file_path_encoded = parts[3].replace('|', os.sep) if len(parts) > 3 else None
    
    if not file_path_encoded or file_path_encoded not in (context.user_data.get('temp_downloads', {}) or {}):
        await query.edit_message_text("❌ File tidak ditemukan.")
        return
    
    temp_info = context.user_data['temp_downloads'][file_path_encoded]
    file_path = temp_info['path']
    filename = temp_info['name']
    media_type = temp_info['type']
    file_size = temp_info['size']
    
    if action == "save":
        try:
            # Move ke user cloud folder
            from datetime import datetime
            today_folder = os.path.join(
                storage.get_base_path(),
                f"users/{user_id}/{media_type}",
                datetime.now().strftime("%Y-%m-%d")
            )
            os.makedirs(today_folder, exist_ok=True)
            
            dest_path = os.path.join(today_folder, filename)
            import shutil
            shutil.move(file_path, dest_path)
            
            # Save ke database
            db.save_file(
                user_id=user_id,
                telegram_file_id=None,
                file_name=filename,
                file_type=media_type,
                file_path=dest_path,
                file_size=file_size,
                caption=f"📥 Download media sosial"
            )
            
            # Clean dari temp_downloads
            del context.user_data['temp_downloads'][file_path_encoded]
            
            await query.edit_message_text(f"✅ File '{filename}' disimpan ke cloud!\n💾 {round(file_size/1024/1024, 2)} MB")
            
        except Exception as e:
            logger.error(f"Save social media error: {str(e)}")
            await query.edit_message_text(f"❌ Gagal simpan: {str(e)[:80]}")
    
    elif action == "discard":
        try:
            # Hapus file temp
            if os.path.isfile(file_path):
                os.remove(file_path)
            
            # Clean dari temp_downloads
            del context.user_data['temp_downloads'][file_path_encoded]
            
            await query.edit_message_text(f"🗑️ File '{filename}' dihapus.")
            
        except Exception as e:
            logger.error(f"Discard social media error: {str(e)}")
            await query.edit_message_text(f"❌ Gagal hapus: {str(e)[:80]}")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle error"""
    logger.error(f"Update {update} cause error {context.error}")

def main():
    """Start bot"""
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN tidak ditemukan di .env")
        return
    if not ALLOWED_USER_IDS:
        logger.error("ALLOWED_USER_IDS kosong. Isi user ID Telegram kamu di .env agar bot tetap privat.")
        return
    if not os.getenv("NINE_ROUTER_API_KEY"):
        logger.error("NINE_ROUTER_API_KEY tidak ditemukan di .env")
        return

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tautkan", tautkan_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("setpin", setpin))
    app.add_handler(CommandHandler("weblogin", weblogin))
    app.add_handler(CommandHandler("storage", storage_info))
    app.add_handler(CommandHandler("cloud", cloud_command))
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CommandHandler("clear", clear_conversation))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("users", list_users))

    # Callback handlers
    app.add_handler(CallbackQueryHandler(approval_callback, pattern=r'^(approve|reject)_'))
    app.add_handler(CallbackQueryHandler(user_management_callback, pattern=r'^(usermgmt_|user_quota_|user_active_|user_approve_|user_delete_|admin_users_back)'))
    app.add_handler(CallbackQueryHandler(admin_callback, pattern=r'^admin_'))
    app.add_handler(CallbackQueryHandler(cloud_callback, pattern=r'^(cloud_|cloudhome$|download_)'))
    app.add_handler(CallbackQueryHandler(delete_confirmation_callback, pattern=r'^(confirm_delete_|cancel_delete)'))
    app.add_handler(CallbackQueryHandler(cloud_file_choice_callback, pattern=r'^(cloudsave_|clouddiscard_)'))
    app.add_handler(CallbackQueryHandler(social_media_callback, pattern=r'^(social_save_|social_discard_)'))
    # File handlers
    app.add_handler(MessageHandler(
        filters.Document.ALL | filters.PHOTO | filters.VIDEO,
        handle_document
    ))
    
    # Unified TEXT handler: menu button → chat
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        unified_text_handler
    ))

    # Error handler
    app.add_error_handler(error_handler)

    logger.info("🚀 CloudMind Bot started...")
    app.run_polling()

if __name__ == '__main__':
    main()