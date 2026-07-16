import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.user import RefreshToken
from app.utils.token_hasher import TokenHasher


class TokenService:
    """
    all DB access + lifecycle for refresh tokens: issue, verify, revoke.
    """

    def __init__(self, db: AsyncSession, hasher: TokenHasher | None = None):
        self._db = db
        self._hasher = hasher or TokenHasher()

    async def create_refresh_token(self, user_id: int) -> str:
        raw_token = secrets.token_urlsafe(64)
        token_hash = self._hasher.hash(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        token_record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            issued_at=datetime.now(timezone.utc),
            expires_at=expires_at,
        )
        self._db.add(token_record)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        return raw_token  # only returned to caller, never stored in plain form

    async def verify_refresh_token(self, raw_token: str) -> RefreshToken | None:
        token_hash = self._hasher.hash(raw_token)
        result = await self._db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        token_record = result.scalar_one_or_none()

        if not token_record:
            return None
        if token_record.revoked_at is not None:
            return None
        if token_record.expires_at < datetime.now(timezone.utc):
            return None
        return token_record

    async def revoke_refresh_token(self, token_record: RefreshToken) -> None:
        token_record.revoked_at = datetime.now(timezone.utc)
        await self._db.commit()

    async def revoke_all_for_user(self, user_id: int) -> None:
        result = await self._db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        active_tokens = result.scalars().all()

        now = datetime.now(timezone.utc)
        for token in active_tokens:
            token.revoked_at = now

        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise