"""SQLAlchemy 2.0 models for every app_db table in SPEC.md Section 8. Schema is owned by Alembic only."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

EMBEDDING_DIM = 768
NODE_STATUSES = ("LOCKED", "AVAILABLE", "BRIEF_READ", "MASTERED", "RUSTY")


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSONB, list[Any]: JSONB}


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def _hnsw(table: str) -> Index:
    return Index(
        f"ix_{table}_embedding_hnsw",
        "embedding",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


# --- Curriculum -------------------------------------------------------------


class World(Base):
    __tablename__ = "worlds"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    order_index: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text, default="")

    nodes: Mapped[list["Node"]] = relationship(back_populates="world", order_by="Node.order_index")


class Node(Base):
    __tablename__ = "nodes"
    __table_args__ = (
        CheckConstraint(f"status IN {NODE_STATUSES}", name="ck_nodes_status"),
        CheckConstraint("mastery_score BETWEEN 0 AND 100", name="ck_nodes_mastery_score"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    world_id: Mapped[int] = mapped_column(ForeignKey("worlds.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    order_index: Mapped[int] = mapped_column(Integer)
    is_boss_fight: Mapped[bool] = mapped_column(Boolean, default=False)
    domain_tag: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(16), default="LOCKED", server_default="LOCKED")
    mastery_score: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    prerequisites_json: Mapped[list[Any]] = mapped_column(default=list)
    verification_tracks_json: Mapped[list[Any]] = mapped_column(default=list)
    root_cause_tags_json: Mapped[list[Any]] = mapped_column(default=list)
    youtube_query: Mapped[str] = mapped_column(Text, default="")
    preferred_channels_json: Mapped[list[Any]] = mapped_column(default=list)
    official_docs_json: Mapped[list[Any]] = mapped_column(default=list)
    # Not in SPEC §8: the seed's starter terms, shown in the Node Inspector before any lesson exists.
    starter_lexicon_terms_json: Mapped[list[Any]] = mapped_column(default=list)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    world: Mapped[World] = relationship(back_populates="nodes")


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        Index("ix_lessons_search_tsv", "search_tsv", postgresql_using="gin"),
        _hnsw("lessons"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), unique=True)
    brief_markdown: Mapped[str] = mapped_column(Text)
    mermaid_code: Mapped[str] = mapped_column(Text, default="")
    failure_modes_json: Mapped[list[Any]] = mapped_column(default=list)
    prompt_version: Mapped[str] = mapped_column(String(32))
    content_hash: Mapped[str] = mapped_column(String(64))
    search_tsv: Mapped[Any] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', coalesce(brief_markdown, ''))", persisted=True)
    )
    embedding: Mapped[Any | None] = mapped_column(Vector(EMBEDDING_DIM))
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class YoutubeChannelCache(Base):
    __tablename__ = "youtube_channels_cache"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_name: Mapped[str] = mapped_column(String(200), unique=True)
    channel_id: Mapped[str | None] = mapped_column(String(64))
    resolved_at: Mapped[datetime] = _created_at()


class NodeVideo(Base):
    __tablename__ = "node_videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), index=True)
    youtube_id: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(Text)
    channel_name: Mapped[str] = mapped_column(String(200), default="")
    duration_sec: Mapped[int | None] = mapped_column(Integer)
    watched: Mapped[bool] = mapped_column(Boolean, default=False)
    timestamp_notes_json: Mapped[list[Any]] = mapped_column(default=list)
    is_manual: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _created_at()


class LexiconTerm(Base):
    __tablename__ = "lexicon_terms"
    __table_args__ = (
        Index("ix_lexicon_terms_search_tsv", "search_tsv", postgresql_using="gin"),
        _hnsw("lexicon_terms"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), index=True)
    term: Mapped[str] = mapped_column(String(200))
    synonyms_json: Mapped[list[Any]] = mapped_column(default=list)
    definition: Mapped[str] = mapped_column(Text)
    scenario_prompt: Mapped[str] = mapped_column(Text, default="")
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    content_hash: Mapped[str] = mapped_column(String(64))
    search_tsv: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(term, '') || ' ' || coalesce(definition, ''))", persisted=True
        ),
    )
    embedding: Mapped[Any | None] = mapped_column(Vector(EMBEDDING_DIM))


# --- Practice ---------------------------------------------------------------


class Exercise(Base):
    __tablename__ = "exercises"
    __table_args__ = (
        CheckConstraint(
            "track IN ('python_pytest', 'postgres_sql', 'audit_or_design')", name="ck_exercises_track"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), index=True)
    track: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(300))
    root_cause_tags_json: Mapped[list[Any]] = mapped_column(default=list)
    prompt_markdown: Mapped[str] = mapped_column(Text)
    starter_code: Mapped[str] = mapped_column(Text, default="")
    reference_solution: Mapped[str] = mapped_column(Text, default="")
    test_suite: Mapped[str] = mapped_column(Text, default="")
    rubric_json: Mapped[dict[str, Any] | None] = mapped_column()
    prompt_version: Mapped[str] = mapped_column(String(32))
    is_vault_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    validated_in_sandbox: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _created_at()


class ExerciseAttempt(Base):
    __tablename__ = "exercise_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), index=True)
    user_submission: Mapped[str] = mapped_column(Text)
    defense_question: Mapped[str | None] = mapped_column(Text)
    defense_answer: Mapped[str | None] = mapped_column(Text)
    sandbox_stdout: Mapped[str | None] = mapped_column(Text)
    sandbox_passed: Mapped[bool | None] = mapped_column(Boolean)
    runtime_ms: Mapped[int | None] = mapped_column(Integer)
    ai_eval_json: Mapped[dict[str, Any] | None] = mapped_column()
    score: Mapped[int | None] = mapped_column(Integer)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _created_at()


class MistakeVault(Base):
    __tablename__ = "mistakes_vault"
    __table_args__ = (_hnsw("mistakes_vault"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    root_cause_tag: Mapped[str] = mapped_column(String(80), index=True)
    source_attempt_id: Mapped[int | None] = mapped_column(
        ForeignKey("exercise_attempts.id", ondelete="SET NULL")
    )
    context_summary: Mapped[str] = mapped_column(Text)
    consecutive_passes: Mapped[int] = mapped_column(Integer, default=0)
    last_passed_local_date: Mapped[date | None] = mapped_column(Date)
    last_generated_local_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), default="OPEN")
    content_hash: Mapped[str] = mapped_column(String(64))
    embedding: Mapped[Any | None] = mapped_column(Vector(EMBEDDING_DIM))
    created_at: Mapped[datetime] = _created_at()


class XpEvent(Base):
    """Append-only XP ledger; the UNIQUE idempotency_key blocks double awards."""

    __tablename__ = "xp_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(200), unique=True)
    event_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[str | None] = mapped_column(String(120))
    xp_delta: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = _created_at()


class UserStats(Base):
    __tablename__ = "user_stats"

    id: Mapped[int] = mapped_column(primary_key=True)  # single user: id = 1
    total_xp: Mapped[int] = mapped_column(Integer, default=0)
    level: Mapped[int] = mapped_column(Integer, default=1)
    current_streak: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    streak_freezes: Mapped[int] = mapped_column(Integer, default=0)
    last_active_local_date: Mapped[date | None] = mapped_column(Date)
    embedding_model_name: Mapped[str | None] = mapped_column(String(120))


class MentorMessage(Base):
    __tablename__ = "mentor_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()


class MentorSummary(Base):
    __tablename__ = "mentor_summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"), unique=True)
    summary_text: Mapped[str] = mapped_column(Text)
    up_to_message_id: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# --- LLMOps -----------------------------------------------------------------


class LlmResponseCache(Base):
    __tablename__ = "llm_response_cache"

    id: Mapped[int] = mapped_column(primary_key=True)
    cache_key: Mapped[str] = mapped_column(String(64), unique=True)
    task_type: Mapped[str] = mapped_column(String(40))
    model_name: Mapped[str] = mapped_column(String(120))
    prompt_version: Mapped[str] = mapped_column(String(32))
    response_payload_json: Mapped[dict[str, Any]] = mapped_column()
    hit_count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = _created_at()


class LlmTrace(Base):
    __tablename__ = "llm_traces"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_type: Mapped[str] = mapped_column(String(40))
    model_name: Mapped[str] = mapped_column(String(120))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cached_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_hit: Mapped[bool] = mapped_column(Boolean, default=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), default=Decimal(0))
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(16))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
