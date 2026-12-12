# SPEC.md — ForgeStack: Gamified Backend & Applied AI Engineering Platform

## 1. Product Vision & Scope
**ForgeStack** is a single-user, self-hosted, all-English (LTR) gamified engineering learning and practice platform modeled after Duolingo's habit engine (Path + Practice Hub: Daily Shift, Mistakes Vault, Vocabulary Lexicon) adapted for **Product-Minded Backend Engineering & Applied AI**.

**Core Design Principle (Anti-Fake-Dopamine):**
No passive trivia or multiple-choice quizzes that reward illusion of competence. Every learning node combines concise, high-signal engineering briefs and curated media with **real code/SQL execution inside isolated sandboxes** or rubric-enforced architectural audits.

---

## 2. Tech Stack & Non-Negotiable Architecture Decisions
- **Language & Content:** Strictly English (LTR) across UI, generated lessons, exercises, prompts, and evaluations.
- **Backend:** Python 3.12+, FastAPI (fully async), Pydantic v2 (strict validation), SQLAlchemy 2.0 (async), Alembic (ALL schema changes via migrations; NEVER call `Base.metadata.create_all()`).
- **Database:** Single PostgreSQL 16 container (`pgvector/pgvector:pg16`) hosting TWO isolated databases initialized via `infra/postgres/init_db.sql`:
  1. `app_db` — Application state, `pgvector` HNSW indexes (`vector(768)`), and PostgreSQL `tsvector` full-text search indexes (`GIN`).
  2. `sandbox_db` — Restricted database owned/accessed by `sandbox_user` (zero privileges on `app_db`, `statement_timeout = '2000ms'`, `lock_timeout = '1000ms'`, `work_mem = '16MB'`) used solely for running user SQL and `EXPLAIN ANALYZE` exercises inside ephemeral per-run schemas (`run_<uuid>`).
- **Code Execution Sandbox (`runner/`):** Separate hardened Python 3.12 container (`code-runner`) running a tiny internal FastAPI execution bridge on port `8001`.
  - **Network Isolation (CRITICAL):** Connected ONLY to a dedicated Docker network `sandbox_net` configured with `internal: true`. It has **ZERO internet access** and **ZERO access to PostgreSQL or API keys**. Never mount `/var/run/docker.sock`. The `backend` attaches to both `app_net` and `sandbox_net` to call `http://code-runner:8001/execute`.
  - **Container & Process Hardening:** Non-root user, `read_only: true`, writable `/tmp` tmpfs (`64m`, `noexec` omitted only if needed by python imports—prefer writing `.py` files to `/tmp` executed by system python), `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, memory limit `256m`, CPU limit `0.5`, hard `10s` execution timeout, plus `resource.setrlimit` inside each subprocess (CPU time, address space, max processes to prevent fork bombs). Temp directory deleted in `finally`.
  - **Closed Library Whitelist:** `pytest`, `pytest-asyncio`, `httpx`, `fastapi`, `pydantic`, `aiosqlite`, `fakeredis`. Exercise generator prompts MUST restrict imports strictly to the Python stdlib + this exact list.
- **Embeddings Service:** Local `ollama` container running `nomic-embed-text` (**768 dimensions**, `$0` cost) paired with a one-shot `ollama-init` service that pulls the model and gates backend startup via `healthcheck` + `depends_on: condition: service_healthy`. Switchable via `EMBEDDING_PROVIDER` (`ollama` | `openrouter`) while preserving fixed `vector(768)` schema compatibility.
- **Frontend:** React 18 + Vite + TypeScript + Tailwind CSS, **Monaco Editor** for coding/SQL challenges, **Mermaid.js** (wrapped in an Error Boundary with a `"Fix Diagram"` button), and **Recharts** for Skill Radar & LLMOps telemetry.
- **Streaming:** Server-Sent Events (SSE):
  - Lesson generation streams **Stage Events** (`generating_brief`, `fetching_videos`, `validating_exercises`, `embedding`, `done`) — never raw partial JSON.
  - Study Mode Mentor streams **live tokens**.
- **Single-User Auth & Port Isolation:** Single user (`user_id = 1`). Optional lightweight gate via `APP_ACCESS_KEY` env var (if set, renders clean login screen issuing an HTTP-only cookie; if empty, auto-enters). In `docker-compose.yml`, ONLY the frontend Nginx reverse proxy exposes a host port (e.g., `127.0.0.1:8080:80` or configurable `APP_PORT`); `postgres`, `code-runner`, `ollama`, and `backend` stay strictly internal.
- **Timezone:** All streak boundaries and Vault "2 distinct calendar days" rules MUST use `APP_TIMEZONE` (default `Asia/Jerusalem`), never raw UTC.

---

## 3. UI/UX Direction — "Tactical Gamified Dark Mode"
Blend **Linear / IDE precision** with **Boot.dev / Duolingo habit feedback**:
- **Palette:** Deep obsidian canvas (`#0B0F17`), elevated surface cards (`#111827`), crisp 1px borders (`#1F2937`), clean sans UI font + monospace font for code, logs, SQL plans, and metrics.
- **Visual Skill Tree:** Interactive 6-World progression map with distinct glowing node states:
  - `LOCKED` (muted slate), `AVAILABLE` (electric cyan), `BRIEF_READ` (indigo), `MASTERED` (emerald), `RUSTY` (amber pulsing indicator), `BOSS_FIGHT` (crimson/gold crest).
