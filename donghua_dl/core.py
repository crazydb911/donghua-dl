"""核心下載引擎 — 排程 provider + downloader"""
import json, time, random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from .providers import BaseProvider, Episode
from .downloaders import BaseDownloader

class Engine:
    def __init__(self, config: dict):
        self.config = config
        self.target_dir = Path(config.get("target_dir", "."))
        self.filename_fmt = config.get("filename_fmt", "{title}_Ep{ep:03d}.mp4")
        self.parallel = config.get("parallel", 3)
        self.max_retries = config.get("max_retries", 3)
        self.min_interval = config.get("min_interval", 2)
        self.max_interval = config.get("max_interval", 8)
        self.state_path = self.target_dir / config.get("state_file", "state.json")
        self._state = {}
        self._providers: list[BaseProvider] = []
        self._downloaders: dict[str, BaseDownloader] = {}

    # ── state ──
    def _load_state(self):
        try: self._state = json.loads(self.state_path.read_text())
        except: self._state = {"done": [], "fail": {}}

    def _save_state(self):
        self.target_dir.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self._state, indent=2, ensure_ascii=False))

    def _is_done(self, ep: int) -> bool:
        if ep in self._state.get("done", []): return True
        fp = self.target_dir / self._filename(ep, "?")
        # 檢查是否存在 (glob 因為 title 可能變)
        for f in self.target_dir.glob(f"*_Ep{ep:03d}.*"):
            if f.stat().st_size > 5_000_000: return True
        return False

    def _mark_done(self, ep: int):
        if ep not in self._state.setdefault("done", []):
            self._state["done"].append(ep)

    def _mark_fail(self, ep: int):
        cnt = self._state.setdefault("fail", {}).get(str(ep), 0) + 1
        self._state["fail"][str(ep)] = cnt
        return cnt

    def _filename(self, ep: int, title: str = "") -> str:
        return self.filename_fmt.format(title=title or self.config.get("title", "Donghua"), ep=ep)

    # ── providers / downloaders ──
    def add_provider(self, provider: BaseProvider):
        self._providers.append(provider)

    def add_downloader(self, dl: BaseDownloader):
        self._downloaders[dl.name] = dl

    def _pick_downloader(self, episode: Episode) -> BaseDownloader | None:
        """根據 episode.source_type 選最合適的 downloader"""
        # 優先順序: torrent → aria2, web → ytdlp
        prefs = {
            "torrent": ["aria2"],
            "magnet": ["aria2"],
            "web": ["ytdlp"],
            "direct": ["ytdlp"],
        }
        for name in prefs.get(episode.source_type, ["ytdlp"]):
            dl = self._downloaders.get(name)
            if dl and dl.enabled(): return dl
        # fallback: 任何可用的
        for dl in self._downloaders.values():
            if dl.enabled(): return dl
        return None

    # ── 指令 ──
    def scan(self) -> dict:
        """掃描所有 provider，回傳統計"""
        self._load_state()
        all_eps: dict[int, list[Episode]] = {}
        for p in self._providers:
            if not p.enabled(): continue
            print(f"[scan] {p.label} …")
            for ep in p.search():
                all_eps.setdefault(ep.number, []).append(ep)

        known = sorted(all_eps.keys())
        done = [e for e in known if self._is_done(e)]
        pending = [e for e in known if e not in done]
        for e in done:
            if e not in self._state.get("done", []):
                self._mark_done(e)

        self._state["known"] = known
        self._save_state()

        print(f"[scan] 已知 {len(known)} 集 | 已下載 {len(done)} | 待補 {len(pending)}")
        if pending:
            preview = pending[:20]
            print(f"[scan] 待補: {preview}{'…' if len(pending) > 20 else ''}")
        return {"known": known, "done": done, "pending": pending, "episodes": all_eps}

    def download_range(self, start: int, end: int):
        """下載指定範圍"""
        info = self.scan()
        # 收集範圍內的 episodes
        target_eps: dict[int, list[Episode]] = {}
        for ep_num in range(start, end + 1):
            if self._is_done(ep_num): continue
            if str(ep_num) in self._state.get("fail", {}) and self._state["fail"][str(ep_num)] >= self.max_retries:
                continue
            sources = info["episodes"].get(ep_num, [])
            if sources:
                target_eps[ep_num] = sources

        if not target_eps:
            print("[dl] 沒有需要下載的集數")
            return

        print(f"[dl] 開始 {len(target_eps)} 集 (並行 {self.parallel})")
        ep_list = sorted(target_eps.keys())
        with ThreadPoolExecutor(max_workers=self.parallel) as pool:
            futures = {}
            for ep in ep_list[:self.parallel]:
                sources = target_eps[ep]
                futures[pool.submit(self._dl_one, ep, sources)] = ep

            idx = self.parallel
            for future in as_completed(futures):
                ep, ok, src = future.result()
                self._load_state()
                if ok:
                    self._mark_done(ep)
                    print(f"[dl] Ep{ep:03d} ✓ {src}")
                else:
                    cnt = self._mark_fail(ep)
                    print(f"[dl] Ep{ep:03d} ✗ {src} (×{cnt})")
                self._save_state()

                if idx < len(ep_list):
                    ep2 = ep_list[idx]; idx += 1
                    futures[pool.submit(self._dl_one, ep2, target_eps[ep2])] = ep2
                    time.sleep(1)

        print(f"[dl] 完成: {len(self._state.get('done', []))} 集")

    def _dl_one(self, ep: int, sources: list[Episode]) -> tuple:
        """嘗試多個 source，任一成功即返回"""
        for src_ep in sources:
            # extract
            for p in self._providers:
                try: src_ep = p.extract(src_ep) or src_ep
                except: pass

            dl = self._pick_downloader(src_ep)
            if not dl: continue

            dest = str(self.target_dir / self._filename(ep, src_ep.title))
            time.sleep(random.uniform(self.min_interval, self.max_interval))

            if dl.download(src_ep.source_url, dest):
                return (ep, True, f"{p.label}+{dl.name}")

        return (ep, False, "all-failed")