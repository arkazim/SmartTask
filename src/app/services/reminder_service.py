from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ReminderChannel
from app.models.scheduling import TaskReminder
from app.models.task import Task
from app.services.notification_service import NotificationService
from app.utils.email import EmailService
from app.utils.exceptions import NotFoundError


class ReminderService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._notification_service = NotificationService(db)
        self._email_service = EmailService()

    async def get_reminder(self, reminder_id: int) -> TaskReminder:
        result = await self._db.execute(select(TaskReminder).where(TaskReminder.id == reminder_id))
        reminder = result.scalar_one_or_none()
        if not reminder:
            raise NotFoundError("Reminder not found")
        return reminder

    async def create_reminder(self, task_id: int, user_id: int, remind_at, channel) -> TaskReminder:
        result = await self._db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_(None)))
        if not result.scalar_one_or_none():
            raise NotFoundError("Task not found")

        reminder = TaskReminder(task_id=task_id, user_id=user_id, remind_at=remind_at, channel=channel)
        self._db.add(reminder)
        await self._db.commit()
        await self._db.refresh(reminder)
        return reminder

    async def delete_reminder(self, reminder_id: int) -> None:
        reminder = await self.get_reminder(reminder_id)
        await self._db.delete(reminder)
        await self._db.commit()

    async def get_due_reminders(self) -> list[TaskReminder]:
        now = datetime.now(timezone.utc)
        result = await self._db.execute(
            select(TaskReminder).where(TaskReminder.remind_at <= now, TaskReminder.sent_at.is_(None))
        )
        return list(result.scalars().all())

    async def send_reminder(self, reminder: TaskReminder) -> None:
        result = await self._db.execute(select(Task).where(Task.id == reminder.task_id))
        task = result.scalar_one_or_none()
        title = f"Reminder: {task.title if task else 'Task'} is due soon"

        if reminder.channel in (ReminderChannel.IN_APP, ReminderChannel.BOTH):
            await self._notification_service.notify(user_id=reminder.user_id, title=title, description="This is a reminder for your upcoming task.")

        if reminder.channel in (ReminderChannel.EMAIL, ReminderChannel.BOTH):
            from app.services.user_service import UserService

            user = await UserService(self._db).get_by_id(reminder.user_id)
            if user:
                await self._email_service.send_email(user.email, title, "This is a reminder for your upcoming task.")

        reminder.sent_at = datetime.now(timezone.utc)
        await self._db.commit()