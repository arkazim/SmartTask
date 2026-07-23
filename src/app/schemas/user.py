from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import UserRole, UserStatus, ProfileVisibility

ALLOWED_EMAIL_DOMAIN = "@wamolabs.com"

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        if not value.lower().endswith(ALLOWED_EMAIL_DOMAIN):
            raise ValueError(f"Only {ALLOWED_EMAIL_DOMAIN} email addresses are allowed")
        return value

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not any(char.isupper() for char in value):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(char.islower() for char in value):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain at least one digit")
        return value


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: UserRole
    status: UserStatus
    is_email_verified: bool
    created_at: datetime
    is_external: bool
    last_login_at: datetime | None
    profile_visibility: ProfileVisibility
    deleted_at: datetime | None

    model_config = {"from_attributes": True}


class UpdateNameRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)


class UpdateEmailRequest(BaseModel):
    new_email: EmailStr
    password: str

    @field_validator("new_email")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        if not value.lower().endswith(ALLOWED_EMAIL_DOMAIN):
            raise ValueError(f"Only {ALLOWED_EMAIL_DOMAIN} email addresses are allowed")
        return value

class UpdateRoleRequest(BaseModel):
    role: UserRole


class UpdateStatusRequest(BaseModel):
    status: UserStatus


class PaginatedUsers(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[UserRead]


class BootstrapAdminRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

class UpdatePrivacyRequest(BaseModel):
    profile_visibility: ProfileVisibility

class InviteExternalUserRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr  # deliberately no domain validator here
    project_id: int