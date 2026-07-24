from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import ProjectMemberRole, ProjectStatus, ProjectVisibility
from app.schemas.classification import CategoryRead, TagRead


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = Field(None, max_length=1000)
    category_id: int | None = None
    tag_ids: list[int] = []
    visibility: ProjectVisibility = ProjectVisibility.TEAM
    start_date: date | None = None
    end_date: date | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=150)
    description: str | None = Field(None, max_length=1000)
    category_id: int | None = None
    tag_ids: list[int] | None = None
    visibility: ProjectVisibility | None = None
    start_date: date | None = None
    end_date: date | None = None


class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    category: CategoryRead | None
    tags: list[TagRead]
    owner_id: int
    status: ProjectStatus
    visibility: ProjectVisibility
    start_date: date | None
    end_date: date | None
    archived_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AddMemberRequest(BaseModel):
    user_id: int
    project_role: ProjectMemberRole


class ProjectMemberRead(BaseModel):
    id: int
    user_id: int
    user_name: str | None
    project_role: ProjectMemberRole
    joined_at: datetime
    deleted_at: datetime | None
    is_active: bool

    model_config = {"from_attributes": True}

class ProjectMemberReadWithExternal(BaseModel):
    id: int
    user_id: int
    user_name: str | None
    project_role: ProjectMemberRole
    is_external: bool | None
    joined_at: datetime
    deleted_at: datetime | None
    is_active: bool

    model_config = {"from_attributes": True}


class UpdateMemberRoleRequest(BaseModel):
    project_role: ProjectMemberRole

    @field_validator("project_role")
    @classmethod
    def disallow_owner(cls, value: ProjectMemberRole) -> ProjectMemberRole:
        if value == ProjectMemberRole.OWNER:
            raise ValueError("There can be only one project owner")
        return value