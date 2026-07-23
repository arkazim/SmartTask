from fastapi import APIRouter, Depends, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.db import get_db
from app.dependencies.roles import RequireRole, RequireProjectMember
from app.dependencies.services import get_task_service
from app.dependencies.task_access import require_task_project_member, require_task_project_manager, require_task_status_permission
from app.models.enums import UserRole, TaskStatus
from app.models.user import User
from app.schemas.task import AssignTaskRequest, TaskAssigneeRead, TaskCreate, TaskRead, TaskUpdate, UpdateAssigneeRoleRequest
from app.services.task_service import TaskService
from app.schemas.task import TaskHistoryRead, AddDependencyRequest, TaskDependencyRead
from app.schemas.user import UserRead
from app.dependencies.auth import get_current_user

router = APIRouter()


@router.get("/project/{project_id}", response_model=list[TaskRead])
async def list_tasks(
    project_id: int,
    task_service: TaskService = Depends(get_task_service),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await RequireProjectMember().check(
        project_id,
        current_user,
        db,
    )
    
    return await task_service.list_by_project(project_id)


# any project member can view the task in the project
@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_member),
):
    return await task_service.get_by_id(task_id)

# only admin or a manager of that project can create a task
@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(RequireRole(UserRole.ADMIN, UserRole.MANAGER)),
    db: AsyncSession = Depends(get_db),
    task_service: TaskService = Depends(get_task_service),
):
    await RequireProjectMember(require_manager=True).check(
        payload.project_id,
        current_user,
        db,
    )
    return await task_service.create(
        payload.project_id, payload.title, payload.description, payload.priority, payload.due_date, current_user.id
    )

# only admin or a manager of that project can update a task
@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    task_service: TaskService = Depends(get_task_service),
    current_user: User = Depends(require_task_project_manager)
):
    return await task_service.update(task_id, payload.title, payload.description, payload.priority, payload.due_date, current_user.id)

# only an admin or a manager of that project or an owner of that task can update status of a task
@router.patch("/{task_id}/status", response_model=TaskRead)
async def update_task_status(
    task_id: int,
    status: TaskStatus,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_task_status_permission),
    task_service: TaskService = Depends(get_task_service),
):
    return await task_service.update_status(task_id, status, current_user.id, background_tasks)

# only admin or a manager of that project can delete a task
@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: User = Depends(require_task_project_manager),
    task_service: TaskService = Depends(get_task_service),
):
    await task_service.soft_delete(task_id, current_user.id)

# only admin or manager of that project can restore that task
@router.post("/{task_id}/restore", response_model=TaskRead)
async def restore_task(
    task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_manager),
):
    return await task_service.restore(task_id)

# only admin or manager of that project or a member can list assignees on a task
@router.get("/{task_id}/assignees", response_model=list[TaskAssigneeRead])
async def list_assignees(
    task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_member),
):
    return await task_service.list_assignees(task_id)

# only admin or manager of that project can assign someone on a task
@router.post("/{task_id}/assignees", response_model=TaskAssigneeRead, status_code=status.HTTP_201_CREATED)
async def assign_user(
    task_id: int,
    payload: AssignTaskRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_task_project_manager),
    task_service: TaskService = Depends(get_task_service),
):
    return await task_service.assign_user(task_id, payload.user_id, payload.task_role, current_user.id, background_tasks)

# only admin or manager of that project can delete a task assignee
@router.delete("/{task_id}/assignees/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unassign_user(
    task_id: int,
    user_id: int,
    task_service: TaskService = Depends(get_task_service),
    current_user: User = Depends(require_task_project_manager),
):
    await task_service.unassign_user(task_id, user_id, current_user.id)

# only admin or manager of that project can edit a task assignee
@router.patch("/{task_id}/assignees/{user_id}", response_model=TaskAssigneeRead)
async def update_assignee_role(
    task_id: int,
    user_id: int,
    background_tasks: BackgroundTasks,
    payload: UpdateAssigneeRoleRequest,
    task_service: TaskService = Depends(get_task_service),
    current_user: User = Depends(require_task_project_manager),
):
    return await task_service.update_assignee_role(task_id, user_id, payload.task_role, current_user.id, background_tasks)


@router.get("/{task_id}/history", response_model=list[TaskHistoryRead])
async def get_task_history(
    task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_member),
):
    return await task_service.list_history(task_id)


@router.get("/{task_id}/dependencies", response_model=list[TaskDependencyRead])
async def list_dependencies(
    task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_member),
):
    return await task_service.list_dependencies(task_id)


@router.post("/{task_id}/dependencies", response_model=TaskDependencyRead, status_code=status.HTTP_201_CREATED)
async def add_dependency(
    task_id: int,
    payload: AddDependencyRequest,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_manager),
):
    return await task_service.add_dependency(task_id, payload.depends_on_task_id)


@router.delete("/{task_id}/dependencies/{depends_on_task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_dependency(
    task_id: int,
    depends_on_task_id: int,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_manager),
):
    await task_service.remove_dependency(task_id, depends_on_task_id)


@router.get("/{task_id}/available-users", response_model=list[UserRead])
async def search_available_users(
    task_id: int,
    query: str,
    task_service: TaskService = Depends(get_task_service),
    _: User = Depends(require_task_project_manager),
):
    return await task_service.search_available_for_task(task_id, query)