- **Persistent Top HUD:** Current Level, XP progress bar with smooth animation, Daily Streak flame counter + Streak Freeze shield count, daily LLM budget indicator (e.g., `$0.04 / $0.75`), and `Cmd/Ctrl + K` Hybrid Search modal.
- **Workspace View:** Split layout with problem brief on one side, Monaco Editor on the other, and a live Terminal Console underneath displaying real `pytest` / PostgreSQL output, per-test pass/fail badges, and runtime in ms.

---

## 4. Curriculum Structure & State Machine
Seeded idempotently at startup from `seed/curriculum_seed.json`: **6 Worlds, 30 Learning Nodes, and 6 Boss Fights (36 nodes total)**.

1. **World 1 — Backend Core & Data Integrity:** PostgreSQL modeling & indexes, `EXPLAIN ANALYZE`, ACID transactions & locks, REST/Auth/RBAC, Idempotency & Pytest, Boss Fight (Concurrency-Safe Ledger API).
2. **World 2 — Asynchrony, Queues & Resilience:** Python asyncio & pools, Redis & task queues, Retries/Backoff/DLQ, Caching & N+1, Structured logging & observability, Boss Fight (Crash-Proof Async Worker).
3. **World 3 — Production Ownership:** Hardened multi-stage Docker, Compose networking/healthchecks, GitHub Actions CI, AWS essentials & IAM, Zero-downtime migrations/secrets/rollbacks, Boss Fight (Production Hardening & Rollback Drill).
4. **World 4 — AI Engineering & Deep RAG:** LLM mechanics & prompt caching, Structured outputs & Pydantic, Embeddings/`pgvector`/HNSW, Chunking & Hybrid Search (BM25 + RRF), Reranking/RBAC-RAG/Fine-Tuning trade-offs, Boss Fight (Permission-Aware Hybrid RAG Engine).
5. **World 5 — Agents, Security, Evals & LLMOps:** Tool calling & MCP, Workflows vs. autonomous agents, Context compaction & memory, Prompt injection defense & Human-in-the-loop, Golden datasets/LLM-as-a-Judge/Model routing/Tracing, Boss Fight (Audited Multi-Tool Agent with CI Eval Gate).
6. **World 6 — Capstone: Integrated System Design & AI Code Auditing:** Hybrid deterministic+probabilistic systems, Latency/token-cost trade-offs, Auditing AI backend code, Auditing AI agent/RAG code, Incident triage & blast radius, Final Boss (End-to-End Platform Design + 5-Flaw Code Audit).

### Node State Machine
`LOCKED` -> `AVAILABLE` -> `BRIEF_READ` (20% XP) -> `MASTERED` (100% XP) -> `RUSTY` (after `RUST_DECAY_DAYS=14` without review)
- Completing all prerequisites transitions a `LOCKED` node to `AVAILABLE`.
- Completing all 5 learning nodes in a world unlocks its Boss Fight; completing a Boss Fight marks the world complete and unlocks dependent worlds.

