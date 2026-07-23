from fastapi import FastAPI, Depends, logger
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.config.settings import settings
from app.routes.router import api_router
from app.utils.exceptions import AppException

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.dependencies.db import get_db
from app.utils.scheduler import start_scheduler


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    async def on_startup():
        start_scheduler()

    @app.exception_handler(AppException)
    async def app_exception_handler(request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )
    
    @app.exception_handler(Exception)
    async def internal_error_handler(request, exc):
        logger.exception(exc)

        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health", tags=["Health"])
    async def health_check(db: AsyncSession = Depends(get_db)):
        try:
            await db.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception:
            db_status = "disconnected"

        return {
            "status": "ok", 
            "environment": settings.ENVIRONMENT,
            "database": db_status
        }

    return app


app = create_app()