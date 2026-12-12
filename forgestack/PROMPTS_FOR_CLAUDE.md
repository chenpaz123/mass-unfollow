# PROMPTS_FOR_CLAUDE.md — Phase-by-Phase Execution Guide

Drop this entire starter folder into your project directory, run `git init`, copy `.env.example` to `.env`, and add your OpenRouter Prepaid API key. Then feed Claude **one phase prompt at a time**. Do not advance until every item in the Definition of Done passes and you commit the checkpoint.

---

## Pre-Flight Setup (Run Once in Terminal)
```bash
git init
cp .env.example .env
# Edit .env with your OpenRouter Prepaid API key & DB passwords
# Also update the password in infra/postgres/init_db.sql if you changed SANDBOX_DB_PASSWORD
chmod +x scripts/backup.sh
git add SPEC.md CLAUDE.md PROMPTS_FOR_CLAUDE.md .env.example .gitignore seed/ infra/ scripts/
git commit -m "chore: add ForgeStack spec, guardrails, curriculum seed, and postgres init"
```

---

## Phase 1 Prompt — Foundation, Docker, Migrations & Skill Tree
> Read `SPEC.md`, `CLAUDE.md`, `seed/curriculum_seed.json`, and `infra/postgres/init_db.sql` completely before writing any code.
>
> Implement **ONLY Phase 1 (Foundation, Docker, Migrations & Skill Tree)**:
> 1. Create `docker-compose.yml` with `postgres` (`pgvector/pgvector:pg16`, mounting `infra/postgres/init_db.sql`), `backend` (FastAPI), and `frontend` (React+Vite+Tailwind served behind Nginx proxying `/api/`). Keep `postgres` and `backend` on an internal network with NO host-exposed DB port; expose ONLY the frontend Nginx port via `APP_PORT`. Ensure `sandbox_user` password syncs cleanly with `SANDBOX_DB_PASSWORD`.
> 2. Implement all core SQLAlchemy 2.0 async models from `SPEC.md` Section 8 (including `vector(768)` columns and `GENERATED ALWAYS AS (to_tsvector(...)) STORED` columns) and create the initial Alembic migration. Never use `create_all()`.
> 3. Build an idempotent startup seed loader reading `seed/curriculum_seed.json` (6 Worlds, 30 Learning Nodes, 6 Boss Fights) and initializing `user_stats` (`user_id=1`).
> 4. Implement optional `APP_ACCESS_KEY` auth gate + core read endpoints (`/api/v1/health`, `/api/v1/worlds`, `/api/v1/stats`).
> 5. Build the Tactical Gamified Dark Mode React shell (`#0B0F17` canvas, `#111827` cards), top HUD bar, and interactive 6-World Skill Tree map rendering real node lock states from the API.
> 6. Write Phase 1 backend `pytest` tests (`LLM_MOCK_MODE=true`).
>
> Run the full Definition of Done from `CLAUDE.md` (`docker compose up -d --build`, `alembic upgrade head`, `pytest -v`, `npm run typecheck && npm run build`, and API smoke tests) and report real command outputs before finishing.

---

