"""
Tests – User Endpoints
"""
import pytest
from httpx import AsyncClient
from app.tests.conftest import TEST_USER, register_and_login


@pytest.mark.asyncio
async def test_get_my_profile(client: AsyncClient):
    tokens = await register_and_login(client)
    resp = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == TEST_USER["name"]
    assert data["elo_rating"] == 1000
    assert "rank_tier" in data


@pytest.mark.asyncio
async def test_update_my_profile(client: AsyncClient):
    tokens = await register_and_login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    resp = await client.put("/api/v1/users/me", json={
        "name": "Updated Name",
        "country": "India",
        "college": "AIIMS Delhi",
    }, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Name"
    assert resp.json()["country"] == "India"


@pytest.mark.asyncio
async def test_get_elo(client: AsyncClient):
    tokens = await register_and_login(client)
    resp = await client.get(
        "/api/v1/elo/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["elo_rating"] == 1000
    assert data["rank_tier"] == "bronze"


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
