from datetime import date
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.modules.expenses import service
from app.modules.expenses.schemas import ExpenseCreate, ExpenseRead, ExpenseUpdate
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["Expenses"])


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def create_expense(
    group_id: UUID, data: ExpenseCreate, user: CurrentUser, db: DbSession
) -> ExpenseRead:
    return service.create_expense(db, user, group_id, data)


@router.get("", response_model=list[ExpenseRead])
def list_expenses(
    group_id: UUID,
    user: CurrentUser,
    db: DbSession,
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[ExpenseRead]:
    return service.list_expenses(
        db, user, group_id, start_date, end_date, category_id, limit, offset
    )


@router.get("/{expense_id}", response_model=ExpenseRead)
def get_expense(group_id: UUID, expense_id: UUID, user: CurrentUser, db: DbSession) -> ExpenseRead:
    return service.get_expense(db, user, group_id, expense_id)


@router.put("/{expense_id}", response_model=ExpenseRead)
def update_expense(
    group_id: UUID,
    expense_id: UUID,
    data: ExpenseUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ExpenseRead:
    return service.update_expense(db, user, group_id, expense_id, data)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(group_id: UUID, expense_id: UUID, user: CurrentUser, db: DbSession) -> Response:
    service.delete_expense(db, user, group_id, expense_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
