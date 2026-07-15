import hashlib


class TokenHasher:
    """Deterministic hashing for opaque tokens (refresh tokens) that need
    direct DB lookup by hash. Not for passwords/OTP — those use PasswordHasher (bcrypt)."""

    def hash(self, raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()