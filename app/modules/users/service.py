from sqlalchemy.orm import Session

from app.modules.users.model import User
from app.modules.users.schemas import UserUpdate


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    user.full_name = data.full_name.strip()
    db.commit()
    db.refresh(user)
    return user
