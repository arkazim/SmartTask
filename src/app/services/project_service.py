from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func as sa_func

from fastapi import BackgroundTasks

from app.models.enums import ProjectMemberRole, ProjectStatus, UserRole
from app.models.project import Project, ProjectMember
from app.models.tags import Tag
from app.models.user import User
from app.services.category_service import CategoryService
from app.services.tag_service import TagService
from app.services.user_service import UserService
from app.utils.exceptions import ConflictError, NotFoundError, ValidationError
from app.services.audit_service import AuditService
from app.constants import AuditActions
from app.services.notification_service import NotificationService


class ProjectService:
    def __init__(self, db: AsyncSession):
        self._db = db
        self._category_service = CategoryService(db)
        self._tag_service = TagService(db)
        self._user_service = UserService(db)
        self._audit_service = AuditService(db)
        self._notification_service = NotificationService(db)

    async def _get_tags(self, tag_ids: list[int]) -> list[Tag]:
        return await self._tag_service.get_by_ids(tag_ids)

    async def get_by_id(self, project_id: int) -> Project:
        result = await self._db.execute(
            select(Project)
            .options(selectinload(Project.tags))
            .where(Project.id == project_id, Project.deleted_at.is_(None))
        )
        project = result.scalar_one_or_none()
        if not project:
            raise NotFoundError("Project not found")
        return project

    async def list_all(self, current_user: User, offset: int, limit: int) -> tuple[list[Project], int]:
        if current_user.role == UserRole.ADMIN:
            total = (
                await self._db.execute(
                    select(sa_func.count())
                    .select_from(Project)
                    .where(
                        Project.deleted_at.is_(None),
                        Project.status != ProjectStatus.ARCHIVED,
                    )
                )
            ).scalar_one()

            result = await self._db.execute(
                select(Project)
                .options(selectinload(Project.tags))
                .where(
                    Project.deleted_at.is_(None),
                    Project.status != ProjectStatus.ARCHIVED,
                )
                .offset(offset)
                .limit(limit)
                .order_by(Project.id)
            )

            return list(result.scalars().all()), total
        
        total = (
            await self._db.execute(
                select(sa_func.count())
                .select_from(Project)
                .join(ProjectMember)
                .where(
                    ProjectMember.user_id == current_user.id,
                    Project.deleted_at.is_(None),
                    Project.status != ProjectStatus.ARCHIVED,
                )
            )
        ).scalar_one()
        result = await self._db.execute(
            select(Project)
            .join(ProjectMember)
            .options(selectinload(Project.tags))
            .where(
                ProjectMember.user_id == current_user.id,
                Project.deleted_at.is_(None),
                Project.status != ProjectStatus.ARCHIVED,
            )
            .offset(offset)
            .limit(limit)
            .order_by(Project.id)
        )
        return list(result.scalars().all()), total
            
    async def get_by_name(self, name: str) -> Project | None:
        result = await self._db.execute(
            select(Project).where(
                Project.name == name,
                Project.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        name: str,
        description: str | None,
        category_id: int | None,
        tag_ids: list[int],
        owner_id: int,
        visibility,
        start_date,
        end_date,
    ) -> Project:
        owner = await self._user_service.get_by_id(owner_id)
        if not owner:
            raise NotFoundError("Owner user not found")
        
        existing = await self.get_by_name(name)
        if existing:
            raise ConflictError("A project with this name already exists")

        if category_id:
            await self._category_service.get_by_id(category_id)  # raises NotFoundError if invalid

        if start_date and end_date and end_date < start_date:
            raise ValidationError("End date cannot be earlier than the start date")

        tags = await self._get_tags(tag_ids)

        project = Project(
            name=name,
            description=description,
            category_id=category_id,
            owner_id=owner_id,
            visibility=visibility,
            start_date=start_date,
            end_date=end_date,
            tags=tags,
        )
        self._db.add(project)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(project)

        # Owner is automatically a project member with the "owner" role
        member = ProjectMember(
            project_id=project.id,
            user_id=owner_id,
            project_role=ProjectMemberRole.OWNER,
            invited_by=owner_id,
            joined_at=datetime.now(timezone.utc),
        )
        self._db.add(member)
        await self._db.commit()

        # audit logs for created project and created project member which is owner
        await self._audit_service.log(actor_user_id=owner_id, action=AuditActions.PROJECT_CREATED, target=project)
        await self._audit_service.log(actor_user_id=owner_id, action=AuditActions.PROJECT_MEMBER_ADDED, target=member)

        return await self.get_by_id(project.id)

    async def update(self, project_id: int, name, description, category_id, tag_ids, visibility, start_date, end_date, updated_by: int) -> Project:
        project = await self.get_by_id(project_id)

        if name is not None:
            existing = await self.get_by_name(name)
            if existing:
                raise ConflictError("A project with this name already exists")
            project.name = name
        if description is not None:
            project.description = description
        if category_id is not None:
            await self._category_service.get_by_id(category_id)
            project.category_id = category_id
        if tag_ids is not None:
            project.tags = await self._get_tags(tag_ids)
        if visibility is not None:
            project.visibility = visibility
        if start_date is not None:
            if project.end_date < start_date:
                raise ValidationError("End date cannot be earlier than the start date")
            project.start_date = start_date
        if end_date is not None:
            if end_date < project.start_date:
                raise ValidationError("End date cannot be earlier than the start date") 
            project.end_date = end_date

        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(project)
        # audit logs
        await self._audit_service.log(actor_user_id=updated_by, action=AuditActions.PROJECT_UPDATED, target=project)
        return project

    async def soft_delete(self, project_id: int, deleted_by: int) -> None:
        project = await self.get_by_id(project_id)
        project.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        await self._audit_service.log(actor_user_id=deleted_by, action=AuditActions.PROJECT_DELETED, target=project)

    async def restore(self, project_id: int, restored_by: int) -> Project:
        result = await self._db.execute(select(Project).where(Project.id == project_id, Project.deleted_at.is_not(None)))
        project = result.scalar_one_or_none()
        if not project:
            raise NotFoundError("No deleted project found with this id")
        project.deleted_at = None
        await self._db.commit()
        await self._db.refresh(project)
        await self._audit_service.log(actor_user_id=restored_by, action=AuditActions.PROJECT_RESTORED, target=project)
        return project

    async def archive(self, project_id: int, archived_by: int) -> Project:
        project = await self.get_by_id(project_id)
        if project.status == ProjectStatus.ARCHIVED:
            raise ConflictError("Project is already archived")

        project.status = ProjectStatus.ARCHIVED
        project.archived_at = datetime.now(timezone.utc)
        project.archived_by = archived_by
        await self._db.commit()
        await self._db.refresh(project)
        # now we audit log it
        await self._audit_service.log(actor_user_id=archived_by, action=AuditActions.PROJECT_ARCHIVED, target=project)
        return project

    async def unarchive(self, project_id: int, actor_user_id: int) -> Project:
        project = await self.get_by_id(project_id)
        if project.status != ProjectStatus.ARCHIVED:
            raise ValidationError("Project is not archived")

        project.status = ProjectStatus.ACTIVE
        project.archived_at = None
        project.archived_by = None
        await self._db.commit()
        await self._db.refresh(project)
        # now we audit log it
        await self._audit_service.log(actor_user_id=actor_user_id, action=AuditActions.PROJECT_UNARCHIVED, target=project)
        return project
    
    async def list_all_archived(self, current_user: User, offset: int, limit: int) -> tuple[list[Project], int]:

        if current_user.role == UserRole.ADMIN:
            total = (
                await self._db.execute(
                    select(sa_func.count())
                    .select_from(Project)
                    .where(
                        Project.deleted_at.is_(None),
                        Project.status == ProjectStatus.ARCHIVED,
                    )
                )
            ).scalar_one()

            result = await self._db.execute(
                select(Project)
                .options(selectinload(Project.tags))
                .where(
                    Project.deleted_at.is_(None),
                    Project.status == ProjectStatus.ARCHIVED,
                )
                .offset(offset)
                .limit(limit)
                .order_by(Project.id)
            )

            return list(result.scalars().all()), total

        total = (
            await self._db.execute(
                select(sa_func.count())
                .select_from(Project)
                .join(ProjectMember)
                .where(
                    ProjectMember.user_id == current_user.id,
                    Project.deleted_at.is_(None),
                    Project.status == ProjectStatus.ARCHIVED,
                )
            )
        ).scalar_one()

        result = await self._db.execute(
            select(Project)
            .join(ProjectMember)
            .options(selectinload(Project.tags))
            .where(
                ProjectMember.user_id == current_user.id,
                Project.deleted_at.is_(None),
                Project.status == ProjectStatus.ARCHIVED,
            )
            .order_by(Project.id)
            .offset(offset)
            .limit(limit)
        )

        return list(result.scalars().all()), total

    async def add_member(self, project_id: int, user_id: int, role: ProjectMemberRole, invited_by: int, background_tasks: BackgroundTasks) -> ProjectMember:
        project = await self.get_by_id(project_id)

        user = await self._user_service.get_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        result = await self._db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        )
        if result.scalar_one_or_none():
            raise ConflictError("User is already a member of this project")
        
        if role == ProjectMemberRole.OWNER:
            raise ConflictError("There can only be one owner of a project")
        
        if role == ProjectMemberRole.ADMIN and user.role != UserRole.ADMIN:
            raise ValidationError("Only users with the 'admin' role can be made a project admin")

        member = ProjectMember(
            project_id=project_id,
            user_id=user_id,
            project_role=role,
            invited_by=invited_by,
            joined_at=datetime.now(timezone.utc),
        )
        self._db.add(member)
        await self._db.commit()
        await self._db.refresh(member)

        member.user_name = user.name
        member.is_active = member.deleted_at is None
        # audit log for added project member
        await self._audit_service.log(actor_user_id=invited_by, action=AuditActions.PROJECT_MEMBER_ADDED, target=member)

        await self._notification_service.notify(
            user_id=user_id, title=f"Added to Project: {project.name}",
            description=f"You were assigned as {role.value}", background_tasks=background_tasks,
        )
        return member

    async def remove_member(self, project_id: int, user_id: int) -> None:
        result = await self._db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id, ProjectMember.deleted_at.is_(None))
        )
        member = result.scalar_one_or_none()
        if not member:
            raise NotFoundError("This user is not a member of this project")

        project = await self.get_by_id(project_id)
        if member.user_id == project.owner_id:
            raise ValidationError("Cannot remove the project owner from the project")

        member.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()
        # audit log for removed project member -since we haven't refreshed the member, object still is in python memory and can be used for logging
        await self._audit_service.log(actor_user_id=member.invited_by, action=AuditActions.PROJECT_MEMBER_REMOVED, target=member)

    async def list_members(self, project_id: int) -> list[ProjectMember]:
        await self.get_by_id(project_id)
        result = await self._db.execute(
            select(ProjectMember).options(selectinload(ProjectMember.user)).where(ProjectMember.project_id == project_id)
        )
        members = list(result.scalars().all())
        for m in members:
            m.user_name = m.user.name if m.user else None
            m.is_external = m.user.is_external if m.user else None
            m.is_active = m.deleted_at is None
        return members
    
    async def restore_member(self, project_id: int, user_id: int) -> ProjectMember:
        result = await self._db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id, ProjectMember.deleted_at.is_not(None)
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise NotFoundError("No removed member found with this user id for this project")

        # Guard against restoring into a duplicate active membership (edge case: they were re-added after removal)
        active_check = await self._db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id, ProjectMember.deleted_at.is_(None)
            )
        )
        if active_check.scalar_one_or_none():
            raise ConflictError("User already has an active membership on this project")

        member.deleted_at = None
        await self._db.commit()
        await self._db.refresh(member)
        member.user_name = member.user.name if member.user else None
        member.is_active = member.deleted_at is None
        return member
    

    async def update_member_role(self, project_id: int, user_id: int, role: ProjectMemberRole, actor_user_id: int) -> ProjectMember:
        project = await self.get_by_id(project_id)

        result = await self._db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        )
        member = result.scalar_one_or_none()
        if not member:
            raise NotFoundError("This user is not a member of this project")

        if member.user_id == project.owner_id:
            raise ValidationError("Cannot change the project owner's role")
        
        if role == ProjectMemberRole.OWNER:
            raise ConflictError("There can only be one owner of a project")
        
        user = await self._user_service.get_by_id(user_id)
        if role == ProjectMemberRole.ADMIN:
            if user.role != UserRole.ADMIN:
                raise ValidationError("Only users with the 'admin' role can be made a project admin")
            
        if user.is_external:
            raise ConflictError("External collaborators can only view project")

        member.project_role = role
        await self._db.commit()
        await self._db.refresh(member)

        member.user_name = member.user.name if member.user else None
        member.is_active = member.deleted_at is None


        # audit log
        await self._audit_service.log(actor_user_id=actor_user_id, action=AuditActions.PROJECT_MEMBER_UPDATED, target=member)
        return member