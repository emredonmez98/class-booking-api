"""Application factory: builds every object once, wires the layers together, and installs the
error handling and logging that every request goes through.

Run with: uvicorn app.main:create_app --factory
"""

import logging
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.body_limit import RequestBodyLimitMiddleware

from app.auth.passwords import PasswordHasher
from app.auth.repository import SessionRepository, UserRepository
from app.auth.router import router as auth_router
from app.auth.service import AuthService
from app.booking.repository import BookingRepository, ClassRepository, CreditRepository
from app.booking.router import router as booking_router
from app.booking.service import BookingService
from app.config import Settings, get_settings
from app.db import create_db_engine
from app.errors import AppError
from app.logging_setup import configure_logging, request_id_var

logger = logging.getLogger(__name__)

# A caller's X-Request-ID (from a gateway or another service) is reused only if it looks like
# an id, so a client cannot inject arbitrary text into the logs.
_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9-]{1,64}")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    engine = create_db_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()  # close pooled connections on shutdown

    show_docs = settings.environment != "production"
    app = FastAPI(
        title="Class Booking API",
        lifespan=lifespan,
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )

    # Composition root: the only place that chooses concrete classes. Everything else gets
    # its collaborators through its constructor, so tests can wire in different ones.
    app.state.engine = engine
    app.state.auth_service = AuthService(
        engine, UserRepository(), SessionRepository(), PasswordHasher(), settings.session_ttl_hours
    )
    app.state.booking_service = BookingService(
        engine, ClassRepository(), BookingRepository(), CreditRepository()
    )

    app.include_router(auth_router)
    app.include_router(booking_router)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        """Readiness probe for the load balancer or Kubernetes. Fails if the database is down."""
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok"}

    _add_error_handlers(app)
    # Middleware added last runs first: the request context wraps everything else.
    app.add_middleware(RequestBodyLimitMiddleware, max_body_size=16 * 1024)
    app.middleware("http")(_request_context)
    return app


async def _request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Wraps every request: tags it with an id, turns unexpected errors into a 500, and writes
    one access log line."""
    incoming_id = request.headers.get("x-request-id", "")
    request_id = incoming_id if _REQUEST_ID_PATTERN.fullmatch(incoming_id) else uuid4().hex
    request_id_var.set(request_id)
    started = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        # A bug or an outage. The full traceback goes to the log. The client gets no
        # internals, only the request id to quote when reporting the problem.
        logger.exception(
            "Unhandled error", extra={"method": request.method, "path": request.url.path}
        )
        response = _error_response(
            500, "INTERNAL_ERROR", "Something went wrong", request_id=request_id
        )

    response.headers["X-Request-ID"] = request_id
    # Method, path and status only. Bodies, query strings and headers are never logged.
    logger.info(
        "Request completed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        },
    )
    return response


def _add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, error: AppError) -> JSONResponse:
        # Expected failures (not allowed, class full, ...). Logged at INFO: they are not bugs.
        logger.info("Request rejected", extra={"code": error.code, "status": error.status_code})
        return _error_response(error.status_code, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, error: RequestValidationError
    ) -> JSONResponse:
        # FastAPI's default 422 body echoes the rejected input, which can be a password.
        # Return only which field is wrong and why.
        fields = [
            {"field": ".".join(str(part) for part in issue["loc"][1:]), "message": issue["msg"]}
            for issue in error.errors()
        ]
        return _error_response(422, "VALIDATION_FAILED", "The request is invalid", fields=fields)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, error: StarletteHTTPException) -> JSONResponse:
        # Raised by the framework: unknown route (404), wrong method (405), body too large (413).
        return _error_response(
            error.status_code, "HTTP_ERROR", str(error.detail), headers=error.headers
        )


def _error_response(
    status: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
    **details: object,
) -> JSONResponse:
    """The API's single error format: {"error": {"code": ..., "message": ..., ...}}."""
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, **details}},
        headers=headers,
    )
