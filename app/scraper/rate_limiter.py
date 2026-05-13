"""Per-domain rate limiter for polite scraping."""

import asyncio
import time


class RateLimiter:
    """Token-bucket rate limiter, one per domain.

    Usage:
        limiter = RateLimiter()
        async with limiter.for_domain("51job.com", max_per_second=2):
            await fetch_page()
    """

    def __init__(self):
        self._last_calls: dict[str, float] = {}

    def for_domain(self, domain: str, max_per_second: float = 1.0):
        return _DomainSlot(self._last_calls, domain, max_per_second)


class _DomainSlot:
    def __init__(
        self, store: dict[str, float], domain: str, max_per_second: float
    ):
        self._store = store
        self._domain = domain
        self._min_interval = 1.0 / max_per_second if max_per_second > 0 else 0

    async def __aenter__(self):
        last = self._store.get(self._domain, 0.0)
        elapsed = time.time() - last
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)
        return self

    async def __aexit__(self, *args):
        self._store[self._domain] = time.time()
