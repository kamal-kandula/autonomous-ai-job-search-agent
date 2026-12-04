"""Optional Redis cache for public ATS discovery responses."""
from __future__ import annotations

import json
import os
from typing import Any


class RedisJobCache:
    def __init__(self, url: str | None = None, ttl_seconds: int = 300):
        try:
            import redis
        except ImportError as exc:
            raise RuntimeError("Redis cache requires pip install -e '.[redis]'") from exc
        self.client = redis.Redis.from_url(url or os.environ["REDIS_URL"], decode_responses=True)
        self.ttl_seconds = ttl_seconds

    def get_or_fetch(self, key: str, fetcher) -> list[dict[str, Any]]:
        cached = self.client.get(key)
        if cached:
            return json.loads(cached)
        jobs = fetcher()
        self.client.setex(key, self.ttl_seconds, json.dumps(jobs))
        return jobs
