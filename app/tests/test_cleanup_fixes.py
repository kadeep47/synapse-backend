"""
Tests – Regression tests for cleanup bug fixes
"""
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import settings
from app.middleware.rate_limiter import RateLimiterMiddleware
from app.utils.helpers import topic_leaderboard_key, weekly_leaderboard_key
from app.workers.arq_settings import get_redis_settings
from app.workers.scheduler import reset_weekly_leaderboard


def test_leaderboard_keys_use_settings_prefixes(monkeypatch):
    monkeypatch.setattr(settings, "leaderboard_weekly_key_prefix", "custom:weekly")
    monkeypatch.setattr(settings, "leaderboard_topic_key_prefix", "custom:topic")

    assert weekly_leaderboard_key(2026, 3) == "custom:weekly:2026:03"
    assert topic_leaderboard_key("anatomy") == "custom:topic:anatomy"


def test_arq_redis_settings_preserves_password(monkeypatch):
    monkeypatch.setattr(
        settings,
        "arq_redis_url",
        "redis://:s3cr3t@redis.internal:6380/2",
    )
    rs = get_redis_settings()
    assert rs.host == "redis.internal"
    assert rs.port == 6380
    assert rs.database == 2
    assert rs.password == "s3cr3t"


@pytest.mark.asyncio
async def test_rate_limiter_uses_unique_sorted_set_members(monkeypatch):
    added_members: list[str] = []

    class FakePipe:
        def zremrangebyscore(self, *args):
            return self

        def zadd(self, key, mapping):
            added_members.extend(mapping.keys())
            return self

        def zcard(self, *args):
            return self

        def expire(self, *args):
            return self

        async def execute(self):
            return [0, 1, 1, True]

    fake_redis = MagicMock()
    fake_redis.pipeline.return_value = FakePipe()

    monkeypatch.setattr(
        "app.middleware.rate_limiter.get_redis", lambda: fake_redis
    )
    monkeypatch.setattr("app.middleware.rate_limiter.time.time", lambda: 1700000000.0)

    middleware = RateLimiterMiddleware(app=AsyncMock())

    class FakeResponse:
        def __init__(self):
            self.headers = {}

    async def call_next(_request):
        return FakeResponse()

    request = MagicMock()
    request.url.path = "/api/v1/questions/"
    request.headers = {}
    request.client.host = "127.0.0.1"

    await middleware.dispatch(request, call_next)
    await middleware.dispatch(request, call_next)

    assert len(added_members) == 2
    assert added_members[0] != added_members[1]


@pytest.mark.asyncio
async def test_reset_weekly_leaderboard_handles_iso_53_week_year(monkeypatch):
    # 2027-01-04 is ISO week 1 of 2027; 7 days earlier is 2026-12-28 (ISO week 53 of 2026)
    from datetime import UTC, datetime

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 1, 4, 0, 0, 0, tzinfo=UTC)

    monkeypatch.setattr("app.workers.scheduler.datetime", FixedDateTime)

    captured_keys: list[str] = []

    async def fake_zrevrange(key, start, end, withscores=False):
        captured_keys.append(key)
        return []

    fake_redis = MagicMock()
    fake_redis.zrevrange = AsyncMock(side_effect=fake_zrevrange)

    await reset_weekly_leaderboard({"redis": fake_redis})

    assert captured_keys == [f"{settings.leaderboard_weekly_key_prefix}:2026:53"]
