from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import Base
from app.models.mixins import TimestampMixin, SoftDeleteMixin

from datetime import datetime


class Tag(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)