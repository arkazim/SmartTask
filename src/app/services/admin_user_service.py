from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.constants import AuditActions
from app.models.enums import UserRole, UserStatus
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.jwt_token_service import TokenService
from app.services.user_service import UserService
from app.utils.exceptions import NotFoundError, ValidationError, ConflictError
from app.utils.security import PasswordHasher


class AdminUserService:
    """
    admin actions performed on other users: role changes, activation/deactivation, soft delete
    """

    def __init__(self, db: AsyncSession):
        self._user_service = UserService(db)
        self._token_service = TokenService(db)
        self._audit_service = AuditService(db)

    async def list_users(
        self, offset: int, limit: int, role: UserRole | None, status: UserStatus | None
    ) -> tuple[list[User], int]:
        return await self._user_service.list_users(offset, limit, role, status)

    async def get_user(self, user_id: int) -> User:
        user = await self._user_service.get_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    async def change_role(self, admin: User, user_id: int, new_role: UserRole) -> User:
        if admin.id == user_id:
            raise ValidationError("You cannot change your own role")

        user = await self.get_user(user_id)
        old_role = user.role
        updated_user = await self._user_service.update_role(user, new_role)

        await self._audit_service.log(
            actor_user_id=admin.id,
            action=AuditActions.ROLE_CHANGED,
            target=user,
            metadata={"old_role": old_role.value, "new_role": new_role.value},
        )
        return updated_user

    async def change_status(self, admin: User, user_id: int, new_status: UserStatus) -> User:
        if admin.id == user_id:
            raise ValidationError("You cannot change your own status")

        user = await self.get_user(user_id)
        updated_user = await self._user_service.update_status(user, new_status)

        if new_status == UserStatus.DEACTIVATED:
            await self._token_service.revoke_all_for_user(user.id)

        await self._audit_service.log(
            actor_user_id=admin.id,
            action=AuditActions.USER_UPDATED,
            target=user,
            metadata={"field": "status", "new_status": new_status.value},
        )
        return updated_user
    

    async def deactivate_and_delete(self, admin: User, user_id: int) -> None:
        if admin.id == user_id:
            raise ValidationError("You cannot delete your own account")

        user = await self.get_user(user_id)

        await self._user_service.soft_delete(user)
        await self._token_service.revoke_all_for_user(user.id)

        await self._audit_service.log(
            actor_user_id=admin.id,
            action=AuditActions.USER_UPDATED,
            target=user,
            metadata={"field": "deleted_at"},
        )

    async def restore_user(self, admin: User, user_id: int) -> User:
        result = await self._user_service._db.execute(
            select(User).where(User.id == user_id, User.deleted_at.is_not(None))
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("No deleted user found with this id")

        restored_user = await self._user_service.undo_soft_delete(user)

        await self._audit_service.log(
            actor_user_id=admin.id, action=AuditActions.USER_UPDATED, target=user, metadata={"field": "restored"}
        )
        return restored_user

    async def bootstrap_admin(self, name: str, email: str, password: str) -> User:
        existing_user = await self._user_service.get_by_email(email)
        if existing_user:
            raise ConflictError("A user with this email already exists")

        hasher = PasswordHasher()
        password_hash = hasher.hash(password)
        user = await self._user_service.create(name=name, email=email, password_hash=password_hash)

        user.role = UserRole.ADMIN
        user.is_email_verified = True  # skip OTP for this one bootstrap case
        await self._user_service._db.commit()
        await self._user_service._db.refresh(user)

        return user