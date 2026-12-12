import logging
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppError
from app.modules.categories.model import Category
from app.modules.email.service import get_email_service
from app.modules.expenses.model import Expense, ExpenseSplit
from app.modules.expenses.schemas import ExpenseCreate, ExpenseUpdate, ExpenseWrite
from app.modules.expenses.split_calculator import calculate
from app.modules.groups.model import Group, GroupMember
from app.modules.groups.service import get_membership
from app.modules.users.model import User

logger = logging.getLogger(__name__)


def _get_expense(db: Session, group_id: UUID, expense_id: UUID) -> Expense:
    expense = db.scalar(
        select(Expense)
        .where(Expense.id == expense_id, Expense.group_id == group_id)
        .options(selectinload(Expense.splits))
    )
    if expense is None:
        raise AppError(404, "Expense not found")
    return expense


def _validate_and_apply(db: Session, expense: Expense, group_id: UUID, data: ExpenseWrite) -> None:
    member_ids = set(
        db.scalars(select(GroupMember.user_id).where(GroupMember.group_id == group_id))
    )
    participant_ids = {split.user_id for split in data.splits}
    if data.paid_by not in member_ids or not participant_ids.issubset(member_ids):
        raise AppError(422, "Payer and participants must be group members")
    category = db.scalar(
        select(Category).where(
            Category.id == data.category_id,
            Category.group_id == group_id,
            Category.is_active.is_(True),
        )
    )
    if category is None:
        raise AppError(422, "Select an active category from this group")

    amounts = calculate(data)
    for field in (
        "title",
        "description",
        "amount",
        "expense_date",
        "category_id",
        "paid_by",
        "split_type",
    ):
        setattr(expense, field, getattr(data, field))
    expense.splits = [ExpenseSplit(user_id=user_id, amount=amount) for user_id, amount in amounts]


def _notify_participants(db: Session, expense: Expense, actor: User) -> None:
    participant_ids = {split.user_id for split in expense.splits} - {actor.id}
    if not participant_ids:
        return
    recipients = db.scalars(select(User).where(User.id.in_(participant_ids))).all()
    group = db.get(Group, expense.group_id)
    for recipient in recipients:
        try:
            get_email_service().send_notification(
                recipient.email,
                f"New expense in {group.name}",
                f"{actor.full_name} added '{expense.title}' for {expense.amount} {group.currency}.",
            )
        except AppError:
            logger.warning("Expense saved, but notification email failed", exc_info=True)


def create_expense(db: Session, user: User, group_id: UUID, data: ExpenseCreate) -> Expense:
    get_membership(db, group_id, user.id)
    expense = Expense(group_id=group_id, created_by=user.id)
    _validate_and_apply(db, expense, group_id, data)
    db.add(expense)
    db.commit()
    expense = _get_expense(db, group_id, expense.id)
    _notify_participants(db, expense, user)
    return expense


def list_expenses(
    db: Session,
    user: User,
    group_id: UUID,
    start_date: date | None,
    end_date: date | None,
    category_id: UUID | None,
    limit: int,
    offset: int,
) -> list[Expense]:
    get_membership(db, group_id, user.id)
    query = (
        select(Expense)
        .where(Expense.group_id == group_id)
        .options(selectinload(Expense.splits))
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
    )
    if start_date:
        query = query.where(Expense.expense_date >= start_date)
    if end_date:
        query = query.where(Expense.expense_date <= end_date)
    if category_id:
        query = query.where(Expense.category_id == category_id)
    return list(db.scalars(query.limit(limit).offset(offset)))


def get_expense(db: Session, user: User, group_id: UUID, expense_id: UUID) -> Expense:
    get_membership(db, group_id, user.id)
    return _get_expense(db, group_id, expense_id)


def update_expense(
    db: Session,
    user: User,
    group_id: UUID,
    expense_id: UUID,
    data: ExpenseUpdate,
) -> Expense:
    membership = get_membership(db, group_id, user.id)
    expense = _get_expense(db, group_id, expense_id)
    if expense.created_by != user.id and membership.role not in {"owner", "admin"}:
        raise AppError(403, "You cannot edit this expense")
    _validate_and_apply(db, expense, group_id, data)
    db.commit()
    return _get_expense(db, group_id, expense_id)


def delete_expense(db: Session, user: User, group_id: UUID, expense_id: UUID) -> None:
    membership = get_membership(db, group_id, user.id)
    expense = _get_expense(db, group_id, expense_id)
    if expense.created_by != user.id and membership.role not in {"owner", "admin"}:
        raise AppError(403, "You cannot delete this expense")
    db.delete(expense)
    db.commit()
