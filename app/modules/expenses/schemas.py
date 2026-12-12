from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SplitType(StrEnum):
    EQUAL = "equal"
    EXACT = "exact"
    PERCENTAGE = "percentage"


class SplitInput(BaseModel):
    user_id: UUID
    value: Decimal | None = Field(default=None, ge=0)


class ExpenseWrite(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    expense_date: date
    category_id: UUID
    paid_by: UUID
    split_type: SplitType
    splits: list[SplitInput] = Field(min_length=1)

    @field_validator("amount")
    @classmethod
    def normalize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"))


class ExpenseCreate(ExpenseWrite):
    pass


class ExpenseUpdate(ExpenseWrite):
    pass


class SplitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    amount: Decimal


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    group_id: UUID
    category_id: UUID
    title: str
    description: str | None
    amount: Decimal
    expense_date: date
    paid_by: UUID
    created_by: UUID
    split_type: SplitType
    splits: list[SplitRead]
    created_at: datetime
    updated_at: datetime
