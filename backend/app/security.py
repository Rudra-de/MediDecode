from datetime import datetime, timedelta, timezone
import hashlib
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from .core.config import settings
from .database import db

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def hash_password(value: str) -> str:
    return pwd.hash(value)

def verify_password(value: str, hashed: str) -> bool:
    return pwd.verify(value, hashed)

def issue_token(user_id: str) -> tuple[str, datetime]:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    token = jwt.encode({"sub": user_id, "exp": exp}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, exp

def token_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

async def current_user(token: str = Depends(oauth)):
    try:
        data = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        user = await db.users.find_one({"_id": __import__('bson').ObjectId(data["sub"])})
        session = await db.user_sessions.find_one({"token_hash": token_fingerprint(token)})
        if not session:
            user = None
    except (JWTError, ValueError, KeyError):
        user = None
    if not user:
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return user
