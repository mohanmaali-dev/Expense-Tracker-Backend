from calendar import monthrange
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.personal.model import PersonalCategory, PersonalExpense
from app.modules.personal.schemas import (
    CategorySpending,
    PersonalCategoryCreate,
    PersonalCategoryUpdate,
    PersonalExpenseSummary,
    PersonalExpenseUpdate,
    PersonalExpenseWrite,
)
from app.modules.users.model import User

DEFAULT_PERSONAL_CATEGORIES = (
    ("Food", "#F97316", "utensils"),
    ("Transport", "#3B82F6", "car"),
    ("Housing", "#8B5CF6", "house"),
    ("Shopping", "#EC4899", "shopping-bag"),
    ("Bills", "#14B8A6", "receipt"),
    ("Health", "#22C55E", "heart-pulse"),
    ("Entertainment", "#EAB308", "popcorn"),
    ("Other", "#64748B", "circle"),
)


def create_default_categories(db: Session, user_id: UUID) -> None:
    db.add_all(
        PersonalCategory(user_id=user_id, name=name, color=color, icon=icon)
        for name, color, icon in DEFAULT_PERSONAL_CATEGORIES
    )


def list_categories(db: Session, user: User) -> list[PersonalCategory]:
    return list(
        db.scalars(
            select(PersonalCategory)
            .where(PersonalCategory.user_id == user.id, PersonalCategory.is_active.is_(True))
            .order_by(PersonalCategory.name)
        )
    )


def _category_name_exists(
    db: Session, user_id: UUID, name: str, exclude_id: UUID | None = None
) -> bool:
    query = select(PersonalCategory.id).where(
        PersonalCategory.user_id == user_id,
        func.lower(PersonalCategory.name) == name.lower(),
    )
    if exclude_id:
        query = query.where(PersonalCategory.id != exclude_id)
    return db.scalar(query) is not None


def create_category(db: Session, user: User, data: PersonalCategoryCreate) -> PersonalCategory:
    name = data.name.strip()
    if _category_name_exists(db, user.id, name):
        raise AppError(409, "A personal category with this name already exists")
    category = PersonalCategory(
        user_id=user.id,
        name=name,
        color=data.color.upper(),
        icon=data.icon,
    )
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A personal category with this name already exists") from None
    db.refresh(category)
    return category


def _get_category(db: Session, user_id: UUID, category_id: UUID) -> PersonalCategory:
    category = db.scalar(
        select(PersonalCategory).where(
            PersonalCategory.id == category_id,
            PersonalCategory.user_id == user_id,
        )
    )
    if category is None:
        raise AppError(404, "Personal category not found")
    return category


def update_category(
    db: Session,
    user: User,
    category_id: UUID,
    data: PersonalCategoryUpdate,
) -> PersonalCategory:
    category = _get_category(db, user.id, category_id)
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if _category_name_exists(db, user.id, changes["name"], category.id):
            raise AppError(409, "A personal category with this name already exists")
    if changes.get("color"):
        changes["color"] = changes["color"].upper()
    for field, value in changes.items():
        setattr(category, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A personal category with this name already exists") from None
    db.refresh(category)
    return category


def archive_category(db: Session, user: User, category_id: UUID) -> None:
    category = _get_category(db, user.id, category_id)
    category.is_active = False
    db.commit()


def _get_expense(db: Session, user_id: UUID, expense_id: UUID) -> PersonalExpense:
    expense = db.scalar(
        select(PersonalExpense).where(
            PersonalExpense.id == expense_id,
            PersonalExpense.user_id == user_id,
        )
    )
    if expense is None:
        raise AppError(404, "Personal expense not found")
    return expense


def _apply_expense(
    db: Session,
    expense: PersonalExpense,
    user_id: UUID,
    data: PersonalExpenseWrite,
) -> None:
    category = db.scalar(
        select(PersonalCategory).where(
            PersonalCategory.id == data.category_id,
            PersonalCategory.user_id == user_id,
            PersonalCategory.is_active.is_(True),
        )
    )
    if category is None:
        raise AppError(422, "Select one of your active personal categories")
    expense.title = data.title.strip()
    expense.description = data.description
    expense.amount = data.amount
    expense.expense_date = data.expense_date
    expense.category_id = data.category_id


def create_expense(db: Session, user: User, data: PersonalExpenseWrite) -> PersonalExpense:
    expense = PersonalExpense(user_id=user.id)
    _apply_expense(db, expense, user.id, data)
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


def list_expenses(
    db: Session,
    user: User,
    start_date: date | None,
    end_date: date | None,
    category_id: UUID | None,
    limit: int,
    offset: int,
) -> list[PersonalExpense]:
    query = (
        select(PersonalExpense)
        .where(PersonalExpense.user_id == user.id)
        .order_by(PersonalExpense.expense_date.desc(), PersonalExpense.created_at.desc())
    )
    if start_date:
        query = query.where(PersonalExpense.expense_date >= start_date)
    if end_date:
        query = query.where(PersonalExpense.expense_date <= end_date)
    if category_id:
        query = query.where(PersonalExpense.category_id == category_id)
    return list(db.scalars(query.limit(limit).offset(offset)))


def get_expense(db: Session, user: User, expense_id: UUID) -> PersonalExpense:
    return _get_expense(db, user.id, expense_id)


def update_expense(
    db: Session,
    user: User,
    expense_id: UUID,
    data: PersonalExpenseUpdate,
) -> PersonalExpense:
    expense = _get_expense(db, user.id, expense_id)
    _apply_expense(db, expense, user.id, data)
    db.commit()
    db.refresh(expense)
    return expense


def delete_expense(db: Session, user: User, expense_id: UUID) -> None:
    expense = _get_expense(db, user.id, expense_id)
    db.delete(expense)
    db.commit()


def get_summary(
    db: Session,
    user: User,
    start_date: date | None,
    end_date: date | None,
) -> PersonalExpenseSummary:
    today = date.today()
    period_start = start_date or today.replace(day=1)
    period_end = end_date or today.replace(day=monthrange(today.year, today.month)[1])
    if period_start > period_end:
        raise AppError(422, "Start date must be before or equal to end date")

    rows = db.execute(
        select(
            PersonalCategory.id,
            PersonalCategory.name,
            PersonalCategory.color,
            func.sum(PersonalExpense.amount),
            func.count(PersonalExpense.id),
        )
        .join(PersonalExpense, PersonalExpense.category_id == PersonalCategory.id)
        .where(
            PersonalExpense.user_id == user.id,
            PersonalExpense.expense_date >= period_start,
            PersonalExpense.expense_date <= period_end,
        )
        .group_by(PersonalCategory.id, PersonalCategory.name, PersonalCategory.color)
        .order_by(func.sum(PersonalExpense.amount).desc())
    ).all()
    by_category = [
        CategorySpending(
            category_id=category_id,
            category_name=name,
            color=color,
            amount=amount,
            expense_count=count,
        )
        for category_id, name, color, amount, count in rows
    ]
    return PersonalExpenseSummary(
        start_date=period_start,
        end_date=period_end,
        total_amount=sum((item.amount for item in by_category), Decimal("0.00")),
        expense_count=sum(item.expense_count for item in by_category),
        by_category=by_category,
    )
