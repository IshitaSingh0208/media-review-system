"""Redis cache with a safe fallback.

If the redis package is missing or the Redis server is not running, every
function quietly does nothing, so the app still works using the database.
"""
import json
import os
import threading

from src.logger import get_logger

try:
    import redis
    from redis.backoff import NoBackoff
    from redis.retry import Retry
except ImportError:          # redis package not installed
    redis = None

log = get_logger("cache")

REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
DEFAULT_TTL = 60             # seconds before a cached value expires

_client = None
_checked = False
_lock = threading.Lock()     # threads may call this at the same time


def _get_client():
    """Connect to Redis once. Return None if it is not available."""
    global _client, _checked
    with _lock:
        if _checked:
            return _client
        _checked = True
        if redis is None:
            log.warning("redis package not installed - running without cache")
            return None
        try:
            client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT,
                                 decode_responses=True,
                                 socket_connect_timeout=1, socket_timeout=1,
                                 retry=Retry(NoBackoff(), 0))
            client.ping()
            _client = client
            log.info("Connected to Redis at %s:%s", REDIS_HOST, REDIS_PORT)
        except Exception:
            _client = None
            log.warning("Redis not reachable - running without cache")
        return _client


def is_available():
    return _get_client() is not None


def get(key):
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        log.exception("Redis get failed for key %s", key)
        return None


def put(key, value, ttl=DEFAULT_TTL):
    client = _get_client()
    if client is None:
        return
    try:
        client.set(key, json.dumps(value), ex=ttl)
        log.debug("Cached %s for %ss", key, ttl)
    except Exception:
        log.exception("Redis set failed for key %s", key)


def delete_prefix(prefix):
    """Remove every key that starts with prefix (used when data changes)."""
    client = _get_client()
    if client is None:
        return
    try:
        for key in client.scan_iter(f"{prefix}*"):
            client.delete(key)
        log.debug("Cache cleared for prefix %s", prefix)
    except Exception:
        log.exception("Redis delete failed for prefix %s", prefix)
