import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes.accounts import router as accounts_router
from app.api.routes.agents import router as agents_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.chat import router as chat_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.data import router as data_router
from app.api.routes.insights import router as insights_router
from app.api.routes.transactions import router as transactions_router
from app.core.config import get_settings
from app.core.logging import configure_logging

configure_logging()
logger = logging.getLogger("finpilot")
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Backend API for FinPilot AI financial intelligence platform",
    version=settings.app_version,
)

# Docker on this machine already binds IPv6 *:8000 and *:3000, so Next.js often
# serves FinPilot from :3001+. Allow any localhost origin in development.
_cors_origins = [
    settings.frontend_url,
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
_cors_origin_regex = (
    r"https?://(localhost|127\.0\.0\.1)(:\d+)?"
    if settings.environment == "development"
    else None
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=_cors_origin_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(data_router)
app.include_router(accounts_router)
app.include_router(transactions_router)
app.include_router(dashboard_router)
app.include_router(analytics_router)
app.include_router(insights_router)
app.include_router(agents_router)
app.include_router(chat_router)


@app.on_event("startup")
def on_startup() -> None:
    logger.info(
        "FinPilot API starting environment=%s groq_configured=%s",
        settings.environment,
        settings.groq_configured,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error")
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred"},
    )


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
