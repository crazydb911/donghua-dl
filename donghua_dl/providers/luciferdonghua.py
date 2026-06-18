"""LuciferDonghua.in provider — Dailymotion / OK.RU web scraping"""
from . import BaseProvider, Episode, register

@register
class LuciferDonghuaProvider(BaseProvider):
    name = "luciferdonghua"
    label = "LuciferDonghua.in (Dailymotion/OK.RU)"

    MAIN = "https://luciferdonghua.in/anime/renegade-immortal-xian-ni/"

    def __init__(self, anime_url: str = ""):
        self.anime_url = anime_url or self.MAIN

    @staticmethod
    def ep_url(n: int) -> str:
        suffix = "subtitle" if n <= 49 else "lucifer-donghua"
        return f"https://luciferdonghua.in/renegade-immortal-xian-ni-episode-{n:02d}-{suffix}/"

    def search(self) -> list[Episode]:
        eps = []
        try:
            from curl_cffi import requests
            r = requests.get(self.anime_url, impersonate="chrome131", timeout=30)
            nums = sorted(set(int(m.group(1)) for m in __import__('re').finditer(r'episode-(\d+)', r.text) if 1 <= int(m.group(1)) <= 999))
            eps = [Episode(number=n, title=f"Ep{n:03d}", url=self.ep_url(n)) for n in nums]
        except Exception:
            pass
        return eps

    def extract(self, episode: Episode) -> Episode:
        # yt-dlp 會直接從 episode URL 提取影片
        episode.source_url = episode.url or self.ep_url(episode.number)
        episode.source_type = "web"
        return episode