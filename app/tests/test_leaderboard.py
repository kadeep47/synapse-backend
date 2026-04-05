"""
Tests – Leaderboard Service (Unit Tests)
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.leaderboard_service import LeaderboardService


@pytest.fixture
def mock_redis():
    redis = AsyncMock()
    redis.zincrby = AsyncMock(return_value=100.0)
    redis.zrevrange = AsyncMock(return_value=[("user_1", 150.0), ("user_2", 120.0)])
    redis.zrevrank = AsyncMock(return_value=0)
    redis.zscore = AsyncMock(return_value=150.0)
    redis.expire = AsyncMock(return_value=True)
    redis.pipeline = MagicMock(return_value=AsyncMock())
    return redis


@pytest.mark.asyncio
async def test_update_global_leaderboard(mock_redis):
    svc = LeaderboardService(mock_redis)
    await svc.update_global("user_1", 50.0)
    mock_redis.zincrby.assert_called_once()


@pytest.mark.asyncio
async def test_get_global_top(mock_redis):
    svc = LeaderboardService(mock_redis)
    result = await svc.get_global_top(10)
    assert len(result) == 2
    assert result[0]["user_id"] == "user_1"
    assert result[0]["score"] == 150.0


@pytest.mark.asyncio
async def test_get_user_rank(mock_redis):
    svc = LeaderboardService(mock_redis)
    rank = await svc.get_user_rank("leaderboard:global", "user_1")
    assert rank == 1  # 0-indexed + 1


@pytest.mark.asyncio
async def test_get_user_score(mock_redis):
    svc = LeaderboardService(mock_redis)
    score = await svc.get_user_score("leaderboard:global", "user_1")
    assert score == 150.0


@pytest.mark.asyncio
async def test_user_not_on_leaderboard(mock_redis):
    mock_redis.zrevrank = AsyncMock(return_value=None)
    svc = LeaderboardService(mock_redis)
    rank = await svc.get_user_rank("leaderboard:global", "unknown_user")
    assert rank is None
