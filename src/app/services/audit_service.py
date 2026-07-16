import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.db import  Base
from app.models.audit import AuditLog


class AuditService:
    """
    Writes audit trail entries
    """

    def __init__(self, db: AsyncSession):
        self._db = db

    async def log(
        self,
        actor_user_id: int | None,
        action: str,
        target: Base,
        metadata: dict | None = None,
    ) -> None:
        entry = AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_type=target.__tablename__,
            target_id=target.id,
            metadata_=json.dumps(metadata) if metadata else None,
        )
        self._db.add(entry)
        await self._db.commit()