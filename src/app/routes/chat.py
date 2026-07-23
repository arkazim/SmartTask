from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.db import AsyncSessionLocal
from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db
from app.dependencies.roles import RequireProjectMember
from app.dependencies.services import get_chat_service
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.chat import ChatMessageCreate, ChatMessageRead, ChatMessageUpdate
from app.services.chat_service import ChatService
from app.utils.websocket_auth import authenticate_websocket
from app.utils.websocket_connection_manager import connection_manager

router = APIRouter()


@router.get("/project/{project_id}", response_model=list[ChatMessageRead])
async def list_messages(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    chat_service: ChatService = Depends(get_chat_service),
):
    await RequireProjectMember().check(project_id, current_user, db)
    return await chat_service.list_for_project(project_id)


@router.patch("/{message_id}", response_model=ChatMessageRead)
async def update_message(
    message_id: int,
    payload: ChatMessageUpdate,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    is_admin = current_user.role == UserRole.ADMIN
    message = await chat_service.update(message_id, current_user.id, is_admin, payload.body)

    await connection_manager.broadcast(
        message.project_id, {"event": "message.updated", "data": ChatMessageRead.model_validate(message).model_dump(mode="json")}
    )
    return message


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    is_admin = current_user.role == UserRole.ADMIN
    message = await chat_service.get_by_id(message_id)
    project_id = message.project_id

    await chat_service.delete(message_id, current_user.id, is_admin)
    await connection_manager.broadcast(project_id, {"event": "message.deleted", "data": {"id": message_id}})


@router.websocket("/ws/{project_id}")
async def chat_websocket(websocket: WebSocket, project_id: int, token: str):
    user = await authenticate_websocket(websocket, token)
    if not user:
        await websocket.close(code=4001)
        return

    async with AsyncSessionLocal() as db:
        try:
            await RequireProjectMember().check(project_id, user, db)
        except Exception:
            await websocket.close(code=4003)
            return

    await connection_manager.connect(project_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            body = data.get("body", "").strip()
            if not body:
                continue

            async with AsyncSessionLocal() as db:
                chat_service = ChatService(db)
                message = await chat_service.create(project_id, user.id, body)
                message.author_name = user.name

            await connection_manager.broadcast(
                project_id,
                {"event": "message.created", "data": ChatMessageRead.model_validate(message).model_dump(mode="json")},
            )
    except WebSocketDisconnect:
        connection_manager.disconnect(project_id, websocket)