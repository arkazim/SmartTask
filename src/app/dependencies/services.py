from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.db import get_db
from app.services.auth_service import AuthService
from app.services.profile_service import ProfileService
from app.services.admin_user_service import AdminUserService    
from app.services.tag_service import TagService
from app.services.category_service import CategoryService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.notification_service import NotificationService
from app.services.recurring_task_service import RecurringTaskService
from app.services.user_service import UserService
from app.services.reminder_service import ReminderService
from app.services.external_collaborator_service import ExternalCollaboratorService
from app.services.comment_service import CommentService
from app.services.chat_service import ChatService
from app.services.auth_service import AuditService

# here we keep all the services with their dependencies, so we can import them from a single place
def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_profile_service(db: AsyncSession = Depends(get_db)) -> ProfileService:
    return ProfileService(db)


def get_admin_user_service(db: AsyncSession = Depends(get_db)) -> AdminUserService:
    return AdminUserService(db)


def get_category_service(db: AsyncSession = Depends(get_db)) -> CategoryService:
    return CategoryService(db)


def get_tag_service(db: AsyncSession = Depends(get_db)) -> TagService:
    return TagService(db)


def get_project_service(db: AsyncSession = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def get_task_service(db: AsyncSession = Depends(get_db)) -> TaskService:
    return TaskService(db)


def get_notification_service(db: AsyncSession = Depends(get_db)) -> NotificationService:
    return NotificationService(db)


def get_recurring_task_service(db: AsyncSession = Depends(get_db)) -> RecurringTaskService:
    return RecurringTaskService(db)


def get_reminder_service(db: AsyncSession = Depends(get_db)) -> ReminderService:
    return ReminderService(db)

def get_external_collaborator_service(db: AsyncSession = Depends(get_db)) -> ExternalCollaboratorService:
    return ExternalCollaboratorService(db)

def get_comment_service(db: AsyncSession = Depends(get_db)) -> CommentService:
    return CommentService(db)

def get_chat_service(db: AsyncSession = Depends(get_db)) -> ChatService:
    return ChatService(db)


def get_audit_service(db: AsyncSession = Depends(get_db)) -> AuditService:
    return AuditService(db)


def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(db)