## Phase 2 Prompt — Lesson Engine, Curated YouTube, Mermaid & Study Mentor
> Phase 1 is committed and green. Read `SPEC.md` Sections 5A, 6, and Phase 2 exit criteria, plus `CLAUDE.md`.
>
> Implement **ONLY Phase 2 (Lesson Engine, Curated YouTube, Mermaid & Study Mentor)**:
> 1. Build the unified `LLMService` + `token_optimizer.py` using the async `openai` SDK pointed at `OPENROUTER_BASE_URL` with `extra_body={"usage": {"include": True}}`, `MockLLMClient` when `LLM_MOCK_MODE=true`, input normalization & minified JSON payloads, `llm_response_cache` lookup by normalized SHA-256 key, task-specific `max_tokens` caps, Dual Circuit Breaker (`DAILY_BUDGET_USD` + `MONTHLY_BUDGET_USD` returning HTTP 429 on breach), and automatic `llm_traces` logging (including `cache_hit`).
> 2. Place all versioned prompts in `backend/app/prompts/` (Combat Brief generator, Mermaid syntax repair, Study Mentor, rolling summary compressor).
> 3. Implement `POST /api/v1/nodes/{id}/generate` guarded by per-node `asyncio.Lock` + `ON CONFLICT DO NOTHING`, using ONE consolidated `STRONG_MODEL` call to generate Combat Brief + Mermaid + Failure Modes + Lexicon Terms together, streaming SSE Stage Events (`generating_brief`, `fetching_videos`, `done`), and caching results in `lessons` and `lexicon_terms`.
> 4. Implement quota-safe YouTube Data API v3 fetching (`youtube_channels_cache` + `videoDuration=medium` + `videos.list` duration check), persistent timestamped notes (`MM:SS`), and graceful degradation + manual YouTube URL add when `YOUTUBE_API_KEY` is unset.
> 5. Build the Lesson screen in React: Combat Brief, Mermaid diagram wrapped in an Error Boundary with a `"Fix Diagram"` button, Curated Video & Notes panel, and Study Mode Mentor side drawer with SSE token streaming and 6-message sliding window + rolling summary.
> 6. Add comprehensive offline `pytest` coverage (including Circuit Breaker 429 test and concurrent generation lock test).
>
> Run the full Definition of Done from `CLAUDE.md` and report actual outputs.

---

## Phase 3 Prompt — Isolated Sandboxes, Self-Validating Gate & Exercise Workspace
> Phase 2 is committed and green. Read `SPEC.md` Sections 2, 5B, 6 (Zero-LLM First), and Phase 3 exit criteria, plus `CLAUDE.md`.
>
> Implement **ONLY Phase 3 (Isolated Sandboxes, Self-Validating Gate & Exercise Workspace)**:
> 1. Build the hardened `runner/` service (`code-runner`) attached ONLY to `sandbox_net` (`internal: true`) — non-root, `read_only: true`, tmpfs `/tmp`, `cap_drop: [ALL]`, `no-new-privileges:true`, `256m` memory cap, `0.5` CPU cap, `10s` timeout, `resource.setrlimit`, closed package list (`pytest`, `pytest-asyncio`, `httpx`, `fastapi`, `pydantic`, `aiosqlite`, `fakeredis`).
> 2. Build the `sandbox_db` SQL/DDL runner creating ephemeral `run_<uuid>` schemas as `sandbox_user` (`statement_timeout=2000ms`), supporting row assertions and `EXPLAIN (ANALYZE, FORMAT JSON)` plan assertions, dropping the schema in `finally`. Enforce in prompts that indexing challenges seed 20,000–50,000 rows via `generate_series` + `ANALYZE`.
> 3. Implement the **Self-Validating Exercise Gate**: execute LLM-generated `reference_solution` against `test_suite` inside the live sandbox before saving (max 2 self-repair retries; normalize tracebacks and aggregate repeated identical error lines via `token_optimizer.py` before sending errors back to the LLM; graceful degradation card on failure).
> 4. Implement `audit_or_design` grading via strict Pydantic LLM-as-a-Judge (`score`, `passed >= 75`, `missed_edge_cases`, `root_cause_tags`, `blunt_critique`, `follow_up_question`).
> 5. Build the Monaco Editor workspace + live Terminal Console in React. Enforce Zero-LLM First: failing sandbox runs display raw test output only; add opt-in `"Ask Mentor for a Hint"` and post-pass `"Get Code Review"` buttons.
> 6. Add integration tests verifying `code-runner` isolation (no internet, no postgres reachability), SQL `EXPLAIN ANALYZE` validation, and the Self-Validating Gate.
>
> Run the full Definition of Done from `CLAUDE.md` and report actual outputs.

---

