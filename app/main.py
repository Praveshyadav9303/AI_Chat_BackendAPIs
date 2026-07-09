from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.chats import router as chats_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.utils.exceptions import register_exception_handlers

configure_logging()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    if settings.app_env != "production":
        app.include_router(admin_router, prefix="/admin", tags=["Admin"])
    app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
    app.include_router(chats_router, prefix="/api", tags=["Chats"])

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
