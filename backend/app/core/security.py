import secrets
import hashlib
import hmac
import jwt
from uuid import uuid4
from pwdlib import PasswordHash
from app.core.config import settings
from datetime import datetime, timedelta, timezone
from app.db.database import get_db
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.models.users import User


password_hash = PasswordHash.recommended()

security = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "type":"access",
        "exp": expire
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db)
) -> User:

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )

        if payload.get("type") != "access":
            raise HTTPException(
        status_code=401,
        detail="Invalid token type"
    )

        user_id = payload.get("sub")

        if user_id is None:
            raise ValueError("Missing user ID")

        user_id = int(user_id)

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"}
        )

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user

def require_role(role:str):
    def role_checker(current_user:User=Depends(get_current_user)):
        if current_user.role != role:
            raise HTTPException(status_code=403,
                                detail="permission denied")
        return current_user
    return role_checker

def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:

    jti = str(uuid4())

    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expire_days
    )

    payload = {
        "sub": str(user_id),
        "jti": jti,
        "type": "refresh",
        "exp": expires_at
    }

    token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )

    return token, jti, expires_at

def generate_reset_otp() -> str:
    return f"{secrets.randbelow(1000000):06d}"


def hash_reset_otp(otp: str) -> str:
    return hmac.new(
        settings.secret_key.encode(),
        otp.encode(),
        hashlib.sha256
    ).hexdigest()


def verify_reset_otp(otp: str, hashed_otp: str) -> bool:
    return hmac.compare_digest(
        hash_reset_otp(otp),
        hashed_otp
    )
