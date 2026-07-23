from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func as sa_func

from app.models.user import User
from app.models.enums import UserRole, UserStatus, ProfileVisibility
from datetime import datetime, timezone


class UserService:
    """Owns all direct DB access for the User model.
    No business rules live here — only queries and persistence.
    """

    def __init__(self, db: AsyncSession):
        self._db = db

    async def get_by_email(self, email: str) -> User | None:
        result = await self._db.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> User | None:
        result = await self._db.execute(
            select(User).where(User.id == user_id, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def create(self, name: str, email: str, password_hash: str) -> User:
        user = User(name=name, email=email, password_hash=password_hash)
        self._db.add(user)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user
    
    # triggered after a user first time verifies their email via otp
    async def mark_email_verified(self, user: User) -> User:
        user.is_email_verified = True
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user
    
    async def update_password(self, user: User, new_password_hash: str) -> User:
        user.password_hash = new_password_hash
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user
    
    async def update_name(self, user: User, name: str) -> User:
        user.name = name
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def update_email(self, user: User, new_email: str) -> User:
        user.email = new_email
        user.is_email_verified = False
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def list_users(self, offset: int, limit: int, role: UserRole | None = None, status: UserStatus | None = None, include_deleted: bool = False,) -> tuple[list[User], int]:
        query = select(User)
        count_query = select(sa_func.count(User.id))

        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
            count_query = count_query.where(User.deleted_at.is_(None))

        if role:
            query = query.where(User.role == role)
            count_query = count_query.where(User.role == role)
        if status:
            query = query.where(User.status == status)
            count_query = count_query.where(User.status == status)

        total = (await self._db.execute(count_query)).scalar_one()
        result = await self._db.execute(query.offset(offset).limit(limit).order_by(User.id))
        return list(result.scalars().all()), total

    async def update_role(self, user: User, role: UserRole) -> User:
        user.role = role
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def update_status(self, user: User, status: UserStatus) -> User:
        user.status = status
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def soft_delete(self, user: User) -> None:
        from datetime import datetime, timezone
        user.deleted_at = datetime.now(timezone.utc)
        user.status = UserStatus.DEACTIVATED
        await self._db.commit()

    async def undo_soft_delete(self, user: User) -> User:
        user.deleted_at = None
        user.status = UserStatus.ACTIVE
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def update_status(self, user: User, status: UserStatus) -> User:
        user.status = status
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user
    
    async def update_privacy(self, user: User, visibility: ProfileVisibility) -> User:
        user.profile_visibility = visibility
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(user)
        return user

    async def update_last_login(self, user: User) -> None:
        user.last_login_at = datetime.now(timezone.utc)
        await self._db.commit()

    async def search_available_for_project(self, project_id: int, query: str, limit: int = 20) -> list[User]:
        from app.models.project import ProjectMember

        subquery = select(ProjectMember.user_id).where(ProjectMember.project_id == project_id)

        result = await self._db.execute(
            select(User)
            .where(
                User.deleted_at.is_(None),
                User.status == UserStatus.ACTIVE,
                User.id.not_in(subquery),
                User.name.ilike(f"%{query}%") | User.email.ilike(f"%{query}%"),
            )
            .limit(limit)
        )
        return list(result.scalars().all())