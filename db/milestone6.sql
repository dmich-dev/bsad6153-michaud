-- Milestone 6 migration for an EXISTING Milestone 5 database (the live Supabase project).
-- A new, empty database gets the same tables from db/schema.sql and the same grants from db/roles.sql;
-- qa/m6_postgres.py proves both paths end with identical agent tables and privileges.
-- Apply privately as the database administrator.
-- Changes no catalogue data. Safe to re-run: tables use IF NOT EXISTS; grants are re-stated.
-- Deliberately no password: set agent_writer's password privately in the Supabase SQL editor
-- (\password agent_writer or ALTER ROLE ... PASSWORD), then put its Session pooler URI in
-- AGENT_DATABASE_URL in the host's environment settings. Never commit it.
BEGIN;
SET LOCAL search_path = pg_catalog, public, pg_temp;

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

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent_writer') THEN
        CREATE ROLE agent_writer LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT
            NOREPLICATION NOBYPASSRLS;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent_writer'
               AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls OR NOT rolcanlogin))
       OR EXISTS (SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member
                  WHERE r.rolname = 'agent_writer') THEN
        RAISE EXCEPTION 'agent_writer has incompatible attributes or memberships; review privately';
    END IF;
END $$;

-- Start from nothing on every table this role can see, then grant exactly what the agent needs.
REVOKE ALL ON public.canonical_models, public.catalog_entries, public.providers, public.serving_endpoints,
              public.sync_runs, public.sync_state, public.agent_runs, public.agent_proposals FROM agent_writer;
GRANT USAGE ON SCHEMA public TO agent_writer;
GRANT SELECT ON public.canonical_models, public.catalog_entries, public.providers, public.serving_endpoints,
               public.sync_runs, public.agent_runs, public.agent_proposals TO agent_writer;
GRANT INSERT, UPDATE ON public.agent_runs TO agent_writer;
-- Only these three columns: every new proposal starts as pending, and the agent cannot review it.
GRANT INSERT (run_id, content, evidence) ON public.agent_proposals TO agent_writer;

-- The signed-in person reviewing in the app: read both tables, and change only the review columns.
GRANT SELECT ON public.agent_runs, public.agent_proposals TO app_reader;
GRANT UPDATE (status, reviewed_at, reviewer_note) ON public.agent_proposals TO app_reader;

-- Supabase's default privileges give anon/authenticated full rights on new public tables.
-- The agent tables are not for the Data API: remove those grants where the roles exist.
REVOKE ALL ON public.agent_runs, public.agent_proposals FROM PUBLIC;
DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON public.agent_runs, public.agent_proposals FROM %I', r);
        END IF;
    END LOOP;
END $$;

-- Refuse to finish if anything broader slipped through (for example inherited PUBLIC rights).
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM unnest(ARRAY['canonical_models', 'catalog_entries', 'providers',
                                         'serving_endpoints', 'sync_runs', 'sync_state']) t
               WHERE has_table_privilege('agent_writer', 'public.' || t, 'INSERT,UPDATE,DELETE,TRUNCATE')
                  OR has_any_column_privilege('agent_writer', 'public.' || t, 'INSERT,UPDATE'))
       OR has_table_privilege('agent_writer', 'public.agent_runs', 'DELETE,TRUNCATE')
       OR has_table_privilege('agent_writer', 'public.agent_proposals', 'UPDATE,DELETE,TRUNCATE')
       OR has_any_column_privilege('agent_writer', 'public.agent_proposals', 'UPDATE')
       OR has_column_privilege('agent_writer', 'public.agent_proposals', 'status', 'INSERT')
       OR has_column_privilege('app_reader', 'public.agent_proposals', 'content', 'UPDATE')
       OR has_table_privilege('app_reader', 'public.agent_proposals', 'INSERT,DELETE,TRUNCATE')
       OR has_table_privilege('app_reader', 'public.agent_runs', 'INSERT,UPDATE,DELETE,TRUNCATE')
       OR has_schema_privilege('agent_writer', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'agent_writer or app_reader has a broader privilege than designed; review privately';
    END IF;
END $$;
COMMIT;
