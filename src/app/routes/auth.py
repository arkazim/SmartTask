from fastapi import APIRouter, Depends, status

from app.dependencies.services import get_auth_service
from app.schemas.auth import MessageResponse, OTPVerifyRequest, RegisterResponse, ResendOTPRequest
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, auth_service: AuthService = Depends(get_auth_service)):
    user = await auth_service.register_user(payload)
    return RegisterResponse(message="Registered successfully. Please verify your email using the OTP sent.", email=user.email)


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(payload: OTPVerifyRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.verify_email(payload.email, payload.code)
    return MessageResponse(message="Email verified successfully.")


@router.post("/resend-otp", response_model=MessageResponse)
async def resend_otp(payload: ResendOTPRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.resend_otp(payload.email)
    return MessageResponse(message="A new OTP has been sent to your email.")