---

## 5. Core Functional Modules

### Module A: The Path (Lazy-Generated Lessons + Curated Media + Mentor)
- **Concurrency-Safe Lazy Generation:** Triggered explicitly via `POST /api/nodes/{id}/generate` (never as a `GET` side-effect, avoiding React StrictMode double-fires). Backend guards generation with a per-`node_id` `asyncio.Lock` + `ON CONFLICT DO NOTHING` in PostgreSQL. Once cached, subsequent loads are instant and `$0`.
- **Lesson Content:**
  1. **Combat Brief:** Problem solved, architectural flow + Mermaid diagram (prompt strictly enforces quoted node labels to prevent syntax breaks), and 3 Real-World Production Failure Modes.
  2. **Curated Video Panel (YouTube Data API v3):**
     - LLM NEVER invents video URLs.
     - Quota-safe flow: For each node's 1–2 `preferred_channels` from `curriculum_seed.json`, resolve channel handle/name once (`channels.list` or cached in `youtube_channels_cache`), run `search.list` with `videoDuration=medium` (blocks Shorts automatically), verify exact duration (4–30 min) via a single `videos.list` call, and cache results permanently in `node_videos`.
     - **Graceful Degradation:** If `YOUTUBE_API_KEY` is unset or quota is hit, lesson generation still succeeds cleanly and shows official documentation links + a manual `"Add YouTube URL"` input.
     - Includes timestamped personal notes (`MM:SS`) per video.
  3. **Study Mode Mentor (Side Drawer):** Token-streamed chat aware of the current Combat Brief and user notes. System prompt forbids giving direct solutions to uncompleted exercises.
  4. **Lock-In Exercises (2–3 per node):** Must pass to reach `MASTERED`.
- **Two-Stage Boss Fight:**
  1. **Submission:** Real sandbox code/SQL check (where applicable) + architectural explanation graded against a strict rubric.
  2. **Defense Turn:** Even after passing Stage 1, the Tech Lead AI asks **1 targeted production edge-case follow-up** specifically attacking the user's own submission. Passing the defense unlocks the next world.

### Module B: Hybrid Verification Engine & Self-Validating Gate
Three verification tracks:
1. **`python_pytest`:** Code + visible/hidden tests sent to `code-runner`. Passes ONLY on exit code `0`.
2. **`postgres_sql`:** Backend creates schema `run_<uuid>` in `sandbox_db`, runs fixture DDL/seed, executes user SQL/DDL, verifies output rows and/or parses `EXPLAIN (ANALYZE, FORMAT JSON)` assertions (e.g., Index Scan vs. Seq Scan), and drops schema in `finally`.
   - **CRITICAL `EXPLAIN ANALYZE` RULE:** Any indexing/performance SQL exercise MUST seed **20,000–50,000 synthetic rows** using `generate_series(...)` and execute `ANALYZE <table_name>;` before running the user's query; otherwise PostgreSQL's planner will legitimately prefer `Seq Scan` on small tables and break valid solutions.
3. **`audit_or_design`:** Code audits, Dockerfile/CI reviews (augmented with static YAML/Dockerfile linting where applicable), and System Design graded by **LLM-as-a-Judge** returning strict Pydantic JSON:
   - `score: int (0-100)`
   - `passed: bool (score >= 75)`
   - `missed_edge_cases: list[str]`
   - `root_cause_tags: list[str]`
   - `blunt_critique: str`
   - `follow_up_question: str | None`

**Self-Validating Exercise Gate (MANDATORY):**
Whenever the LLM generates a `python_pytest` or `postgres_sql` exercise, it MUST output `starter_code`, `reference_solution`, and `test_suite`. Before persisting to `app_db`, the backend **executes `reference_solution` against `test_suite` inside the live sandbox**. On failure, feed the exact traceback back to the LLM and retry up to **2 times**.
- **Graceful Degradation:** If an individual exercise still fails validation after 2 retries, save the rest of the lesson and valid exercises cleanly, and render a `"Retry Exercise Generation"` card for the failed slot.

