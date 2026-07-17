from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks

from app.constants import AuditActions
from app.models.enums import OTPPurpose, ProfileVisibility
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.otp_service import OTPService
from app.services.user_service import UserService
from app.utils.email import EmailService
from app.utils.exceptions import AuthenticationError, ConflictError, InvalidOTPError
from app.utils.security import PasswordHasher, password_hasher
from app.services.jwt_token_service import TokenService


class ProfileService:
    """
    User profile management
    """

    def __init__(self, db: AsyncSession, hasher: PasswordHasher = password_hasher):
        self._user_service = UserService(db)
        self._otp_service = OTPService(db, hasher)
        self._email_service = EmailService()
        self._audit_service = AuditService(db)
        self._token_service = TokenService(db)

        self._hasher = hasher

    async def change_name(self, user: User, name: str) -> User:
        updated_user = await self._user_service.update_name(user, name)
        await self._audit_service.log(
            actor_user_id=user.id, action=AuditActions.USER_UPDATED, target=user, metadata={"field": "name"}
        )
        return updated_user

    async def change_email(self, user: User, new_email: str, password: str, background_tasks: BackgroundTasks) -> None:
        if not self._hasher.verify(password, user.password_hash):
            raise AuthenticationError("Incorrect password")

        existing_user = await self._user_service.get_by_email(new_email)
        if existing_user:
            raise ConflictError("This email is already in use")

        await self._user_service.update_email(user, new_email)

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.EMAIL_VERIFICATION)
        background_tasks.add_task(self._email_service.send_otp_email, new_email, otp_code)

        await self._audit_service.log(
            actor_user_id=user.id, action=AuditActions.USER_UPDATED, target=user, metadata={"field": "email"}
        )
    
    async def change_privacy(self, user: User, visibility: ProfileVisibility) -> User:
        return await self._user_service.update_privacy(user, visibility)

    async def forgot_password(self, email: str, background_tasks: BackgroundTasks) -> None:
        user = await self._user_service.get_by_email(email)
        if not user:
            # Deliberately silent — don't reveal whether this email is registered.
            return

        otp_code = await self._otp_service.create_otp(user.id, OTPPurpose.PASSWORD_RESET)
        background_tasks.add_task(self._email_service.send_otp_email, user.email, otp_code)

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