from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.database.redis import get_redis_pool, close_redis_pool
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.error_handler import global_exception_handler
from app.api.v1 import health, auth, trips, plan, chat, ws, exports

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(debug=settings.DEBUG)
    logger.info("voyagerai_starting", version=settings.APP_VERSION, debug=settings.DEBUG)

    await get_redis_pool()
    logger.info("redis_connected")

    yield

    await close_redis_pool()
    logger.info("voyagerai_shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "**VoyagerAI** is a multi-agent AI travel planner.\n\n"
        "## Features\n"
        "- **AI Planning** — 12 parallel LangGraph agents build a full trip plan (flights, hotels, itinerary, budget, packing list)\n"
        "- **Real-time streaming** — SSE endpoint streams each agent's result as it completes\n"
        "- **WebSocket chat** — live travel assistant with per-trip conversation memory\n"
        "- **Exports** — async PDF generation, iCalendar (.ics) export, and email delivery via Celery\n\n"
        "## Authentication\n"
        "All protected endpoints require `Authorization: Bearer <access_token>`.\n"
        "Obtain tokens via `POST /api/auth/login`.\n\n"
        "## Rate limits (enforced at nginx)\n"
        "| Endpoint group | Limit |\n"
        "|---|---|\n"
        "| `/api/auth/*` | 10 req/min |\n"
        "| `/api/chat`, `/api/plan` | 20 req/min |\n"
        "| All other `/api/*` | 120 req/min |\n"
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
    contact={
        "name": "VoyagerAI Support",
        "email": "support@voyagerai.com",
    },
    license_info={
        "name": "MIT",
    },
)

# ─── Middleware ───────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(LoggingMiddleware)

app.add_exception_handler(Exception, global_exception_handler)

# ─── Routers ─────────────────────────────────────────────────────────────────

app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(auth.router, prefix="/api")
app.include_router(trips.router, prefix="/api")
app.include_router(plan.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(exports.router, prefix="/api")
app.include_router(ws.router)  # /ws/chat — no /api prefix (nginx proxies /ws separately)


@app.get("/", tags=["Health"], include_in_schema=False)
async def root() -> dict:
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
    }


# ─── OpenAPI tag ordering & descriptions ──────────────────────────────────────

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        contact=app.contact,
        license_info=app.license_info,
        routes=app.routes,
    )

    schema["tags"] = [
        {
            "name": "Health",
            "description": "Liveness and readiness probes. No authentication required.",
        },
        {
            "name": "Auth",
            "description": (
                "Register, login, token refresh, and password reset.\n\n"
                "> **Rate limited** to 10 requests/min per IP."
            ),
        },
        {
            "name": "Trips",
            "description": "Create and manage travel trips. Each trip can have an AI-generated plan.",
        },
        {
            "name": "Plan",
            "description": (
                "Trigger multi-agent AI plan generation for a trip.\n\n"
                "Use the SSE endpoint under **Chat** to stream live progress."
            ),
        },
        {
            "name": "Chat",
            "description": (
                "Conversational travel assistant (REST) and real-time plan generation (SSE).\n\n"
                "> **Rate limited** to 20 requests/min per IP."
            ),
        },
        {
            "name": "Exports",
            "description": (
                "Async export pipeline powered by Celery.\n\n"
                "1. POST to enqueue a job → receive `task_id`\n"
                "2. Poll `GET /api/exports/status/{task_id}` until `status == 'success'`\n"
                "3. Download via `GET /api/exports/download/{task_id}`"
            ),
        },
    ]

    # Mark all Bearer-protected endpoints with the security scheme
    schema.setdefault("components", {})
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT access token. Obtain via `POST /api/auth/login`.",
        }
    }

    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi  # type: ignore[method-assign]
