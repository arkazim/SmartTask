from fastapi import APIRouter, Depends

from app.dependencies.pagination import PaginationParams, get_pagination_params
from app.dependencies.roles import RequireRole
from app.dependencies.services import get_audit_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.audit import AuditLogRead, PaginatedAuditLogs
from app.services.audit_service import AuditService

router = APIRouter()


@router.get("", response_model=PaginatedAuditLogs)
async def list_audit_logs(
    actor_user_id: int | None = None,
    target_type: str | None = None,
    pagination: PaginationParams = Depends(get_pagination_params),
    audit_service: AuditService = Depends(get_audit_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    items, total = await audit_service.list_logs(pagination.offset, pagination.page_size, actor_user_id, target_type)
    return PaginatedAuditLogs(total=total, page=pagination.page, page_size=pagination.page_size, items=items)