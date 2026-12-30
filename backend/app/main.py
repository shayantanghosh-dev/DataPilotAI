from contextlib import asynccontextmanager
from io import BytesIO
from time import monotonic
from uuid import uuid4

from fastapi import FastAPI, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from backend.app.api.router import api_router
from backend.app.core.config import BASE_DIR, settings
from backend.app.core.database import (
    SessionLocal,
    close_database,
    init_db,
)
from backend.app.core.exceptions import (
    AppException,
    register_exception_handlers,
)
from backend.app.core.logging import (
    configure_logging,
    get_logger,
)
from backend.app.core.workspaces import rate_limit
from backend.app.schemas.health import RootResponse

configure_logging()

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting DataPilot AI")

    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    settings.processed_dir.mkdir(parents=True, exist_ok=True)

    settings.reports_dir.mkdir(parents=True, exist_ok=True)

    if settings.app_env == "production":
        if not settings.hosted_ui:
            raise RuntimeError("Production requires the same-origin hosted UI")
        if len(settings.workspace_password.get_secret_value().encode()) < 24:
            raise RuntimeError("Set a strong WORKSPACE_PASSWORD (at least 24 bytes)")
    init_db()
    if settings.hosted_ui:
        from backend.app.api.datasets import upload
        from backend.app.models import Dataset

        sample = BASE_DIR / "frontend" / "dist" / "sample.csv"
        if sample.is_file():
            with SessionLocal() as db:
                from backend.app.models.workspace import DatasetOwnership

                if (
                    db.scalar(
                        select(Dataset.id)
                        .where(~Dataset.id.in_(select(DatasetOwnership.dataset_id)))
                        .limit(1)
                    )
                    is None
                ):
                    upload(
                        UploadFile(BytesIO(sample.read_bytes()), filename="sample.csv"),
                        db,
                    )

    logger.info("Database initialization completed")

    try:
        yield

    finally:
        close_database()

        logger.info("DataPilot AI shutdown completed")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=("An agentic business intelligence platform powered by Generative AI."),
    lifespan=lifespan,
    debug=False,
    docs_url=None if settings.app_env == "production" else "/docs",
    redoc_url=None if settings.app_env == "production" else "/redoc",
    openapi_url=None if settings.app_env == "production" else "/openapi.json",
)


if settings.app_env != "production":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def protect_workspace(request: Request, call_next):
    request_id = uuid4().hex
    started = monotonic()
    api_request = request.url.path.startswith("/api/")
    status = 500
    try:
        if settings.app_env == "production" and api_request:
            try:
                rate_limit(request, "api", 180)
            except AppException:
                response = JSONResponse(
                    {
                        "success": False,
                        "error": {
                            "code": "RATE_LIMITED",
                            "message": "Too many requests. Please try again in a minute.",
                        },
                    },
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
            else:
                response = await validate_hosted_request(request, call_next)
        else:
            response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        if settings.app_env == "production" and request.url.path != "/healthz":
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["X-Frame-Options"] = "DENY"
        return response
    finally:
        if api_request:
            # Log the matched route template only, never request bodies, tokens or query strings.
            route = getattr(request.scope.get("route"), "path", "unmatched")
            logger.info(
                "request_id=%s method=%s route=%s status=%s duration_ms=%.1f",
                request_id,
                request.method,
                route,
                status,
                (monotonic() - started) * 1000,
            )


async def validate_hosted_request(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("x-datapilot-request") != "1":
            return JSONResponse(
                {"detail": "Missing same-origin request header"}, status_code=403
            )
        try:
            size = int(request.headers.get("content-length", "0"))
            if size < 0:
                raise ValueError()
        except ValueError:
            return JSONResponse({"detail": "Invalid request length"}, status_code=400)
        if size > settings.max_upload_size_bytes + 64 * 1024:
            return JSONResponse(
                {"detail": "Request exceeds upload limit"}, status_code=413
            )
    return await call_next(request)


@app.get("/healthz", include_in_schema=False)
def readiness():
    from backend.app.core.database import check_database_connection

    try:
        if check_database_connection():
            return {"status": "ok"}
    except SQLAlchemyError:
        logger.warning("Metadata readiness check failed")
    return JSONResponse({"status": "unavailable"}, status_code=503)


register_exception_handlers(app)


app.include_router(
    api_router,
    prefix="/api/v1",
)


if settings.hosted_ui:
    app.mount(
        "/",
        StaticFiles(directory=BASE_DIR / "frontend" / "dist", html=True),
        name="workspace",
    )
else:

    @app.get(
        "/",
        response_model=RootResponse,
        tags=["Application"],
    )
    def root():

        return RootResponse(
            application=settings.app_name,
            version=settings.app_version,
            description=("Agentic Business Intelligence Platform"),
            status="running",
        )
