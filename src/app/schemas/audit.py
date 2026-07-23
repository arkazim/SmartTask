from datetime import datetime

from pydantic import BaseModel


class AuditLogRead(BaseModel):
    id: int
    actor_user_id: int |None
    actor_name: str | None      # NEW

    action: str

    target_type: str
    target_id: int
    target_name: str | None     # NEW

    metadata_: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PaginatedAuditLogs(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[AuditLogRead]