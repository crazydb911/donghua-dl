"""aria2c BT downloader"""
import subprocess, shutil, os, re, urllib.request
from pathlib import Path
from . import BaseDownloader

TRACKERS = "udp://open.stealth.si:80/announce,udp://tracker.opentrackr.org:1337/announce,udp://exodus.desync.com:6969/announce,udp://tracker.torrent.eu.org:451/announce,http://nyaa.tracker.wf:7777/announce"

class Aria2Downloader(BaseDownloader):
    name = "aria2"

    def enabled(self) -> bool:
        return shutil.which("aria2c") is not None

    def download(self, url: str, dest: str, **kwargs) -> bool:
        """
        url: .torrent 檔案 HTTP URL 或 magnet link
        dest: 完整目標路徑 (含檔名)
        """
        fp = Path(dest)
        fp.parent.mkdir(parents=True, exist_ok=True)
        if fp.exists() and fp.stat().st_size > 5_000_000:
            return True

        tmpd = fp.parent / f".bt_{fp.stem}"
        tmpd.mkdir(exist_ok=True)
        try:
            torrent = tmpd / "dl.torrent"
            if url.startswith("magnet:"):
                # magnet → 先抓 metadata
                r = subprocess.run(["aria2c", "--bt-metadata-only=true", "--bt-save-metadata=true",
                    "-d", str(tmpd), "--stop=1", url],
                    capture_output=True, text=True, timeout=60)
                torrent = next(tmpd.glob("*.torrent"), torrent)
            else:
                urllib.request.urlretrieve(url, str(torrent))

            if not torrent.exists(): return False

            # 選影片檔 index
            vid_idx = self._pick_video(torrent)

            subprocess.run(["aria2c", f"--select-file={vid_idx}",
                "-d", str(tmpd), "--bt-tracker=" + TRACKERS,
                "--max-connection-per-server=16", "--split=16",
                "--seed-time=0", "--bt-stop-timeout=600",
                "--max-overall-upload-limit=10K",
                str(torrent)
            ], capture_output=True, text=True, timeout=1800)

            # 搬檔案
            for f in tmpd.rglob("*"):
                if f.is_file() and f.suffix.lower() in [".mp4", ".mkv", ".avi", ".ts"]:
                    if f.stat().st_size > 5_000_000:
                        shutil.move(str(f), str(fp))
                        break
            return self.verify(str(fp))
        except Exception:
            return False
        finally:
            shutil.rmtree(tmpd, ignore_errors=True)

    def _pick_video(self, torrent: Path) -> str:
        r = subprocess.run(["aria2c", "--show-files", str(torrent)],
            capture_output=True, text=True, timeout=10)
        for line in r.stdout.split("\n"):
            m = re.match(r'\s*(\d+)\|\s*(\S.*)', line)
            if m:
                name = m.group(2).lower()
                if any(name.endswith(e) for e in [".mp4", ".mkv", ".avi", ".ts"]):
                    if "sample" not in name:
                        return m.group(1)
        return "1"