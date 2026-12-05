"""Read only the public catalogue through the project's standalone Session pooler login."""
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urlsplit

import psycopg


class CatalogueUnavailable(Exception):
    """Safe to catch at the UI boundary; never carry connection details."""


def _reader_options():
    # No dotenv discovery, administrator fallback, or ambient libpq overrides.
    if any(key.startswith("PG") for key in os.environ):
        raise CatalogueUnavailable()
    url = urlsplit(os.environ.get("APP_DATABASE_URL", ""))
    allowed = {"sslmode", "sslrootcert", "gssencmode", "connect_timeout"}
    if not (
        url.scheme in {"postgres", "postgresql"}
        and re.fullmatch(r"app_reader\.[a-z0-9]{20}", url.username or "")
        and re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", url.hostname or "")
        and url.port in (None, 5432) and url.path == "/postgres"
        and url.password and not url.fragment
        and all(k in allowed for k, _ in parse_qsl(url.query, keep_blank_values=True, strict_parsing=True))
    ):
        raise CatalogueUnavailable()
    # Use our verified CA, not a machine-specific path or weaker mode in the URL.
    return dict(host=url.hostname, port=5432, dbname="postgres", user=url.username,
                password=unquote(url.password, errors="strict"), sslmode="verify-full",
                sslrootcert=str(Path(__file__).resolve().parents[1] / "db" / "supabase-root-2021.crt"),
                gssencmode="disable", connect_timeout=6)


def _select(sql, params=()):
    try:
        with psycopg.connect(**_reader_options()) as conn:
            if not conn.pgconn.ssl_in_use:
                raise CatalogueUnavailable()
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            conn.execute("SET LOCAL statement_timeout = '8s'")
            identity = conn.execute(
                "SELECT session_user, current_user, current_setting('transaction_read_only')"
            ).fetchone()
            if identity != ("app_reader", "app_reader", "on"):
                raise CatalogueUnavailable()
            return conn.execute(sql, params).fetchall()
    except (psycopg.Error, ValueError, OSError):
        raise CatalogueUnavailable() from None


SHORTLIST = """
SELECT c.catalog_id, c.context_length,
       c.prompt_usd_per_token * 1000000, c.completion_usd_per_token * 1000000,
       c.prompt_usd_per_token * 1000000 + c.completion_usd_per_token * 250000 AS example_usd
FROM public.catalog_entries AS c
WHERE 'text' = ANY(c.output_modalities) AND 'tools' = ANY(c.supported_parameters)
  AND c.context_length >= %s
  AND c.prompt_usd_per_token IS NOT NULL AND c.completion_usd_per_token IS NOT NULL
  AND (NOT %s OR EXISTS (
      SELECT 1 FROM public.serving_endpoints AS e
      WHERE e.catalog_entry_id = c.catalog_entry_id AND 'tools' = ANY(e.supported_parameters)))
  AND (NOT %s OR (c.catalog_id NOT LIKE '~%%' AND c.catalog_id NOT LIKE '%%:batch'))
  AND (NOT %s OR split_part(c.catalog_id, '/', 1) = ANY(%s::text[]))
ORDER BY example_usd, c.catalog_id
LIMIT 20
"""

# Labs whose newest entries stand in for "frontier" models. A proxy chosen by DJ's project, not a quality score.
MAJOR_LABS = ("anthropic", "openai", "google", "x-ai", "deepseek", "qwen", "moonshotai", "mistralai", "meta-llama")


SHORTLIST_ORDER = {   # fixed ORDER BY choices; the page's choice selects one, never builds SQL text
    "cheapest": "example_usd, c.catalog_id",
    "highest_price": "example_usd DESC, c.catalog_id",
    "newest": "c.catalog_created_at DESC NULLS LAST, c.catalog_id",
    "largest_context": "c.context_length DESC, example_usd, c.catalog_id",
}


def shortlist(minimum, sampled, order="cheapest", hide_variants=True, major_labs=False):
    """Up to 20 tool-capable text entries. hide_variants drops '~...-latest' aliases and ':batch' copies,
    which duplicate other entries; major_labs keeps only MAJOR_LABS."""
    if order not in SHORTLIST_ORDER:
        raise ValueError("unknown shortlist order")
    sql = SHORTLIST.replace("ORDER BY example_usd, c.catalog_id", "ORDER BY " + SHORTLIST_ORDER[order])
    return _select(sql, (minimum, sampled, bool(hide_variants), bool(major_labs), list(MAJOR_LABS)))


ROUTES = """
SELECT p.provider_name, e.tag, e.name, e.service_tier, e.context_length, e.max_completion_tokens,
       e.prompt_usd_per_token * 1000000, e.completion_usd_per_token * 1000000
FROM public.serving_endpoints AS e
JOIN public.providers AS p USING (provider_id)
JOIN public.catalog_entries AS c USING (catalog_entry_id)
WHERE c.catalog_id = %s AND 'text' = ANY(c.output_modalities)
  AND 'tools' = ANY(c.supported_parameters) AND 'tools' = ANY(e.supported_parameters)
ORDER BY e.prompt_usd_per_token NULLS LAST, p.provider_name, e.tag, e.service_tier NULLS FIRST,
         e.name NULLS FIRST, e.serving_endpoint_id
"""


def routes(model):
    return _select(ROUTES, (model,))


def latest_sync():
    return _select("SELECT max(finished_at) FROM public.sync_runs WHERE status = %s", ("success",))[0][0]


# --- Milestone 6: the signed-in reviewer reads agent output and accepts or rejects proposals ---

PROPOSALS = """
SELECT p.proposal_id, p.run_id, p.created_at, p.status, p.content, p.evidence, p.reviewed_at,
       p.reviewer_note, r.goal, r.status, r.steps, r.tokens_in, r.tokens_out, r.cost_usd
FROM public.agent_proposals AS p JOIN public.agent_runs AS r USING (run_id)
ORDER BY p.proposal_id DESC
LIMIT %s
"""


def proposals(limit=10):
    return _select(PROPOSALS, (limit,))


RUNS = """
SELECT run_id, started_at, finished_at, status, goal, steps, tokens_in, tokens_out, cost_usd
FROM public.agent_runs ORDER BY run_id DESC LIMIT %s
"""


def recent_runs(limit=10):
    return _select(RUNS, (limit,))


REVIEW = """
UPDATE public.agent_proposals
SET status = %s, reviewed_at = now(), reviewer_note = %s
WHERE proposal_id = %s AND status = 'pending'
RETURNING proposal_id, status, reviewed_at
"""


def review_proposal(proposal_id, decision, note):
    """The app's only write: set a pending proposal's three review columns as app_reader.

    Returns the updated row, or None if the proposal was not pending (already reviewed or absent).
    """
    if decision not in ("accepted", "rejected"):
        raise ValueError("decision must be accepted or rejected")
    if type(proposal_id) is not int or proposal_id < 1:
        raise ValueError("proposal_id must be a positive integer")
    note = (note or "").strip()[:1000] or None
    try:
        with psycopg.connect(**_reader_options()) as conn:
            if not conn.pgconn.ssl_in_use:
                raise CatalogueUnavailable()
            conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ WRITE")
            conn.execute("SET LOCAL statement_timeout = '8s'")
            if conn.execute("SELECT session_user, current_user").fetchone() != ("app_reader", "app_reader"):
                raise CatalogueUnavailable()
            return conn.execute(REVIEW, (decision, note, proposal_id)).fetchone()
    except (psycopg.Error, ValueError, OSError):
        raise CatalogueUnavailable() from None
