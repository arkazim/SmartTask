import jwt
from fastapi import WebSocket

from app.config.db import AsyncSessionLocal
from app.models.user import User
from app.services.user_service import UserService
from app.utils.jwt_handler import jwt_handler


async def authenticate_websocket(websocket: WebSocket, token: str) -> User | None:
    try:
        payload = jwt_handler.decode_token(token)
    except jwt.PyJWTError:
        return None

    if payload.get("type") != "access":
        return None

    user_id = payload.get("sub")
    if user_id is None:
        return None

    async with AsyncSessionLocal() as db:
        user = await UserService(db).get_by_id(int(user_id))
        return user