### Module C: Practice Hub
1. **Daily Shift (5–10 min):** One-click session assembled strictly from unlocked/mastered nodes (prioritizing `RUSTY` nodes):
   - 2 due Tech Lexicon cards (SM-2).
   - 1 Code Audit or `python_pytest`/`postgres_sql` bug-fix exercise.
   - 1 short "What Breaks in Production?" scenario.
2. **Post-Mortem Vault (Mistakes):**
   - Failed attempts log their `root_cause_tag` (e.g., `race_condition`, `sql_n_plus_one`, `prompt_injection`) + 768-dim embedding.
   - **No Recycled Questions:** Drilling a Vault item dynamically generates a **brand-new scenario** for the same `root_cause_tag` (validated through the sandbox gate, capped at 1 fresh regeneration per tag per day to save tokens).
   - **Clear Rule:** 2 consecutive passes on **2 distinct calendar days** (evaluated in `APP_TIMEZONE`).
   - **Cross-World Semantic Link:** Queries `pgvector` cosine distance to surface related mistakes from earlier worlds.
3. **Tech Lexicon + Global Hybrid Search (`Cmd+K`):**
   - Auto-populated when lessons generate; reviewed via **SM-2** (`ease_factor`, `interval_days`, `repetitions`, `next_review_at`).
   - Two drill modes:
     - *Scenario-to-Term:* Deterministic Python match + synonym check (`0` LLM tokens).
     - *2-Sentence Interview Explanation:* Graded by `FAST_MODEL`.
   - **Hybrid Search (Single SQL Query):** Combines `tsvector` full-text ranking (`ts_rank_cd`) and `pgvector` HNSW cosine ranking using **Reciprocal Rank Fusion (`1 / (60 + rank)`)** across `lessons`, `lexicon_terms`, and `mistakes_vault`.

---

## 6. AI Layer, Token-Saving Architecture & Mini-LLMOps
- **Unified Provider-Agnostic Client:** Uses the official `openai` async SDK pointed at `OPENROUTER_BASE_URL` (default `https://openrouter.ai/api/v1`) with `extra_body={"usage": {"include": True}}` so actual USD cost is captured directly from OpenRouter into `llm_traces` (with fallback local rate table if omitted).
- **Offline Zero-Cost Test Mode (`LLM_MOCK_MODE=true`):** Injects a deterministic `MockLLMClient` so `pytest` runs completely offline in `< 2s` at `$0` cost.
- **Prompt Versioning:** All prompts live as dedicated files under `backend/app/prompts/` (never inline inside FastAPI route handlers). Lessons and exercises store `prompt_version`.

### Five Mandatory Token & Budget Protection Layers
1. **Zero-LLM First:**
   - Failing sandbox tests shows raw `pytest`/Postgres output ONLY — no automatic AI explanation unless the user clicks `"Ask Mentor for a Hint"`.
   - Passing sandbox tests awards XP immediately — AI code review runs ONLY if the user clicks `"Get Code Review"`.
   - Scenario-to-Term Lexicon drills use deterministic Python matching (`$0`).
   - Embeddings use SHA-256 `content_hash` caching (skip re-embedding unchanged text) + `$0` local Ollama default.
2. **Input Normalization & Normalized Response Caching (`backend/app/services/token_optimizer.py`):**
   - **Text, Log & Traceback Normalization:** Before sending any user input, SQL output, or `pytest` failure to an LLM (including Self-Validating Gate retries and opt-in Mentor Hints), deterministically strip ANSI color escape codes, trim trailing whitespace, collapse excessive blank lines, remove noisy stdlib/framework traceback frames (keep user-code frames + assertion/exception summary only), and enforce a hard character cap (`1,500 chars` for tracebacks/logs).
   - **Payload Normalization & Minification:** NEVER send pretty-printed JSON (`indent=2`) or internal DB metadata (`id`, `created_at`, `updated_at`, `content_hash`) to the LLM. Project inputs strictly to allowlisted fields serialized as compact minified JSON (`separators=(",", ":")`) or dense key-value lines.
   - **Normalized Cache Key (`llm_response_cache`):** For repeatable tasks (lexicon interview grading, Mermaid syntax fixes, common error hints), normalize the input text (lowercase, collapsed whitespace, trimmed punctuation), hash `(task_type, model_name, prompt_version, normalized_input)` with SHA-256, and check PostgreSQL `llm_response_cache` (with TTL) before calling OpenRouter.
