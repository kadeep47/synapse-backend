"""
Synapse – Quiz Endpoints
POST /quiz/sessions          (start a new quiz session)
GET  /quiz/sessions/{id}     (get session state)
POST /quiz/sessions/{id}/answer   (submit an answer)
POST /quiz/sessions/{id}/abandon  (abandon session)
GET  /quiz/sessions/{id}/result   (get final result)

POST /quiz/speedrun          (start a speedrun session)
"""
import uuid

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession, RedisClient, CurrentUserID
from app.middleware.anti_cheat import check_duplicate_attempt, mark_attempt_submitted, validate_time_taken
from app.services.quiz_engine import QuizEngine
from app.services.question_service import QuestionService
from app.services.speedrun_service import SpeedRunService
from app.sessions.quiz_session_manager import QuizSessionManager
from app.events.event_publisher import emit_attempt_made, emit_quiz_completed
from app.schemas.quiz import (
    QuizSessionCreate, QuizSessionPublic, AnswerSubmit, AnswerResult, SessionResult
)
from app.schemas.question import QuestionPublic
from app.utils.enums import SessionStatus, SessionType
from sqlalchemy import select
from app.models.quiz_session import QuizSession
from app.models.attempt import Attempt
from sqlalchemy import func

router = APIRouter(prefix="/quiz", tags=["Quiz"])


