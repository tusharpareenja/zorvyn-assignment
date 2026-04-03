from datetime import date, datetime, UTC

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.enums import TransactionType
from app.models.financial_record import FinancialRecord
from app.schemas.financial_record import FinancialRecordCreate, FinancialRecordUpdate


def _not_deleted():
    return FinancialRecord.deleted_at.is_(None)


async def create_record(
    db: AsyncSession, data: FinancialRecordCreate, created_by_id: int | None
) -> FinancialRecord:
    rec = FinancialRecord(
        amount=data.amount,
        type=data.type,
        category=data.category.strip(),
        transaction_date=data.transaction_date,
        description=data.description,
        created_by_id=created_by_id,
    )
    db.add(rec)
    await db.flush()
    await db.refresh(rec)
    return rec


async def get_record(db: AsyncSession, record_id: int) -> FinancialRecord | None:
    r = await db.execute(
        select(FinancialRecord).where(
            and_(FinancialRecord.id == record_id, _not_deleted())
        )
    )
    return r.scalar_one_or_none()


async def list_records(
    db: AsyncSession,
    *,
    skip: int = 0,
    limit: int = 20,
    type_filter: TransactionType | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
) -> tuple[list[FinancialRecord], int]:
    conditions = [_not_deleted()]
    if type_filter is not None:
        conditions.append(FinancialRecord.type == type_filter)
    if category:
        conditions.append(FinancialRecord.category.ilike(f"%{category.strip()}%"))
    if date_from is not None:
        conditions.append(FinancialRecord.transaction_date >= date_from)
    if date_to is not None:
        conditions.append(FinancialRecord.transaction_date <= date_to)
    if search:
        term = f"%{search.strip()}%"
        conditions.append(
            or_(
                FinancialRecord.category.ilike(term),
                FinancialRecord.description.ilike(term),
            )
        )

    base = select(FinancialRecord).where(and_(*conditions))
    count_r = await db.execute(
        select(func.count()).select_from(FinancialRecord).where(and_(*conditions))
    )
    total = int(count_r.scalar_one())

    r = await db.execute(
        base.order_by(FinancialRecord.transaction_date.desc(), FinancialRecord.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(r.scalars().all()), total


async def update_record(
    db: AsyncSession, record_id: int, data: FinancialRecordUpdate
) -> FinancialRecord:
    rec = await get_record(db, record_id)
    if rec is None:
        raise NotFoundError("Financial record not found")
    if data.amount is not None:
        rec.amount = data.amount
    if data.type is not None:
        rec.type = data.type
    if data.category is not None:
        rec.category = data.category.strip()
    if data.transaction_date is not None:
        rec.transaction_date = data.transaction_date
    if data.description is not None:
        rec.description = data.description
    await db.flush()
    await db.refresh(rec)
    return rec


async def soft_delete_record(db: AsyncSession, record_id: int) -> None:
    rec = await get_record(db, record_id)
    if rec is None:
        raise NotFoundError("Financial record not found")
    rec.deleted_at = datetime.now(UTC)
    await db.flush()
