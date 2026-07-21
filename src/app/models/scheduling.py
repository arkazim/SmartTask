from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import Base
from app.models.enums import ReminderChannel, RecurrenceEndCondition, RecurrenceFrequency


class RecurringTaskRule(Base):
    __tablename__ = "recurring_task_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    frequency: Mapped[RecurrenceFrequency] = mapped_column(SAEnum(RecurrenceFrequency, name="recurrence_frequency"), nullable=False)
    interval: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_condition: Mapped[RecurrenceEndCondition] = mapped_column(
        SAEnum(RecurrenceEndCondition, name="recurrence_end_condition"), default=RecurrenceEndCondition.NEVER, nullable=False
    )
    occurrences_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_occurrences: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class TaskReminder(Base):
    __tablename__ = "task_reminders"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    remind_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    channel: Mapped[ReminderChannel] = mapped_column(SAEnum(ReminderChannel, name="reminder_channel"), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)