@router.post("/sessions", response_model=QuizSessionPublic, status_code=status.HTTP_201_CREATED)
async def start_session(
    data: QuizSessionCreate,
    current_user_id: CurrentUserID,
    db: DBSession,
    redis: RedisClient,
):
    """Start a new practice or speedrun quiz session."""
    try:
        session = await QuizEngine.start_session(db, uuid.UUID(current_user_id), data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    # Cache in Redis for fast access during play
    manager = QuizSessionManager(redis)
    await manager.cache_session(session)

    return QuizSessionPublic(
        id=session.id,
        session_type=session.session_type,
        status=session.status,
        current_index=session.current_index,
        total_questions=len(session.question_ids),
        score=session.score,
        created_at=session.created_at,
    )


@router.get("/sessions/{session_id}", response_model=QuizSessionPublic)
async def get_session(session_id: uuid.UUID, current_user_id: CurrentUserID, db: DBSession):
    """Get the current state of a quiz session."""
    result = await db.execute(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.user_id == uuid.UUID(current_user_id),
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return QuizSessionPublic(
        id=session.id,
        session_type=session.session_type,
        status=session.status,
        current_index=session.current_index,
        total_questions=len(session.question_ids),
        score=session.score,
        created_at=session.created_at,
    )


@router.get("/sessions/{session_id}/question", response_model=QuestionPublic)
async def get_current_question(
    session_id: uuid.UUID, current_user_id: CurrentUserID, db: DBSession
):
    """Get the current question for this session."""
    result = await db.execute(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.user_id == uuid.UUID(current_user_id),
            QuizSession.status == SessionStatus.ACTIVE,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Active session not found")

    if session.current_index >= len(session.question_ids):
        raise HTTPException(status_code=410, detail="Session is complete")

    q_id = uuid.UUID(session.question_ids[session.current_index])
    q_map = await QuestionService.fetch_by_ids(db, [q_id])
    question = q_map.get(q_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question


@router.post("/sessions/{session_id}/answer", response_model=AnswerResult)
async def submit_answer(
    session_id: uuid.UUID,
    data: AnswerSubmit,
    current_user_id: CurrentUserID,
    db: DBSession,
    redis: RedisClient,
):
    """
    Submit an answer for the current question in a session.
    Returns correctness, score, explanation, and next question.
    """
    # Anti-cheat: time validation
    is_valid, error = validate_time_taken(data.time_taken)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=error)

    # Anti-cheat: duplicate check
    is_dup = await check_duplicate_attempt(redis, str(session_id), str(data.question_id))
    if is_dup:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Answer already submitted for this question")

    # Load session
    result = await db.execute(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.user_id == uuid.UUID(current_user_id),
            QuizSession.status == SessionStatus.ACTIVE,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Active session not found")

    # Check speedrun expiry
    if session.session_type == SessionType.SPEEDRUN:
        if SpeedRunService.is_session_expired(session):
            session.status = SessionStatus.ABANDONED
            raise HTTPException(status_code=status.HTTP_408_REQUEST_TIMEOUT, detail="Speedrun session expired")

    # Load question
    q_map = await QuestionService.fetch_by_ids(db, [data.question_id])
    question = q_map.get(data.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Process answer
    answer_result, session = await QuizEngine.submit_answer(db, session, question, data)

    # Mark as submitted (anti-cheat dedup)
    await mark_attempt_submitted(redis, str(session_id), str(data.question_id))

    # Update Redis cache
    manager = QuizSessionManager(redis)
    await manager.cache_session(session)

    # Emit events for async processing
    await emit_attempt_made(
        redis=redis,
        user_id=current_user_id,
        question_id=str(data.question_id),
        topic_tags=question.topic_tags,
        is_correct=answer_result.is_correct,
        time_taken=data.time_taken,
        score_awarded=answer_result.score_awarded,
    )

    # Emit completion event if session done
    if session.status == SessionStatus.COMPLETED:
        await emit_quiz_completed(
            redis=redis,
            user_id=current_user_id,
            session_id=str(session.id),
            session_type=session.session_type.value,
            total_score=session.score,
            topics=list(set(t for t in question.topic_tags)),
        )
        # Invalidate Redis cache
        await manager.invalidate(session.id)

    return answer_result


@router.post("/sessions/{session_id}/abandon", status_code=status.HTTP_200_OK)
async def abandon_session(
    session_id: uuid.UUID, current_user_id: CurrentUserID, db: DBSession, redis: RedisClient
):
    """Abandon an active session."""
    result = await db.execute(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.user_id == uuid.UUID(current_user_id),
            QuizSession.status == SessionStatus.ACTIVE,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Active session not found")

    await QuizEngine.abandon_session(db, session)
    manager = QuizSessionManager(redis)
    await manager.invalidate(session.id)
    return {"message": "Session abandoned", "session_id": str(session_id)}


@router.get("/sessions/{session_id}/result", response_model=SessionResult)
async def get_session_result(
    session_id: uuid.UUID, current_user_id: CurrentUserID, db: DBSession
):
    """Get the final result of a completed session."""
    result = await db.execute(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.user_id == uuid.UUID(current_user_id),
            QuizSession.status == SessionStatus.COMPLETED,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Completed session not found")

    # Count correct attempts for this session
    stats = await db.execute(
        select(
            func.count(Attempt.id).label("total"),
            func.sum(func.cast(Attempt.is_correct, type_=None)).label("correct"),
        ).where(Attempt.quiz_session_id == session_id)
    )
    row = stats.one()
    total = row.total or 0
    correct = int(row.correct or 0)

    from datetime import UTC, datetime
    elapsed = (datetime.now(UTC) - session.created_at.replace(tzinfo=UTC)).total_seconds()

    return SessionResult(
        session_id=session.id,
        session_type=session.session_type,
        total_score=session.score,
        total_questions=len(session.question_ids),
        correct_count=correct,
        accuracy=round(correct / total, 4) if total else 0.0,
        time_taken_seconds=round(elapsed, 2),
        rank_change=None,
    )


@router.post("/speedrun", response_model=QuizSessionPublic, status_code=status.HTTP_201_CREATED)
async def start_speedrun(
    current_user_id: CurrentUserID,
    db: DBSession,
    redis: RedisClient,
    question_count: int = 20,
    time_limit: int = 120,
):
    """Start a speedrun session with a time limit (default 120 seconds)."""
    try:
        session = await SpeedRunService.start(
            db, uuid.UUID(current_user_id), question_count, time_limit
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    manager = QuizSessionManager(redis)
    await manager.cache_session(session)

    return QuizSessionPublic(
        id=session.id,
        session_type=session.session_type,
        status=session.status,
        current_index=session.current_index,
        total_questions=len(session.question_ids),
        score=session.score,
        created_at=session.created_at,
    )