3. **Call & Data Aggregation (`Aggregate Before Prompting`):**
   - **SQL-First Context Aggregation:** NEVER pass raw lists of historical DB rows (e.g., raw `exercise_attempts`, `mistakes_vault` entries, or `llm_traces`) to an LLM. Aggregate in PostgreSQL first (`GROUP BY root_cause_tag`, `COUNT(*)`, `AVG(score)`, top-3 weakest domains) and inject only a compact pre-aggregated learner summary (`<= 100 tokens`) into Daily Shift, Mentor, or Boss Defense prompts.
   - **Consolidated Multi-Artifact Generation (Call Batching):** Combine artifacts sharing the same system prompt and node context into a single LLM call instead of multiple sequential calls — specifically, **Lesson Generation** MUST produce Combat Brief + Mermaid diagram + Failure Modes + Lexicon Terms in **one consolidated `STRONG_MODEL` call** (paying shared input tokens once, not 4 times).
   - **Repeated Error Aggregation:** Before passing sandbox output into retries or hints, collapse repeated identical failure/assertion lines into frequency summaries (e.g., `AssertionError: balance mismatch [x12]`).
   - **Batched Embeddings:** Always compute embeddings via `embed_batch(texts)` in a single batched request per lesson/sync rather than N individual HTTP calls.
4. **Context Budgeting, Prompt Caching & 80/20 Routing:**
   - Mentor chat uses a **Sliding Window**: sends ONLY the last **6 messages** + a compressed rolling summary (`<= 150 tokens`) + current Combat Brief.
   - Prompts place static prefixes (System Prompt + Brief + Rubric) first to maximize provider-side Prompt Caching.
   - ~80% of routine calls route to `FAST_MODEL`; `STRONG_MODEL` is reserved for one-time consolidated lesson/test generation, audits, and Boss Fights. Max 3 manual node regenerations per day.
   - Hard `max_tokens` caps per task:
     - `lesson_generation` (consolidated brief + diagram + failures + lexicon): `STRONG_MODEL`, `max_tokens=2200`
     - `exercise_generation`: `STRONG_MODEL`, `max_tokens=1600`
     - `boss_or_audit_judge`: `STRONG_MODEL`, `max_tokens=600`
     - `mentor_chat` / `hint`: `FAST_MODEL`, `max_tokens=400`
     - `lexicon_grade` / `mermaid_fix` / `summary`: `FAST_MODEL`, `max_tokens=180`
5. **Dual Circuit Breaker:** Before every LLM call, sum today's and this month's `cost_usd` in `llm_traces`. If exceeding `DAILY_BUDGET_USD` (default `0.75`) or `MONTHLY_BUDGET_USD` (default `8.00`), immediately return `HTTP 429` (`Budget Cap Reached`) while keeping all cached lessons, sandboxes, videos, and local lexicon drills fully functional. Max 2 auto-retries on JSON/Mermaid/Sandbox failures.

---

## 7. Gamification Rules & Formulas
- **Asymmetric XP:** 20% XP on completing Combat Brief + Video; 80% XP strictly on passing sandbox/rubric exercises and Boss Fights.
- **XP Idempotency:** `xp_events` has a `UNIQUE` `idempotency_key` (e.g., `brief_read:node_1`, `exercise_pass:ex_14`, `daily_shift:2026-11-27`) preventing duplicate XP farming or double-click exploits.
- **Level Formula (Single Source of Truth in Backend):** `level = floor((total_xp / 100) ** 0.65) + 1`.
- **Streak & Freezes:** Increments once per local calendar day (`APP_TIMEZONE`) upon completing a Daily Shift or passing >=1 Lock-In/Vault exercise. Every `1,000 XP` grants 1 Streak Freeze (max 2 stored).
- **Skill Radar:** Aggregates pass rates across 8 domains: `SQL`, `Concurrency`, `Security`, `Async/Queues`, `Docker/CI`, `RAG`, `Agents/Evals`, `System Design`.

