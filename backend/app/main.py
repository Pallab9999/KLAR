"""FastAPI application factory for Klar."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
import sentry_sdk

from app.auth.middleware import StytchAuthMiddleware
from app.middleware import SecurityHeadersMiddleware, RequestIDMiddleware, RateLimitMiddleware
from app.config import settings
from app.modules.analytics.router import router as analytics_router
from app.modules.compliance.router import router as compliance_router
from app.modules.integrations.router import router as integrations_router
from app.modules.interviews.router import router as interviews_router
from app.modules.interviews.ws import router as interviews_ws_router
from app.modules.organisations.router import router as orgs_router
from app.modules.reports.router import router as reports_router
from app.modules.webhooks.router import router as webhooks_router
from app.modules.webhooks.sse import router as sse_router


def create_app() -> FastAPI:
    """Create and configure the Klar FastAPI application."""
    
    # Initialize Sentry
    if getattr(settings, "SENTRY_DSN", None):
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT,
            traces_sample_rate=1.0,
            profiles_sample_rate=1.0,
        )
        
    app = FastAPI(
        title="Klar API",
        description="Organizational Intelligence Platform for European SMEs",
        version="0.1.0",
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Security & Logging
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIDMiddleware)

    # Auth
    app.add_middleware(StytchAuthMiddleware, exclude_paths=["/health", "/docs", "/redoc", "/openapi.json", "/webhooks", "/ws", "/api/v1/signals/stream"])

    # Routers
    app.include_router(orgs_router, prefix="/api/v1/orgs")
    app.include_router(integrations_router, prefix="/api/v1/integrations")
    app.include_router(interviews_router, prefix="/api/v1/interviews")
    app.include_router(reports_router, prefix="/api/v1/reports")
    app.include_router(compliance_router, prefix="/api/v1/compliance")
    app.include_router(interviews_ws_router)
    app.include_router(webhooks_router)
    app.include_router(sse_router)
    app.include_router(analytics_router, prefix="/api/v1")

    # Metrics
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "version": "0.1.0", "environment": settings.ENVIRONMENT}

    return app


app = create_app()
