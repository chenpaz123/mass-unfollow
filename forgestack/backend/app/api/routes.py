import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import security
from app.core.config import settings
from app.core.db import get_session
from app.core.timezone import local_day_bounds, local_today
from app.models import LlmTrace, UserStats, World
from app.schemas.api import AuthStatusOut, HealthOut, LoginIn, NodeOut, StatsOut, WorldOut
from app.services.gamification import MAX_STREAK_FREEZES, level_progress
from app.services.seed import SINGLE_USER_ID

log = logging.getLogger(__name__)

public = APIRouter(prefix="/api/v1")
gated = APIRouter(prefix="/api/v1", dependencies=[Depends(security.require_access)])


@public.get("/health", response_model=HealthOut)
async def health(response: Response, session: AsyncSession = Depends(get_session)) -> HealthOut:
    try:
        await session.execute(text("SELECT 1"))
        pgvector = await session.scalar(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))
    except Exception:
        log.exception("health check: database unreachable")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="degraded", database="error", pgvector=None)
    if pgvector is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthOut(status="ok" if pgvector else "degraded", database="ok", pgvector=pgvector)


@public.get("/auth/status", response_model=AuthStatusOut)
async def auth_status(request: Request) -> AuthStatusOut:
    return AuthStatusOut(
        auth_required=security.auth_required(), authenticated=security.is_authenticated(request)
    )


@public.post("/auth/login", response_model=AuthStatusOut)
async def login(body: LoginIn, response: Response) -> AuthStatusOut:
    if not security.auth_required():
        return AuthStatusOut(auth_required=False, authenticated=True)
    if not security.check_access_key(body.access_key):
        await asyncio.sleep(
            0.5
        )  # shortcut: fixed delay only, no lockout; add rate limiting if exposed beyond localhost
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid access key")
    response.set_cookie(
        security.COOKIE_NAME,
        security.make_session_token(),
        max_age=settings.SESSION_MAX_AGE_SEC,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return AuthStatusOut(auth_required=True, authenticated=True)


@public.post("/auth/logout", response_model=AuthStatusOut)
async def logout(response: Response) -> AuthStatusOut:
    response.delete_cookie(security.COOKIE_NAME, path="/", httponly=True, samesite="strict")
    return AuthStatusOut(auth_required=security.auth_required(), authenticated=not security.auth_required())


@gated.get("/worlds", response_model=list[WorldOut])
async def list_worlds(session: AsyncSession = Depends(get_session)) -> list[WorldOut]:
    worlds = (
        await session.scalars(select(World).options(selectinload(World.nodes)).order_by(World.order_index))
    ).all()
    return [
        WorldOut(
            id=w.id,
            slug=w.slug,
            title=w.title,
            order_index=w.order_index,
            description=w.description,
            nodes=[
                NodeOut(
                    id=n.id,
                    slug=n.slug,
                    title=n.title,
                    order_index=n.order_index,
                    is_boss_fight=n.is_boss_fight,
                    domain_tag=n.domain_tag,
                    status=n.status,
                    mastery_score=n.mastery_score,
                    prerequisites=n.prerequisites_json,
                    verification_tracks=n.verification_tracks_json,
                    root_cause_tags=n.root_cause_tags_json,
                    official_docs=n.official_docs_json,
                    starter_lexicon_terms=n.starter_lexicon_terms_json,
                )
                for n in w.nodes
            ],
        )
        for w in worlds
    ]


@gated.get("/stats", response_model=StatsOut)
async def get_stats(session: AsyncSession = Depends(get_session)) -> StatsOut:
    stats = await session.get(UserStats, SINGLE_USER_ID)
    if stats is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "user_stats not initialized; seed has not run"
        )
    today = local_today()
    start, end = local_day_bounds(today)
    spend = await session.scalar(
        select(func.coalesce(func.sum(LlmTrace.cost_usd), 0)).where(
            LlmTrace.created_at >= start, LlmTrace.created_at < end
        )
    )
    return StatsOut(
        total_xp=stats.total_xp,
        **level_progress(stats.total_xp),
        current_streak=stats.current_streak,
        longest_streak=stats.longest_streak,
        streak_freezes=stats.streak_freezes,
        max_streak_freezes=MAX_STREAK_FREEZES,
        last_active_local_date=stats.last_active_local_date,
        local_date=today,
        timezone=settings.APP_TIMEZONE,
        today_spend_usd=float(spend or 0),
        daily_budget_usd=settings.DAILY_BUDGET_USD,
    )
