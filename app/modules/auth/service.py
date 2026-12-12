from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.security import (
    create_token,
    decode_token,
    generate_otp,
    hash_otp,
    hash_password,
    verify_otp,
    verify_password,
)
from app.modules.auth.model import EmailOtp, RefreshSession
from app.modules.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenPair,
    VerifyEmailRequest,
)
from app.modules.email.service import get_email_service
from app.modules.personal.service import create_default_categories as create_personal_categories
from app.modules.users.model import User


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _send_verification_otp(db: Session, user: User) -> None:
    code = generate_otp()
    db.add(
        EmailOtp(
            user_id=user.id,
            code_hash=hash_otp(code),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.otp_expire_minutes),
        )
    )
    db.commit()
    get_email_service().send_otp(user.email, code)


def register(db: Session, data: RegisterRequest) -> User:
    existing = db.scalar(select(User).where(User.email == data.email))
    if existing:
        raise AppError(409, "An account with this email already exists")

    user = User(
        email=data.email,
        full_name=data.full_name.strip(),
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.flush()
    create_personal_categories(db, user.id)
    db.commit()
    db.refresh(user)
    _send_verification_otp(db, user)
    return user


def resend_otp(db: Session, email: str) -> None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        return
    if user.is_email_verified:
        raise AppError(409, "Email is already verified")
    db.execute(
        update(EmailOtp)
        .where(EmailOtp.user_id == user.id, EmailOtp.consumed_at.is_(None))
        .values(consumed_at=datetime.now(UTC))
    )
    _send_verification_otp(db, user)


def verify_email(db: Session, data: VerifyEmailRequest) -> User:
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None:
        raise AppError(400, "Invalid verification request")
    if user.is_email_verified:
        return user

    otp = db.scalar(
        select(EmailOtp)
        .where(EmailOtp.user_id == user.id, EmailOtp.consumed_at.is_(None))
        .order_by(EmailOtp.created_at.desc())
    )
    now = datetime.now(UTC)
    if otp is None or _aware(otp.expires_at) < now:
        raise AppError(400, "OTP is invalid or expired")
    if otp.attempts >= settings.otp_max_attempts:
        raise AppError(429, "Too many OTP attempts; request a new code")
    if not verify_otp(data.otp, otp.code_hash):
        otp.attempts += 1
        db.commit()
        raise AppError(400, "OTP is invalid or expired")

    otp.consumed_at = now
    user.is_email_verified = True
    db.commit()
    db.refresh(user)
    return user


def _issue_tokens(db: Session, user: User) -> TokenPair:
    access, _, _ = create_token(
        user.id, "access", timedelta(minutes=settings.access_token_expire_minutes)
    )
    refresh, jti, expires_at = create_token(
        user.id, "refresh", timedelta(days=settings.refresh_token_expire_days)
    )
    db.add(RefreshSession(jti=jti, user_id=user.id, expires_at=expires_at))
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)


def login(db: Session, data: LoginRequest) -> TokenPair:
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None or not verify_password(data.password, user.hashed_password):
        raise AppError(401, "Invalid email or password")
    if not user.is_active:
        raise AppError(403, "Account is inactive")
    if not user.is_email_verified:
        raise AppError(403, "Verify your email before logging in")
    return _issue_tokens(db, user)


def refresh(db: Session, token: str) -> TokenPair:
    try:
        payload = decode_token(token, "refresh")
        user_id = UUID(str(payload["sub"]))
        jti = str(payload["jti"])
    except (KeyError, ValueError):
        raise AppError(401, "Invalid or expired refresh token") from None

    session = db.scalar(select(RefreshSession).where(RefreshSession.jti == jti))
    if session is None or session.revoked or _aware(session.expires_at) < datetime.now(UTC):
        raise AppError(401, "Refresh session is unavailable")
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(401, "User account is unavailable")

    session.revoked = True
    return _issue_tokens(db, user)


def logout(db: Session, token: str) -> None:
    try:
        payload = decode_token(token, "refresh")
    except ValueError:
        return
    session = db.scalar(select(RefreshSession).where(RefreshSession.jti == str(payload["jti"])))
    if session:
        session.revoked = True
        db.commit()


def logout_all(db: Session, user: User) -> None:
    db.execute(update(RefreshSession).where(RefreshSession.user_id == user.id).values(revoked=True))
    db.commit()
