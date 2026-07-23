from fastapi import Depends

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.auth import get_current_user
from app.models.enums import UserRole, ProjectMemberRole
from app.models.user import User
from app.utils.exceptions import PermissionDeniedError
from app.dependencies.db import get_db
from app.models.project import ProjectMember


class RequireRole:
    """
    Dependency factory — usage: Depends(RequireRole(UserRole.ADMIN))
    or Depends(RequireRole(UserRole.ADMIN, UserRole.MANAGER)) for multiple allowed roles.
    """

    def __init__(self, *allowed_roles: UserRole):
        self._allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in self._allowed_roles:
            raise PermissionDeniedError(
                f"This action requires one of these roles: {[r.value for r in self._allowed_roles]}"
            )
        return current_user
    

class RequireProjectRole:
    """
    Dependency factory — checks the current user holds one of the given
    project-level roles for the specific project_id in the path.
    """

    def __init__(self, *allowed_roles: ProjectMemberRole):
        self._allowed_roles = allowed_roles

    async def __call__(
        self,
        project_id: int,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        result = await db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == current_user.id,
            )
        )
        member = result.scalar_one_or_none()

        if not member or member.project_role not in self._allowed_roles:
            raise PermissionDeniedError("You do not have sufficient permissions on this project")

        return current_user
    

class RequireProjectMember:
    def __init__(self, *allowed_roles: ProjectMemberRole, require_manager: bool = False):
        self._allowed_roles = allowed_roles
        self._require_manager = require_manager

    async def check(self, project_id: int, current_user: User, db: AsyncSession) -> User:
        if current_user.role == UserRole.ADMIN:
            return current_user

        if self._require_manager and current_user.role != UserRole.MANAGER:
            raise PermissionDeniedError("Only managers can perform this action")

        result = await db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == current_user.id)
        )
        member = result.scalar_one_or_none()
        if not member:
            raise PermissionDeniedError("You are not a member of this project")
        if self._allowed_roles and member.project_role not in self._allowed_roles:
            raise PermissionDeniedError("You do not have sufficient permissions on this project")
        return current_user