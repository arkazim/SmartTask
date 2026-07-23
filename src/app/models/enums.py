import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"


class UserStatus(str, enum.Enum):
    ACTIVE = "active"
    DEACTIVATED = "deactivated"

class OTPPurpose(str, enum.Enum):
    EMAIL_VERIFICATION = "email_verification"
    LOGIN = "login"
    PASSWORD_RESET = "password_reset"

class ProfileVisibility(str, enum.Enum):
    MEMBER = "member"
    MANAGER = "manager"  
    ADMIN = "admin"      


class ProjectStatus(str, enum.Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    ARCHIVED = "archived"


class ProjectVisibility(str, enum.Enum):
    PRIVATE = "private"
    TEAM = "team"
    INVITE_ONLY = "invite_only"


class ProjectMemberRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    COLLABORATOR = "collaborator"
    VIEWER = "viewer"


class TaskStatus(str, enum.Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    BLOCKED = "blocked"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskAssigneeRole(str, enum.Enum):
    OWNER = "owner"
    COLLABORATOR = "collaborator"


class RecurrenceFrequency(str, enum.Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class RecurrenceEndCondition(str, enum.Enum):
    NEVER = "never"
    AFTER_N = "after_n"
    ON_DATE = "on_date"


class ReminderChannel(str, enum.Enum):
    EMAIL = "email"
    IN_APP = "in_app"
    BOTH = "both"