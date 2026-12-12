from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PersonalCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    color: str = Field(default="#64748B", pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = Field(default=None, max_length=50)


class PersonalCategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = Field(default=None, max_length=50)


class PersonalCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    color: str
    icon: str | None
    is_active: bool
    created_at: datetime


class PersonalExpenseWrite(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    expense_date: date
    category_id: UUID

    @field_validator("amount")
    @classmethod
    def normalize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"))


class PersonalExpenseCreate(PersonalExpenseWrite):
    pass


class PersonalExpenseUpdate(PersonalExpenseWrite):
    pass


class PersonalExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_id: UUID
    title: str
    description: str | None
    amount: Decimal
    expense_date: date
    created_at: datetime
    updated_at: datetime


class CategorySpending(BaseModel):
    category_id: UUID
    category_name: str
    color: str
    amount: Decimal
    expense_count: int


class PersonalExpenseSummary(BaseModel):
    start_date: date
    end_date: date
    total_amount: Decimal
    expense_count: int
    by_category: list[CategorySpending]
