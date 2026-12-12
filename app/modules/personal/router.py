from datetime import date
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.modules.personal import service
from app.modules.personal.schemas import (
    PersonalCategoryCreate,
    PersonalCategoryRead,
    PersonalCategoryUpdate,
    PersonalExpenseCreate,
    PersonalExpenseRead,
    PersonalExpenseSummary,
    PersonalExpenseUpdate,
)
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/personal", tags=["Personal Expenses"])


@router.get("/categories", response_model=list[PersonalCategoryRead])
def list_categories(user: CurrentUser, db: DbSession) -> list[PersonalCategoryRead]:
    return service.list_categories(db, user)


@router.post(
    "/categories", response_model=PersonalCategoryRead, status_code=status.HTTP_201_CREATED
)
def create_category(
    data: PersonalCategoryCreate, user: CurrentUser, db: DbSession
) -> PersonalCategoryRead:
    return service.create_category(db, user, data)


@router.patch("/categories/{category_id}", response_model=PersonalCategoryRead)
def update_category(
    category_id: UUID,
    data: PersonalCategoryUpdate,
    user: CurrentUser,
    db: DbSession,
) -> PersonalCategoryRead:
    return service.update_category(db, user, category_id, data)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_category(category_id: UUID, user: CurrentUser, db: DbSession) -> Response:
    service.archive_category(db, user, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/expenses", response_model=PersonalExpenseRead, status_code=status.HTTP_201_CREATED)
def create_expense(
    data: PersonalExpenseCreate, user: CurrentUser, db: DbSession
) -> PersonalExpenseRead:
    return service.create_expense(db, user, data)


@router.get("/expenses", response_model=list[PersonalExpenseRead])
def list_expenses(
    user: CurrentUser,
    db: DbSession,
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[PersonalExpenseRead]:
    return service.list_expenses(db, user, start_date, end_date, category_id, limit, offset)


@router.get("/expenses/{expense_id}", response_model=PersonalExpenseRead)
def get_expense(expense_id: UUID, user: CurrentUser, db: DbSession) -> PersonalExpenseRead:
    return service.get_expense(db, user, expense_id)


@router.put("/expenses/{expense_id}", response_model=PersonalExpenseRead)
def update_expense(
    expense_id: UUID,
    data: PersonalExpenseUpdate,
    user: CurrentUser,
    db: DbSession,
) -> PersonalExpenseRead:
    return service.update_expense(db, user, expense_id, data)


@router.delete("/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: UUID, user: CurrentUser, db: DbSession) -> Response:
    service.delete_expense(db, user, expense_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/summary", response_model=PersonalExpenseSummary)
def get_summary(
    user: CurrentUser,
    db: DbSession,
    start_date: date | None = None,
    end_date: date | None = None,
) -> PersonalExpenseSummary:
    return service.get_summary(db, user, start_date, end_date)
