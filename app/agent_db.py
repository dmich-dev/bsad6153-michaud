"""The agent's only write path: agent_writer over verified TLS, to agent_runs and agent_proposals.

agent_writer can read the catalogue, insert/update its own runs and insert proposals using only
(run_id, content, evidence). The database, not this code, stops it from approving a proposal.
"""
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urlsplit

import psycopg


class AgentDatabaseUnavailable(Exception):
    """Safe to show; never carries connection details or driver text."""


ROLE = "agent_writer"


def _writer_options():
    if any(key.startswith("PG") for key in os.environ):
        raise AgentDatabaseUnavailable()
    url = urlsplit(os.environ.get("AGENT_DATABASE_URL", ""))
    allowed = {"sslmode", "sslrootcert", "gssencmode", "connect_timeout"}
    try:
        port = url.port
        query = parse_qsl(url.query, keep_blank_values=True, strict_parsing=True) if url.query else []
    except ValueError:
        raise AgentDatabaseUnavailable() from None
    if not (
        url.scheme in {"postgres", "postgresql"}
        and re.fullmatch(r"agent_writer\.[a-z0-9]{20}", url.username or "")
        and re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", url.hostname or "")
        and port in (None, 5432) and url.path == "/postgres"
        and url.password and not url.fragment and all(k in allowed for k, _ in query)
    ):
        raise AgentDatabaseUnavailable()
    return dict(host=url.hostname, port=5432, dbname="postgres", user=url.username,
                password=unquote(url.password, errors="strict"), sslmode="verify-full",
                sslrootcert=str(Path(__file__).resolve().parents[1] / "db" / "supabase-root-2021.crt"),
                gssencmode="disable", connect_timeout=6)


def configured():
    try:
        _writer_options()
    except AgentDatabaseUnavailable:
        return False
    return True


def _run(statements):
    """Run [(sql, params), ...] in one short read-write transaction as agent_writer; return the last row."""
    try:
        with psycopg.connect(**_writer_options()) as conn:
            if not conn.pgconn.ssl_in_use:
                raise AgentDatabaseUnavailable()
            conn.execute("SET LOCAL statement_timeout = '8s'")
            if conn.execute("SELECT session_user, current_user").fetchone() != (ROLE, ROLE):
                raise AgentDatabaseUnavailable()
            row = None
            for sql, params in statements:
                cursor = conn.execute(sql, params)
                row = cursor.fetchone() if cursor.description else None
            return row
    except (psycopg.Error, ValueError, OSError):
        raise AgentDatabaseUnavailable() from None


def _json(value):
    return json.dumps(value, default=str)


def runs_in_last_day():
    """Agent runs started in the last 24 hours, from every session (the per-day cap; red team R13)."""
    return _run([("SELECT count(*) FROM public.agent_runs WHERE started_at > now() - interval '24 hours'", ())])[0]


def start_run(goal):
    return _run([("INSERT INTO public.agent_runs (goal) VALUES (%s) RETURNING run_id", (goal,))])[0]


def record_progress(run_id, steps, tokens_in, tokens_out, cost_usd):
    _run([("UPDATE public.agent_runs SET steps = %s::jsonb, tokens_in = %s, tokens_out = %s, cost_usd = %s "
           "WHERE run_id = %s AND status = 'running'",
           (_json(steps), tokens_in, tokens_out, cost_usd, run_id))])


def finish_run(run_id, status, steps, tokens_in, tokens_out, cost_usd):
    if status not in {"proposed", "declined", "stopped", "failed"}:
        raise ValueError("unknown final status")
    _run([("UPDATE public.agent_runs SET status = %s, finished_at = clock_timestamp(), steps = %s::jsonb, "
           "tokens_in = %s, tokens_out = %s, cost_usd = %s WHERE run_id = %s AND status = 'running'",
           (status, _json(steps), tokens_in, tokens_out, cost_usd, run_id))])


EXISTS_SQL = {
    "model": "SELECT %s::text[] AS wanted, array(SELECT catalog_id FROM public.catalog_entries WHERE catalog_id = ANY(%s::text[]))",
    "route": "SELECT %s::text[] AS wanted, array(SELECT serving_endpoint_id::text FROM public.serving_endpoints WHERE serving_endpoint_id::text = ANY(%s::text[]))",
    "sync_run": "SELECT %s::text[] AS wanted, array(SELECT run_id::text FROM public.sync_runs WHERE run_id::text = ANY(%s::text[]))",
}


def missing_records(record_ids):
    """Return the cited IDs that do not exist in the database (checked as agent_writer)."""
    groups = {}
    malformed = []
    for record in record_ids:
        kind, _, value = record.partition(":")
        if kind in EXISTS_SQL and value:
            groups.setdefault(kind, []).append(value)
        else:
            malformed.append(record)
    missing = list(malformed)
    for kind, values in groups.items():
        found = set(_run([(EXISTS_SQL[kind], (values, values))])[1])
        missing += [f"{kind}:{v}" for v in values if v not in found]
    return missing


def save_proposal(run_id, content, evidence):
    """Insert a pending proposal. Only run_id, content and evidence are written; status defaults to pending."""
    return _run([("INSERT INTO public.agent_proposals (run_id, content, evidence) VALUES (%s, %s, %s::jsonb) "
                  "RETURNING proposal_id", (run_id, content, _json(evidence)))])[0]
