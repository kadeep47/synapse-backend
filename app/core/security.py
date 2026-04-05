"""
Synapse – Security: JWT, Refresh Tokens, Password Hashing
Implements:
  - Access token generation (short-lived)
  - Refresh token generation with rotation
  - Token verification and revocation (via Redis)
  - Password hashing with bcrypt
"""
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from redis.asyncio import Redis

from app.core.config import settings

# ── Password Hashing ──────────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── Access Token ──────────────────────────────────────────────────────────────
def create_access_token(user_id: uuid.UUID, extra_claims: dict | None = None) -> str:
    """
    Create a short-lived JWT access token.
    Payload: sub (user_id), iat, exp, jti (unique token ID for revocation).
    """
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires_at,
        "jti": str(uuid.uuid4()),  # unique ID for revocation
        "type": "access",
        **(extra_claims or {}),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


# ── Refresh Token ─────────────────────────────────────────────────────────────
def create_refresh_token() -> str:
    """
    Generate a cryptographically secure opaque refresh token.
    Stored hashed in the DB; raw value returned to client once.
    """
    return secrets.token_urlsafe(64)


# ── Token Verification ────────────────────────────────────────────────────────
def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT access token.
    Raises JWTError if invalid or expired.
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        if payload.get("type") != "access":
            raise JWTError("Invalid token type")
        return payload
    except JWTError:
        raise


# ── Token Revocation (Redis) ──────────────────────────────────────────────────
REVOKED_TOKEN_PREFIX = "revoked_token:"


async def revoke_access_token(redis: Redis, jti: str, expiry_seconds: int) -> None:
    """
    Blacklist a JWT by its jti claim until its natural expiry.
    This handles immediate logout without shortening token TTL.
    """
    key = f"{REVOKED_TOKEN_PREFIX}{jti}"
    await redis.setex(key, expiry_seconds, "1")


async def is_token_revoked(redis: Redis, jti: str) -> bool:
    """Check if a token's jti has been added to the revocation list."""
    return await redis.exists(f"{REVOKED_TOKEN_PREFIX}{jti}") > 0


# ── Refresh Token Hashing ─────────────────────────────────────────────────────
def hash_refresh_token(token: str) -> str:
    """Hash the raw refresh token for secure DB storage."""
    return pwd_context.hash(token)


def verify_refresh_token(raw: str, hashed: str) -> bool:
    return pwd_context.verify(raw, hashed)
