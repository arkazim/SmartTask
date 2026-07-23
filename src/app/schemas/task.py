from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import TaskAssigneeRole, TaskPriority, TaskStatus


class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(None, max_length=2000)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=200)
    description: str | None = Field(None, max_length=2000)
    priority: TaskPriority | None = None
    due_date: date | None = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskRead(BaseModel):
    id: int
    project_id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    created_by: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AssignTaskRequest(BaseModel):
    user_id: int
    task_role: TaskAssigneeRole


class TaskAssigneeRead(BaseModel):
    id: int
    user_id: int
    user_name: str | None
    task_role: TaskAssigneeRole
    assigned_at: datetime

    model_config = {"from_attributes": True}


class UpdateAssigneeRoleRequest(BaseModel):
    task_role: TaskAssigneeRole


class TaskHistoryRead(BaseModel):
    id: int
    changed_by: int | None
    field_changed: str
    user_name: str | None
    old_value: str | None
    new_value: str | None
    changed_at: datetime

    model_config = {"from_attributes": True}

class AddDependencyRequest(BaseModel):
    depends_on_task_id: int


class TaskDependencyRead(BaseModel):
    id: int
    depends_on_task_id: int
    created_at: datetime

    model_config = {"from_attributes": True}