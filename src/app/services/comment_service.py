from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User
from app.models.comment import TaskComment
from app.models.task import Task, TaskAssignee
from app.models.enums import TaskAssigneeRole
from app.services.notification_service import NotificationService
from app.services.user_service import UserService
from app.utils.exceptions import NotFoundError, PermissionDeniedError, ValidationError


class CommentService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._notification_service = NotificationService(db)
        self._user_service = UserService(db)

    async def get_by_id(self, comment_id: int) -> TaskComment:
        result = await self._db.execute(
            select(TaskComment).where(TaskComment.id == comment_id, TaskComment.deleted_at.is_(None))
        )
        comment = result.scalar_one_or_none()
        if not comment:
            raise NotFoundError("Comment not found")
        return comment

    async def _attach_author_names(self, comments: list[TaskComment]) -> list[TaskComment]:
        user_ids = {c.user_id for c in comments if c.user_id}
        if not user_ids:
            for c in comments:
                c.author_name = None
            return comments

        result = await self._db.execute(select(User.id, User.name).where(User.id.in_(user_ids)))
        name_map = {row.id: row.name for row in result.all()}

        for c in comments:
            c.author_name = name_map.get(c.user_id) if c.user_id else None
        return comments

    async def list_for_task(self, task_id: int) -> list[TaskComment]:
        result = await self._db.execute(
            select(TaskComment)
            .options(selectinload(TaskComment.user))
            .where(TaskComment.task_id == task_id)
            .order_by(TaskComment.created_at)
        )

        comments = list(result.scalars().all())

        for comment in comments:
            comment.author_name = comment.user.name if comment.user else None

        return comments

    async def _get_task_owner_user_id(self, task_id: int) -> int | None:
        result = await self._db.execute(
            select(TaskAssignee.user_id).where(
                TaskAssignee.task_id == task_id, TaskAssignee.task_role == TaskAssigneeRole.OWNER
            )
        )
        return result.scalar_one_or_none()

    async def create(self, task_id: int, user_id: int, body: str, parent_comment_id: int | None, background_tasks) -> TaskComment:
        result = await self._db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_(None)))
        if not result.scalar_one_or_none():
            raise NotFoundError("Task not found")

        parent_comment = None
        if parent_comment_id is not None:
            parent_comment = await self.get_by_id(parent_comment_id)
            if parent_comment.task_id != task_id:
                raise ValidationError("Parent comment does not belong to this task")
            if parent_comment.parent_comment_id is not None:
                raise ValidationError("Only one level of replies is allowed")

        comment = TaskComment(task_id=task_id, user_id=user_id, body=body, parent_comment_id=parent_comment_id)
        self._db.add(comment)
        await self._db.commit()
        await self._db.refresh(comment)

        commenter = await self._user_service.get_by_id(user_id)
        commenter_name = commenter.name if commenter else "Someone"

        if parent_comment is not None:
            # Reply — notify the parent comment's author (if not replying to themselves)
            if parent_comment.user_id and parent_comment.user_id != user_id:
                await self._notification_service.notify(
                    user_id=parent_comment.user_id,
                    title="New reply to your comment",
                    description=f"{commenter_name} replied: {body[:100]}",
                    background_tasks=background_tasks,
                )
        else:
            # Top-level comment — notify the task owner (if not commenting on their own task)
            owner_user_id = await self._get_task_owner_user_id(task_id)
            if owner_user_id and owner_user_id != user_id:
                await self._notification_service.notify(
                    user_id=owner_user_id,
                    title="New comment on your task",
                    description=f"{commenter_name} commented: {body[:100]}",
                    background_tasks=background_tasks,
                )

        commenter = await self._user_service.get_by_id(user_id) 
        comment.author_name = commenter.name if commenter else None

        return comment

    async def update(self, comment_id: int, user_id: int, is_admin: bool, body: str) -> TaskComment:
        comment = await self.get_by_id(comment_id)

        if comment.user_id != user_id and not is_admin:
            raise PermissionDeniedError("You can only edit your own comments")

        comment.body = body
        comment.edited_at = datetime.now(timezone.utc)
        await self._db.commit()
        await self._db.refresh(comment)
        return comment

    async def delete(self, comment_id: int, user_id: int, is_admin: bool) -> None:
        comment = await self.get_by_id(comment_id)

        if comment.user_id != user_id and not is_admin:
            raise PermissionDeniedError("You can only delete your own comments")

        comment.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()