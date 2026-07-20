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