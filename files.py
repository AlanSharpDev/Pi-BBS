import os
import time
from pathlib import Path
from config import config

class FileManager:
    def __init__(self):
        self.ftp_dir = config.get("ftp_directory", "ftp_files")
        self.ensure_ftp_dir()

    def ensure_ftp_dir(self):
        os.makedirs(self.ftp_dir, exist_ok=True)

    async def get_files(self):
        """Scan FTP directory and return list of files with metadata."""
        files = []
        try:
            for item in os.listdir(self.ftp_dir):
                item_path = os.path.join(self.ftp_dir, item)
                if os.path.isfile(item_path):
                    stat = os.stat(item_path)
                    files.append({
                        "name": item,
                        "path": item_path,
                        "size": stat.st_size,
                        "modified": stat.st_mtime,
                    })
        except Exception as e:
            print(f"Error scanning FTP directory: {e}")
            return []

        return sorted(files, key=lambda x: x["modified"], reverse=True)

    async def format_size(self, size):
        """Format file size in human-readable format."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    async def format_timestamp(self, timestamp):
        """Format timestamp as date string."""
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(timestamp))

    async def get_file_content(self, filename):
        """Get file content for downloading."""
        filepath = os.path.join(self.ftp_dir, filename)

        if not os.path.exists(filepath) or not os.path.isfile(filepath):
            return None

        if not os.path.abspath(filepath).startswith(os.path.abspath(self.ftp_dir)):
            return None

        try:
            with open(filepath, "rb") as f:
                return f.read()
        except Exception as e:
            print(f"Error reading file {filename}: {e}")
            return None

    async def file_exists(self, filename):
        """Check if file exists and is accessible."""
        filepath = os.path.join(self.ftp_dir, filename)
        if not os.path.isabs(filepath):
            filepath = os.path.abspath(filepath)

        ftp_abs = os.path.abspath(self.ftp_dir)
        if not filepath.startswith(ftp_abs):
            return False

        return os.path.isfile(filepath)

file_manager = FileManager()
