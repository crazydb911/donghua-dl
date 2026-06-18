# donghua-dl

華語動漫（國漫）批次下載器。Provider plugin 架構，支援 BT (Nyaa.si) + Web (luciferdonghua.in 等站) 多來源自動切換。

## 特色

- **雙來源備援** — BT 種子優先（aria2c），Web 串流 fallback（yt-dlp）
- **Plugin 架構** — 新增來源只需實作 `BaseProvider`，不改核心
- **並行下載** — ThreadPool 同時跑多集
- **自動校驗** — ffprobe 檢查影片時長，確保檔案完整
- **範圍選擇** — 支援 `--start 1 --end 49` 分批下載
- **斷點續傳** — 已下載自動跳過，失敗追蹤

## 安裝

```bash
# 系統依賴
apt install aria2 ffmpeg   # Debian/Ubuntu
pip install yt-dlp curl_cffi

# 安裝 donghua-dl
git clone https://github.com/YOUR_USER/donghua-dl.git
cd donghua-dl
pip install -e .
```

> **BT 下載需 host 網路**：Docker 容器內使用 aria2c BT 需 `--network host`，否則 peer 連線會失敗。Web 來源 (yt-dlp) 不受影響。

## 快速開始

### 1. 建立 config

複製 `examples/xianyi.json` 修改：

```json
{
  "title": "你的動漫名稱",
  "target_dir": "/path/to/download/dir",
  "filename_fmt": "{title}_Ep{ep:03d}.mp4",
  "parallel": 3,
  "providers": [
    { "name": "nyaa", "query": "動漫名 GM-Team" },
    { "name": "luciferdonghua", "anime_url": "https://luciferdonghua.in/anime/your-anime/" }
  ]
}
```

### 2. 掃描可用集數

```bash
donghua-dl -c my_anime.json scan
```

### 3. 下載全部

```bash
donghua-dl -c my_anime.json dl
```

### 4. 下載指定範圍

```bash
donghua-dl -c my_anime.json dl --start 1 --end 49
```

## 自訂 Provider

```python
from donghua_dl.providers import BaseProvider, Episode, register

@register
class MySiteProvider(BaseProvider):
    name = "mysite"
    label = "My Site"

    def search(self) -> list[Episode]:
        # 掃描站點，回傳所有 Episode
        return [Episode(number=1, title="Ep01", url="https://...")]

    def extract(self, episode: Episode) -> Episode:
        # 填入 source_url / source_type
        episode.source_url = "https://..."
        episode.source_type = "web"  # or "torrent"
        return episode
```

## License

MIT