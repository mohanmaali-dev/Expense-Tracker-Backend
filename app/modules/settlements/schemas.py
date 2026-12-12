from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SettlementCreate(BaseModel):
    paid_by: UUID
    paid_to: UUID
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    settlement_date: date
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("amount")
    @classmethod
    def normalize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"))


class SettlementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    group_id: UUID
    paid_by: UUID
    paid_to: UUID
    amount: Decimal
    settlement_date: date
    note: str | None
    created_by: UUID
    created_at: datetime


class UserBalance(BaseModel):
    user_id: UUID
    full_name: str
    balance: Decimal


class SimplifiedDebt(BaseModel):
    from_user_id: UUID
    from_user_name: str
    to_user_id: UUID
    to_user_name: str
    amount: Decimal


class GroupBalances(BaseModel):
    currency: str
    balances: list[UserBalance]
    simplified_debts: list[SimplifiedDebt]
