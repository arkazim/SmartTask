from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.dependencies.roles import RequireRole
from app.dependencies.services import get_external_collaborator_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import InviteExternalUserRequest
from app.services.external_collaborator_service import ExternalCollaboratorService

router = APIRouter()


@router.post("/invite", status_code=status.HTTP_201_CREATED)
async def invite_external_collaborator(
    payload: InviteExternalUserRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
    service: ExternalCollaboratorService = Depends(get_external_collaborator_service),
):
    await service.invite(payload.name, payload.email, payload.project_id, current_user.id, background_tasks)
    return {"message": "Invitation sent."}