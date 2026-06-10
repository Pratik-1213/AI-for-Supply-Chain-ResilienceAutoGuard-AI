"""
Lightweight JSON-backed data store. On first run, `seed.py` populates the
`data/` directory; the API loads it into memory at startup. Keeps the prototype
dependency-free (no DB server) while still being a real persistence layer.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)


def _path(name: str) -> Path:
    return DATA_DIR / f"{name}.json"


def save(name: str, obj: Any) -> None:
    with open(_path(name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def load(name: str, default: Any = None) -> Any:
    p = _path(name)
    if not p.exists():
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def exists(name: str) -> bool:
    return _path(name).exists()


class Store:
    """In-memory cache of all datasets, loaded once at startup."""

    def __init__(self) -> None:
        self.suppliers: list[dict] = load("suppliers", [])
        self.parts: list[dict] = load("parts", [])
        self.timeseries: dict[str, list[dict]] = load("timeseries", {})
        self.signals: list[dict] = load("signals", [])
        self._sup_idx = {s["id"]: s for s in self.suppliers}
        self._part_idx = {p["id"]: p for p in self.parts}

    @property
    def ready(self) -> bool:
        return bool(self.suppliers and self.parts)

    def supplier(self, sid: str) -> dict | None:
        return self._sup_idx.get(sid)

    def part(self, pid: str) -> dict | None:
        return self._part_idx.get(pid)


_store: Store | None = None


def get_store() -> Store:
    global _store
    if _store is None:
        _store = Store()
    return _store


def reload_store() -> Store:
    global _store
    _store = Store()
    return _store