---

## 8. Database Schema (`app_db` — PostgreSQL 16 + `pgvector`)
All managed strictly via Alembic. Text search columns use `GENERATED ALWAYS AS (to_tsvector('english', ...)) STORED` with `GIN` indexes; vector columns use `vector(768)` with `HNSW (vector_cosine_ops)` indexes.

- `worlds` (`id`, `slug` UNIQUE, `title`, `order_index`, `description`)
- `nodes` (`id`, `world_id`, `slug` UNIQUE, `title`, `order_index`, `is_boss_fight`, `domain_tag`, `status`, `mastery_score`, `prerequisites_json`, `verification_tracks_json`, `root_cause_tags_json`, `youtube_query`, `preferred_channels_json`, `official_docs_json`, `last_reviewed_at`)
- `lessons` (`id`, `node_id` UNIQUE, `brief_markdown`, `mermaid_code`, `failure_modes_json`, `prompt_version`, `content_hash`, `search_tsv` GENERATED, `embedding vector(768)`, `created_at`, `updated_at`)
- `youtube_channels_cache` (`id`, `channel_name` UNIQUE, `channel_id`, `resolved_at`)
- `node_videos` (`id`, `node_id`, `youtube_id`, `title`, `channel_name`, `duration_sec`, `watched`, `timestamp_notes_json`, `is_manual`, `created_at`)
- `lexicon_terms` (`id`, `node_id`, `term`, `synonyms_json`, `definition`, `scenario_prompt`, `ease_factor`, `interval_days`, `repetitions`, `next_review_at`, `content_hash`, `search_tsv` GENERATED, `embedding vector(768)`)
- `exercises` (`id`, `node_id`, `track`, `title`, `root_cause_tags_json`, `prompt_markdown`, `starter_code`, `reference_solution`, `test_suite`, `rubric_json`, `prompt_version`, `is_vault_generated`, `validated_in_sandbox`, `created_at`)
- `exercise_attempts` (`id`, `exercise_id`, `user_submission`, `defense_question`, `defense_answer`, `sandbox_stdout`, `sandbox_passed`, `runtime_ms`, `ai_eval_json`, `score`, `passed`, `created_at`)
- `mistakes_vault` (`id`, `root_cause_tag`, `source_attempt_id`, `context_summary`, `consecutive_passes`, `last_passed_local_date`, `last_generated_local_date`, `status`, `content_hash`, `embedding vector(768)`, `created_at`)
- `xp_events` (`id`, `idempotency_key` UNIQUE, `event_type`, `source_id`, `xp_delta`, `created_at`) — Append-only ledger
- `user_stats` (`id`, `total_xp`, `level`, `current_streak`, `longest_streak`, `streak_freezes`, `last_active_local_date`, `embedding_model_name`)
- `mentor_messages` (`id`, `node_id`, `role`, `content`, `created_at`)
- `mentor_summaries` (`id`, `node_id` UNIQUE, `summary_text`, `up_to_message_id`, `updated_at`)
- `llm_response_cache` (`id`, `cache_key` UNIQUE, `task_type`, `model_name`, `prompt_version`, `response_payload_json`, `hit_count`, `expires_at`, `created_at`)
- `llm_traces` (`id`, `task_type`, `model_name`, `input_tokens`, `output_tokens`, `cached_tokens`, `cache_hit`, `latency_ms`, `cost_usd`, `retry_count`, `status`, `error_message`, `created_at`)

Plus maintenance endpoint: `POST /api/system/reindex-embeddings` to recompute embeddings if the embedding model changes.

---

## 9. Phased Implementation Plan (Strict Sequential Execution)
Build, verify, and commit ONE phase at a time. Never jump ahead.

- **Phase 1 — Foundation, Docker, Migrations & Skill Tree:**
  - `docker-compose.yml` (`postgres` with `init_db.sql`, `backend`, `frontend` via Nginx; internal networks; zero public DB port).
  - SQLAlchemy async models, initial Alembic migration, idempotent `seed/curriculum_seed.json` loader, optional `APP_ACCESS_KEY` gate.
  - Tactical Dark Mode React shell, HUD bar, and interactive 6-World Skill Tree map.
  - *Exit Criteria:* `docker compose up -d --build` healthy; `alembic upgrade head` idempotent; 6 worlds + 30 nodes + 6 Boss Fights render from live API; `pytest` + `npm run typecheck && npm run build` pass.

