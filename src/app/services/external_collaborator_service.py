import secrets
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AuditActions
from app.models.enums import ProjectMemberRole
from app.services.audit_service import AuditService
from app.services.project_service import ProjectService
from app.services.user_service import UserService
from app.utils.email import EmailService
from app.utils.exceptions import ConflictError
from app.utils.security import PasswordHasher, password_hasher


class ExternalCollaboratorService:
    """
    Invites an external (non-@wamolabs.com) user, creates their account
    with is_external=True, and adds them to a project as a viewer.
    """

    def __init__(self, db: AsyncSession, hasher: PasswordHasher = password_hasher):
        self._db = db
        self._user_service = UserService(db)
        self._project_service = ProjectService(db)
        self._audit_service = AuditService(db)
        self._email_service = EmailService()
        self._hasher = hasher

    async def invite(self, name: str, email: str, project_id: int, invited_by: int, background_tasks: BackgroundTasks) -> None:
        await self._project_service.get_by_id(project_id)  # ensures project exists

        existing_user = await self._user_service.get_by_email(email)
        if existing_user:
            user = existing_user
        else:
            temp_password = secrets.token_urlsafe(32)
            password_hash = self._hasher.hash(temp_password)
            user = await self._user_service.create(name=name, email=email, password_hash=password_hash)
            user.is_external = True
            user.is_email_verified = True  # skip normal OTP verification for invited externals
            await self._db.commit()
            await self._db.refresh(user)
        
        background_tasks.add_task(self._email_service.send_external_invite_email, email, (await self._project_service.get_by_id(project_id)).name)

        await self._project_service.add_member(
            project_id, user.id, ProjectMemberRole.VIEWER, invited_by, background_tasks
        )

        await self._audit_service.log(
            actor_user_id=invited_by, action=AuditActions.EXTERNAL_INVITED, target=user,
            metadata={"project_id": project_id},
        )