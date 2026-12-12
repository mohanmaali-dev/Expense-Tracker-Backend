import os

os.environ["EXPENSE_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["EXPENSE_JWT_SECRET_KEY"] = "test-secret-key-with-at-least-thirty-two-characters"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.db.models  # noqa: F401, E402
from app.db.base import Base  # noqa: E402
from app.modules.auth import service as auth_service  # noqa: E402
from app.modules.auth.schemas import (  # noqa: E402
    LoginRequest,
    RegisterRequest,
    VerifyEmailRequest,
)
from app.modules.expenses import service as expense_service  # noqa: E402
from app.modules.groups import service as group_service  # noqa: E402


class FakeEmailService:
    def __init__(self) -> None:
        self.otps: dict[str, str] = {}
        self.notifications: list[tuple[str, str, str]] = []

    def send_otp(self, recipient: str, code: str) -> None:
        self.otps[recipient] = code

    def send_notification(self, recipient: str, subject: str, message: str) -> None:
        self.notifications.append((recipient, subject, message))


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with testing_session() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def fake_email(monkeypatch: pytest.MonkeyPatch) -> FakeEmailService:
    email = FakeEmailService()
    monkeypatch.setattr(auth_service, "get_email_service", lambda: email)
    monkeypatch.setattr(group_service, "get_email_service", lambda: email)
    monkeypatch.setattr(expense_service, "get_email_service", lambda: email)
    return email


def create_verified_user(db: Session, email_service: FakeEmailService, email: str, name: str):
    user = auth_service.register(
        db,
        RegisterRequest(email=email, full_name=name, password="password123"),
    )
    auth_service.verify_email(
        db,
        VerifyEmailRequest(email=email, otp=email_service.otps[email]),
    )
    tokens = auth_service.login(db, LoginRequest(email=email, password="password123"))
    return user, tokens
