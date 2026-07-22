from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessageCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class ChatMessageUpdate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class ChatMessageRead(BaseModel):
    id: int
    project_id: int
    user_id: int | None
    author_name: str | None
    body: str
    created_at: datetime
    edited_at: datetime | None

    model_config = {"from_attributes": True}


class ChatWebSocketEvent(BaseModel):
    event: str  # "message.created" | "message.updated" | "message.deleted"
    data: dict