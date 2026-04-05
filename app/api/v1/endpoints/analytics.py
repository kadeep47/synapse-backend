"""
Synapse – Analytics Endpoints
GET /analytics/me       (personal performance stats)
"""
import uuid

from fastapi import APIRouter

from app.core.dependencies import DBSession, CurrentUserID
from app.services.analytics_service import AnalyticsService
from app.schemas.analytics import UserAnalytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/me", response_model=UserAnalytics)
async def my_analytics(current_user_id: CurrentUserID, db: DBSession):
    """
    Return full analytics for the authenticated user:
    accuracy, weak/strong topics, session counts, battle stats.
    """
    return await AnalyticsService.get_user_analytics(db, uuid.UUID(current_user_id))
