import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.categories.service import create_default_categories
from app.modules.email.service import get_email_service
from app.modules.groups.model import Group, GroupMember
from app.modules.groups.schemas import (
    GroupCreate,
    GroupRead,
    GroupRole,
    GroupUpdate,
    MemberAdd,
    MemberRead,
)
from app.modules.users.model import User

logger = logging.getLogger(__name__)


def get_membership(db: Session, group_id: UUID, user_id: UUID) -> GroupMember:
    membership = db.get(GroupMember, (group_id, user_id))
    if membership is None:
        raise AppError(404, "Group not found")
    return membership


def require_manager(db: Session, group_id: UUID, user_id: UUID) -> GroupMember:
    membership = get_membership(db, group_id, user_id)
    if membership.role not in {GroupRole.OWNER, GroupRole.ADMIN}:
        raise AppError(403, "Group manager access required")
    return membership


def _to_read(db: Session, group: Group, role: str) -> GroupRead:
    count = db.scalar(
        select(func.count()).select_from(GroupMember).where(GroupMember.group_id == group.id)
    )
    return GroupRead(
        id=group.id,
        name=group.name,
        description=group.description,
        currency=group.currency,
        created_by=group.created_by,
        created_at=group.created_at,
        current_user_role=role,
        member_count=count or 0,
    )


def create_group(db: Session, user: User, data: GroupCreate) -> GroupRead:
    group = Group(**data.model_dump(), created_by=user.id)
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=user.id, role=GroupRole.OWNER))
    create_default_categories(db, group.id, user.id)
    db.commit()
    db.refresh(group)
    return _to_read(db, group, GroupRole.OWNER)


def list_groups(db: Session, user: User) -> list[GroupRead]:
    rows = db.execute(
        select(Group, GroupMember.role)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == user.id)
        .order_by(Group.updated_at.desc())
    ).all()
    return [_to_read(db, group, role) for group, role in rows]


def get_group(db: Session, user: User, group_id: UUID) -> GroupRead:
    membership = get_membership(db, group_id, user.id)
    group = db.get(Group, group_id)
    return _to_read(db, group, membership.role)


def update_group(db: Session, user: User, group_id: UUID, data: GroupUpdate) -> GroupRead:
    membership = require_manager(db, group_id, user.id)
    group = db.get(Group, group_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(group, field, value)
    db.commit()
    db.refresh(group)
    return _to_read(db, group, membership.role)


def delete_group(db: Session, user: User, group_id: UUID) -> None:
    membership = get_membership(db, group_id, user.id)
    if membership.role != GroupRole.OWNER:
        raise AppError(403, "Only the owner can delete this group")
    db.delete(db.get(Group, group_id))
    db.commit()


def list_members(db: Session, user: User, group_id: UUID) -> list[MemberRead]:
    get_membership(db, group_id, user.id)
    rows = db.execute(
        select(GroupMember, User)
        .join(User, User.id == GroupMember.user_id)
        .where(GroupMember.group_id == group_id)
        .order_by(GroupMember.joined_at)
    ).all()
    return [
        MemberRead(
            user_id=member.user_id,
            email=member_user.email,
            full_name=member_user.full_name,
            role=member.role,
            joined_at=member.joined_at,
        )
        for member, member_user in rows
    ]


def add_member(db: Session, actor: User, group_id: UUID, data: MemberAdd) -> MemberRead:
    manager = require_manager(db, group_id, actor.id)
    if data.role == GroupRole.OWNER:
        raise AppError(422, "Ownership transfer is not supported")
    if manager.role == GroupRole.ADMIN and data.role == GroupRole.ADMIN:
        raise AppError(403, "Only the owner can add administrators")

    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None or not user.is_active or not user.is_email_verified:
        raise AppError(404, "No verified user has that email")
    if db.get(GroupMember, (group_id, user.id)):
        raise AppError(409, "User is already a group member")

    member = GroupMember(group_id=group_id, user_id=user.id, role=data.role)
    db.add(member)
    db.commit()
    db.refresh(member)
    group = db.get(Group, group_id)
    try:
        get_email_service().send_notification(
            user.email,
            f"You joined {group.name}",
            f"{actor.full_name} added you to the expense group '{group.name}'.",
        )
    except AppError:
        logger.warning("Member added, but notification email failed", exc_info=True)

    return MemberRead(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=member.role,
        joined_at=member.joined_at,
    )


def update_member_role(
    db: Session, actor: User, group_id: UUID, member_id: UUID, role: GroupRole
) -> MemberRead:
    manager = require_manager(db, group_id, actor.id)
    target = db.get(GroupMember, (group_id, member_id))
    if target is None:
        raise AppError(404, "Group member not found")
    if manager.role != GroupRole.OWNER:
        raise AppError(403, "Only the owner can change member roles")
    if target.role == GroupRole.OWNER or role == GroupRole.OWNER:
        raise AppError(422, "Ownership transfer is not supported")
    target.role = role
    db.commit()
    member = db.get(User, member_id)
    return MemberRead(
        user_id=member.id,
        email=member.email,
        full_name=member.full_name,
        role=target.role,
        joined_at=target.joined_at,
    )


def remove_member(db: Session, actor: User, group_id: UUID, member_id: UUID) -> None:
    manager = require_manager(db, group_id, actor.id)
    target = db.get(GroupMember, (group_id, member_id))
    if target is None:
        raise AppError(404, "Group member not found")
    if target.role == GroupRole.OWNER:
        raise AppError(422, "The group owner cannot be removed")
    if manager.role == GroupRole.ADMIN and target.role == GroupRole.ADMIN:
        raise AppError(403, "Administrators cannot remove other administrators")
    db.delete(target)
    db.commit()
