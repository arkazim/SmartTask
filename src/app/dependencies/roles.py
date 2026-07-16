from fastapi import Depends

from app.dependencies.auth import get_current_user
from app.models.enums import UserRole
from app.models.user import User
from app.utils.exceptions import PermissionDeniedError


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