"""Nyaa.si provider — GM-Team 1080P  torrent"""
import re, urllib.request
from . import BaseProvider, Episode, register

TRACKERS = "udp://open.stealth.si:80/announce,udp://tracker.opentrackr.org:1337/announce,udp://exodus.desync.com:6969/announce,udp://tracker.torrent.eu.org:451/announce,http://nyaa.tracker.wf:7777/announce"

@register
class NyaaProvider(BaseProvider):
    name = "nyaa"
    label = "Nyaa.si (GM-Team 1080P)"

    def __init__(self, query: str = "", max_page: int = 5):
        self.query = query
        self.max_page = max_page
        self._episodes: list[Episode] = []

    def search(self) -> list[Episode]:
        self._episodes = []
        seen = set()
        for p in range(1, self.max_page + 1):
            url = f"https://nyaa.si/?f=0&c=0_0&q={urllib.request.quote(self.query)}&s=seeders&o=desc&p={p}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                html = urllib.request.urlopen(req, timeout=15).read().decode()
                for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.DOTALL):
                    tm = re.search(r'<a href="/view/(\d+)"[^>]*title="([^"]+)"', row)
                    mm = re.search(r'href="(magnet:\?[^"]+)"', row)
                    if not (tm and mm): continue
                    vid, title = tm.group(1), tm.group(2)
                    magnet = mm.group(1).replace("&amp;", "&")
                    durl = f"https://nyaa.si/download/{vid}.torrent"
                    nums = sorted(set(int(n) for n in re.findall(r'\b(\d+)\b', title) if 1 <= int(n) <= 999))
                    if not nums: continue
                    for n in nums:
                        if n in seen: continue
                        seen.add(n)
                        self._episodes.append(Episode(
                            number=n, title=title,
                            source_url=durl, source_type="torrent",
                            extra={"magnet": magnet, "nyaa_id": vid}
                        ))
            except Exception as e:
                continue
        return self._episodes

    def extract(self, episode: Episode) -> Episode:
        # .torrent URL 已在 search() 填入
        return episode