- **Phase 2 — Lesson Engine, Curated YouTube, Mermaid & Study Mentor:**
  - Unified OpenRouter/OpenAI client + `MockLLMClient` (`LLM_MOCK_MODE`) + `token_optimizer.py` (input normalization, minified JSON payloads, `llm_response_cache`) + Dual Circuit Breaker + `llm_traces` logging + `backend/app/prompts/` folder.
  - `POST /api/nodes/{id}/generate` with `asyncio.Lock`, consolidated single-call lesson+lexicon generation, SSE Stage Events, Pydantic validation, Mermaid Error Boundary + `"Fix Diagram"`.
  - Quota-safe YouTube Data API v3 integration with channel cache, timestamp notes, and manual URL fallback.
  - Study Mode Mentor side drawer with SSE token streaming and 6-message sliding window + rolling summary.
  - *Exit Criteria:* Clicking Node 1.1 generates, caches, and displays Combat Brief, valid Mermaid diagram, videos/docs, and working Mentor chat; second open loads in `<100ms` with 0 LLM calls.

- **Phase 3 — Isolated Sandboxes, Self-Validating Gate & Exercise Workspace:**
  - Hardened `runner/` container (`code-runner` on `sandbox_net` `internal: true`, `setrlimit`, `10s` timeout, closed package list).
  - `sandbox_db` ephemeral schema runner supporting `EXPLAIN (ANALYZE, FORMAT JSON)` with mandatory 20k–50k synthetic rows + `ANALYZE`.
  - Self-Validating Exercise Gate (run `reference_solution` against `test_suite` before saving, max 2 retries with normalized & error-aggregated tracebacks, graceful degradation).
  - Monaco Editor + live test console + Zero-LLM-on-failure rule + opt-in Hint/Review buttons + LLM-as-a-Judge rubric grading.
  - *Exit Criteria:* Solve a real `python_pytest` challenge, a real `postgres_sql` `EXPLAIN ANALYZE` indexing challenge, and an `audit_or_design` challenge end-to-end; verify `code-runner` cannot reach the internet or `postgres`.

- **Phase 4 — Practice Hub, Gamification & Two-Stage Boss Fights:**
  - Asymmetric 20/80 XP ledger with `idempotency_key`, level curve, `APP_TIMEZONE` Streak + Freezes, 14-day Rust Decay.
  - Tech Lexicon auto-extraction + SM-2 scheduler + `$0` Scenario-to-Term drill + Interview Explanation drill.
  - Post-Mortem Vault with `root_cause_tag` fresh scenario regeneration & 2-distinct-day clear rule.
  - Daily Shift assembler + Two-Stage Boss Fight (submission + defense turn fed by SQL-first aggregated weakness profiles, never raw DB row dumps).
  - *Exit Criteria:* Failing a challenge logs to Vault; Vault generates a fresh validated exercise; Daily Shift increments Streak accurately; Boss Fight requires defense turn before unlocking next world.

- **Phase 5 — Semantic Layer (`pgvector`), Hybrid Search & LLMOps Telemetry:**
  - Add `ollama` + `ollama-init` (`nomic-embed-text`, 768 dims) to `docker-compose.yml` + batched (`embed_batch`) SHA-256 hash-cached embedding pipeline + `/api/system/reindex-embeddings`.
  - Global `Cmd+K` Hybrid Search (`tsvector` + `pgvector` HNSW merged via RRF SQL query).
  - Cross-World semantic mistake suggestions in Post-Mortem Vault.
  - Skill Radar chart (8 domains) + Engine Telemetry dashboard (`llm_traces` + `llm_response_cache`: daily/monthly spend, cache hit rate, token breakdown, latency, retry rates).
  - *Exit Criteria:* Hybrid search retrieves both exact technical terms and natural-language concepts; Telemetry reflects real OpenRouter usage; full backup script (`scripts/backup.sh`) verified.
