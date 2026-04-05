"""
Synapse – Question Endpoints
POST /questions          (admin: add question)
GET  /questions          (list/filter questions)
GET  /questions/{id}     (single question with answer – admin)
GET  /questions/random   (random question for practice)
"""
import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import DBSession, CurrentUserID
from app.services.question_service import QuestionService
from app.schemas.question import QuestionCreate, QuestionPublic, QuestionWithAnswer, QuestionFilter
from app.utils.enums import Difficulty

router = APIRouter(prefix="/questions", tags=["Questions"])


@router.post("/", response_model=QuestionPublic, status_code=status.HTTP_201_CREATED)
async def create_question(data: QuestionCreate, db: DBSession, _: CurrentUserID):
    """Create a new question (authenticated users only — admin gate to be added)."""
    question = await QuestionService.create(db, data)
    return question


@router.get("/", response_model=list[QuestionPublic])
async def list_questions(
    db: DBSession,
    topics: list[str] | None = Query(None),
    difficulty: Difficulty | None = Query(None),
    count: int = Query(10, ge=1, le=50),
):
    """
    Fetch questions filtered by topic and difficulty.
    Returns random selection of up to `count` questions.
    """
    questions = await QuestionService.fetch_for_quiz(db, count, topics, difficulty)
    return questions


@router.get("/{question_id}", response_model=QuestionWithAnswer)
async def get_question(question_id: uuid.UUID, db: DBSession, _: CurrentUserID):
    """Get a single question including the correct answer and explanation."""
    question = await QuestionService.get_by_id(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question
