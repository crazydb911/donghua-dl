"""Downloader 基底類別"""
from abc import ABC, abstractmethod
from pathlib import Path

class BaseDownloader(ABC):
    name: str = "base"

    @abstractmethod
    def download(self, url: str, dest: str, **kwargs) -> bool:
        """下載檔案到 dest，回傳成功/失敗"""
        ...

    def verify(self, filepath: str, min_size_mb: int = 5, min_duration_s: int = 60) -> bool:
        """校驗下載完成的檔案"""
        import subprocess, os
        fp = Path(filepath)
        if not fp.exists(): return False
        if fp.stat().st_size < min_size_mb * 1024 * 1024: return False
        # ffprobe 校驗
        try:
            r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration",
                "-of","csv=p=0", str(fp)], capture_output=True, text=True, timeout=30)
            dur = float(r.stdout.strip() or 0)
            return dur > min_duration_s
        except: pass
        return True

    def enabled(self) -> bool:
        return True