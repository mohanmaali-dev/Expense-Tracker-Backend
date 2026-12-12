from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.categories.model import Category
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate
from app.modules.users.model import User

DEFAULT_CATEGORIES = (
    ("Food", "#F97316", "utensils"),
    ("Travel", "#3B82F6", "plane"),
    ("Accommodation", "#8B5CF6", "hotel"),
    ("Shopping", "#EC4899", "shopping-bag"),
    ("Bills", "#14B8A6", "receipt"),
    ("Other", "#64748B", "circle"),
)


def create_default_categories(db: Session, group_id: UUID, user_id: UUID) -> None:
    db.add_all(
        Category(group_id=group_id, name=name, color=color, icon=icon, created_by=user_id)
        for name, color, icon in DEFAULT_CATEGORIES
    )


def list_categories(db: Session, user: User, group_id: UUID) -> list[Category]:
    from app.modules.groups.service import get_membership

    get_membership(db, group_id, user.id)
    return list(
        db.scalars(
            select(Category)
            .where(Category.group_id == group_id, Category.is_active.is_(True))
            .order_by(Category.name)
        )
    )


def create_category(db: Session, user: User, group_id: UUID, data: CategoryCreate) -> Category:
    from app.modules.groups.service import require_manager

    require_manager(db, group_id, user.id)
    category = Category(
        group_id=group_id,
        created_by=user.id,
        name=data.name.strip(),
        color=data.color.upper(),
        icon=data.icon,
    )
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A category with this name already exists") from None
    db.refresh(category)
    return category


def update_category(
    db: Session, user: User, group_id: UUID, category_id: UUID, data: CategoryUpdate
) -> Category:
    from app.modules.groups.service import require_manager

    require_manager(db, group_id, user.id)
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.group_id == group_id)
    )
    if category is None:
        raise AppError(404, "Category not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(category, field, value.strip() if field == "name" and value else value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "A category with this name already exists") from None
    db.refresh(category)
    return category


def archive_category(db: Session, user: User, group_id: UUID, category_id: UUID) -> None:
    from app.modules.groups.service import require_manager

    require_manager(db, group_id, user.id)
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.group_id == group_id)
    )
    if category is None:
        raise AppError(404, "Category not found")
    category.is_active = False
    db.commit()
