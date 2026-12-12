from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppError
from app.modules.expenses.model import Expense
from app.modules.groups.model import Group, GroupMember
from app.modules.groups.service import get_membership
from app.modules.settlements.model import Settlement
from app.modules.settlements.schemas import (
    GroupBalances,
    SettlementCreate,
    SimplifiedDebt,
    UserBalance,
)
from app.modules.users.model import User

ZERO = Decimal("0.00")


def calculate_balances(db: Session, user: User, group_id: UUID) -> GroupBalances:
    get_membership(db, group_id, user.id)
    group = db.get(Group, group_id)
    member_rows = db.execute(
        select(GroupMember.user_id, User.full_name)
        .join(User, User.id == GroupMember.user_id)
        .where(GroupMember.group_id == group_id)
    ).all()
    names = dict(member_rows)
    balances = dict.fromkeys(names, ZERO)

    expenses = db.scalars(
        select(Expense).where(Expense.group_id == group_id).options(selectinload(Expense.splits))
    )
    for expense in expenses:
        balances[expense.paid_by] += expense.amount
        for split in expense.splits:
            balances[split.user_id] -= split.amount

    settlements = db.scalars(select(Settlement).where(Settlement.group_id == group_id))
    for settlement in settlements:
        balances[settlement.paid_by] += settlement.amount
        balances[settlement.paid_to] -= settlement.amount

    balances = {key: value.quantize(Decimal("0.01")) for key, value in balances.items()}
    creditors = [[key, value] for key, value in balances.items() if value > ZERO]
    debtors = [[key, -value] for key, value in balances.items() if value < ZERO]
    debts: list[SimplifiedDebt] = []

    creditor_index = debtor_index = 0
    while creditor_index < len(creditors) and debtor_index < len(debtors):
        creditor_id, credit = creditors[creditor_index]
        debtor_id, debt = debtors[debtor_index]
        amount = min(credit, debt)
        debts.append(
            SimplifiedDebt(
                from_user_id=debtor_id,
                from_user_name=names[debtor_id],
                to_user_id=creditor_id,
                to_user_name=names[creditor_id],
                amount=amount,
            )
        )
        creditors[creditor_index][1] -= amount
        debtors[debtor_index][1] -= amount
        if creditors[creditor_index][1] == ZERO:
            creditor_index += 1
        if debtors[debtor_index][1] == ZERO:
            debtor_index += 1

    return GroupBalances(
        currency=group.currency,
        balances=[
            UserBalance(user_id=user_id, full_name=names[user_id], balance=amount)
            for user_id, amount in balances.items()
        ],
        simplified_debts=debts,
    )


def create_settlement(
    db: Session, user: User, group_id: UUID, data: SettlementCreate
) -> Settlement:
    membership = get_membership(db, group_id, user.id)
    if data.paid_by == data.paid_to:
        raise AppError(422, "Payer and recipient must be different")
    member_ids = set(
        db.scalars(select(GroupMember.user_id).where(GroupMember.group_id == group_id))
    )
    if data.paid_by not in member_ids or data.paid_to not in member_ids:
        raise AppError(422, "Payer and recipient must be group members")
    if user.id not in {data.paid_by, data.paid_to} and membership.role not in {
        "owner",
        "admin",
    }:
        raise AppError(403, "You cannot record this settlement")
    settlement = Settlement(group_id=group_id, created_by=user.id, **data.model_dump())
    db.add(settlement)
    db.commit()
    db.refresh(settlement)
    return settlement


def list_settlements(
    db: Session, user: User, group_id: UUID, limit: int, offset: int
) -> list[Settlement]:
    get_membership(db, group_id, user.id)
    return list(
        db.scalars(
            select(Settlement)
            .where(Settlement.group_id == group_id)
            .order_by(Settlement.settlement_date.desc(), Settlement.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )


def delete_settlement(db: Session, user: User, group_id: UUID, settlement_id: UUID) -> None:
    membership = get_membership(db, group_id, user.id)
    settlement = db.scalar(
        select(Settlement).where(Settlement.id == settlement_id, Settlement.group_id == group_id)
    )
    if settlement is None:
        raise AppError(404, "Settlement not found")
    if settlement.created_by != user.id and membership.role not in {"owner", "admin"}:
        raise AppError(403, "You cannot delete this settlement")
    db.delete(settlement)
    db.commit()
