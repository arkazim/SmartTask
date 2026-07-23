from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tags import Tag
from app.utils.exceptions import ConflictError, NotFoundError

from datetime import datetime, timezone


class TagService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def list_all(self) -> list[Tag]:
        result = await self._db.execute(select(Tag).order_by(Tag.name))
        return list(result.scalars().all())

    async def get_by_id(self, tag_id: int) -> Tag:
        result = await self._db.execute(select(Tag).where(Tag.id == tag_id, Tag.deleted_at.is_(None)))
        tag = result.scalar_one_or_none()
        if not tag:
            raise NotFoundError("Tag not found")
        return tag
    
    # bulk method to get many tags in one query
    async def get_by_ids(self, tag_ids: list[int]) -> list[Tag]:
        if not tag_ids:
            return []

        unique_ids = list(set(tag_ids))
        result = await self._db.execute(
            select(Tag).where(Tag.id.in_(unique_ids), Tag.deleted_at.is_(None))
        )
        tags = list(result.scalars().all())

        found_ids = {tag.id for tag in tags}
        missing_ids = set(unique_ids) - found_ids
        if missing_ids:
            raise NotFoundError(f"Tag(s) not found: {sorted(missing_ids)}")

        return tags

    async def get_by_name(self, name: str) -> Tag | None:
        result = await self._db.execute(select(Tag).where(Tag.name == name, Tag.deleted_at.is_(None)))
        return result.scalar_one_or_none()

    async def create(self, name: str, color: str | None) -> Tag:
        if await self.get_by_name(name):
            raise ConflictError("A tag with this name already exists")

        tag = Tag(name=name, color=color)
        self._db.add(tag)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(tag)
        return tag

    async def update(self, tag_id: int, name: str | None, color: str | None) -> Tag:
        tag = await self.get_by_id(tag_id)

        if name and name != tag.name:
            if await self.get_by_name(name):
                raise ConflictError("A tag with this name already exists")
            tag.name = name
        if color is not None:
            tag.color = color

        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(tag)
        return tag

    async def delete(self, tag_id: int) -> None:
        tag = await self.get_by_id(tag_id)
        tag.deleted_at = datetime.now(timezone.utc)
        await self._db.commit()

    async def restore(self, tag_id: int) -> Tag:
        result = await self._db.execute(select(Tag).where(Tag.id == tag_id, Tag.deleted_at.is_not(None)))
        tag = result.scalar_one_or_none()
        if not tag:
            raise NotFoundError("No deleted tag found with this id")

        active_conflict = await self.get_by_name(tag.name)
        if active_conflict:
            raise ConflictError(
                f"Cannot restore — a tag named '{tag.name}' already exists. "
            )

        tag.deleted_at = None
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(tag)
        return tag