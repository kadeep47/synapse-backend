"""
Synapse – Test Configuration
pytest fixtures for real PostgreSQL test database.
"""
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.redis import init_redis, close_redis, get_redis
from app.main import app

# ── Use a separate test database ──────────────────────────────────────────────
TEST_DATABASE_URL = settings.database_url.replace(
    "/synapse_db", "/synapse_test_db"
)

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionFactory = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    """Single event loop for the whole test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def setup_database():
    """Create all tables before tests, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session(setup_database) -> AsyncSession:
    """Fresh DB session per test, rolled back after."""
    async with TestSessionFactory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session) -> AsyncClient:
    """Test HTTP client with DB override."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Shared test data helpers ───────────────────────────────────────────────────
TEST_USER = {
    "name": "Test User",
    "email": "test@synapse.dev",
    "password": "TestPass123!",
}


async def register_and_login(client: AsyncClient) -> dict:
    """Register a user and return token pair."""
    await client.post("/api/v1/auth/register", json=TEST_USER)
    resp = await client.post("/api/v1/auth/login", json={
        "email": TEST_USER["email"],
        "password": TEST_USER["password"],
        "device_type": "web",
    })
    return resp.json()
