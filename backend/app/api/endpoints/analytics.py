"""Analytics API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.schemas import AnalyticsSummary
from app.services.review_service import get_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsSummary)
async def get_analytics_summary(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> AnalyticsSummary:
    """Return aggregate analytics for the dashboard."""
    user_id = int(current_user["sub"])
    data = await get_analytics(db, user_id=user_id)
    return AnalyticsSummary(**data)
