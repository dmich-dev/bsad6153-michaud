-- Milestone 2 baseline. Apply once to an EMPTY, trusted PostgreSQL 15+ schema.
BEGIN;
SET LOCAL search_path = pg_catalog, public, pg_temp;
CREATE TABLE public.canonical_models (
    canonical_model_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    canonical_slug text NOT NULL UNIQUE CHECK (canonical_slug <> '' AND canonical_slug !~ '[[:space:]]'),
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (last_updated_at >= first_seen_at)
);

CREATE TABLE public.catalog_entries (
    catalog_entry_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    catalog_id text NOT NULL UNIQUE CHECK (catalog_id <> '' AND catalog_id !~ '[[:space:]]'),
    canonical_model_id bigint REFERENCES canonical_models(canonical_model_id),
    name text,
    catalog_created_at timestamptz,
    context_length bigint CHECK (context_length >= 0),
    max_completion_tokens bigint CHECK (max_completion_tokens >= 0),
    prompt_usd_per_token numeric CHECK (prompt_usd_per_token >= 0 AND prompt_usd_per_token < 'Infinity'::numeric),
    completion_usd_per_token numeric CHECK (completion_usd_per_token >= 0 AND completion_usd_per_token < 'Infinity'::numeric),
    input_modalities text[],
    output_modalities text[],
    supported_parameters text[],
    pricing jsonb CHECK (jsonb_typeof(pricing) = 'object'),
    raw_payload jsonb NOT NULL CHECK (jsonb_typeof(raw_payload) = 'object'),
    payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    source_observed_at timestamptz NOT NULL,
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (last_updated_at >= first_seen_at)
);

CREATE TABLE public.providers (
    provider_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    provider_name text NOT NULL UNIQUE CHECK (btrim(provider_name) <> ''),
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (last_updated_at >= first_seen_at)
);

CREATE TABLE public.serving_endpoints (
    serving_endpoint_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    catalog_entry_id bigint NOT NULL REFERENCES catalog_entries(catalog_entry_id),
    provider_id bigint NOT NULL REFERENCES providers(provider_id),
    tag text,
    name text,
    service_tier text,
    context_length bigint CHECK (context_length >= 0),
    max_completion_tokens bigint CHECK (max_completion_tokens >= 0),
    prompt_usd_per_token numeric CHECK (prompt_usd_per_token >= 0 AND prompt_usd_per_token < 'Infinity'::numeric),
    completion_usd_per_token numeric CHECK (completion_usd_per_token >= 0 AND completion_usd_per_token < 'Infinity'::numeric),
    supported_parameters text[],
    pricing jsonb CHECK (jsonb_typeof(pricing) = 'object'),
    raw_payload jsonb NOT NULL CHECK (jsonb_typeof(raw_payload) = 'object'),
    payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    source_observed_at timestamptz NOT NULL,
    UNIQUE NULLS NOT DISTINCT (catalog_entry_id, provider_id, tag, name, service_tier),
    CHECK (coalesce(tag, '') <> '' OR coalesce(name, '') <> ''),
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (last_updated_at >= first_seen_at)
);
-- >>> Milestone 6: agent tables (same text as db/milestone6.sql; qa/m6_postgres.py checks they match)
CREATE TABLE IF NOT EXISTS public.agent_runs (
    run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    status text NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'proposed', 'declined', 'stopped', 'failed')),
    goal text NOT NULL CHECK (length(goal) BETWEEN 1 AND 2000),
    steps jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(steps) = 'array'),
    tokens_in integer NOT NULL DEFAULT 0 CHECK (tokens_in >= 0),
    tokens_out integer NOT NULL DEFAULT 0 CHECK (tokens_out >= 0),
    cost_usd numeric(12, 6) NOT NULL DEFAULT 0 CHECK (cost_usd >= 0),
    CHECK (finished_at IS NULL OR finished_at >= started_at),
    CHECK ((status = 'running') = (finished_at IS NULL))
);

CREATE TABLE IF NOT EXISTS public.agent_proposals (
    proposal_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES public.agent_runs(run_id),
    created_at timestamptz NOT NULL DEFAULT now(),
    content text NOT NULL CHECK (length(content) BETWEEN 1 AND 8000),
    evidence jsonb NOT NULL CHECK (jsonb_typeof(evidence) = 'object'),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    reviewed_at timestamptz,
    reviewer_note text CHECK (reviewer_note IS NULL OR length(reviewer_note) <= 1000),
    -- A proposal is reviewed exactly when it is no longer pending.
    CHECK ((status = 'pending') = (reviewed_at IS NULL))
);
CREATE INDEX IF NOT EXISTS agent_proposals_run ON public.agent_proposals(run_id);
CREATE INDEX IF NOT EXISTS agent_runs_started ON public.agent_runs(started_at DESC);
-- <<< Milestone 6: agent tables
COMMIT;
