"""yt-dlp web downloader"""
import subprocess
from pathlib import Path
from . import BaseDownloader

class YtdlpDownloader(BaseDownloader):
    name = "ytdlp"

    def enabled(self) -> bool:
        import shutil
        return shutil.which("yt-dlp") is not None

    def download(self, url: str, dest: str, **kwargs) -> bool:
        fp = Path(dest)
        fp.parent.mkdir(parents=True, exist_ok=True)
        if fp.exists() and fp.stat().st_size > 5_000_000:
            return True

        try:
            r = subprocess.run(["yt-dlp", "-o", str(fp),
                "--no-playlist", "--no-mtime",
                "--socket-timeout", "30",
                "--retries", "3", "--fragment-retries", "3",
                url
            ], capture_output=True, text=True, timeout=900)
            return r.returncode == 0 and self.verify(str(fp))
        except Exception:
            return False