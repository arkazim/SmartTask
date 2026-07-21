from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.services import get_recurring_task_service, get_reminder_service
from app.dependencies.task_access import require_task_project_manager
from app.models.user import User
from app.schemas.scheduling import ReminderCreate, ReminderRead, RecurringRuleCreate, RecurringRuleRead
from app.services.recurring_task_service import RecurringTaskService
from app.services.reminder_service import ReminderService
from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db
from app.dependencies.roles import RequireProjectMember
from app.dependencies.task_access import get_task

router = APIRouter()


@router.post("/recurring-rules", response_model=RecurringRuleRead, status_code=status.HTTP_201_CREATED)
async def create_recurring_rule(
    payload: RecurringRuleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: RecurringTaskService = Depends(get_recurring_task_service),
):
    task = await get_task(payload.source_task_id, db)
    await RequireProjectMember(require_manager=True).check(task.project_id, current_user, db)

    return await service.create_rule(
        payload.source_task_id, payload.frequency, payload.interval, payload.next_run_at,
        payload.end_condition, payload.max_occurrences, payload.end_date,
    )


@router.delete("/recurring-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_recurring_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: RecurringTaskService = Depends(get_recurring_task_service),
):
    rule = await service.get_rule(rule_id)
    task = await get_task(rule.source_task_id, db)
    await RequireProjectMember(require_manager=True).check(task.project_id, current_user, db)

    await service.deactivate_rule(rule_id)


@router.post("/reminders", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ReminderService = Depends(get_reminder_service),
):
    task = await get_task(payload.task_id, db)
    await RequireProjectMember(require_manager=True).check(task.project_id, current_user, db)

    return await service.create_reminder(payload.task_id, payload.user_id, payload.remind_at, payload.channel)


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    service: ReminderService = Depends(get_reminder_service),
):
    reminder = await service.get_reminder(reminder_id)
    task = await get_task(reminder.task_id, db)
    await RequireProjectMember(require_manager=True).check(task.project_id, current_user, db)

    await service.delete_reminder(reminder_id)