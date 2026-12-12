-- ==============================================================================
-- ForgeStack PostgreSQL Initialization Script
-- Runs automatically on first boot of postgres container (/docker-entrypoint-initdb.d)
-- Creates:
--   1. pgvector extension on app_db
--   2. Isolated sandbox_db + restricted sandbox_user for SQL / EXPLAIN ANALYZE challenges
-- ==============================================================================

-- 1. Enable pgvector inside app_db (default POSTGRES_DB)
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Create restricted sandbox_user (password overridden via env/entrypoint if needed)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'sandbox_user') THEN
        CREATE ROLE sandbox_user LOGIN PASSWORD 'change-me-strong-sandbox-password';
    END IF;
END
$$;

-- Hard safety limits on sandbox_user
ALTER ROLE sandbox_user SET statement_timeout = '2000ms';
ALTER ROLE sandbox_user SET lock_timeout = '1000ms';
ALTER ROLE sandbox_user SET work_mem = '16MB';

-- Explicitly revoke access to app_db
REVOKE ALL ON DATABASE app_db FROM PUBLIC;
REVOKE ALL ON DATABASE app_db FROM sandbox_user;

-- 3. Create isolated sandbox_db owned by sandbox_user
CREATE DATABASE sandbox_db OWNER sandbox_user;

\connect sandbox_db

-- Allow pgvector inside sandbox_db as well (needed for World 4 pgvector SQL challenges)
CREATE EXTENSION IF NOT EXISTS vector;

REVOKE ALL ON DATABASE sandbox_db FROM PUBLIC;
GRANT CONNECT, CREATE, TEMPORARY ON DATABASE sandbox_db TO sandbox_user;
