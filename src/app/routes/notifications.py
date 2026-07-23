from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_user
from app.dependencies.pagination import PaginationParams, get_pagination_params
from app.dependencies.services import get_notification_service
from app.models.user import User
from app.schemas.notification import PaginatedNotifications, NotificationRead
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("", response_model=PaginatedNotifications)
async def list_notifications(
    unread_only: bool = False,
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    notification_service: NotificationService = Depends(get_notification_service),
):
    items, total, unread_count = await notification_service.list_for_user(
        current_user.id, pagination.offset, pagination.page_size, unread_only
    )
    return PaginatedNotifications(
        total=total, unread_count=unread_count, page=pagination.page, page_size=pagination.page_size, items=items
    )


@router.patch("/{notification_id}/read", response_model=NotificationRead)
async def mark_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    notification_service: NotificationService = Depends(get_notification_service),
):
    return await notification_service.mark_read(notification_id, current_user.id)


@router.patch("/{notification_id}/unread", response_model=NotificationRead)
async def mark_unread(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    notification_service: NotificationService = Depends(get_notification_service),
):
    return await notification_service.mark_unread(notification_id, current_user.id)


@router.post("/mark-all-read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    notification_service: NotificationService = Depends(get_notification_service),
):
    await notification_service.mark_all_read(current_user.id)