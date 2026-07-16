from fastapi import APIRouter, Depends, status

from app.dependencies.services import get_auth_service
from app.schemas.auth import MessageResponse, OTPVerifyRequest, RegisterResponse, ResendOTPRequest,LoginOTPVerifyRequest, LoginRequest, RefreshTokenRequest, TokenResponse, ForgotPasswordRequest, ResetPasswordRequest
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


@router.post("/login", response_model=MessageResponse)
async def login(payload: LoginRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.login(payload.email, payload.password)
    return MessageResponse(message="OTP sent to your email. Please verify to continue.")


@router.post("/login/verify-otp", response_model=TokenResponse)
async def verify_login_otp(payload: LoginOTPVerifyRequest, auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.verify_login_otp(payload.email, payload.code)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.refresh_access_token(payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(payload: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.logout(payload.refresh_token)
    return MessageResponse(message="Logged out successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.forgot_password(payload.email)
    return MessageResponse(message="If an account with that email exists, a reset code has been sent.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.reset_password(payload.email, payload.code, payload.new_password)
    return MessageResponse(message="Password reset successfully. Please log in with your new password.")
