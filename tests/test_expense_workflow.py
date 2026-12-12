from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.categories import service as category_service
from app.modules.categories.schemas import CategoryCreate
from app.modules.expenses import service as expense_service
from app.modules.expenses.schemas import ExpenseCreate, SplitInput, SplitType
from app.modules.groups import service as group_service
from app.modules.groups.schemas import GroupCreate, MemberAdd
from app.modules.settlements import service as settlement_service
from app.modules.settlements.schemas import SettlementCreate
from tests.conftest import FakeEmailService, create_verified_user


def test_complete_group_expense_and_settlement_workflow(
    db_session: Session, fake_email: FakeEmailService
) -> None:
    owner, _ = create_verified_user(db_session, fake_email, "owner@example.com", "Owner")
    member, _ = create_verified_user(db_session, fake_email, "member@example.com", "Member")
    group = group_service.create_group(
        db_session,
        owner,
        GroupCreate(name="Goa Trip", description="Shared trip costs", currency="inr"),
    )
    categories = category_service.list_categories(db_session, owner, group.id)
    assert {category.name for category in categories} >= {"Food", "Travel", "Other"}

    group_service.add_member(
        db_session,
        owner,
        group.id,
        MemberAdd(email=member.email, role="member"),
    )
    assert fake_email.notifications[-1][0] == member.email

    accommodation = next(item for item in categories if item.name == "Accommodation")
    expense = expense_service.create_expense(
        db_session,
        owner,
        group.id,
        ExpenseCreate(
            title="Hotel",
            amount=Decimal("1000.01"),
            expense_date="2026-12-10",
            category_id=accommodation.id,
            paid_by=owner.id,
            split_type=SplitType.EQUAL,
            splits=[SplitInput(user_id=owner.id), SplitInput(user_id=member.id)],
        ),
    )
    assert [split.amount for split in expense.splits] == [
        Decimal("500.01"),
        Decimal("500.00"),
    ]

    balances = settlement_service.calculate_balances(db_session, member, group.id)
    by_user = {item.user_id: item.balance for item in balances.balances}
    assert by_user[owner.id] == Decimal("500.00")
    assert by_user[member.id] == Decimal("-500.00")

    settlement_service.create_settlement(
        db_session,
        member,
        group.id,
        SettlementCreate(
            paid_by=member.id,
            paid_to=owner.id,
            amount=Decimal("500.00"),
            settlement_date="2026-12-12",
            note="UPI",
        ),
    )
    final = settlement_service.calculate_balances(db_session, owner, group.id)
    assert all(item.balance == Decimal("0.00") for item in final.balances)
    assert final.simplified_debts == []


def test_permissions_categories_and_split_validation(
    db_session: Session, fake_email: FakeEmailService
) -> None:
    owner, _ = create_verified_user(db_session, fake_email, "owner2@example.com", "Owner Two")
    outsider, _ = create_verified_user(db_session, fake_email, "outside@example.com", "Outsider")
    group = group_service.create_group(db_session, owner, GroupCreate(name="Private Group"))

    with pytest.raises(AppError) as hidden:
        group_service.get_group(db_session, outsider, group.id)
    assert hidden.value.status_code == 404

    custom = category_service.create_category(
        db_session,
        owner,
        group.id,
        CategoryCreate(name="Activities", color="#22C55E", icon="ticket"),
    )
    assert custom.name == "Activities"

    with pytest.raises(AppError) as forbidden:
        category_service.create_category(
            db_session,
            outsider,
            group.id,
            CategoryCreate(name="Hidden"),
        )
    assert forbidden.value.status_code == 404

    with pytest.raises(AppError) as invalid_split:
        expense_service.create_expense(
            db_session,
            owner,
            group.id,
            ExpenseCreate(
                title="Invalid",
                amount=Decimal("100.00"),
                expense_date="2026-12-12",
                category_id=custom.id,
                paid_by=owner.id,
                split_type=SplitType.EXACT,
                splits=[SplitInput(user_id=owner.id, value=Decimal("90.00"))],
            ),
        )
    assert invalid_split.value.message == "Exact split values must total the expense"
