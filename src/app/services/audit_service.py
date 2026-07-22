import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func as sa_func, select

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

    async def list_logs(
        self, offset: int, limit: int, actor_user_id: int | None = None, target_type: str | None = None
    ) -> tuple[list[AuditLog], int]:
        query = select(AuditLog)
        count_query = select(sa_func.count()).select_from(AuditLog)

        if actor_user_id:
            query = query.where(AuditLog.actor_user_id == actor_user_id)
            count_query = count_query.where(AuditLog.actor_user_id == actor_user_id)
        if target_type:
            query = query.where(AuditLog.target_type == target_type)
            count_query = count_query.where(AuditLog.target_type == target_type)

        total = (await self._db.execute(count_query)).scalar_one()
        result = await self._db.execute(query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit))
        return list(result.scalars().all()), total