"""
Synapse – Application Entry Point

FastAPI application with:
  - Lifespan events (Redis init/close, DB engine)
  - CORS for Web + Mobile clients
  - Rate limiting middleware
  - REST routers (v1)
  - WebSocket routers
  - Health check endpoint
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.redis import init_redis, close_redis
from app.api.v1.router import router as api_v1_router
from app.api.v1.ws_router import ws_router
from app.middleware.rate_limiter import RateLimiterMiddleware


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle hooks."""
    # Startup
    await init_redis()
    yield
    # Shutdown
    await close_redis()


# ── App Factory ───────────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description=settings.app_description,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Development: allow all origins. Production: read comma-separated CORS_ORIGINS.
    prod_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.app_debug else prod_origins,
        allow_credentials=not settings.app_debug,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Rate Limiter ──────────────────────────────────────────────────────────
    app.add_middleware(RateLimiterMiddleware)

    # ── REST Routes ───────────────────────────────────────────────────────────
    app.include_router(api_v1_router)

    # ── WebSocket Routes ──────────────────────────────────────────────────────
    app.include_router(ws_router)

    # ── Health Check ──────────────────────────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health():
        return {
            "status": "ok",
            "service": settings.app_title,
            "version": settings.app_version,
            "environment": settings.app_env,
        }

    return app


app = create_app()
