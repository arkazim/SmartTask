from fastapi import APIRouter, Depends, status

from app.dependencies.roles import RequireRole
from app.dependencies.services import get_tag_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.classification import TagCreate, TagRead, TagUpdate
from app.services.tag_service import TagService

router = APIRouter()


@router.get("", response_model=list[TagRead])
async def list_tags(
    tag_service: TagService = Depends(get_tag_service),
    _: User = Depends(RequireRole(UserRole.ADMIN, UserRole.MANAGER)),
):
    return await tag_service.list_all()


@router.post("", response_model=TagRead, status_code=status.HTTP_201_CREATED)
async def create_tag(
    payload: TagCreate,
    tag_service: TagService = Depends(get_tag_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await tag_service.create(payload.name, payload.color)


@router.patch("/{tag_id}", response_model=TagRead)
async def update_tag(
    tag_id: int,
    payload: TagUpdate,
    tag_service: TagService = Depends(get_tag_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await tag_service.update(tag_id, payload.name, payload.color)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: int,
    tag_service: TagService = Depends(get_tag_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    await tag_service.delete(tag_id)

@router.post("/{tag_id}/restore", response_model=TagRead)
async def restore_tag(
    tag_id: int,
    tag_service: TagService = Depends(get_tag_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await tag_service.restore(tag_id)