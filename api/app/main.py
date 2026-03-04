from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mail Manager API",
        version="0.1.0",
        description="Backend API for OpenClaw Mail Manager",
    )
    app.include_router(v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
