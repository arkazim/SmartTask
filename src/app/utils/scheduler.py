from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config.db import AsyncSessionLocal
from app.services.recurring_task_service import RecurringTaskService
from app.services.reminder_service import ReminderService
from app.scripts.backup_db import run_backup

scheduler = AsyncIOScheduler()


async def process_recurring_tasks():
    async with AsyncSessionLocal() as db:
        service = RecurringTaskService(db)
        for rule in await service.get_due_rules():
            await service.process_rule(rule)


async def process_due_reminders():
    async with AsyncSessionLocal() as db:
        service = ReminderService(db)
        for reminder in await service.get_due_reminders():
            await service.send_reminder(reminder)


def start_scheduler():
    scheduler.add_job(process_recurring_tasks, "interval", minutes=5, id="process_recurring_tasks")
    scheduler.add_job(process_due_reminders, "interval", minutes=1, id="process_due_reminders")
    scheduler.add_job(run_backup, "cron", hour=2, minute=0, id="daily_db_backup")
    scheduler.start()
