"""Shared TTL cache for cross-domain use (e.g. HTML caching in analyze → localize flows)."""

import time
from typing import Any, Optional


class TTLCache:
    """Simple in-memory key-value cache with time-to-live expiry."""

    def __init__(self, ttl: int = 900) -> None:
        self._store: dict[str, tuple[Any, float]] = {}
        self._ttl = ttl

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (value, time.time())

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, ts = entry
        if time.time() - ts > self._ttl:
            del self._store[key]
            return None
        return value

    def delete(self, key: str) -> None:
        self._store.pop(key, None)
