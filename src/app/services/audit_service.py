import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func as sa_func, select
from sqlalchemy.orm import selectinload

from app.config.db import  Base
from app.models.audit import AuditLog
from app.models.task import Task
from app.models.project import Project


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
        query = select(AuditLog).options(selectinload(AuditLog.actor))
        count_query = select(sa_func.count()).select_from(AuditLog)

        if actor_user_id:
            query = query.where(AuditLog.actor_user_id == actor_user_id)
            count_query = count_query.where(AuditLog.actor_user_id == actor_user_id)
        if target_type:
            query = query.where(AuditLog.target_type == target_type)
            count_query = count_query.where(AuditLog.target_type == target_type)

        total = (await self._db.execute(count_query)).scalar_one()
        result = await self._db.execute(query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit))
        logs = list(result.scalars().all())

        # Fetch all referenced projects and tasks in bulk
        project_ids = {log.target_id for log in logs if log.target_type == "projects"}
        task_ids = {log.target_id for log in logs if log.target_type == "tasks"}

        projects = {}
        if project_ids:
            result = await self._db.execute(
                select(Project).where(Project.id.in_(project_ids))
            )
            projects = {p.id: p for p in result.scalars()}

        tasks = {}
        if task_ids:
            result = await self._db.execute(
                select(Task).where(Task.id.in_(task_ids))
            )
            tasks = {t.id: t for t in result.scalars()}

        for log in logs:
            log.actor_name = log.actor.name if log.actor else None

            if log.target_type == "projects":
                log.target_name = (
                    projects[log.target_id].name
                    if log.target_id in projects
                    else None
                )

            elif log.target_type == "tasks":
                log.target_name = (
                    tasks[log.target_id].title
                    if log.target_id in tasks
                    else None
                )

            else:
                log.target_name = None

        return logs, total