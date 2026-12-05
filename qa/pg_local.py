"""A disposable local PostgreSQL 17 cluster for Milestone 6 integration tests.

It never touches Supabase or any existing database. It creates a temporary cluster with TLS on
127.0.0.1, applies the repository's own SQL files as the administrator, gives app_reader and
agent_writer random local-only passwords, loads a tiny synthetic catalogue, and deletes
everything on exit. Point PG_BIN at a PostgreSQL 17 bin directory (and PG_LIB at its libpq
directory if the binaries need it).
"""
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile

import psycopg
from psycopg import sql as pgsql

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BIN = "/home/hermes-worker/backup-catalog/vendor/postgresql/root/usr/lib/postgresql/17/bin"
DEFAULT_LIB = "/home/hermes-worker/backup-catalog/vendor/postgresql/root/usr/lib/x86_64-linux-gnu"
SQL_FILES = ["db/schema.sql", "db/milestone3.sql", "db/roles.sql"]  # the empty-database path

FIXTURE = """
INSERT INTO public.canonical_models (canonical_slug) VALUES
 ('fix/cheap-20261101'), ('fix/mid-20261101'), ('fix/big-20261101'), ('fix/notools-20261101'), ('fix/alias-20261101');
INSERT INTO public.catalog_entries (catalog_id, canonical_model_id, name, catalog_created_at, context_length,
  max_completion_tokens, prompt_usd_per_token, completion_usd_per_token, input_modalities, output_modalities,
  supported_parameters, pricing, raw_payload, payload_sha256, source_observed_at)
SELECT v.id, m.canonical_model_id, v.name, now() - interval '3 days', v.ctx, v.maxout, v.p_in, v.p_out,
       ARRAY['text'], ARRAY['text'], v.params, '{}'::jsonb, '{}'::jsonb, repeat('a', 64), now()
FROM (VALUES
  ('fix/cheap', 'Fix Cheap', 131072, 16384, 0.0000001, 0.0000004, ARRAY['tools','max_tokens'], 'fix/cheap-20261101'),
  ('fix/mid', 'Fix Mid', 262144, 32768, 0.000001, 0.000004, ARRAY['tools'], 'fix/mid-20261101'),
  ('fix/big', 'Fix Big', 1048576, 65536, 0.000003, 0.000015, ARRAY['tools'], 'fix/big-20261101'),
  ('fix/notools', 'Fix No Tools', 200000, 8192, 0.0000002, 0.0000002, ARRAY['max_tokens'], 'fix/notools-20261101'),
  ('fix/mid:batch', 'Fix Mid Batch', 262144, 32768, 0.0000005, 0.000002, ARRAY['tools'], 'fix/mid-20261101'),
  ('fix/unpriced', 'Fix Unpriced', 400000, 8192, NULL, NULL, ARRAY['tools'], 'fix/alias-20261101')
) AS v(id, name, ctx, maxout, p_in, p_out, params, slug)
JOIN public.canonical_models AS m ON m.canonical_slug = v.slug;
INSERT INTO public.providers (provider_name) VALUES ('Alpha Cloud'), ('Beta Hosting');
INSERT INTO public.serving_endpoints (catalog_entry_id, provider_id, tag, name, service_tier, context_length,
  max_completion_tokens, prompt_usd_per_token, completion_usd_per_token, supported_parameters, pricing,
  raw_payload, payload_sha256, source_observed_at)
SELECT c.catalog_entry_id, p.provider_id, v.tag, v.name, v.tier, v.ctx, v.maxout, v.p_in, v.p_out,
       ARRAY['tools'], '{}'::jsonb, '{}'::jsonb, repeat('b', 64), now()
FROM (VALUES
  ('fix/cheap', 'Alpha Cloud', 'alpha/fp8', 'Alpha | fix/cheap', NULL, 131072, 16384, 0.0000001, 0.0000004),
  ('fix/cheap', 'Beta Hosting', 'beta/fp16', 'Beta | fix/cheap', 'standard', 131072, 8192, 0.00000015, NULL),
  ('fix/big', 'Alpha Cloud', 'alpha/fp8', 'Alpha | fix/big', NULL, 1048576, 65536, 0.000003, 0.000015)
) AS v(model, provider, tag, name, tier, ctx, maxout, p_in, p_out)
JOIN public.catalog_entries AS c ON c.catalog_id = v.model
JOIN public.providers AS p ON p.provider_name = v.provider;
INSERT INTO public.sync_runs (started_at, finished_at, status, records_fetched, records_inserted, records_updated, trigger)
VALUES (now() - interval '3 hours', now() - interval '3 hours' + interval '2 minutes', 'success', 6, 18, 0, 'schedule');
"""


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LocalPostgres:
    def __init__(self):
        self.bin = Path(os.environ.get("PG_BIN", DEFAULT_BIN))
        lib = os.environ.get("PG_LIB", DEFAULT_LIB)
        self.env = {**os.environ, "LD_LIBRARY_PATH": lib} if Path(lib).exists() else dict(os.environ)
        for name in [k for k in self.env if k.startswith("PG")]:
            self.env.pop(name)
        self.passwords = {role: secrets.token_urlsafe(24) for role in ("app_reader", "agent_writer")}

    def _cmd(self, *args):
        subprocess.run([str(self.bin / args[0]), *args[1:]], env=self.env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)

    def __enter__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="m6pg-", dir=os.environ.get("TMPDIR")))
        self.data = self.dir / "data"
        self.port = _free_port()
        self._cmd("initdb", "-D", str(self.data), "-U", "postgres", "-A", "trust", "-E", "UTF8", "--no-instructions")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=127.0.0.1", "-keyout", str(self.data / "server.key"),
                        "-out", str(self.data / "server.crt")], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        (self.data / "server.key").chmod(0o600)
        with open(self.data / "postgresql.conf", "a") as conf:
            conf.write(f"\nlisten_addresses = '127.0.0.1'\nport = {self.port}\nunix_socket_directories = '{self.dir}'\n"
                       "ssl = on\nssl_cert_file = 'server.crt'\nssl_key_file = 'server.key'\nfsync = off\n")
        (self.data / "pg_hba.conf").write_text(
            "local all postgres trust\nhostssl all app_reader,agent_writer 127.0.0.1/32 scram-sha-256\n")
        self._cmd("pg_ctl", "-D", str(self.data), "-l", str(self.dir / "server.log"), "-w", "-t", "60", "start")
        with self.admin() as conn:
            for name in SQL_FILES:
                conn.execute((ROOT / name).read_text())
            for role, password in self.passwords.items():
                conn.execute(pgsql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    pgsql.Identifier(role), pgsql.Literal(password)))
            conn.execute(FIXTURE)
        return self

    def admin(self, dbname="postgres"):
        return psycopg.connect(host=str(self.dir), port=self.port, user="postgres", dbname=dbname,
                               autocommit=True)

    def options(self, role):
        return dict(host="127.0.0.1", port=self.port, dbname="postgres", user=role, password=self.passwords[role],
                    sslmode="require", gssencmode="disable", connect_timeout=5)

    def __exit__(self, *exc):
        try:
            self._cmd("pg_ctl", "-D", str(self.data), "-m", "fast", "-w", "stop")
        finally:
            shutil.rmtree(self.dir, ignore_errors=True)
