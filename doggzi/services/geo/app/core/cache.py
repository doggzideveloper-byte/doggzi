"""Tiny cache: Redis when REDIS_URL is set, otherwise an in-process dict (dev/tests)."""
import json
import time
from typing import Any

from .config import get_settings

_mem: dict[str, tuple[float, str]] = {}
_redis = None


def _client():
    global _redis
    url = get_settings().redis_url
    if not url:
        return None
    if _redis is None:
        import redis

        _redis = redis.Redis.from_url(url, socket_timeout=1)
    return _redis


def get(key: str) -> Any | None:
    try:
        r = _client()
        if r is not None:
            raw = r.get(key)
            return json.loads(raw) if raw else None
    except Exception:  # cache is best-effort: never fail a request because Redis is down
        return None
    hit = _mem.get(key)
    if hit and hit[0] > time.time():
        return json.loads(hit[1])
    return None


def set(key: str, value: Any, ttl: int) -> None:
    raw = json.dumps(value)
    try:
        r = _client()
        if r is not None:
            r.setex(key, ttl, raw)
            return
    except Exception:
        return
    _mem[key] = (time.time() + ttl, raw)


def clear() -> None:
    _mem.clear()


def delete_prefix(prefix: str) -> None:
    try:
        r = _client()
        if r is not None:
            for k in r.scan_iter(f"{prefix}*"):
                r.delete(k)
            return
    except Exception:
        return
    for k in [k for k in _mem if k.startswith(prefix)]:
        _mem.pop(k, None)


def incr_with_ttl(key: str, ttl: int) -> int:
    """Atomic counter for rate limiting. Falls back to a best-effort in-process counter."""
    try:
        r = _client()
        if r is not None:
            n = r.incr(key)
            if n == 1:
                r.expire(key, ttl)
            return int(n)
    except Exception:
        pass
    now = time.time()
    hit = _mem.get(key)
    if hit and hit[0] > now:
        n = int(json.loads(hit[1])) + 1
        _mem[key] = (hit[0], json.dumps(n))
        return n
    _mem[key] = (now + ttl, json.dumps(1))
    return 1
