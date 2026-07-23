from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db
from app.models.user import User
from app.utils.exceptions import PermissionDeniedError, NotFoundError
from app.models.enums import TaskAssigneeRole, UserRole
from app.models.task import TaskAssignee
from app.models.task import Task
from app.dependencies.roles import RequireProjectMember

async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
) -> Task:
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.deleted_at.is_(None))
    )
    task = result.scalar_one_or_none()

    if not task:
        raise NotFoundError("Task not found")

    return task


async def require_task_project_member(
    task: Task = Depends(get_task),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await RequireProjectMember().check(task.project_id, current_user, db)
    return current_user


async def require_task_project_manager(
    task: Task = Depends(get_task),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await RequireProjectMember(require_manager=True).check(
        task.project_id,
        current_user,
        db,
    )
    return current_user


async def require_task_status_permission(
    task: Task = Depends(get_task),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == UserRole.ADMIN:
        return current_user

    if current_user.role == UserRole.MANAGER:
        await RequireProjectMember(require_manager=True).check(
            task.project_id,
            current_user,
            db,
        )
        return current_user

    result = await db.execute(
        select(TaskAssignee).where(
            TaskAssignee.task_id == task.id,
            TaskAssignee.user_id == current_user.id,
            TaskAssignee.task_role == TaskAssigneeRole.OWNER,
        )
    )

    if not result.scalar_one_or_none():
        raise PermissionDeniedError(
            "Only the task owner, project manager or admin can update status"
        )

    return current_user