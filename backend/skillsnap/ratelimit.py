"""In-process, per-client rate limiting for the endpoint that does real work.

Scope, stated plainly: these counters live inside one Python process. The
production deployment runs two gunicorn workers, so the effective ceiling for a
single client is up to twice the configured limit, and a restart clears the
counters. That is enough to stop one script from burning the service; it is not
a distributed quota. A shared store is the next step if that matters.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Window:
    """`limit` requests per `seconds` seconds, per key."""

    limit: int
    seconds: float

    @classmethod
    def parse(cls, raw: str | None, default: "Window") -> "Window":
        """Parse "12/60" (12 requests per 60 seconds). Malformed input keeps the default."""
        if not raw:
            return default
        count, _, seconds = str(raw).partition("/")
        try:
            parsed = cls(int(count), float(seconds))
        except ValueError:
            return default
        return parsed if parsed.limit > 0 and parsed.seconds > 0 else default


class SlidingWindowLimiter:
    """A monotonic-clock sliding window, keyed by client, bounded in memory."""

    MAX_KEYS = 4096

    def __init__(self, window: Window) -> None:
        self.window = window
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, now: float | None = None) -> tuple[bool, int, float]:
        """Record one request. Returns (allowed, remaining, retry_after_seconds)."""
        moment = time.monotonic() if now is None else now
        cutoff = moment - self.window.seconds
        with self._lock:
            if len(self._hits) > self.MAX_KEYS:
                self._sweep(cutoff)
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.window.limit:
                return False, 0, max(0.0, bucket[0] + self.window.seconds - moment)
            bucket.append(moment)
            return True, self.window.limit - len(bucket), 0.0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _sweep(self, cutoff: float) -> None:
        for key in [key for key, hits in self._hits.items() if not hits or hits[-1] <= cutoff]:
            self._hits.pop(key, None)
