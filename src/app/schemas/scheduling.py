from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import ReminderChannel, RecurrenceEndCondition, RecurrenceFrequency


class RecurringRuleCreate(BaseModel):
    source_task_id: int
    frequency: RecurrenceFrequency
    interval: int = 1
    next_run_at: datetime
    end_condition: RecurrenceEndCondition = RecurrenceEndCondition.NEVER
    max_occurrences: int | None = None
    end_date: date | None = None


class RecurringRuleRead(BaseModel):
    id: int
    source_task_id: int
    frequency: RecurrenceFrequency
    interval: int
    next_run_at: datetime
    end_condition: RecurrenceEndCondition
    occurrences_count: int
    max_occurrences: int | None
    end_date: date | None
    is_active: bool

    model_config = {"from_attributes": True}


class ReminderCreate(BaseModel):
    task_id: int
    user_id: int
    remind_at: datetime
    channel: ReminderChannel


class ReminderRead(BaseModel):
    id: int
    task_id: int
    user_id: int
    remind_at: datetime
    channel: ReminderChannel
    sent_at: datetime | None

    model_config = {"from_attributes": True}