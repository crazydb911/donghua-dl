"""Provider 基底類別 — 所有來源實作此接口"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Episode:
    """單集資訊"""
    number: int
    title: str = ""
    url: str = ""            # 集數頁面 URL
    source_url: str = ""     # 實際下載 URL（影片檔/磁力/.torrent）
    source_type: str = ""    # "torrent" | "magnet" | "direct" | "hls"
    size_mb: int = 0
    extra: dict = field(default_factory=dict)

class BaseProvider(ABC):
    name: str = "base"
    label: str = "Base Provider"

    @abstractmethod
    def search(self) -> list[Episode]:
        """掃描所有可用集數，回傳 Episode 列表"""
        ...

    @abstractmethod
    def extract(self, episode: Episode) -> Optional[Episode]:
        """提取單集實際下載 URL，填入 source_url / source_type"""
        ...

    def enabled(self) -> bool:
        """檢查此 provider 的依賴是否可用"""
        return True

# Provider registry
_registry: dict[str, type[BaseProvider]] = {}

def register(cls):
    _registry[cls.name] = cls
    return cls

def get(name: str) -> Optional[BaseProvider]:
    return _registry[name]() if name in _registry else None

def list_all() -> list[str]:
    return list(_registry.keys())