from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.user import OTPCode
from app.utils.otp import OTPGenerator
from app.utils.security import PasswordHasher, password_hasher
from app.models.enums import OTPPurpose


class OTPService:
    def __init__(
        self,
        db: AsyncSession,
        hasher: PasswordHasher = password_hasher,
        generator: OTPGenerator | None = None,
    ):
        self._db = db
        self._hasher = hasher
        self._generator = generator or OTPGenerator()

    async def create_otp(self, user_id: int, purpose: OTPPurpose) -> str:
        code = self._generator.generate()
        code_hash = self._hasher.hash(code)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        otp = OTPCode(user_id=user_id, code_hash=code_hash, purpose=purpose, expires_at=expires_at)
        self._db.add(otp)
        try:
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            raise
        await self._db.refresh(otp)
        return code  # plain code returned only so the caller can email it — never stored in plain form

    async def verify_otp(self, user_id: int, code: str, purpose: OTPPurpose) -> bool:
        result = await self._db.execute(
            select(OTPCode)
            .where(OTPCode.user_id == user_id, OTPCode.purpose == purpose, OTPCode.is_used.is_(False))
            .order_by(OTPCode.created_at.desc())
        )
        otp_records = result.scalars().all()

        now = datetime.now(timezone.utc)
        for otp in otp_records:
            print(otp.expires_at >= now)
            if otp.expires_at < now:
                continue
            if self._hasher.verify(code, otp.code_hash):
                otp.is_used = True
                await self._db.commit()
                return True
        return False