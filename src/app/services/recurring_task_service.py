from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import RecurrenceEndCondition, RecurrenceFrequency
from app.models.scheduling import RecurringTaskRule
from app.models.task import Task
from app.utils.exceptions import NotFoundError


class RecurringTaskService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def get_rule(self, rule_id: int) -> RecurringTaskRule:
        result = await self._db.execute(select(RecurringTaskRule).where(RecurringTaskRule.id == rule_id))
        rule = result.scalar_one_or_none()
        if not rule:
            raise NotFoundError("Recurring rule not found")
        return rule

    async def create_rule(self, source_task_id: int, frequency, interval: int, next_run_at, end_condition, max_occurrences, end_date) -> RecurringTaskRule:
        result = await self._db.execute(select(Task).where(Task.id == source_task_id, Task.deleted_at.is_(None)))
        if not result.scalar_one_or_none():
            raise NotFoundError("Source task not found")

        rule = RecurringTaskRule(
            source_task_id=source_task_id, frequency=frequency, interval=interval, next_run_at=next_run_at,
            end_condition=end_condition, max_occurrences=max_occurrences, end_date=end_date,
        )
        self._db.add(rule)
        await self._db.commit()
        await self._db.refresh(rule)
        return rule

    async def deactivate_rule(self, rule_id: int) -> None:
        rule = await self.get_rule(rule_id)
        rule.is_active = False
        await self._db.commit()

    def _compute_next_run(self, current: datetime, frequency: RecurrenceFrequency, interval: int) -> datetime:
        if frequency == RecurrenceFrequency.DAILY:
            return current + timedelta(days=interval)
        if frequency == RecurrenceFrequency.WEEKLY:
            return current + timedelta(weeks=interval)
        # MONTHLY — naive 30-day approximation; swap for dateutil.relativedelta if exact calendar months matter
        return current + timedelta(days=30 * interval)

    async def get_due_rules(self) -> list[RecurringTaskRule]:
        now = datetime.now(timezone.utc)
        result = await self._db.execute(
            select(RecurringTaskRule).where(RecurringTaskRule.is_active.is_(True), RecurringTaskRule.next_run_at <= now)
        )
        return list(result.scalars().all())

    async def process_rule(self, rule: RecurringTaskRule) -> Task | None:
        """
        Spawns a new Task from the rule's source task, advances next_run_at,
        and deactivates the rule if its end_condition has been reached.
        """
        result = await self._db.execute(select(Task).where(Task.id == rule.source_task_id))
        source_task = result.scalar_one_or_none()
        if not source_task:
            rule.is_active = False
            await self._db.commit()
            return None

        new_task = Task(
            project_id=source_task.project_id, title=source_task.title, description=source_task.description,
            priority=source_task.priority, created_by=source_task.created_by,
        )
        self._db.add(new_task)

        rule.occurrences_count += 1
        rule.next_run_at = self._compute_next_run(rule.next_run_at, rule.frequency, rule.interval)

        if rule.end_condition == RecurrenceEndCondition.AFTER_N and rule.max_occurrences is not None:
            if rule.occurrences_count >= rule.max_occurrences:
                rule.is_active = False
        elif rule.end_condition == RecurrenceEndCondition.ON_DATE and rule.end_date is not None:
            if rule.next_run_at.date() > rule.end_date:
                rule.is_active = False

        await self._db.commit()
        await self._db.refresh(new_task)
        return new_task