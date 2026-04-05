"""
Tests – Quiz Engine Flows
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.tests.conftest import register_and_login
from app.services.question_service import QuestionService
from app.schemas.question import QuestionCreate, AnswerOption
from app.utils.enums import Difficulty


async def seed_questions(db: AsyncSession, count: int = 5):
    """Helper: insert test questions into DB."""
    for i in range(count):
        await QuestionService.create(db, QuestionCreate(
            question_text=f"Test question {i}?",
            options=[
                AnswerOption(key="A", text="Correct answer"),
                AnswerOption(key="B", text="Wrong answer"),
            ],
            correct_answers=["A"],
            difficulty=Difficulty.EASY,
            topic_tags=["anatomy"],
            explanation_text="A is correct.",
        ))
    await db.commit()


@pytest.mark.asyncio
async def test_start_quiz_session(client: AsyncClient, db_session: AsyncSession):
    await seed_questions(db_session)
    tokens = await register_and_login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = await client.post("/api/v1/quiz/sessions", json={
        "session_type": "practice",
        "question_count": 5,
    }, headers=headers)

    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "active"
    assert data["total_questions"] == 5
    assert data["current_index"] == 0


@pytest.mark.asyncio
async def test_get_session(client: AsyncClient, db_session: AsyncSession):
    await seed_questions(db_session)
    tokens = await register_and_login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_resp = await client.post("/api/v1/quiz/sessions", json={
        "session_type": "practice", "question_count": 3
    }, headers=headers)
    session_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/quiz/sessions/{session_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == session_id


@pytest.mark.asyncio
async def test_elo_calculation():
    """Unit test for pure ELO calculation — no DB needed."""
    from app.services.elo_service import calculate_elo_change
    winner_delta, loser_delta = calculate_elo_change(1000, 1000)
    assert winner_delta == 16
    assert loser_delta == -16

    # Player with lower rating upsets higher
    winner_delta, loser_delta = calculate_elo_change(800, 1200)
    assert winner_delta > 16  # Upset bonus
    assert loser_delta < -16


@pytest.mark.asyncio
async def test_start_speedrun(client: AsyncClient, db_session: AsyncSession):
    await seed_questions(db_session, count=20)
    tokens = await register_and_login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = await client.post(
        "/api/v1/quiz/speedrun?question_count=10&time_limit=60",
        headers=headers
    )
    assert resp.status_code == 201
    assert resp.json()["session_type"] == "speedrun"
