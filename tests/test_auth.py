import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.modules.auth import service
from app.modules.auth.schemas import LoginRequest, RegisterRequest, VerifyEmailRequest
from tests.conftest import FakeEmailService, create_verified_user


def test_registration_requires_email_otp(db_session: Session, fake_email: FakeEmailService) -> None:
    email = "new@example.com"
    user = service.register(
        db_session,
        RegisterRequest(email=email, full_name="New User", password="password123"),
    )
    assert user.is_email_verified is False
    assert len(fake_email.otps[email]) == 6

    with pytest.raises(AppError) as unverified:
        service.login(db_session, LoginRequest(email=email, password="password123"))
    assert unverified.value.status_code == 403

    verified = service.verify_email(
        db_session,
        VerifyEmailRequest(email=email, otp=fake_email.otps[email]),
    )
    assert verified.is_email_verified is True
    assert service.login(db_session, LoginRequest(email=email, password="password123"))


def test_refresh_tokens_are_rotated(db_session: Session, fake_email: FakeEmailService) -> None:
    _, tokens = create_verified_user(db_session, fake_email, "rotate@example.com", "Rotate User")
    rotated = service.refresh(db_session, tokens.refresh_token)

    with pytest.raises(AppError) as replay:
        service.refresh(db_session, tokens.refresh_token)
    assert replay.value.status_code == 401

    service.logout(db_session, rotated.refresh_token)
    with pytest.raises(AppError):
        service.refresh(db_session, rotated.refresh_token)
