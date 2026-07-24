from fastapi import APIRouter, Depends, BackgroundTasks
from fastapi import status as http_status

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_auth_service, get_profile_service
from app.models.user import User
from app.schemas.auth import ForgotPasswordRequest, MessageResponse, ResetPasswordRequest
from app.schemas.user import UpdateEmailRequest, UpdateNameRequest, UserRead, UpdatePrivacyRequest
from app.services.profile_service import ProfileService
from app.dependencies.pagination import get_pagination_params, PaginationParams
from app.schemas.user import PaginatedUsers, UpdateRoleRequest, UpdateStatusRequest
from app.dependencies.services import get_admin_user_service
from app.dependencies.roles import RequireRole
from app.services.admin_user_service import AdminUserService
from app.models.enums import UserRole, UserStatus, ProfileVisibility

router = APIRouter()


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me/name", response_model=UserRead)
async def update_name(
    payload: UpdateNameRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    return await profile_service.change_name(current_user, payload.name)


@router.patch("/me/email", response_model=MessageResponse)
async def update_email(
    payload: UpdateEmailRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    await profile_service.change_email(current_user, payload.new_email, payload.password)
    return MessageResponse(message="Email updated. Please verify your new email using the OTP sent.")


@router.patch("/me/privacy", response_model=UserRead)
async def update_privacy(
    profile_visibility: ProfileVisibility,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    return await profile_service.change_privacy(current_user, profile_visibility)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest, background_tasks: BackgroundTasks, profile_service: ProfileService = Depends(get_profile_service)):
    await profile_service.forgot_password(payload.email, background_tasks)
    return MessageResponse(message="If an account with that email exists, a reset code has been sent.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest, profile_service: ProfileService = Depends(get_profile_service)):
    await profile_service.reset_password(payload.email, payload.code, payload.new_password)
    return MessageResponse(message="Password reset successfully. Please log in with your new password.")


@router.get("", response_model=PaginatedUsers)
async def list_users(
    role: UserRole | None = None,
    status: UserStatus | None = None,
    include_deleted: bool = False,
    pagination: PaginationParams = Depends(get_pagination_params),
    admin_service: AdminUserService = Depends(get_admin_user_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    users, total = await admin_service.list_users(pagination.offset, pagination.page_size, role, status, include_deleted)
    return PaginatedUsers(total=total, page=pagination.page, page_size=pagination.page_size, items=users)

@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: int,
    admin_service: AdminUserService = Depends(get_admin_user_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await admin_service.get_user(user_id)


@router.patch("/{user_id}/role", response_model=UserRead)
async def update_user_role(
    user_id: int,
    payload: UpdateRoleRequest,
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
    admin_service: AdminUserService = Depends(get_admin_user_service),
):
    return await admin_service.change_role(current_user, user_id, payload.role)

@router.patch("/{user_id}/status", response_model=UserRead)
async def update_user_status(
    user_id: int,
    status: UserStatus | None = None,
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
    admin_service: AdminUserService = Depends(get_admin_user_service),
):
    return await admin_service.change_status(current_user, user_id, status)

@router.delete("/{user_id}", status_code=http_status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
    admin_service: AdminUserService = Depends(get_admin_user_service),
):
    await admin_service.deactivate_and_delete(current_user, user_id)


@router.post("/{user_id}/restore", response_model=UserRead)
async def restore_user(
    user_id: int,
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
    admin_service: AdminUserService = Depends(get_admin_user_service),
):
    return await admin_service.restore_user(current_user, user_id)



# for creating an admin user for the first time

# from app.schemas.user import BootstrapAdminRequest


# @router.post("/bootstrap-admin", response_model=UserRead, status_code=http_status.HTTP_201_CREATED)
# async def bootstrap_admin(
#     payload: BootstrapAdminRequest,
#     admin_service: AdminUserService = Depends(get_admin_user_service),
# ):
#     return await admin_service.bootstrap_admin(payload.name, payload.email, payload.password)
