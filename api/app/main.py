from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.storage.sqlite_store import initialize_database


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    initialize_database()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mail Manager API",
        version="0.2.0",
        description="Backend API for OpenClaw Mail Manager (gws-powered)",
        lifespan=lifespan,
    )
    app.include_router(v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
