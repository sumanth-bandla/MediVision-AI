from __future__ import annotations

import copy
import time
from collections import OrderedDict
from threading import RLock


class PendingAnalysisStore:
    def __init__(self, max_entries: int = 1000, ttl_seconds: int = 86400):
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._items: OrderedDict[tuple[str, str], tuple[float, dict]] = OrderedDict()
        self._lock = RLock()

    def _remove_expired(self, now: float) -> None:
        expired = [key for key, (expires_at, _) in self._items.items() if expires_at <= now]
        for key in expired:
            self._items.pop(key, None)

    def put(self, user_id: str, analysis_id: str, record: dict) -> None:
        now = time.monotonic()
        key = (user_id, analysis_id)
        with self._lock:
            self._remove_expired(now)
            self._items[key] = (now + self._ttl_seconds, copy.deepcopy(record))
            self._items.move_to_end(key)
            while len(self._items) > self._max_entries:
                self._items.popitem(last=False)

    def get(self, user_id: str, analysis_id: str) -> dict | None:
        now = time.monotonic()
        key = (user_id, analysis_id)
        with self._lock:
            self._remove_expired(now)
            entry = self._items.get(key)
            return copy.deepcopy(entry[1]) if entry else None

    def discard(self, user_id: str, analysis_id: str) -> None:
        with self._lock:
            self._items.pop((user_id, analysis_id), None)


pending_analyses = PendingAnalysisStore()
