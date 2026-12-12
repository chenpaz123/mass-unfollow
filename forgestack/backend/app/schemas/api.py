from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

NodeStatus = Literal["LOCKED", "AVAILABLE", "BRIEF_READ", "MASTERED", "RUSTY"]


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "error"]
    pgvector: str | None


class AuthStatusOut(BaseModel):
    auth_required: bool
    authenticated: bool


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    access_key: str = Field(min_length=1, max_length=512)


class DocLink(BaseModel):
    title: str
    url: str


class NodeOut(BaseModel):
    id: int
    slug: str
    title: str
    order_index: int
    is_boss_fight: bool
    domain_tag: str
    status: NodeStatus
    mastery_score: int
    prerequisites: list[str]
    verification_tracks: list[str]
    root_cause_tags: list[str]
    official_docs: list[DocLink]
    starter_lexicon_terms: list[str]


class WorldOut(BaseModel):
    id: int
    slug: str
    title: str
    order_index: int
    description: str
    nodes: list[NodeOut]


class StatsOut(BaseModel):
    total_xp: int
    level: int
    level_floor_xp: int
    next_level_xp: int
    progress: float = Field(ge=0, le=1)
    current_streak: int
    longest_streak: int
    streak_freezes: int
    max_streak_freezes: int
    last_active_local_date: date | None
    local_date: date
    timezone: str
    today_spend_usd: float
    daily_budget_usd: float
