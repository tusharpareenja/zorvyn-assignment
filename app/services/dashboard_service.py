from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TransactionType
from app.models.financial_record import FinancialRecord
from app.schemas.dashboard import (
    CategoryTotal,
    DashboardSummary,
    MonthlyTrendPoint,
    RecentActivityItem,
)


def _active():
    return FinancialRecord.deleted_at.is_(None)


async def build_dashboard_summary(
    db: AsyncSession,
    *,
    recent_limit: int = 10,
    trend_months: int = 12,
) -> DashboardSummary:
    """Aggregates for dashboard — visible to viewer/analyst/admin (RBAC at route)."""
    # Totals by type
    income_r = await db.execute(
        select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
            and_(_active(), FinancialRecord.type == TransactionType.income)
        )
    )
    expense_r = await db.execute(
        select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
            and_(_active(), FinancialRecord.type == TransactionType.expense)
        )
    )
    total_income = Decimal(str(income_r.scalar_one()))
    total_expenses = Decimal(str(expense_r.scalar_one()))
    net_balance = total_income - total_expenses

    # Category totals (both types)
    cat_r = await db.execute(
        select(
            FinancialRecord.category,
            FinancialRecord.type,
            func.coalesce(func.sum(FinancialRecord.amount), 0),
        )
        .where(_active())
        .group_by(FinancialRecord.category, FinancialRecord.type)
        .order_by(FinancialRecord.category)
    )
    category_totals = [
        CategoryTotal(
            category=row[0],
            total=Decimal(str(row[2])),
            type=row[1],
        )
        for row in cat_r.all()
    ]

    # Recent activity
    recent_r = await db.execute(
        select(FinancialRecord)
        .where(_active())
        .order_by(
            FinancialRecord.transaction_date.desc(),
            FinancialRecord.id.desc(),
        )
        .limit(recent_limit)
    )
    recent_activity = [
        RecentActivityItem(
            id=r.id,
            amount=r.amount,
            type=r.type,
            category=r.category,
            transaction_date=r.transaction_date,
            description=r.description,
        )
        for r in recent_r.scalars().all()
    ]

    # Monthly trends — last N calendar months from DB
    today = date.today()
    start_month = date(today.year, today.month, 1)
    # roll back (trend_months - 1) months
    y, m = start_month.year, start_month.month
    for _ in range(trend_months - 1):
        m -= 1
        if m < 1:
            m = 12
            y -= 1
    window_start = date(y, m, 1)

    tr = await db.execute(
        select(FinancialRecord).where(
            and_(
                _active(),
                FinancialRecord.transaction_date >= window_start,
            )
        )
    )
    rows = list(tr.scalars().all())

    by_month: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"income": Decimal("0"), "expense": Decimal("0")}
    )
    for r in rows:
        key = r.transaction_date.strftime("%Y-%m")
        if r.type == TransactionType.income:
            by_month[key]["income"] += r.amount
        else:
            by_month[key]["expense"] += r.amount

    # Ensure sorted months in window
    monthly_trends: list[MonthlyTrendPoint] = []
    cy, cm = y, m
    for _ in range(trend_months):
        key = f"{cy:04d}-{cm:02d}"
        inc = by_month[key]["income"]
        exp = by_month[key]["expense"]
        monthly_trends.append(
            MonthlyTrendPoint(
                period=key,
                income=inc,
                expense=exp,
                net=inc - exp,
            )
        )
        cm += 1
        if cm > 12:
            cm = 1
            cy += 1

    return DashboardSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=net_balance,
        category_totals=category_totals,
        recent_activity=recent_activity,
        monthly_trends=monthly_trends,
    )
