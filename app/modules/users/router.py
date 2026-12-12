from fastapi import APIRouter

from app.modules.users import service
from app.modules.users.schemas import UserRead, UserUpdate
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
def get_profile(user: CurrentUser) -> UserRead:
    return user


@router.patch("/me", response_model=UserRead)
def update_profile(data: UserUpdate, user: CurrentUser, db: DbSession) -> UserRead:
    return service.update_profile(db, user, data)
