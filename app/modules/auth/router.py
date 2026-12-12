from fastapi import APIRouter, status

from app.modules.auth import service
from app.modules.auth.schemas import (
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegistrationResponse,
    ResendOtpRequest,
    TokenPair,
    VerifyEmailRequest,
)
from app.modules.users.schemas import UserRead
from app.shared.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: DbSession) -> RegistrationResponse:
    user = service.register(db, data)
    return RegistrationResponse(message="Verification OTP sent", user=user)


@router.post("/verify-email", response_model=UserRead)
def verify_email(data: VerifyEmailRequest, db: DbSession) -> UserRead:
    return service.verify_email(db, data)


@router.post("/resend-otp", response_model=MessageResponse)
def resend_otp(data: ResendOtpRequest, db: DbSession) -> MessageResponse:
    service.resend_otp(db, str(data.email))
    return MessageResponse(message="If the account exists, a verification OTP was sent")


@router.post("/login", response_model=TokenPair)
def login(data: LoginRequest, db: DbSession) -> TokenPair:
    return service.login(db, data)


@router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshRequest, db: DbSession) -> TokenPair:
    return service.refresh(db, data.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(data: RefreshRequest, db: DbSession) -> MessageResponse:
    service.logout(db, data.refresh_token)
    return MessageResponse(message="Logged out")


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(user: CurrentUser, db: DbSession) -> MessageResponse:
    service.logout_all(db, user)
    return MessageResponse(message="Logged out from all sessions")
