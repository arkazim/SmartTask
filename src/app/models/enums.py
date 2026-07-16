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