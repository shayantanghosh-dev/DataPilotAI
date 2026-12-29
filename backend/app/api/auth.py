from hmac import compare_digest
from io import BytesIO
from secrets import token_hex
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.app.core.config import BASE_DIR, settings
from backend.app.core.database import get_db
from backend.app.core.exceptions import AppException
from backend.app.core.workspaces import (
    ACCOUNT_LOCK,
    COOKIE,
    account_info,
    current_workspace,
    digest,
    hash_password,
    new_session,
    rate_limit,
    verify_password,
)
from backend.app.models.workspace import WorkspaceAccount, WorkspaceSession

router = APIRouter(prefix="/auth", tags=["Authentication"])


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=1, max_length=128)


def hosted_only():
    if settings.app_env != "production":
        raise AppException("Hosted authentication is not enabled", 404)


@router.get("/me")
def me(request: Request, db: Annotated[Session, Depends(get_db)]):
    username = current_workspace(request, db)
    return {
        "authenticated": username is not None,
        **(account_info(username) if username else {"hosted": True}),
    }


@router.post("/login")
def login(
    body: Credentials,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    hosted_only()
    rate_limit(request, "login")
    username = body.username.lower()
    if username == "owner":
        valid = compare_digest(
            body.password.encode(),
            settings.workspace_password.get_secret_value().encode(),
        )
    else:
        account = db.get(WorkspaceAccount, username)
        valid = verify_password(body.password, account.password_hash if account else "")
    if not valid:
        raise AppException("Incorrect username or password", 401)
    new_session(request, response, db, username)
    return {"authenticated": True, **account_info(username)}


def provision(username, password_hash, request, response, db):
    # Free instance budget: demo workspaces use synthetic data and reset on restart.
    from backend.app.api.datasets import upload

    with ACCOUNT_LOCK:
        if db.get(WorkspaceAccount, username):
            raise AppException("That username is already taken", 409)
        if db.scalar(select(func.count()).select_from(WorkspaceAccount)) >= 40:
            raise AppException(
                "Demo workspace capacity reached. Please try later.", 503
            )
        db.add(WorkspaceAccount(username=username, password_hash=password_hash))
        db.commit()
        db.info["workspace"] = username
        sample = BASE_DIR / "frontend" / "dist" / "sample.csv"
        if sample.is_file():
            upload(
                UploadFile(BytesIO(sample.read_bytes()), filename="sample-sales.csv"),
                db,
            )
        new_session(request, response, db, username)
    return {"authenticated": True, **account_info(username)}


@router.post("/signup", status_code=201)
def signup(
    body: Credentials,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    hosted_only()
    rate_limit(request, "provision", 6)
    username = body.username.lower()
    if username in ("owner", "local") or username.startswith("demo_"):
        raise AppException("Choose another username", 422)
    if len(body.password) < 12:
        raise AppException("Use a password of at least 12 characters", 422)
    return provision(username, hash_password(body.password), request, response, db)


@router.post("/demo", status_code=201)
def demo(request: Request, response: Response, db: Annotated[Session, Depends(get_db)]):
    hosted_only()
    rate_limit(request, "provision", 6)
    return provision("demo_" + token_hex(8), "", request, response, db)


@router.post("/logout")
def logout(
    request: Request, response: Response, db: Annotated[Session, Depends(get_db)]
):
    token = request.cookies.get(COOKIE, "")
    if token:
        db.execute(
            delete(WorkspaceSession).where(WorkspaceSession.token_hash == digest(token))
        )
        db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"authenticated": False}
