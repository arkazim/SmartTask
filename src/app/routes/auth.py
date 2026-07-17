from fastapi import APIRouter, Depends, status, BackgroundTasks

from app.dependencies.services import get_auth_service
from app.schemas.auth import MessageResponse, OTPVerifyRequest, RegisterResponse, ResendOTPRequest,LoginOTPVerifyRequest, LoginRequest, RefreshTokenRequest, TokenResponse, LoginResponse 
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, background_tasks: BackgroundTasks, auth_service: AuthService = Depends(get_auth_service)):
    user = await auth_service.register_user(payload, background_tasks)
    return RegisterResponse(message="Registered successfully. Please verify your email using the OTP sent.", email=user.email)


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(payload: OTPVerifyRequest, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.verify_email(payload.email, payload.code)
    return MessageResponse(message="Email verified successfully.")


@router.post("/resend-otp", response_model=MessageResponse)
async def resend_otp(payload: ResendOTPRequest, background_tasks: BackgroundTasks, auth_service: AuthService = Depends(get_auth_service)):
    await auth_service.resend_otp(payload.email, background_tasks)
    return MessageResponse(message="A new OTP has been sent to your email.")


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, background_tasks: BackgroundTasks, auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.login(payload.email, payload.password, background_tasks)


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
