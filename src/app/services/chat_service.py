from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.chat import ProjectChatMessage
from app.utils.exceptions import NotFoundError, PermissionDeniedError
from app.services.user_service import UserService


class ChatService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self.user_service = UserService(self._db)

    async def get_by_id(self, message_id: int) -> ProjectChatMessage:
        result = await self._db.execute(
            select(ProjectChatMessage).where(ProjectChatMessage.id == message_id, ProjectChatMessage.deleted_at.is_(None))
        )
        message = result.scalar_one_or_none()
        if not message:
            raise NotFoundError("Message not found")
        return message
    
    async def _attach_author_names(self, messages: list[ProjectChatMessage]) -> list[ProjectChatMessage]:
        user_ids = {m.user_id for m in messages if m.user_id}
        if not user_ids:
            for m in messages:
                m.author_name = None
            return messages

        result = await self._db.execute(select(User.id, User.name).where(User.id.in_(user_ids)))
        name_map = {row.id: row.name for row in result.all()}

        for m in messages:
            m.author_name = name_map.get(m.user_id) if m.user_id else None
        return messages

    async def list_for_project(self, project_id: int, limit: int = 50) -> list[ProjectChatMessage]:
        result = await self._db.execute(
            select(ProjectChatMessage)
            .where(ProjectChatMessage.project_id == project_id, ProjectChatMessage.deleted_at.is_(None))
            .order_by(ProjectChatMessage.created_at.desc())
            .limit(limit)
        )
        messages = list(reversed(result.scalars().all()))
        return await self._attach_author_names(messages)

    async def create(self, project_id: int, user_id: int, body: str) -> ProjectChatMessage:
        message = ProjectChatMessage(project_id=project_id, user_id=user_id, body=body)
        self._db.add(message)
        await self._db.commit()
        await self._db.refresh(message)

        author = await self.user_service.get_by_id(message.user_id) if message.user_id else None
        message.author_name = author.name if author else None
        return message

    async def update(self, message_id: int, user_id: int, is_admin: bool, body: str) -> ProjectChatMessage:
        message = await self.get_by_id(message_id)
        if message.user_id != user_id and not is_admin:
            raise PermissionDeniedError("You can only edit your own messages")

        message.body = body
        message.edited_at = datetime.now(timezone.utc)
        await self._db.commit()
        await self._db.refresh(message)

        author = await self.user_service.get_by_id(message.user_id) if message.user_id else None
        message.author_name = author.name if author else None
        return message

    async def delete(self, message_id: int, user_id: int, is_admin: bool) -> None:
        message = await self.get_by_id(message_id)
        if message.user_id != user_id and not is_admin:
            raise PermissionDeniedError("You can only delete your own messages")

        message.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()