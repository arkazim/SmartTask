from sqlalchemy import func as sa_func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.services.user_service import UserService
from app.utils.email import EmailService
from app.utils.exceptions import NotFoundError


class NotificationService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._user_service = UserService(db)
        self._email_service = EmailService()

    async def notify(
        self,
        user_id: int,
        title: str,
        description: str | None = None,
        background_tasks=None,
    ) -> Notification | None:
        user = await self._user_service.get_by_id(user_id)
        if not user:
            return None

        notification = None
        if user.in_app_notifications_enabled:
            notification = Notification(user_id=user_id, title=title, description=description)
            self._db.add(notification)
            await self._db.commit()
            await self._db.refresh(notification)

        if user.email_notifications_enabled and background_tasks is not None:
            background_tasks.add_task(
                self._email_service.send_email, user.email, title, description or title
            )

        return notification

    async def list_for_user(self, user_id: int, offset: int, limit: int, unread_only: bool):
        query = select(Notification).where(Notification.user_id == user_id)
        count_query = select(sa_func.count()).select_from(Notification).where(Notification.user_id == user_id)
        unread_query = select(sa_func.count()).select_from(Notification).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )

        if unread_only:
            query = query.where(Notification.is_read.is_(False))
            count_query = count_query.where(Notification.is_read.is_(False))

        total = (await self._db.execute(count_query)).scalar_one()
        unread_count = (await self._db.execute(unread_query)).scalar_one()
        result = await self._db.execute(query.order_by(Notification.created_at.desc()).offset(offset).limit(limit))
        return list(result.scalars().all()), total, unread_count

    async def mark_read(self, notification_id: int, user_id: int) -> Notification:
        result = await self._db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
        )
        notification = result.scalar_one_or_none()
        if not notification:
            raise NotFoundError("Notification not found")
        notification.is_read = True
        await self._db.commit()
        await self._db.refresh(notification)
        return notification

    async def mark_unread(self, notification_id: int, user_id: int) -> Notification:
        result = await self._db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
        )
        notification = result.scalar_one_or_none()
        if not notification:
            raise NotFoundError("Notification not found")
        notification.is_read = False
        await self._db.commit()
        await self._db.refresh(notification)
        return notification

    async def mark_all_read(self, user_id: int) -> None:
        result = await self._db.execute(
            select(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False))
        )
        for notification in result.scalars().all():
            notification.is_read = True
        await self._db.commit()