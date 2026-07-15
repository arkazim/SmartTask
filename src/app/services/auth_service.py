from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate
from app.services.otp_service import OTPService
from app.services.user_service import UserService
from app.utils.email import EmailService
from app.utils.exceptions import InvalidOTPError, ConflictError, NotFoundError
from app.utils.security import PasswordHasher, password_hasher


class AuthService:
    """
    Owns authentication business rules
    """

    def __init__(self, db: AsyncSession, hasher: PasswordHasher = password_hasher):
        self._user_service = UserService(db)
        self._otp_service = OTPService(db, hasher)
        self._email_service = EmailService()
        self._hasher = hasher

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

        otp_code = await self._otp_service.create_otp(user.id)
        await self._email_service.send_otp_email(user.email, otp_code)

        return user

    async def verify_email(self, email: str, code: str) -> User:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise InvalidOTPError("Invalid email or OTP")

        is_valid = await self._otp_service.verify_otp(user.id, code)
        if not is_valid:
            raise InvalidOTPError("Invalid or expired OTP")

        return await self._user_service.mark_email_verified(user)
    

    async def resend_otp(self, email: str) -> None:
        user = await self._user_service.get_by_email(email)
        if not user:
            raise NotFoundError("No account found with this email")

        if user.is_email_verified:
            raise ConflictError("Email is already verified")

        otp_code = await self._otp_service.create_otp(user.id)
        await self._email_service.send_otp_email(user.email, otp_code)