from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.dependencies.auth import get_current_user
from app.dependencies.task_access import require_task_project_member
from app.dependencies.services import get_comment_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead, CommentUpdate
from app.services.comment_service import CommentService

router = APIRouter()


@router.get("/task/{task_id}", response_model=list[CommentRead])
async def list_comments(
    task_id: int,
    comment_service: CommentService = Depends(get_comment_service),
    _: User = Depends(require_task_project_member),
):
    return await comment_service.list_for_task(task_id)


@router.post("/task/{task_id}", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def create_comment(
    task_id: int,
    payload: CommentCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_task_project_member),
    comment_service: CommentService = Depends(get_comment_service),
):
    return await comment_service.create(task_id, current_user.id, payload.body, payload.parent_comment_id, background_tasks)


@router.patch("/{comment_id}", response_model=CommentRead)
async def update_comment(
    comment_id: int,
    payload: CommentUpdate,
    current_user: User = Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service),
):
    is_admin = current_user.role == UserRole.ADMIN
    return await comment_service.update(comment_id, current_user.id, is_admin, payload.body)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service),
):
    is_admin = current_user.role == UserRole.ADMIN
    await comment_service.delete(comment_id, current_user.id, is_admin)