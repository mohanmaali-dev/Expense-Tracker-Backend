from uuid import UUID

from fastapi import APIRouter, Response, status

from app.modules.groups import service
from app.modules.groups.schemas import (
    GroupCreate,
    GroupRead,
    GroupUpdate,
    MemberAdd,
    MemberRead,
    MemberRoleUpdate,
)
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.post("", response_model=GroupRead, status_code=status.HTTP_201_CREATED)
def create_group(data: GroupCreate, user: CurrentUser, db: DbSession) -> GroupRead:
    return service.create_group(db, user, data)


@router.get("", response_model=list[GroupRead])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupRead]:
    return service.list_groups(db, user)


@router.get("/{group_id}", response_model=GroupRead)
def get_group(group_id: UUID, user: CurrentUser, db: DbSession) -> GroupRead:
    return service.get_group(db, user, group_id)


@router.patch("/{group_id}", response_model=GroupRead)
def update_group(group_id: UUID, data: GroupUpdate, user: CurrentUser, db: DbSession) -> GroupRead:
    return service.update_group(db, user, group_id, data)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: UUID, user: CurrentUser, db: DbSession) -> Response:
    service.delete_group(db, user, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{group_id}/members", response_model=list[MemberRead])
def list_members(group_id: UUID, user: CurrentUser, db: DbSession) -> list[MemberRead]:
    return service.list_members(db, user, group_id)


@router.post("/{group_id}/members", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
def add_member(group_id: UUID, data: MemberAdd, user: CurrentUser, db: DbSession) -> MemberRead:
    return service.add_member(db, user, group_id, data)


@router.patch("/{group_id}/members/{member_id}", response_model=MemberRead)
def update_member_role(
    group_id: UUID,
    member_id: UUID,
    data: MemberRoleUpdate,
    user: CurrentUser,
    db: DbSession,
) -> MemberRead:
    return service.update_member_role(db, user, group_id, member_id, data.role)


@router.delete("/{group_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(group_id: UUID, member_id: UUID, user: CurrentUser, db: DbSession) -> Response:
    service.remove_member(db, user, group_id, member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
