from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class GroupRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class GroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    currency: str = Field(default="INR", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        if not value.isalpha():
            raise ValueError("Currency must contain three letters")
        return value.upper()


class GroupUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)


class GroupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    currency: str
    created_by: UUID
    created_at: datetime
    current_user_role: GroupRole
    member_count: int


class MemberAdd(BaseModel):
    email: EmailStr
    role: GroupRole = GroupRole.MEMBER


class MemberRoleUpdate(BaseModel):
    role: GroupRole


class MemberRead(BaseModel):
    user_id: UUID
    email: EmailStr
    full_name: str
    role: GroupRole
    joined_at: datetime
