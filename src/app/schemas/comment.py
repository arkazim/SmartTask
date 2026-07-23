from datetime import datetime

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)
    parent_comment_id: int | None = None


class CommentUpdate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class CommentRead(BaseModel):
    id: int
    task_id: int
    user_id: int | None
    author_name: str | None
    parent_comment_id: int | None
    body: str
    edited_at: datetime | None
    created_at: datetime
    deleted_at: datetime | None

    model_config = {"from_attributes": True}