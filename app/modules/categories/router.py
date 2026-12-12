from uuid import UUID

from fastapi import APIRouter, Response, status

from app.modules.categories import service
from app.modules.categories.schemas import CategoryCreate, CategoryRead, CategoryUpdate
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/groups/{group_id}/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryRead])
def list_categories(group_id: UUID, user: CurrentUser, db: DbSession) -> list[CategoryRead]:
    return service.list_categories(db, user, group_id)


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    group_id: UUID, data: CategoryCreate, user: CurrentUser, db: DbSession
) -> CategoryRead:
    return service.create_category(db, user, group_id, data)


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(
    group_id: UUID,
    category_id: UUID,
    data: CategoryUpdate,
    user: CurrentUser,
    db: DbSession,
) -> CategoryRead:
    return service.update_category(db, user, group_id, category_id, data)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_category(
    group_id: UUID, category_id: UUID, user: CurrentUser, db: DbSession
) -> Response:
    service.archive_category(db, user, group_id, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
