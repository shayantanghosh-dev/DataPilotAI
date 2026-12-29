from collections import OrderedDict
from hashlib import scrypt, sha256
from hmac import compare_digest
from secrets import token_hex, token_urlsafe
from threading import RLock
from time import time
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.exceptions import AppException
from backend.app.models.workspace import WorkspaceSession

COOKIE = "datapilot_session"
TTL = 60 * 60 * 12
ACCOUNT_LOCK = RLock()
attempts = OrderedDict()


def rate_limit(request: Request, action: str, limit: int = 12):
    now = int(time())
    key = (request.client.host if request.client else "unknown", action)
    with ACCOUNT_LOCK:
        entries = [t for t in attempts.get(key, []) if now - t < 60]
        if len(entries) >= limit:
            raise AppException("Too many attempts. Please try again in a minute.", 429)
        attempts[key] = entries + [now]
        attempts.move_to_end(key)
        while len(attempts) > 500:
            attempts.popitem(last=False)


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def hash_password(password: str, salt=None) -> str:
    salt = salt or token_hex(16)
    return (
        salt
        + ":"
        + scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    )


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        # Keep nonexistent-account verification comparable to ordinary verification.
        hash_password(password, "0" * 32)
        return False
    return compare_digest(hash_password(password, stored.split(":")[0]), stored)


def current_workspace(request: Request, db: Session) -> str | None:
    if settings.app_env != "production":
        return "local"
    token = request.cookies.get(COOKIE, "")
    if not token or len(token) > 100:
        return None
    session = db.get(WorkspaceSession, digest(token))
    if not session or session.expires_at <= int(time()):
        return None
    return session.username


def new_session(request: Request, response: Response, db: Session, username: str):
    existing = request.cookies.get(COOKIE, "")
    if existing:
        db.execute(
            delete(WorkspaceSession).where(
                WorkspaceSession.token_hash == digest(existing)
            )
        )
    db.execute(
        delete(WorkspaceSession).where(WorkspaceSession.expires_at <= int(time()))
    )
    token = token_urlsafe(32)
    db.add(
        WorkspaceSession(
            token_hash=digest(token), username=username, expires_at=int(time()) + TTL
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=TTL,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
        path="/",
    )


def workspace_db(request: Request, db: Annotated[Session, Depends(get_db)]):
    username = current_workspace(request, db)
    if username is None:
        raise AppException("Sign in to access your workspace", 401)
    if username != "local":
        db.info["workspace"] = username
    return db


def account_info(username: str):
    return {
        "username": username,
        "demo": username not in ("owner", "local"),
        "hosted": settings.app_env == "production",
        "ai_enabled": username in ("owner", "local")
        and bool(settings.google_api_key.get_secret_value()),
    }
