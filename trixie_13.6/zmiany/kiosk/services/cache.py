"""Thread-safe cache collectorów z niezależnymi interwałami aktualizacji."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class CacheEntry:
    value: Any = None
    last_attempt: float | None = None
    last_success: float | None = None
    last_error: str | None = None
    error_at: float | None = None


class DataCache:
    """Przechowuje ostatni poprawny wynik i metadane prób odczytu."""

    def __init__(self) -> None:
        self._entries: dict[str, CacheEntry] = {}
        self._lock = threading.RLock()

    def _entry(self, name: str) -> CacheEntry:
        return self._entries.setdefault(name, CacheEntry())

    def needs_update(self, name: str, interval: float) -> bool:
        if interval < 0:
            raise ValueError("Cache interval cannot be negative.")
        with self._lock:
            entry = self._entries.get(name)
            if entry is None or entry.last_attempt is None:
                return True
            return time.monotonic() - entry.last_attempt >= interval

    def mark_attempt(self, name: str, timestamp: float | None = None) -> None:
        with self._lock:
            self._entry(name).last_attempt = (
                time.monotonic() if timestamp is None else timestamp
            )

    def set(self, name: str, value: Any, timestamp: float | None = None) -> None:
        now = time.monotonic() if timestamp is None else timestamp
        with self._lock:
            entry = self._entry(name)
            entry.value = value
            entry.last_attempt = now
            entry.last_success = now
            entry.last_error = None
            entry.error_at = None

    def get(self, name: str, default: Any = None) -> Any:
        with self._lock:
            entry = self._entries.get(name)
            return default if entry is None or entry.value is None else entry.value

    def has(self, name: str) -> bool:
        with self._lock:
            entry = self._entries.get(name)
            return entry is not None and entry.value is not None

    def set_error(
        self, name: str, error: str, timestamp: float | None = None
    ) -> None:
        now = time.monotonic() if timestamp is None else timestamp
        with self._lock:
            entry = self._entry(name)
            entry.last_attempt = now
            entry.last_error = error
            entry.error_at = now
            # Celowo nie nadpisujemy entry.value ani last_success.

    def get_entry(self, name: str) -> CacheEntry | None:
        with self._lock:
            entry = self._entries.get(name)
            if entry is None:
                return None
            return CacheEntry(
                value=entry.value,
                last_attempt=entry.last_attempt,
                last_success=entry.last_success,
                last_error=entry.last_error,
                error_at=entry.error_at,
            )

    def last_success(self, name: str) -> float | None:
        with self._lock:
            entry = self._entries.get(name)
            return None if entry is None else entry.last_success

    def last_error(self, name: str) -> str | None:
        with self._lock:
            entry = self._entries.get(name)
            return None if entry is None else entry.last_error

    def age(self, name: str) -> float | None:
        with self._lock:
            entry = self._entries.get(name)
            if entry is None or entry.last_success is None:
                return None
            return max(0.0, time.monotonic() - entry.last_success)

    def invalidate(self, name: str | None = None) -> None:
        """Wymusza kolejny odczyt, zachowując ostatnie poprawne wartości."""
        with self._lock:
            entries = (
                self._entries.values()
                if name is None
                else (self._entries[name],) if name in self._entries else ()
            )
            for entry in entries:
                entry.last_attempt = None

    def clear(self, name: str | None = None) -> None:
        """Usuwa wpisy cache. Do wymuszania odczytu używaj invalidate()."""
        with self._lock:
            if name is None:
                self._entries.clear()
            else:
                self._entries.pop(name, None)


cache = DataCache()
