-- Website reader (app_reader) and, from Milestone 6, the agent's agent_writer.
-- Do not apply to replace an already verified reader; an existing Milestone 5 database gets db/milestone6.sql.
-- The independent one-time writer provisioning is in db/sync_writer.sql.
-- Deliberately no password statement. Assign the password privately in Supabase.
BEGIN;
SET LOCAL search_path = pg_catalog, public, pg_temp;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='app_reader') THEN
        CREATE ROLE app_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='app_reader'
               AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls OR NOT rolcanlogin))
       OR EXISTS (SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid=m.member
                  WHERE r.rolname='app_reader') THEN
        RAISE EXCEPTION 'app_reader has incompatible privileges or memberships; review privately';
    END IF;
    -- Ownership authorizes DROP/ALTER independently of ordinary ACLs. Refuse
    -- rather than silently transfer objects or alter PUBLIC/unrelated roles.
    IF EXISTS (SELECT 1 FROM pg_database
               WHERE datname=current_database() AND datdba='app_reader'::regrole)
       OR EXISTS (SELECT 1 FROM pg_namespace
                  WHERE nspname='public' AND nspowner='app_reader'::regrole)
       OR EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                  WHERE n.nspname='public' AND c.relowner='app_reader'::regrole) THEN
        RAISE EXCEPTION 'app_reader owns the database, public schema or a public relation; review ownership privately';
    END IF;
END $$;
GRANT USAGE ON SCHEMA public TO app_reader;
REVOKE ALL ON public.canonical_models, public.catalog_entries, public.providers,
              public.serving_endpoints, public.sync_runs, public.sync_state FROM app_reader;
GRANT SELECT ON public.canonical_models TO app_reader;
GRANT SELECT ON public.catalog_entries TO app_reader;
GRANT SELECT ON public.providers TO app_reader;
GRANT SELECT ON public.serving_endpoints TO app_reader;
GRANT SELECT ON public.sync_runs TO app_reader;
-- Refuse inherited PUBLIC permissions instead of silently changing other roles.
DO $$
BEGIN
    IF has_schema_privilege('app_reader','public','CREATE') THEN
        RAISE EXCEPTION 'PUBLIC schema CREATE remains available; owner must review schema ACL';
    END IF;
    IF EXISTS (
        SELECT 1 FROM unnest(ARRAY['canonical_models','catalog_entries','providers',
                                  'serving_endpoints','sync_runs','sync_state']) t
        WHERE has_table_privilege('app_reader','public.'||t,'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
           OR has_any_column_privilege('app_reader','public.'||t,'INSERT,UPDATE,REFERENCES')
    ) THEN
        RAISE EXCEPTION 'Inherited write privilege remains; owner must review table ACL';
    END IF;
END $$;
-- >>> Milestone 6: agent_writer and the reviewer grants (same text as db/milestone6.sql)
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
-- <<< Milestone 6: agent_writer and the reviewer grants
COMMIT;
