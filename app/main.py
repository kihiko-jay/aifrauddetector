"""FastAPI application: Automated Refund & Fraud Detection Agent."""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.api.v1 import api_router
from app.config import get_settings
from app.core.license import LicenseError, validate_license
from app.core.middleware import (
    ErrorHandlingMiddleware,
    LoggingMiddleware,
    RequestIDMiddleware,
)
from app.db.session import init_async_db
from app.models import (  # noqa: F401 - register models with Base
    AuditLog,
    Chargeback,
    FraudEvaluation,
    FraudRule,
    Order,
    Payment,
    RefundRequest,
    ReviewTask,
    User,
)

settings = get_settings()

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB, validate license. Shutdown: close connections."""
    await init_async_db()
    try:
        validate_license(get_settings())
    except LicenseError as e:
        logger.exception("license_check_failed", error=str(e))
        raise
    yield
    # Optional: close Redis, etc.


app = FastAPI(
    title="Refund & Fraud Detection API",
    description="Automated refund evaluation and fraud detection for e-commerce",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)

if settings.metrics_enabled:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)


@app.get("/health")
async def health():
    """Health check for load balancers."""
    return {"status": "ok"}


@app.get("/")
async def root():
    """API info."""
    return {
        "service": "Refund & Fraud Detection API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "metrics": "/metrics" if settings.metrics_enabled else None,
    }