## Phase 4 Prompt — Practice Hub, Gamification & Two-Stage Boss Fights
> Phase 3 is committed and green. Read `SPEC.md` Sections 4, 5C, 7, and Phase 4 exit criteria, plus `CLAUDE.md`.
>
> Implement **ONLY Phase 4 (Practice Hub, Gamification & Two-Stage Boss Fights)**:
> 1. Implement the Gamification service: asymmetric 20/80 XP awards with `UNIQUE idempotency_key` in `xp_events`, level formula `floor((total_xp / 100) ** 0.65) + 1`, `APP_TIMEZONE` Daily Streak + Streak Freezes (1 per 1,000 XP, max 2), and 14-day Rust Decay checks.
> 2. Build **Tech Lexicon** with SM-2 spaced repetition (`ease_factor`, `interval_days`, `repetitions`, `next_review_at`) and both drill modes: deterministic `$0` Scenario-to-Term matching + `FAST_MODEL` 2-Sentence Interview Explanation grading.
> 3. Build **Post-Mortem Vault**: auto-capture failed exercises by `root_cause_tag`, dynamically generate a brand-new sandbox-validated scenario when practicing (max 1 regeneration per tag per day), and enforce the 2-consecutive-passes on 2 distinct calendar days (`APP_TIMEZONE`) clear rule.
> 4. Build **Daily Shift** (5–10 min mixed session strictly from unlocked nodes prioritizing `RUSTY` nodes) and the **Two-Stage Boss Fight** flow (Stage 1 sandbox/rubric submission -> Stage 2 mandatory targeted defense follow-up -> world unlock). Aggregate learner history/weaknesses in PostgreSQL (`GROUP BY root_cause_tag`, `COUNT`, `AVG`) before injecting compact summaries into prompts—never dump raw history rows.
> 5. Wire all Practice Hub views, Boss Fight UI, and live HUD updates cleanly in React, plus full offline `pytest` unit tests for SM-2, timezone streak boundaries, XP idempotency, and Vault clear rules.
>
> Run the full Definition of Done from `CLAUDE.md` and report actual outputs.

---

## Phase 5 Prompt — Semantic Layer (`pgvector`), Hybrid Search & LLMOps Telemetry
> Phase 4 is committed and green. Read `SPEC.md` Sections 2, 5C, 6, 8, and Phase 5 exit criteria, plus `CLAUDE.md`.
>
> Implement **ONLY Phase 5 (Semantic Layer, Hybrid Search & LLMOps Telemetry)**:
> 1. Add `ollama` + one-shot `ollama-init` (`ollama pull nomic-embed-text`) with healthcheck to `docker-compose.yml` (internal network only). Implement `EmbeddingService` supporting `EMBEDDING_PROVIDER=ollama` (`$0`) or `openrouter` (768 dims), with batched `embed_batch(texts)` calls, normalized SHA-256 `content_hash` caching, and `POST /api/v1/system/reindex-embeddings`.
> 2. Create HNSW (`vector_cosine_ops`) and GIN (`search_tsv`) indexes via a clean Alembic migration and populate embeddings for lessons, lexicon terms, and vault mistakes.
> 3. Implement Global Hybrid Search (`GET /api/v1/search/hybrid?q=...`) using a single PostgreSQL query combining `tsvector` (`ts_rank_cd`) and `pgvector` cosine distance via Reciprocal Rank Fusion (`1 / (60 + rank)`), wired to a `Cmd/Ctrl + K` modal in React.
> 4. Add Cross-World Mistake Similarity callouts in the Post-Mortem Vault using `pgvector` cosine similarity.
> 5. Build the **Skill Radar** (8 engineering domains via Recharts) and **Engine Telemetry** dashboard (`llm_traces` + `llm_response_cache`: daily/monthly spend vs. budget caps, cache hit rate, token breakdown, cached tokens, latency P50/P95, retry rates).
> 6. Verify `scripts/backup.sh` creates a valid compressed `pg_dump` backup, and run the full Definition of Done from `CLAUDE.md`.
