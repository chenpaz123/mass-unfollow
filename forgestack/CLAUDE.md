# CLAUDE.md — Engineering Rules & Execution Discipline for ForgeStack

You are building **ForgeStack** according to `SPEC.md` (the single source of truth). Follow every rule below strictly without cutting corners.

## 1. Golden Execution Rules
1. **ONE PHASE AT A TIME:** Only implement the phase explicitly requested by the user. Never prematurely scaffold future phases or leave broken stub buttons.
2. **NO SHORTCUTS ON MIGRATIONS:** All PostgreSQL schema changes MUST go through Alembic (`alembic revision --autogenerate` / manual review). NEVER call `Base.metadata.create_all()`.
3. **ZERO MOCK DATA IN PRODUCTION UI:** Every UI component must consume real FastAPI endpoints backed by PostgreSQL.
4. **ZERO-COST OFFLINE TESTS:** All backend `pytest` suites MUST run with `LLM_MOCK_MODE=true` using `MockLLMClient`. Tests must NEVER make paid OpenRouter or live YouTube network calls.
5. **PROMPTS SEPARATED & VERSIONED:** Store all LLM system/user prompts as dedicated files under `backend/app/prompts/` with a `PROMPT_VERSION` constant. Never embed long prompt strings inside route handlers.
6. **STRICT COST, NORMALIZATION, AGGREGATION & LOOP GUARDS:**
   - Every LLM call MUST pass through the central `LLMService` + `token_optimizer.py` (enforcing `DAILY_BUDGET_USD`, `MONTHLY_BUDGET_USD`, `max_tokens` caps, and logging to `llm_traces`).
   - **Normalize before prompting:** Strip ANSI codes/redundant whitespace, trim stdlib traceback frames (cap logs at 1,500 chars), minify JSON payloads (`separators=(",", ":")`) with allowlisted fields only, and check `llm_response_cache` (normalized SHA-256 key) on repeatable tasks.
   - **Aggregate before prompting:** NEVER dump raw DB attempt/mistake rows into prompts — aggregate in PostgreSQL first (`GROUP BY`, `COUNT`, `AVG`, top-K). Consolidate shared-context outputs (Combat Brief + Mermaid + Failure Modes + Lexicon in one LLM call), collapse repeated sandbox error lines (`[xN]`), and always use batched embedding calls (`embed_batch`).
   - Hard cap of 2 retries on JSON/Mermaid/Sandbox validation loops.
   - Never trigger automatic LLM calls on sandbox test failures or passes unless explicitly requested by user action.
7. **SANDBOX SECURITY IS NON-NEGOTIABLE:**
   - `code-runner` MUST only attach to `sandbox_net` (`internal: true`) — zero internet, zero DB access, zero `/var/run/docker.sock`.
   - `sandbox_db` runs under `sandbox_user` with `statement_timeout = 2000ms` and drops ephemeral `run_<uuid>` schemas in `finally`.
   - Every SQL indexing/performance exercise MUST seed >= 20,000 rows via `generate_series` and run `ANALYZE` so `EXPLAIN ANALYZE` behaves realistically.
8. **TIMEZONE & IDEMPOTENCY:**
   - All Streak and Vault calendar-day checks MUST use `ZoneInfo(settings.APP_TIMEZONE)`.
   - All XP awards MUST supply a deterministic `idempotency_key` to `xp_events`.

## 2. Repository Structure
```text
forgestack/
├── SPEC.md
├── CLAUDE.md
├── PROMPTS_FOR_CLAUDE.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── seed/
│   └── curriculum_seed.json
├── infra/
│   └── postgres/
│       └── init_db.sql
├── scripts/
│   └── backup.sh
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config, db, security, timezone
│   │   ├── models/        # SQLAlchemy 2.0 async models
│   │   ├── schemas/       # Pydantic v2 request/response & LLM structured schemas
│   │   ├── services/      # llm, token_optimizer, sandbox, youtube, gamification, search, seed
│   │   ├── prompts/       # Versioned prompt templates
│   │   └── api/           # FastAPI routers
│   └── tests/             # pytest suite (runs offline via LLM_MOCK_MODE=true)
├── runner/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── main.py            # Isolated pytest execution bridge with setrlimit
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    └── src/
```

## 3. Coding Standards
- **Backend:** Python 3.12+ type hints everywhere, `ruff` clean, async SQLAlchemy sessions properly scoped per request, explicit error handling with meaningful HTTP status codes (`409` conflict, `429` budget cap, `422` validation).
- **Frontend:** TypeScript `strict: true`, zero `any` leaks, clean Tailwind components matching Tactical Dark Mode (`#0B0F17` canvas, `#111827` cards), Mermaid wrapped in an Error Boundary.
- **API Conventions:** Prefix all backend endpoints with `/api/v1/...` (proxied cleanly via frontend Nginx so browser makes same-origin calls with zero CORS headaches).

## 4. Definition of Done (Mandatory Gate Before Finishing ANY Phase)
Before reporting a phase complete, you MUST run and report actual output for ALL of the following:
1. `docker compose up -d --build` — all services start and pass healthchecks.
2. `alembic upgrade head` — succeeds cleanly on both fresh DB and re-run (idempotent).
3. Backend tests: `pytest -v` (with `LLM_MOCK_MODE=true`) — 100% passing.
4. Frontend checks: `npm run typecheck && npm run build` — 0 TypeScript or build errors.
5. Smoke test of the phase's specific Exit Criteria from `SPEC.md` (actual `curl` or test output).
6. Summarize changed files and suggest the exact `git commit` command for the user to checkpoint the phase.
