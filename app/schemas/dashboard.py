from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import TransactionType


class CategoryTotal(BaseModel):
    category: str
    total: Decimal
    type: TransactionType


class RecentActivityItem(BaseModel):
    id: int
    amount: Decimal
    type: TransactionType
    category: str
    transaction_date: date
    description: str | None


class MonthlyTrendPoint(BaseModel):
    period: str = Field(description="YYYY-MM")
    income: Decimal
    expense: Decimal
    net: Decimal


class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    category_totals: list[CategoryTotal]
    recent_activity: list[RecentActivityItem]
    monthly_trends: list[MonthlyTrendPoint]
