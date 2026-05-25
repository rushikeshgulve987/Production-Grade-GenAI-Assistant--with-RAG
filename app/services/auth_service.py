"""
JWT authentication service (bonus feature).
Uses jose + passlib. Users stored in-memory (extend to DB for production).
"""

from __future__ import annotations
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("auth")

pwd_context = CryptContext(schemes=["bcrypt", "sha256_crypt"], deprecated="auto")

# In-memory user store {username: {hashed_password, email}}
_users: Dict[str, Dict] = {}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def register_user(username: str, password: str, email: str) -> bool:
    if username in _users:
        return False
    _users[username] = {
        "hashed_password": hash_password(password),
        "email": email,
        "created_at": datetime.utcnow().isoformat(),
    }
    logger.info(f"Registered user: {username}")
    return True


def authenticate_user(username: str, password: str) -> bool:
    user = _users.get(username)
    if not user:
        return False
    return verify_password(password, user["hashed_password"])


def create_access_token(username: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": username, "exp": expire, "iat": datetime.utcnow()}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return payload.get("sub")
    except JWTError:
        return None
