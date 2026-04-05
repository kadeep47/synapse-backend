"""
Synapse – Quiz Engine
The core game brain for Practice and Speed Run sessions.

Responsibilities:
  - Question selection (topic, difficulty, adaptive future hook)
  - Session creation and progression
  - Scoring (correct answer + speed bonus)
  - Answer evaluation
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quiz_session import QuizSession
from app.models.attempt import Attempt
from app.models.question import Question
from app.schemas.quiz import QuizSessionCreate, AnswerSubmit, AnswerResult
from app.services.question_service import QuestionService
from app.utils.enums import SessionStatus, SessionType
from app.utils.constants import (
    SCORE_CORRECT_BASE,
    SCORE_SPEED_BONUS_MAX,
    SPEEDRUN_TIME_BONUS_THRESHOLD_SECONDS,
)


class QuizEngine:

    @staticmethod
    async def start_session(
        db: AsyncSession, user_id: uuid.UUID, data: QuizSessionCreate
    ) -> QuizSession:
        """
        Create a new quiz session:
        1. Select questions via QuestionService based on config.
        2. Store question_ids in session (ordered list).
        3. Persist QuizSession with ACTIVE status.
        """
        questions = await QuestionService.fetch_for_quiz(
            db=db,
            count=data.question_count,
            topics=data.topics,
            difficulty=data.difficulty,
        )
        if not questions:
            raise ValueError("No questions found matching the given filters.")

        question_ids = [str(q.id) for q in questions]

        config = {
            "topics": data.topics,
            "difficulty": data.difficulty.value if data.difficulty else None,
            "question_count": data.question_count,
        }

        session = QuizSession(
            user_id=user_id,
            session_type=data.session_type,
            status=SessionStatus.ACTIVE,
            question_ids=question_ids,
            current_index=0,
            score=0.0,
            config=config,
            time_limit_seconds=data.time_limit_seconds,
        )
        db.add(session)
        await db.flush()
        return session

    @staticmethod
    def calculate_score(
        is_correct: bool,
        time_taken: float,
        session_type: SessionType,
    ) -> float:
        """
        Scoring logic:
          - Base score for correct answer: SCORE_CORRECT_BASE (10)
          - Speed bonus in speedrun: up to SCORE_SPEED_BONUS_MAX (5)
          - Wrong answers: 0 (no penalty by default)
        """
        if not is_correct:
            return 0.0

        base = float(SCORE_CORRECT_BASE)

        if session_type == SessionType.SPEEDRUN:
            # Speed bonus: max bonus if answered within threshold, linearly scaled
            if time_taken <= SPEEDRUN_TIME_BONUS_THRESHOLD_SECONDS:
                bonus = SCORE_SPEED_BONUS_MAX
            else:
                bonus = max(
                    0.0,
                    SCORE_SPEED_BONUS_MAX * (1 - (time_taken - SPEEDRUN_TIME_BONUS_THRESHOLD_SECONDS) / 30),
                )
            return base + round(bonus, 2)

        return base

    @staticmethod
    def evaluate_answer(question: Question, selected_answers: list[str]) -> bool:
        """
        Check if selected_answers exactly match the question's correct_answers.
        Order-insensitive comparison.
        """
        return set(selected_answers) == set(question.correct_answers)

    @staticmethod
    async def submit_answer(
        db: AsyncSession,
        session: QuizSession,
        question: Question,
        data: AnswerSubmit,
    ) -> tuple[AnswerResult, QuizSession]:
        """
        Process a single answer submission:
        1. Evaluate correctness.
        2. Calculate score.
        3. Record Attempt.
        4. Advance session index or mark as completed.
        5. Return AnswerResult with next question (if any).
        """
        is_correct = QuizEngine.evaluate_answer(question, data.selected_answers)
        score_awarded = QuizEngine.calculate_score(is_correct, data.time_taken, session.session_type)

        # Record attempt
        attempt = Attempt(
            user_id=session.user_id,
            question_id=question.id,
            quiz_session_id=session.id,
            selected_answers=data.selected_answers,
            is_correct=is_correct,
            time_taken=data.time_taken,
            score_awarded=score_awarded,
        )
        db.add(attempt)

        # Advance session
        session.score += score_awarded
        session.current_index += 1

        total = len(session.question_ids)
        next_question = None

        if session.current_index >= total:
            session.status = SessionStatus.COMPLETED
        else:
            # Load next question (returned in response — no extra round-trip needed)
            from app.services.question_service import QuestionService  # local to avoid circular
            next_id = uuid.UUID(session.question_ids[session.current_index])
            next_q_map = await QuestionService.fetch_by_ids(db, [next_id])
            next_question_model = next_q_map.get(next_id)
            if next_question_model:
                from app.schemas.question import QuestionPublic
                next_question = QuestionPublic.model_validate(next_question_model)

        result = AnswerResult(
            is_correct=is_correct,
            correct_answers=question.correct_answers,
            score_awarded=score_awarded,
            cumulative_score=session.score,
            explanation_text=question.explanation_text if is_correct is False else None,
            next_question=next_question,
        )
        return result, session

    @staticmethod
    async def abandon_session(db: AsyncSession, session: QuizSession) -> QuizSession:
        session.status = SessionStatus.ABANDONED
        return session
