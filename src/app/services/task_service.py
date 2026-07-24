from datetime import datetime, timezone

from fastapi import BackgroundTasks

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AuditActions
from app.models.enums import TaskAssigneeRole, TaskStatus, UserStatus
from app.models.task import Task, TaskAssignee
from app.services.audit_service import AuditService
from app.models.user import User
from app.services.project_service import ProjectService
from app.services.user_service import UserService
from app.utils.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.project import ProjectMember
from app.models.task_history import TaskHistory
from app.models.task_dependency import TaskDependency
from app.services.notification_service import NotificationService


class TaskService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._project_service = ProjectService(db)
        self._user_service = UserService(db)
        self._audit_service = AuditService(db)
        self.notification_service = NotificationService(self._db)

    async def get_by_id(self, task_id: int) -> Task:
        result = await self._db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_(None)))
        task = result.scalar_one_or_none()
        if not task:
            raise NotFoundError("Task not found")
        return task
    
    async def _record_history(self, task_id: int, changed_by: int | None, field: str, old_value, new_value) -> None:
        entry = TaskHistory(
            task_id=task_id, changed_by=changed_by, field_changed=field,
            old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
        )
        self._db.add(entry)
        await self._db.commit()

    async def list_history(self, task_id: int) -> list[TaskHistory]:
        await self.get_by_id(task_id)

        result = await self._db.execute(
            select(TaskHistory)
            .options(selectinload(TaskHistory.changed_by_user))
            .where(TaskHistory.task_id == task_id)
            .order_by(TaskHistory.changed_at.desc())
        )

        history = list(result.scalars().all())

        for record in history:
            record.user_name = (
                record.changed_by_user.name
                if record.changed_by_user
                else None
            )

        return history

    async def list_by_project(self, project_id: int) -> list[Task]:
        await self._project_service.get_by_id(project_id)  # ensures project exists
        result = await self._db.execute(
            select(Task).where(Task.project_id == project_id, Task.deleted_at.is_(None)).order_by(Task.id)
        )
        return list(result.scalars().all())

    async def create(self, project_id: int, title: str, description: str | None, priority, due_date, created_by: int) -> Task:
        await self._project_service.get_by_id(project_id)  # raises NotFoundError if invalid

        task = Task(
            project_id=project_id, title=title, description=description, priority=priority,
            due_date=due_date, created_by=created_by,
        )
        self._db.add(task)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(task)
        return task

    async def update(self, task_id: int, title, description, priority, due_date, actor_user_id) -> Task:
        task = await self.get_by_id(task_id)

        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if priority is not None and priority != task.priority:
            old_priority = task.priority
            task.priority = priority
            await self._record_history(task_id, actor_user_id, "priority", old_priority.value, priority.value)
        if due_date is not None:
            task.due_date = due_date

        await self._db.commit()
        await self._db.refresh(task)
        return task

    async def update_status(self, task_id: int, status, actor_user_id: int, background_tasks: BackgroundTasks) -> Task:
        task = await self.get_by_id(task_id)

        if status == TaskStatus.DONE:
            blockers = await self.get_incomplete_blockers(task_id)
            if blockers:
                blocker_titles = [f"'{t.title}' (id={t.id})" for t in blockers]
                raise ValidationError(
                    f"Cannot mark this task as done — the following tasks must be completed first: {', '.join(blocker_titles)}"
                )
            
        old_status = task.status
        task.status = status
        await self._db.commit()
        await self._db.refresh(task)

        await self._record_history(task_id, actor_user_id, "status", old_status.value, status.value)
        await self._audit_service.log(
            actor_user_id=actor_user_id, action=AuditActions.TASK_STATUS_CHANGED, target=task,
            metadata={"old_status": old_status.value, "new_status": status.value},
        )
        await self._notify_assignees(
            task_id,
            title=f"Task status updated: {task.title}",
            description=f"Status changed from {old_status.value} to {status.value}",
            background_tasks=background_tasks,
            exclude_user_id=actor_user_id,
        )
        return task

    async def soft_delete(self, task_id: int, actor_user_id: int) -> None:
        task = await self.get_by_id(task_id)
        task.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        await self._audit_service.log(actor_user_id=actor_user_id, action=AuditActions.TASK_DELETED, target=task)

    async def restore(self, task_id: int) -> Task:
        result = await self._db.execute(select(Task).where(Task.id == task_id, Task.deleted_at.is_not(None)))
        task = result.scalar_one_or_none()
        if not task:
            raise NotFoundError("No deleted task found with this id")
        task.deleted_at = None
        await self._db.commit()
        await self._db.refresh(task)
        return task

    async def list_assignees(self, task_id: int) -> list[TaskAssignee]:
        await self.get_by_id(task_id)
        result = await self._db.execute(
            select(TaskAssignee)
            .options(selectinload(TaskAssignee.user))
            .where(TaskAssignee.task_id == task_id)
        )

        assignees = list(result.scalars().all())

        for assignee in assignees:
            assignee.user_name = assignee.user.name if assignee.user else None

        return assignees

    async def assign_user(self, task_id: int, user_id: int, role: TaskAssigneeRole, assigned_by: int, background_tasks: BackgroundTasks) -> TaskAssignee:
        task = await self.get_by_id(task_id)

        user = await self._user_service.get_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        
        if user.is_external:
            raise ValidationError("External collaborators cannot be assigned to tasks")

        result = await self._db.execute(
            select(ProjectMember).where(ProjectMember.project_id == task.project_id, ProjectMember.user_id == user_id)
        )
        if not result.scalar_one_or_none():
            raise ValidationError("User must be a member of this task's project before being assigned")
        
        if role == TaskAssigneeRole.OWNER:
            result = await self._db.execute(
                select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.task_role == TaskAssigneeRole.OWNER)
            )
            if result.scalar_one_or_none():
                raise ConflictError("This task already has an owner")

        result = await self._db.execute(select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.user_id == user_id))
        if result.scalar_one_or_none():
            raise ConflictError("User is already assigned to this task")

        assignee = TaskAssignee(
            task_id=task_id, user_id=user_id, task_role=role, assigned_by=assigned_by,
            assigned_at=datetime.now(timezone.utc),
        )
        self._db.add(assignee)
        await self._db.commit()
        await self._db.refresh(assignee)

        result = await self._db.execute(
            select(TaskAssignee)
            .options(selectinload(TaskAssignee.user))
            .where(TaskAssignee.id == assignee.id)
        )
        assignee = result.scalar_one()

        assignee.user_name = assignee.user.name if assignee.user else None

        await self._record_history(task_id, assigned_by, "assignment", None, f"{user_id}:{role.value}")

        await self.notification_service.notify(
            user_id=user_id,
            title="New task assignment",
            description=f"You were assigned to task '{task.title}' as {role.value}",
            background_tasks=background_tasks,
        )
        return assignee

    async def unassign_user(self, task_id: int, user_id: int, actor_user_id) -> None:
        result = await self._db.execute(
            select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.user_id == user_id)
        )
        assignee = result.scalar_one_or_none()
        if not assignee:
            raise NotFoundError("This user is not assigned to this task")
        
        old_value = f"{user_id}:{assignee.task_role.value}"
        await self._db.delete(assignee)
        await self._db.commit()
        await self._record_history(task_id, actor_user_id, "assignment", old_value, None)


    async def is_user_assigned(self, task_id: int, user_id: int) -> bool:
        result = await self._db.execute(
            select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.user_id == user_id)
        )
        return result.scalar_one_or_none() is not None
    

    async def update_assignee_role(self, task_id: int, user_id: int, role: TaskAssigneeRole, actor_user_id, background_tasks: BackgroundTasks) -> TaskAssignee:
        task = await self.get_by_id(task_id)
        
        result = await self._db.execute(
            select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.user_id == user_id)
        )
        assignee = result.scalar_one_or_none()
        if not assignee:
            raise NotFoundError("This user is not assigned to this task")
        
        if role == TaskAssigneeRole.OWNER:
            result = await self._db.execute(
                select(TaskAssignee).where(TaskAssignee.task_id == task_id, TaskAssignee.task_role == TaskAssigneeRole.OWNER)
            )
            if result.scalar_one_or_none():
                raise ConflictError("This task already has an owner")

        old_role = assignee.task_role
        assignee.task_role = role
        await self._db.commit()
        await self._db.refresh(assignee)
        await self._record_history(task_id, actor_user_id, "assignment_role", f"{user_id}:{old_role.value}", f"{user_id}:{role.value}")

        await self.notification_service.notify(
            user_id=user_id,
            title="Task role change",
            description=f"Your role was changed to task '{task.title}' as {role.value}",
            background_tasks=background_tasks,
        )
        return assignee
    

    async def add_dependency(self, task_id: int, depends_on_task_id: int) -> TaskDependency:
        if task_id == depends_on_task_id:
            raise ValidationError("A task cannot depend on itself")

        await self.get_by_id(task_id)
        await self.get_by_id(depends_on_task_id)

        # prevent direct circular dependency (A depends on B, B depends on A)
        result = await self._db.execute(
            select(TaskDependency).where(
                TaskDependency.task_id == depends_on_task_id, TaskDependency.depends_on_task_id == task_id
            )
        )
        if result.scalar_one_or_none():
            raise ConflictError("Circular dependency detected")

        result = await self._db.execute(
            select(TaskDependency).where(TaskDependency.task_id == task_id, TaskDependency.depends_on_task_id == depends_on_task_id)
        )
        if result.scalar_one_or_none():
            raise ConflictError("This dependency already exists")

        dependency = TaskDependency(task_id=task_id, depends_on_task_id=depends_on_task_id)
        self._db.add(dependency)
        await self._db.commit()
        await self._db.refresh(dependency)
        return dependency

    async def remove_dependency(self, task_id: int, depends_on_task_id: int) -> None:
        result = await self._db.execute(
            select(TaskDependency).where(TaskDependency.task_id == task_id, TaskDependency.depends_on_task_id == depends_on_task_id)
        )
        dependency = result.scalar_one_or_none()
        if not dependency:
            raise NotFoundError("This dependency does not exist")
        await self._db.delete(dependency)
        await self._db.commit()

    async def list_dependencies(self, task_id: int) -> list[TaskDependency]:
        await self.get_by_id(task_id)
        result = await self._db.execute(select(TaskDependency).where(TaskDependency.task_id == task_id))
        return list(result.scalars().all())

    async def get_incomplete_blockers(self, task_id: int) -> list[Task]:
        result = await self._db.execute(
            select(Task)
            .join(TaskDependency, TaskDependency.depends_on_task_id == Task.id)
            .where(TaskDependency.task_id == task_id, Task.status != TaskStatus.DONE, Task.deleted_at.is_(None))
        )
        return list(result.scalars().all())
    

    async def _notify_assignees(self, task_id: int, title: str, description: str, background_tasks: BackgroundTasks, exclude_user_id: int | None = None) -> None:
        result = await self._db.execute(select(TaskAssignee).where(TaskAssignee.task_id == task_id))
        assignees = result.scalars().all()
        for assignee in assignees:
            if assignee.user_id == exclude_user_id:
                continue
            await self.notification_service.notify(
                user_id=assignee.user_id, title=title, description=description, background_tasks=background_tasks
            )


    async def search_available_for_task(self, task_id: int, query: str, limit: int = 20) -> list[User]:
        task = await self.get_by_id(task_id)

        assigned_subquery = (
            select(TaskAssignee.user_id)
            .where(TaskAssignee.task_id == task_id)
        )

        result = await self._db.execute(
            select(User)
            .join(ProjectMember, ProjectMember.user_id == User.id)
            .where(
                ProjectMember.project_id == task.project_id,
                User.deleted_at.is_(None),
                User.status == UserStatus.ACTIVE,
                User.is_external.is_(False),
                User.id.not_in(assigned_subquery),
                User.name.ilike(f"%{query}%") | User.email.ilike(f"%{query}%"),
            )
            .limit(limit)
        )

        return list(result.scalars().all())