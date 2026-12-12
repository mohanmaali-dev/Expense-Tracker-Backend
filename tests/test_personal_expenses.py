from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.personal import service
from app.modules.personal.schemas import (
    PersonalCategoryCreate,
    PersonalExpenseCreate,
    PersonalExpenseUpdate,
)
from tests.conftest import FakeEmailService, create_verified_user


def test_personal_expense_workflow(db_session: Session, fake_email: FakeEmailService) -> None:
    user, _ = create_verified_user(db_session, fake_email, "personal@example.com", "Personal User")
    categories = service.list_categories(db_session, user)
    assert {category.name for category in categories} >= {
        "Food",
        "Transport",
        "Housing",
        "Health",
        "Other",
    }

    food = next(category for category in categories if category.name == "Food")
    expense = service.create_expense(
        db_session,
        user,
        PersonalExpenseCreate(
            title="Lunch",
            description="Workday meal",
            amount=Decimal("250.50"),
            expense_date="2026-12-12",
            category_id=food.id,
        ),
    )
    assert expense.user_id == user.id
    assert expense.amount == Decimal("250.50")

    updated = service.update_expense(
        db_session,
        user,
        expense.id,
        PersonalExpenseUpdate(
            title="Lunch with coffee",
            amount=Decimal("300.00"),
            expense_date="2026-12-12",
            category_id=food.id,
        ),
    )
    assert updated.title == "Lunch with coffee"

    summary = service.get_summary(
        db_session,
        user,
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert summary.total_amount == Decimal("300.00")
    assert summary.expense_count == 1
    assert summary.by_category[0].category_name == "Food"


def test_personal_expenses_are_private_and_validate_categories(
    db_session: Session, fake_email: FakeEmailService
) -> None:
    user, _ = create_verified_user(db_session, fake_email, "one@example.com", "User One")
    other, _ = create_verified_user(db_session, fake_email, "two@example.com", "User Two")
    custom = service.create_category(
        db_session,
        user,
        PersonalCategoryCreate(name="Education", color="#2563EB", icon="book"),
    )
    expense = service.create_expense(
        db_session,
        user,
        PersonalExpenseCreate(
            title="Course",
            amount=Decimal("999.00"),
            expense_date="2026-12-01",
            category_id=custom.id,
        ),
    )

    with pytest.raises(AppError) as hidden:
        service.get_expense(db_session, other, expense.id)
    assert hidden.value.status_code == 404
    assert service.list_expenses(db_session, other, None, None, None, 50, 0) == []

    service.archive_category(db_session, user, custom.id)
    assert service.get_expense(db_session, user, expense.id).category_id == custom.id
    with pytest.raises(AppError) as inactive:
        service.create_expense(
            db_session,
            user,
            PersonalExpenseCreate(
                title="Another course",
                amount=Decimal("500.00"),
                expense_date="2026-12-02",
                category_id=custom.id,
            ),
        )
    assert inactive.value.status_code == 422


def test_personal_expense_summary_rejects_invalid_period(
    db_session: Session, fake_email: FakeEmailService
) -> None:
    user, _ = create_verified_user(db_session, fake_email, "period@example.com", "Period User")
    with pytest.raises(AppError) as invalid:
        service.get_summary(db_session, user, date(2026, 12, 31), date(2026, 12, 1))
    assert invalid.value.message == "Start date must be before or equal to end date"
