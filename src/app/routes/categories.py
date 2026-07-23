from fastapi import APIRouter, Depends, status

from app.dependencies.roles import RequireRole
from app.dependencies.services import get_category_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.classification import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.category_service import CategoryService

router = APIRouter()


@router.get("", response_model=list[CategoryRead])
async def list_categories(
    category_service: CategoryService = Depends(get_category_service),
    _: User = Depends(RequireRole(UserRole.ADMIN, UserRole.MANAGER)),
):
    return await category_service.list_all()


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: CategoryCreate,
    category_service: CategoryService = Depends(get_category_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await category_service.create(payload.name, payload.description)


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: int,
    payload: CategoryUpdate,
    category_service: CategoryService = Depends(get_category_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await category_service.update(category_id, payload.name, payload.description)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    category_service: CategoryService = Depends(get_category_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    await category_service.delete(category_id)

@router.post("/{category_id}/restore", response_model=CategoryRead)
async def restore_category(
    category_id: int,
    category_service: CategoryService = Depends(get_category_service),
    _: User = Depends(RequireRole(UserRole.ADMIN)),
):
    return await category_service.restore(category_id)