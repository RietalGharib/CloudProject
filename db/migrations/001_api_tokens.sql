-- Migration 001: personal API tokens (bonus: MCP server, Bundle 4).
-- For databases created before this table was added to db/schema.sql.
-- Safe to run twice. Apply with:
--   docker compose exec -T db psql -v ON_ERROR_STOP=1 -U biolab -d biolab < db/migrations/001_api_tokens.sql
CREATE TABLE IF NOT EXISTS api_tokens (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id      BIGINT      NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    token_hash   TEXT        NOT NULL UNIQUE,
    label        TEXT        NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at TIMESTAMPTZ,
    revoked_at   TIMESTAMPTZ,
    CONSTRAINT api_tokens_label_length CHECK (char_length(label) BETWEEN 1 AND 100)
);
CREATE INDEX IF NOT EXISTS api_tokens_user_idx ON api_tokens (user_id);
