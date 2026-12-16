"""Small in-process fixed-window rate limiter.

The application runs as one process on a single free-tier instance, so an
in-memory counter is enough. It resets when the process restarts, including
after a hosting cold start; this is documented in the README.
"""

import math
import time
from dataclasses import dataclass


@dataclass
class _Bucket:
    reset_at: float
    count: int


_buckets: dict[str, _Bucket] = {}

# Expired buckets are pruned once the dict grows past this size.
_PRUNE_THRESHOLD = 5000


def consume(key: str, limit: int, window_seconds: int) -> int:
    """Record one attempt for `key`.

    Returns `0` when the attempt is allowed, otherwise the number of seconds
    until the window resets so callers can send `Retry-After`.
    """

    now = time.monotonic()
    bucket = _buckets.get(key)

    if bucket is None or now >= bucket.reset_at:
        _buckets[key] = _Bucket(reset_at=now + window_seconds, count=1)
        if len(_buckets) > _PRUNE_THRESHOLD:
            _prune(now)
        return 0

    if bucket.count >= limit:
        return max(1, math.ceil(bucket.reset_at - now))

    bucket.count += 1
    return 0


def _prune(now: float) -> None:
    expired = [key for key, bucket in _buckets.items() if now >= bucket.reset_at]
    for key in expired:
        _buckets.pop(key, None)


def reset_rate_limits() -> None:
    """Clear all counters (used by tests and local tooling)."""

    _buckets.clear()
