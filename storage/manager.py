import os
import shutil
from datetime import datetime
from pathlib import Path

# Use G:\My Drive\CloudMind for Google Drive storage; fallback to local if not accessible
GOOGLE_DRIVE_PATH = Path("G:/My Drive/CloudMind")
LOCAL_PATH = Path(__file__).parent.parent / "data" / "cloudmind_storage"

# Check if Google Drive path accessible, otherwise use local
STORAGE_BASE = str(GOOGLE_DRIVE_PATH) if GOOGLE_DRIVE_PATH.exists() else str(LOCAL_PATH)

class StorageManager:
    """Manage file storage & organization"""
    
    def __init__(self, base_path=STORAGE_BASE):
        self.base = Path(base_path)
        self.base.mkdir(exist_ok=True)
    
    def get_user_storage_path(self, user_id: int) -> Path:
        """Get storage path per user"""
        user_path = self.base / "users" / str(user_id)
        user_path.mkdir(parents=True, exist_ok=True)
        return user_path
    
    def get_storage_path(self, file_type: str, filename: str, user_id: int = None) -> Path:
        """Tentukan path penyimpanan berdasarkan tipe, user & tanggal"""
        if user_id:
            today = datetime.now().strftime("%Y-%m-%d")
            type_map = {
                "photo": "images",
                "video": "videos",
                "document": "documents",
                "audio": "audio",
                "other": "others"
            }
            folder = type_map.get(file_type, "others")
            path = self.base / "users" / str(user_id) / folder / today
            path.mkdir(parents=True, exist_ok=True)
            return path / filename
        
        # Fallback tanpa user_id (old behavior)
        today = datetime.now().strftime("%Y-%m-%d")
        type_map = {
            "photo": "images",
            "video": "videos",
            "document": "documents",
            "audio": "audio",
            "other": "others"
        }
        folder = type_map.get(file_type, "others")
        path = self.base / folder / today
        path.mkdir(parents=True, exist_ok=True)
        return path / filename
    
    def save_file(self, file_path: str, file_type: str, filename: str, user_id: int = None) -> str:
        """Simpan file ke storage"""
        dest = self.get_storage_path(file_type, filename, user_id)
        
        if os.path.exists(file_path):
            shutil.copy2(file_path, dest)
            return str(dest)
        
        return None
    
    def get_storage_info(self, user_id: int = None) -> dict:
        """Info storage (file count, space)"""
        if user_id:
            base = self.base / "users" / str(user_id)
        else:
            base = self.base
            
        total_files = 0
        total_size = 0
        
        for root, dirs, files in os.walk(base):
            total_files += len(files)
            for file in files:
                total_size += os.path.getsize(os.path.join(root, file))
        
        size_mb = total_size / (1024 * 1024)
        
        return {
            "total_files": total_files,
            "total_size_mb": round(size_mb, 2),
            "storage_path": str(base)
        }
    
    def get_base_path(self) -> str:
        """Return base storage path as string"""
        return str(self.base)
