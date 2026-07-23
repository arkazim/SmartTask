from datetime import datetime, timedelta, timezone

import jwt

from app.config.settings import settings


class JWTHandler:
    """
    Encode/decode access tokens
    """

    def __init__(self, secret_key: str | None = None, algorithm: str | None = None):
        self._secret_key = secret_key or settings.JWT_SECRET_KEY
        self._algorithm = algorithm or settings.JWT_ALGORITHM

    def create_access_token(self, user_id: int, role: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = {"sub": str(user_id), "role": role, "type": "access", "exp": expire}
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict:
        return jwt.decode(token, self._secret_key, algorithms=[self._algorithm])


jwt_handler = JWTHandler()