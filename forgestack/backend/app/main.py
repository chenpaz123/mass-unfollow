import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import gated, public
from app.core.db import SessionLocal, engine, sync_sandbox_password
from app.services.seed import seed_curriculum

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Schema is already migrated by `alembic upgrade head` (container command); never create_all().
    async with SessionLocal() as session:
        await sync_sandbox_password(session)
        await seed_curriculum(session)
    yield
    await engine.dispose()


app = FastAPI(
    title="ForgeStack API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/v1/docs",
    openapi_url="/api/v1/openapi.json",
    redoc_url=None,
)
app.include_router(public)
app.include_router(gated)
