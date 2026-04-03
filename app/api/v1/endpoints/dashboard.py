from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireRoles
from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.dashboard import DashboardSummary
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[
        User,
        Depends(RequireRoles(UserRole.viewer, UserRole.analyst, UserRole.admin)),
    ],
    recent_limit: int = Query(10, ge=1, le=50),
    trend_months: int = Query(12, ge=1, le=36),
) -> DashboardSummary:
    return await dashboard_service.build_dashboard_summary(
        db,
        recent_limit=recent_limit,
        trend_months=trend_months,
    )
