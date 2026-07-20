from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.utils.exceptions import ConflictError, NotFoundError

from datetime import datetime, timezone


class CategoryService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def list_all(self) -> list[Category]:
        result = await self._db.execute(select(Category).order_by(Category.name))
        return list(result.scalars().all())

    async def get_by_id(self, category_id: int) -> Category:
        result = await self._db.execute(select(Category).where(Category.id == category_id, Category.deleted_at.is_(None)))
        category = result.scalar_one_or_none()
        if not category:
            raise NotFoundError("Category not found")
        return category

    async def get_by_name(self, name: str) -> Category | None:
        result = await self._db.execute(select(Category).where(Category.name == name, Category.deleted_at.is_(None)))
        return result.scalar_one_or_none()

    async def create(self, name: str, description: str | None) -> Category:
        if await self.get_by_name(name):
            raise ConflictError("A category with this name already exists")

        category = Category(name=name, description=description)
        self._db.add(category)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(category)
        return category

    async def update(self, category_id: int, name: str | None, description: str | None) -> Category:
        category = await self.get_by_id(category_id)

        if name and name != category.name:
            if await self.get_by_name(name):
                raise ConflictError("A category with this name already exists")
            category.name = name
        if description is not None:
            category.description = description

        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(category)
        return category

    async def delete(self, category_id: int) -> None:
        category = await self.get_by_id(category_id)
        category.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()


    async def restore(self, category_id: int) -> Category:
        result = await self._db.execute(
            select(Category).where(Category.id == category_id, Category.deleted_at.is_not(None))
        )
        category = result.scalar_one_or_none()
        if not category:
            raise NotFoundError("No deleted category found with this id")

        active_conflict = await self.get_by_name(category.name)
        if active_conflict:
            raise ConflictError(
                f"Cannot restore — a category named '{category.name}' already exists."
            )

        category.deleted_at = None
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(category)
        return category