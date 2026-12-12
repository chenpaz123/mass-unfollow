"""Initial schema: every app_db table from SPEC.md Section 8 (pgvector, tsvector, HNSW + GIN indexes).

Revision ID: 0001
Revises:
Create Date: 2026-12-12 18:20:48.496385
"""

from collections.abc import Sequence

import pgvector.sqlalchemy
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # init_db.sql also creates it; repeated here so a bare database migrates cleanly.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "llm_response_cache",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cache_key", sa.String(length=64), nullable=False),
        sa.Column("task_type", sa.String(length=40), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("response_payload_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("hit_count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cache_key"),
    )
    op.create_index(
        op.f("ix_llm_response_cache_expires_at"), "llm_response_cache", ["expires_at"], unique=False
    )
    op.create_table(
        "llm_traces",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("task_type", sa.String(length=40), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cached_tokens", sa.Integer(), nullable=False),
        sa.Column("cache_hit", sa.Boolean(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=12, scale=6), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_llm_traces_created_at"), "llm_traces", ["created_at"], unique=False)
    op.create_table(
        "user_stats",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("total_xp", sa.Integer(), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False),
        sa.Column("longest_streak", sa.Integer(), nullable=False),
        sa.Column("streak_freezes", sa.Integer(), nullable=False),
        sa.Column("last_active_local_date", sa.Date(), nullable=True),
        sa.Column("embedding_model_name", sa.String(length=120), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "worlds",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_table(
        "xp_events",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=200), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("source_id", sa.String(length=120), nullable=True),
        sa.Column("xp_delta", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_table(
        "youtube_channels_cache",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("channel_name", sa.String(length=200), nullable=False),
        sa.Column("channel_id", sa.String(length=64), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_name"),
    )
    op.create_table(
        "nodes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("world_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("is_boss_fight", sa.Boolean(), nullable=False),
        sa.Column("domain_tag", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="LOCKED", nullable=False),
        sa.Column("mastery_score", sa.Integer(), server_default="0", nullable=False),
        sa.Column("prerequisites_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("verification_tracks_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("root_cause_tags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("youtube_query", sa.Text(), nullable=False),
        sa.Column("preferred_channels_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("official_docs_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("starter_lexicon_terms_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('LOCKED', 'AVAILABLE', 'BRIEF_READ', 'MASTERED', 'RUSTY')", name="ck_nodes_status"
        ),
        sa.CheckConstraint("mastery_score BETWEEN 0 AND 100", name="ck_nodes_mastery_score"),
        sa.ForeignKeyConstraint(["world_id"], ["worlds.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(op.f("ix_nodes_world_id"), "nodes", ["world_id"], unique=False)
    op.create_table(
        "exercises",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("track", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("root_cause_tags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("prompt_markdown", sa.Text(), nullable=False),
        sa.Column("starter_code", sa.Text(), nullable=False),
        sa.Column("reference_solution", sa.Text(), nullable=False),
        sa.Column("test_suite", sa.Text(), nullable=False),
        sa.Column("rubric_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("is_vault_generated", sa.Boolean(), nullable=False),
        sa.Column("validated_in_sandbox", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "track IN ('python_pytest', 'postgres_sql', 'audit_or_design')", name="ck_exercises_track"
        ),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_exercises_node_id"), "exercises", ["node_id"], unique=False)
    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("brief_markdown", sa.Text(), nullable=False),
        sa.Column("mermaid_code", sa.Text(), nullable=False),
        sa.Column("failure_modes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('english', coalesce(brief_markdown, ''))", persisted=True),
            nullable=False,
        ),
        sa.Column("embedding", pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("node_id"),
    )
    op.create_index(
        "ix_lessons_embedding_hnsw",
        "lessons",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index("ix_lessons_search_tsv", "lessons", ["search_tsv"], unique=False, postgresql_using="gin")
    op.create_table(
        "lexicon_terms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("term", sa.String(length=200), nullable=False),
        sa.Column("synonyms_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("definition", sa.Text(), nullable=False),
        sa.Column("scenario_prompt", sa.Text(), nullable=False),
        sa.Column("ease_factor", sa.Float(), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("repetitions", sa.Integer(), nullable=False),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('english', coalesce(term, '') || ' ' || coalesce(definition, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.Column("embedding", pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=True),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_lexicon_terms_embedding_hnsw",
        "lexicon_terms",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index(op.f("ix_lexicon_terms_node_id"), "lexicon_terms", ["node_id"], unique=False)
    op.create_index(
        "ix_lexicon_terms_search_tsv", "lexicon_terms", ["search_tsv"], unique=False, postgresql_using="gin"
    )
    op.create_table(
        "mentor_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mentor_messages_node_id"), "mentor_messages", ["node_id"], unique=False)
    op.create_table(
        "mentor_summaries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("up_to_message_id", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("node_id"),
    )
    op.create_table(
        "node_videos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("youtube_id", sa.String(length=32), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("channel_name", sa.String(length=200), nullable=False),
        sa.Column("duration_sec", sa.Integer(), nullable=True),
        sa.Column("watched", sa.Boolean(), nullable=False),
        sa.Column("timestamp_notes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_manual", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_node_videos_node_id"), "node_videos", ["node_id"], unique=False)
    op.create_table(
        "exercise_attempts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("exercise_id", sa.Integer(), nullable=False),
        sa.Column("user_submission", sa.Text(), nullable=False),
        sa.Column("defense_question", sa.Text(), nullable=True),
        sa.Column("defense_answer", sa.Text(), nullable=True),
        sa.Column("sandbox_stdout", sa.Text(), nullable=True),
        sa.Column("sandbox_passed", sa.Boolean(), nullable=True),
        sa.Column("runtime_ms", sa.Integer(), nullable=True),
        sa.Column("ai_eval_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_exercise_attempts_exercise_id"), "exercise_attempts", ["exercise_id"], unique=False
    )
    op.create_table(
        "mistakes_vault",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("root_cause_tag", sa.String(length=80), nullable=False),
        sa.Column("source_attempt_id", sa.Integer(), nullable=True),
        sa.Column("context_summary", sa.Text(), nullable=False),
        sa.Column("consecutive_passes", sa.Integer(), nullable=False),
        sa.Column("last_passed_local_date", sa.Date(), nullable=True),
        sa.Column("last_generated_local_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["source_attempt_id"], ["exercise_attempts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_mistakes_vault_embedding_hnsw",
        "mistakes_vault",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index(
        op.f("ix_mistakes_vault_root_cause_tag"), "mistakes_vault", ["root_cause_tag"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_mistakes_vault_root_cause_tag"), table_name="mistakes_vault")
    op.drop_index(
        "ix_mistakes_vault_embedding_hnsw",
        table_name="mistakes_vault",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.drop_table("mistakes_vault")
    op.drop_index(op.f("ix_exercise_attempts_exercise_id"), table_name="exercise_attempts")
    op.drop_table("exercise_attempts")
    op.drop_index(op.f("ix_node_videos_node_id"), table_name="node_videos")
    op.drop_table("node_videos")
    op.drop_table("mentor_summaries")
    op.drop_index(op.f("ix_mentor_messages_node_id"), table_name="mentor_messages")
    op.drop_table("mentor_messages")
    op.drop_index("ix_lexicon_terms_search_tsv", table_name="lexicon_terms", postgresql_using="gin")
    op.drop_index(op.f("ix_lexicon_terms_node_id"), table_name="lexicon_terms")
    op.drop_index(
        "ix_lexicon_terms_embedding_hnsw",
        table_name="lexicon_terms",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.drop_table("lexicon_terms")
    op.drop_index("ix_lessons_search_tsv", table_name="lessons", postgresql_using="gin")
    op.drop_index(
        "ix_lessons_embedding_hnsw",
        table_name="lessons",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.drop_table("lessons")
    op.drop_index(op.f("ix_exercises_node_id"), table_name="exercises")
    op.drop_table("exercises")
    op.drop_index(op.f("ix_nodes_world_id"), table_name="nodes")
    op.drop_table("nodes")
    op.drop_table("youtube_channels_cache")
    op.drop_table("xp_events")
    op.drop_table("worlds")
    op.drop_table("user_stats")
    op.drop_index(op.f("ix_llm_traces_created_at"), table_name="llm_traces")
    op.drop_table("llm_traces")
    op.drop_index(op.f("ix_llm_response_cache_expires_at"), table_name="llm_response_cache")
    op.drop_table("llm_response_cache")
