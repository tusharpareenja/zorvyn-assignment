from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TransactionType


class FinancialRecordBase(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    type: TransactionType
    category: str = Field(min_length=1, max_length=128)
    transaction_date: date
    description: str | None = Field(default=None, max_length=5000)


class FinancialRecordCreate(FinancialRecordBase):
    pass


class FinancialRecordUpdate(BaseModel):
    amount: Decimal | None = Field(
        default=None, gt=0, max_digits=14, decimal_places=2
    )
    type: TransactionType | None = None
    category: str | None = Field(default=None, min_length=1, max_length=128)
    transaction_date: date | None = None
    description: str | None = Field(default=None, max_length=5000)


class FinancialRecordRead(FinancialRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime
