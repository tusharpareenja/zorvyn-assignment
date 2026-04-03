from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import RequireRoles, get_current_user
from app.core.exceptions import NotFoundError
from app.database import get_db
from app.models.enums import TransactionType, UserRole
from app.models.user import User
from app.schemas.common import Message, Paginated
from app.schemas.financial_record import (
    FinancialRecordCreate,
    FinancialRecordRead,
    FinancialRecordUpdate,
)
from app.services import financial_record_service

router = APIRouter(prefix="/records", tags=["financial records"])


@router.get("", response_model=Paginated[FinancialRecordRead])
async def list_records(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.analyst, UserRole.admin))],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    type: TransactionType | None = Query(None, alias="type"),
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = Query(None, max_length=200),
) -> Paginated[FinancialRecordRead]:
    skip = (page - 1) * page_size
    items, total = await financial_record_service.list_records(
        db,
        skip=skip,
        limit=page_size,
        type_filter=type,
        category=category,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    return Paginated(
        items=[FinancialRecordRead.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=FinancialRecordRead, status_code=201)
async def create_record(
    data: FinancialRecordCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: Annotated[User, Depends(RequireRoles(UserRole.admin))],
) -> FinancialRecordRead:
    rec = await financial_record_service.create_record(
        db, data, created_by_id=current.id
    )
    await db.commit()
    return FinancialRecordRead.model_validate(rec)


@router.get("/{record_id}", response_model=FinancialRecordRead)
async def get_record(
    record_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.analyst, UserRole.admin))],
) -> FinancialRecordRead:
    rec = await financial_record_service.get_record(db, record_id)
    if rec is None:
        raise NotFoundError("Financial record not found")
    return FinancialRecordRead.model_validate(rec)


@router.patch("/{record_id}", response_model=FinancialRecordRead)
async def update_record(
    record_id: int,
    data: FinancialRecordUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.admin))],
) -> FinancialRecordRead:
    rec = await financial_record_service.update_record(db, record_id, data)
    await db.commit()
    return FinancialRecordRead.model_validate(rec)


@router.delete("/{record_id}", response_model=Message)
async def delete_record(
    record_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(RequireRoles(UserRole.admin))],
) -> Message:
    await financial_record_service.soft_delete_record(db, record_id)
    await db.commit()
    return Message(detail="Record deleted")
