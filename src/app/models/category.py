from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import Base
from app.models.mixins import TimestampMixin, SoftDeleteMixin
from app.models.project import Project


class Category(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    projects: Mapped[list["Project"]] = relationship(
        back_populates="category"
    )