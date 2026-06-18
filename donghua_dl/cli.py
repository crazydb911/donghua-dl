#!/usr/bin/env python3
"""donghua-dl CLI"""
import sys, json, argparse
from pathlib import Path
from .core import Engine
from .providers.nyaa import NyaaProvider
from .providers.luciferdonghua import LuciferDonghuaProvider
from .downloaders.aria2 import Aria2Downloader
from .downloaders.ytdlp import YtdlpDownloader

def main():
    p = argparse.ArgumentParser(prog="donghua-dl", description="華語動漫批次下載器")
    p.add_argument("-c", "--config", default="donghua_config.json", help="設定檔路徑")
    sub = p.add_subparsers(dest="cmd")

    s1 = sub.add_parser("scan", help="掃描所有來源，列出可用集數")
    s2 = sub.add_parser("dl", help="下載所有缺失集數")
    s2.add_argument("--start", type=int, default=0, help="起始集數")
    s2.add_argument("--end", type=int, default=0, help="結束集數")

    args = p.parse_args()
    if not args.cmd:
        p.print_help(); return

    # 載入 config
    config = {}
    if Path(args.config).exists():
        config = json.loads(Path(args.config).read_text())

    engine = Engine(config)

    # 註冊 providers (由 config 控制)
    for pc in config.get("providers", []):
        name = pc.get("name", "")
        if name == "nyaa":
            engine.add_provider(NyaaProvider(query=pc.get("query", "")))
        elif name == "luciferdonghua":
            engine.add_provider(LuciferDonghuaProvider(anime_url=pc.get("anime_url", "")))

    # 註冊 downloaders
    engine.add_downloader(Aria2Downloader())
    engine.add_downloader(YtdlpDownloader())

    if args.cmd == "scan":
        engine.scan()
    elif args.cmd == "dl":
        engine.scan()
        s = args.start; e = args.end or max(engine._state.get("known", [999]))
        engine.download_range(s, e)