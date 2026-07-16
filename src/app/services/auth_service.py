from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate
from app.services.otp_service import OTPService
from app.services.user_service import UserService
from app.services.jwt_token_service import TokenService
from app.utils.email import EmailService
from app.utils.exceptions import InvalidOTPError, ConflictError, NotFoundError, AuthenticationError
from app.utils.security import PasswordHasher, password_hasher
from app.utils.jwt_handler import JWTHandler, jwt_handler
from app.models.enums import UserStatus, OTPPurpose
from app.schemas.auth import TokenResponse
from app.services.audit_service import AuditService
from app.constants import AuditActions


class AuthService:
    """
    Owns authentication business rules
    """

    def __init__(self, db: AsyncSession, hasher: PasswordHasher = password_hasher, jwt_handler_: JWTHandler = jwt_handler):
        self._user_service = UserService(db)
        self._otp_service = OTPService(db, hasher)
        self._token_service = TokenService(db)
        self._email_service = EmailService()
        self._hasher = hasher
        self._jwt_handler = jwt_handler_
        self._audit_service = AuditService(db)

    async def register_user(self, payload: UserCreate) -> User:
        existing_user = await self._user_service.get_by_email(payload.email)
        if existing_user:
            raise ConflictError("A user with this email already exists")

        password_hash = self._hasher.hash(payload.password)
        user = await self._user_service.create(
            name=payload.name,
            email=payload.email,
            password_hash=password_hash,
        )

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.EMAIL_VERIFICATION)
        await self._email_service.send_otp_email(user.email, otp_code)

        return user

    async def verify_email(self, email: str, code: str) -> User:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise InvalidOTPError("Invalid email or OTP")

        is_valid = await self._otp_service.verify_otp(user.id, code, OTPPurpose.EMAIL_VERIFICATION)
        if not is_valid:
            raise InvalidOTPError("Invalid or expired OTP")

        return await self._user_service.mark_email_verified(user)
    

    async def resend_otp(self, email: str) -> None:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise NotFoundError("No account found with this email")

        if user.is_email_verified:
            raise ConflictError("Email is already verified")

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.EMAIL_VERIFICATION)
        await self._email_service.send_otp_email(user.email, otp_code)

    async def login(self, email: str, password: str) -> None:
        user = await self._user_service.get_by_email(email)
        if not user or not self._hasher.verify(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")

        if user.status == UserStatus.DEACTIVATED:
            raise AuthenticationError("This account has been deactivated")
        if not user.is_email_verified:
            raise AuthenticationError("Please verify your email before logging in")

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.LOGIN)
        await self._email_service.send_otp_email(user.email, otp_code)

    async def verify_login_otp(self, email: str, code: str) -> TokenResponse:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise NotFoundError("No account found with this email")

        is_valid = await self._otp_service.verify_otp(user.id, code, OTPPurpose.LOGIN)
        if not is_valid:
            raise InvalidOTPError()

        access_token = self._jwt_handler.create_access_token(user.id, user.role.value)
        refresh_token = await self._token_service.create_refresh_token(user.id)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def refresh_access_token(self, raw_refresh_token: str) -> TokenResponse:
        token_record = await self._token_service.verify_refresh_token(raw_refresh_token)
        if not token_record:
            raise AuthenticationError("Invalid or expired refresh token")

        user = await self._user_service.get_by_id(token_record.user_id)
        if not user:
            raise AuthenticationError("Invalid or expired refresh token")

        # Rotate: revoke the used refresh token, issue a brand new pair.
        # Prevents a leaked-but-unused old refresh token from being replayed later.
        await self._token_service.revoke_refresh_token(token_record)
        access_token = self._jwt_handler.create_access_token(user.id, user.role.value)
        new_refresh_token = await self._token_service.create_refresh_token(user.id)
        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

    async def logout(self, raw_refresh_token: str) -> None:
        token_record = await self._token_service.verify_refresh_token(raw_refresh_token)
        if token_record:
            await self._token_service.revoke_refresh_token(token_record)

    async def forgot_password(self, email: str) -> None:
        user = await self._user_service.get_by_email(email)
        if not user:
            # Deliberately silent — don't reveal whether this email is registered.
            return

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.PASSWORD_RESET)
        await self._email_service.send_otp_email(user.email, otp_code)

    async def reset_password(self, email: str, code: str, new_password: str) -> None:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise InvalidOTPError()

        is_valid = await self._otp_service.verify_otp(user.id, code, OTPPurpose.PASSWORD_RESET)
        if not is_valid:
            raise InvalidOTPError()

        new_password_hash = self._hasher.hash(new_password)
        await self._user_service.update_password(user, new_password_hash)
        await self._token_service.revoke_all_for_user(user.id)
        await self._audit_service.log(actor_user_id=user.id, action=AuditActions.PASSWORD_RESET, target=user)