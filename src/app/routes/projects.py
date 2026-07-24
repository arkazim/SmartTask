from fastapi import APIRouter, Depends, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.pagination import PaginationParams, get_pagination_params
from app.dependencies.roles import RequireRole, RequireProjectRole, RequireProjectMember
from app.dependencies.services import get_project_service
from app.models.enums import UserRole, ProjectMemberRole
from app.models.user import User
from app.schemas.project import AddMemberRequest, ProjectCreate, ProjectMemberRead, ProjectRead, ProjectUpdate, UpdateMemberRoleRequest, ProjectMemberReadWithExternal
from app.services.project_service import ProjectService
from app.schemas.user import UserRead
from app.services.user_service import UserService
from app.dependencies.services import get_user_service
from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db

router = APIRouter()


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    pagination: PaginationParams = Depends(get_pagination_params),
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(get_current_user),
):
    projects, _total = await project_service.list_all(current_user, pagination.offset, pagination.page_size)
    return projects


@router.get("/archived", response_model=list[ProjectRead])
async def list_projects(
    pagination: PaginationParams = Depends(get_pagination_params),
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(get_current_user),
):
    projects, _total = await project_service.list_all_archived(current_user, pagination.offset, pagination.page_size)
    return projects


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: int,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await project_service.get_by_id(project_id)

    await RequireProjectMember().check(
        project_id,
        current_user,
        db,
    )

    return project


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await project_service.create(
        name=payload.name,
        description=payload.description,
        category_id=payload.category_id,
        tag_ids=payload.tag_ids,
        owner_id=current_user.id,
        visibility=payload.visibility,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    return await project_service.update(
        project_id,
        payload.name,
        payload.description,
        payload.category_id,
        payload.tag_ids,
        payload.visibility,
        payload.start_date,
        payload.end_date,
        updated_by=current_user.id
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    await project_service.soft_delete(project_id, current_user.id)


@router.post("/{project_id}/restore", response_model=ProjectRead)
async def restore_project(
    project_id: int,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await project_service.restore(project_id, current_user.id)


@router.post("/{project_id}/archive", response_model=ProjectRead)
async def archive_project(
    project_id: int,
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
    project_service: ProjectService = Depends(get_project_service),
):
    return await project_service.archive(project_id, current_user.id)


@router.post("/{project_id}/unarchive", response_model=ProjectRead)
async def unarchive_project(
    project_id: int,
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
    project_service: ProjectService = Depends(get_project_service),
):
    return await project_service.unarchive(project_id, current_user.id)


@router.get("/{project_id}/members", response_model=list[ProjectMemberReadWithExternal])
async def list_members(
    project_id: int,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await RequireProjectMember().check(
        project_id,
        current_user,
        db,
    )
    return await project_service.list_members(project_id)


@router.post("/{project_id}/members", response_model=ProjectMemberRead, status_code=status.HTTP_201_CREATED)
async def add_member(
    project_id: int,
    payload: AddMemberRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
    project_service: ProjectService = Depends(get_project_service),
):
    return await project_service.add_member(project_id, payload.user_id, payload.project_role, current_user.id, background_tasks)


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    project_id: int,
    user_id: int,
    project_service: ProjectService = Depends(get_project_service),
    _: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    await project_service.remove_member(project_id, user_id)


@router.patch("/{project_id}/members/{user_id}", response_model=ProjectMemberRead)
async def update_member_role(
    project_id: int,
    user_id: int,
    payload: UpdateMemberRoleRequest,
    project_service: ProjectService = Depends(get_project_service),
    current_user: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    return await project_service.update_member_role(project_id, user_id, payload.project_role, current_user.id)

@router.post("/{project_id}/members/{user_id}/restore", response_model=ProjectMemberRead)
async def restore_member(
    project_id: int,
    user_id: int,
    project_service: ProjectService = Depends(get_project_service),
    _: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    return await project_service.restore_member(project_id, user_id)


@router.get("/{project_id}/members/search", response_model=list[UserRead])
async def search_available_members(
    project_id: int,
    q: str,
    user_service: UserService = Depends(get_user_service),
    _: User = Depends(RequireProjectRole(ProjectMemberRole.OWNER, ProjectMemberRole.ADMIN)),
):
    return await user_service.search_available_for_project(project_id, q)