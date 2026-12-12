from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def sync_sandbox_password(session: AsyncSession) -> None:
    """Keep sandbox_user's password equal to SANDBOX_DB_PASSWORD (init_db.sql ships a placeholder)."""
    if not settings.SANDBOX_DB_PASSWORD:
        raise RuntimeError("SANDBOX_DB_PASSWORD must be set")
    # ALTER ROLE takes no bind parameters, so let Postgres quote both values itself.
    stmt = await session.scalar(
        text("SELECT format('ALTER ROLE %I WITH PASSWORD %L', CAST(:role AS text), CAST(:pw AS text))"),
        {"role": settings.SANDBOX_DB_USER, "pw": settings.SANDBOX_DB_PASSWORD},
    )
    await (await session.connection()).exec_driver_sql(stmt)  # raw: text() would parse ':x' in a password
    await session.commit()
