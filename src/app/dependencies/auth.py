import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.db import get_db
from app.models.enums import UserStatus
from app.models.user import User
from app.services.user_service import UserService
from app.utils.exceptions import AuthenticationError
from app.utils.jwt_handler import JWTHandler, jwt_handler

security_scheme = HTTPBearer()


class CurrentUserAuthenticator:
    
    def __init__(self, db: AsyncSession, jwt_handler_: JWTHandler = jwt_handler):
        self._user_service = UserService(db)
        self._jwt_handler = jwt_handler_

    async def authenticate(self, token: str) -> User:
        try:
            payload = self._jwt_handler.decode_token(token)
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Access token has expired")
        except jwt.PyJWTError:
            raise AuthenticationError("Invalid access token")

        if payload.get("type") != "access":
            raise AuthenticationError("Invalid token type")

        user_id = payload.get("sub")
        if user_id is None:
            raise AuthenticationError("Invalid token payload")

        user = await self._user_service.get_by_id(int(user_id))
        if not user:
            raise AuthenticationError("User not found")
        if user.status == UserStatus.DEACTIVATED:
            raise AuthenticationError("This account has been deactivated")

        return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    authenticator = CurrentUserAuthenticator(db)
    return await authenticator.authenticate(credentials.credentials)