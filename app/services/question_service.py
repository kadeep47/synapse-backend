"""
Synapse – Question Service
Manages the question repository: CRUD, filtering, and bank queries.
"""
import uuid
from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.schemas.question import QuestionCreate
from app.utils.enums import Difficulty


class QuestionService:

    @staticmethod
    async def create(db: AsyncSession, data: QuestionCreate) -> Question:
        question = Question(
            question_text=data.question_text,
            options=[opt.model_dump() for opt in data.options],
            correct_answers=data.correct_answers,
            difficulty=data.difficulty,
            topic_tags=data.topic_tags,
            explanation_text=data.explanation_text,
            explanation_type=data.explanation_type,
            source=data.source,
        )
        db.add(question)
        await db.flush()
        return question

    @staticmethod
    async def get_by_id(db: AsyncSession, question_id: uuid.UUID) -> Question | None:
        result = await db.execute(
            select(Question).where(Question.id == question_id, Question.is_active == True)  # noqa: E712
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def fetch_for_quiz(
        db: AsyncSession,
        count: int,
        topics: list[str] | None = None,
        difficulty: Difficulty | None = None,
    ) -> Sequence[Question]:
        """
        Fetch `count` questions matching the given filters.
        Questions are selected randomly to provide variety per session.
        """
        query = select(Question).where(Question.is_active == True)  # noqa: E712

        if difficulty:
            query = query.where(Question.difficulty == difficulty)

        if topics:
            # PostgreSQL JSONB overlap operator
            query = query.where(
                Question.topic_tags.op("?|")(topics)
            )

        query = query.order_by(func.random()).limit(count)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def fetch_by_ids(
        db: AsyncSession, question_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Question]:
        """Fetch questions by a list of IDs, returned as a keyed dict."""
        result = await db.execute(
            select(Question).where(Question.id.in_(question_ids))
        )
        return {q.id: q for q in result.scalars().all()}
