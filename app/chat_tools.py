"""The chatbot's only way to see data: five narrow, read-only tools.

Each tool validates its inputs in Python, runs one fixed parameterized query through
catalogue._select (app_reader, TLS, read-only transaction, statement timeout), caps the
rows it returns and reports the IDs of the records it used. The model never writes SQL.
"""
from datetime import datetime, timezone
import re

import catalogue

MAX_ROWS = 50
FRESHNESS_TARGET_HOURS = 24
CATALOG_ID = re.compile(r"~?[a-z0-9][a-z0-9._:/~-]{1,119}")
SEARCH = re.compile(r"[A-Za-z0-9 ._:/~-]{2,60}")


class ToolInputError(ValueError):
    """The model sent an argument outside the tool's contract. Safe to show to the model."""


def _int(name, value, low, high):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ToolInputError(f"{name} must be a whole number from {low:,} to {high:,}")
    return value


def _bool(name, value):
    if not isinstance(value, bool):
        raise ToolInputError(f"{name} must be true or false")
    return value


def _number(name, value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ToolInputError(f"{name} must be a number from {low} to {high}")
    return value


def _iso(value):
    return value.astimezone(timezone.utc).isoformat(timespec="seconds") if value else None


def _result(rows, ids, total=None, note=None):
    out = {"row_count": len(rows), "record_ids": ids, "rows": rows}
    if total is not None and total > len(rows):
        out["truncated"] = True
        out["total_matching"] = total
    if note:
        out["note"] = note
    return out


# --- 1. Freshness -----------------------------------------------------------------------

FRESHNESS_SQL = """
SELECT max(finished_at) FILTER (WHERE status = 'success') AS last_success_at,
       coalesce(sum(records_inserted) FILTER (WHERE status = 'success' AND finished_at >= now() - interval '7 days'), 0),
       coalesce(sum(records_updated) FILTER (WHERE status = 'success' AND finished_at >= now() - interval '7 days'), 0),
       count(*) FILTER (WHERE status = 'success' AND finished_at >= now() - interval '7 days'),
       count(*) FILTER (WHERE status <> 'success' AND started_at >= now() - interval '7 days')
FROM public.sync_runs
"""
RECENT_RUNS_SQL = """
SELECT run_id, status, trigger, started_at, finished_at, records_fetched, records_inserted, records_updated
FROM public.sync_runs ORDER BY run_id DESC LIMIT %s
"""


def get_data_freshness(now=None):
    last, inserted, updated, ok_runs, bad_runs = catalogue._select(FRESHNESS_SQL)[0]
    now = now or datetime.now(timezone.utc)
    age = None if last is None else round((now - last).total_seconds() / 3600, 1)
    runs = catalogue._select(RECENT_RUNS_SQL, (5,))
    rows = [{"run_id": r[0], "status": r[1], "trigger": r[2], "started_at": _iso(r[3]),
             "finished_at": _iso(r[4]), "records_fetched": r[5], "records_inserted": r[6],
             "records_updated": r[7]} for r in runs]
    summary = {"last_success_at": _iso(last), "age_hours": age,
               "freshness_target_hours": FRESHNESS_TARGET_HOURS,
               "stale": last is None or age is None or age > FRESHNESS_TARGET_HOURS or age < 0,
               "successful_runs_7d": ok_runs, "unsuccessful_runs_7d": bad_runs,
               "rows_inserted_7d": int(inserted), "rows_updated_7d": int(updated)}
    out = _result(rows, [f"sync_run:{r['run_id']}" for r in rows],
                  note="Inserted/updated counts span four normalized tables; a successful check "
                       "with zero changes is still a real fetch.")
    out["summary"] = summary
    return out


# --- 2. Shortlist -----------------------------------------------------------------------

SHORTLIST_SQL = """
SELECT c.catalog_id, m.canonical_slug, c.context_length, c.max_completion_tokens,
       c.prompt_usd_per_token * 1000000, c.completion_usd_per_token * 1000000,
       c.prompt_usd_per_token * 1000000 + c.completion_usd_per_token * 250000 AS example_usd,
       c.catalog_created_at, 'reasoning' = ANY(c.supported_parameters),
       count(*) OVER () AS total
FROM public.catalog_entries AS c
LEFT JOIN public.canonical_models AS m USING (canonical_model_id)
WHERE 'text' = ANY(c.output_modalities) AND 'tools' = ANY(c.supported_parameters)
  AND c.context_length >= %s
  AND c.prompt_usd_per_token IS NOT NULL AND c.completion_usd_per_token IS NOT NULL
  AND (%s::numeric IS NULL
       OR c.prompt_usd_per_token * 1000000 + c.completion_usd_per_token * 250000 <= %s::numeric)
  AND (NOT %s OR EXISTS (
      SELECT 1 FROM public.serving_endpoints AS e
      WHERE e.catalog_entry_id = c.catalog_entry_id AND 'tools' = ANY(e.supported_parameters)))
  AND (%s::text[] IS NULL OR ltrim(split_part(c.catalog_id, '/', 1), '~') = ANY(%s::text[]))
  AND (NOT %s OR 'reasoning' = ANY(c.supported_parameters))
  AND (NOT %s OR (c.catalog_id NOT LIKE '~%%' AND c.catalog_id NOT LIKE '%%:batch'))
ORDER BY example_usd, c.catalog_id
LIMIT %s
"""

PROVIDER_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,39}")


def shortlist_models(min_context=128000, sampled_routes_only=False, max_example_cost_usd=None,
                     max_results=20, sort="cheapest", providers=None, reasoning_only=False,
                     exclude_variants=False):
    _int("min_context", min_context, 1000, 10_000_000)
    _bool("sampled_routes_only", sampled_routes_only)
    _bool("reasoning_only", reasoning_only)
    _bool("exclude_variants", exclude_variants)
    if max_example_cost_usd is not None:
        _number("max_example_cost_usd", max_example_cost_usd, 0, 100_000)
    _int("max_results", max_results, 1, 25)
    if sort not in catalogue.SHORTLIST_ORDER:
        raise ToolInputError("sort must be one of: " + ", ".join(catalogue.SHORTLIST_ORDER))
    if providers is not None:
        if (not isinstance(providers, list) or not 1 <= len(providers) <= 12
                or not all(isinstance(p, str) and PROVIDER_NAME.fullmatch(p.strip().lower()) for p in providers)):
            raise ToolInputError("providers must be a list of 1-12 lab names such as 'anthropic' or 'openai'")
        providers = [p.strip().lower() for p in providers]
    sql = SHORTLIST_SQL.replace("ORDER BY example_usd, c.catalog_id", "ORDER BY " + catalogue.SHORTLIST_ORDER[sort])
    rows = catalogue._select(sql, (min_context, max_example_cost_usd, max_example_cost_usd,
                                   sampled_routes_only, providers, providers, reasoning_only,
                                   exclude_variants, max_results))
    out = [{"catalog_id": r[0], "canonical_slug": r[1], "context_tokens": r[2],
            "max_output_tokens": r[3], "input_usd_per_million": _f(r[4]),
            "output_usd_per_million": _f(r[5]), "example_cost_usd": _f(r[6]),
            "added_to_catalog_at": _iso(r[7]), "advertises_reasoning": r[8]} for r in rows]
    return _result(out, [f"model:{r['catalog_id']}" for r in out], total=rows[0][9] if rows else 0,
                   note="Example cost = 1M input + 250k output tokens at listed base rates. Not a bill, "
                        "benchmark or availability guarantee. Only text-output entries advertising tools. "
                        f"Ranked by {sort}. Price, recency and reasoning support are not quality scores.")


def _f(value):
    return None if value is None else float(value)


# --- 3. Model lookup --------------------------------------------------------------------

LOOKUP_SQL = """
SELECT c.catalog_id, c.name, m.canonical_slug, c.context_length, c.max_completion_tokens,
       c.prompt_usd_per_token * 1000000, c.completion_usd_per_token * 1000000,
       'tools' = ANY(c.supported_parameters), c.output_modalities, c.catalog_created_at,
       (SELECT count(*) FROM public.serving_endpoints AS e WHERE e.catalog_entry_id = c.catalog_entry_id),
       count(*) OVER () AS total
FROM public.catalog_entries AS c
LEFT JOIN public.canonical_models AS m USING (canonical_model_id)
WHERE %s::text IS NULL
   OR c.catalog_id ILIKE '%%' || %s || '%%' ESCAPE '\\'
   OR c.name ILIKE '%%' || %s || '%%' ESCAPE '\\'
   OR regexp_replace(lower(c.catalog_id), '[^a-z0-9]', '', 'g') LIKE '%%' || %s || '%%'
   OR regexp_replace(lower(coalesce(c.name, '')), '[^a-z0-9]', '', 'g') LIKE '%%' || %s || '%%'
ORDER BY c.catalog_id
LIMIT %s
"""


def lookup_models(search=None, max_results=10):
    compact = None
    if search is not None:
        if not isinstance(search, str) or not SEARCH.fullmatch(search.strip()):
            raise ToolInputError("search must be 2-60 letters, digits, spaces or . _ : / ~ -")
        # Letters and digits only, so 'opus5.5' also finds 'claude-opus-5.5' (live miss, Dec 1, 2026).
        compact = re.sub(r"[^a-z0-9]", "", search.lower()) or None
        compact = compact if compact and len(compact) >= 2 else None
        search = search.strip().replace("\\", "").replace("%", "").replace("_", "\\_")
    _int("max_results", max_results, 1, 25)
    rows = catalogue._select(LOOKUP_SQL, (search, search, search, compact, compact, max_results))
    out = [{"catalog_id": r[0], "name": r[1], "canonical_slug": r[2], "context_tokens": r[3],
            "max_output_tokens": r[4], "input_usd_per_million": _f(r[5]),
            "output_usd_per_million": _f(r[6]), "advertises_tools": r[7],
            "output_modalities": r[8], "added_to_catalog_at": _iso(r[9]),
            "collected_routes": r[10]} for r in rows]
    return _result(out, [f"model:{r['catalog_id']}" for r in out], total=rows[0][11] if rows else 0,
                   note="Sorted by catalogue ID. A null price or limit means not listed, not zero. "
                        "collected_routes counts only our sampled routes, not every provider.")


# --- 4. Provider routes -----------------------------------------------------------------

ROUTES_SQL = """
SELECT e.serving_endpoint_id, c.catalog_id, p.provider_name, e.tag, e.name, e.service_tier,
       e.context_length, e.max_completion_tokens,
       e.prompt_usd_per_token * 1000000, e.completion_usd_per_token * 1000000,
       count(*) OVER () AS total
FROM public.serving_endpoints AS e
JOIN public.catalog_entries AS c USING (catalog_entry_id)
JOIN public.providers AS p USING (provider_id)
WHERE (%s::text IS NULL OR c.catalog_id = %s)
  AND 'text' = ANY(c.output_modalities) AND 'tools' = ANY(c.supported_parameters)
  AND 'tools' = ANY(e.supported_parameters)
ORDER BY c.catalog_id, e.prompt_usd_per_token NULLS LAST, p.provider_name, e.tag,
         e.service_tier NULLS FIRST, e.name NULLS FIRST, e.serving_endpoint_id
LIMIT %s
"""


def get_provider_routes(catalog_id=None, max_results=50):
    if catalog_id is not None and (not isinstance(catalog_id, str) or not CATALOG_ID.fullmatch(catalog_id)):
        raise ToolInputError("catalog_id must be an exact catalogue ID such as 'openai/gpt-4o'")
    _int("max_results", max_results, 1, MAX_ROWS)
    rows = catalogue._select(ROUTES_SQL, (catalog_id, catalog_id, max_results))
    out = [{"route_id": r[0], "catalog_id": r[1], "provider": r[2], "tag": r[3], "route_name": r[4],
            "tier": r[5], "context_tokens": r[6], "max_output_tokens": r[7],
            "input_usd_per_million": _f(r[8]), "output_usd_per_million": _f(r[9])} for r in rows]
    return _result(out, [f"route:{r['route_id']}" for r in out], total=rows[0][10] if rows else 0,
                   note="Routes are a recent sample of tool-capable text models, not complete provider "
                        "coverage. Route limits and prices can differ from the catalogue listing.")


# --- 5. Catalogue summaries -------------------------------------------------------------

SUMMARIES = {
    "counts": ("""
        SELECT (SELECT count(*) FROM public.catalog_entries),
               (SELECT count(*) FROM public.canonical_models),
               (SELECT count(*) FROM public.catalog_entries WHERE 'tools' = ANY(supported_parameters)),
               (SELECT count(*) FROM public.catalog_entries WHERE prompt_usd_per_token IS NULL),
               (SELECT count(*) FROM public.catalog_entries WHERE completion_usd_per_token IS NULL),
               (SELECT count(*) FROM public.providers),
               (SELECT count(*) FROM public.serving_endpoints),
               (SELECT max(source_observed_at) FROM public.catalog_entries)""",
               ("catalog_ids", "canonical_identities", "tool_advertised_entries", "missing_input_price",
                "missing_output_price", "providers", "collected_routes", "latest_source_observation")),
    "shared_identities": ("""
        SELECT m.canonical_slug, count(*), array_agg(c.catalog_id ORDER BY c.catalog_id)
        FROM public.canonical_models AS m JOIN public.catalog_entries AS c USING (canonical_model_id)
        GROUP BY m.canonical_model_id, m.canonical_slug HAVING count(*) > 1
        ORDER BY count(*) DESC, m.canonical_slug LIMIT %s""",
        ("canonical_slug", "catalog_id_count", "catalog_ids")),
    "recent_additions": ("""
        SELECT c.catalog_id, c.catalog_created_at, c.context_length, c.prompt_usd_per_token * 1000000
        FROM public.catalog_entries AS c
        WHERE c.catalog_created_at >= (SELECT max(source_observed_at) FROM public.catalog_entries) - interval '720 hours'
          AND c.catalog_created_at <= (SELECT max(source_observed_at) FROM public.catalog_entries)
          AND 'text' = ANY(c.output_modalities) AND 'tools' = ANY(c.supported_parameters)
        ORDER BY c.catalog_created_at DESC, c.catalog_id LIMIT %s""",
        ("catalog_id", "added_to_catalog_at", "context_tokens", "input_usd_per_million")),
    "endpoint_coverage": ("""
        SELECT c.output_modalities, count(*),
               count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.serving_endpoints AS e
                                              WHERE e.catalog_entry_id = c.catalog_entry_id))
        FROM public.catalog_entries AS c GROUP BY c.output_modalities
        ORDER BY count(*) DESC, c.output_modalities LIMIT %s""",
        ("output_modalities", "catalog_entries", "entries_with_collected_routes")),
    "routes_by_provider": ("""
        SELECT p.provider_name, count(*) FROM public.serving_endpoints AS e
        JOIN public.providers AS p USING (provider_id)
        GROUP BY p.provider_name ORDER BY p.provider_name LIMIT %s""",
        ("provider", "collected_routes")),
}
SUMMARY_NOTES = {
    "counts": "Catalogue IDs can share one canonical identity; neither count proves distinct architectures. "
              "A missing price is unknown, not free. Advertised tools are not a tested workflow.",
    "shared_identities": "A shared canonical identity is an alias relationship, not proof of identical models.",
    "recent_additions": "Window: the 720 hours (30 days) before the latest stored observation. "
                        "Added-to-catalogue time is not a release date or a price change.",
    "endpoint_coverage": "Routes are sampled for recent text/tool models only; missing coverage is not "
                         "proof that providers are missing.",
    "routes_by_provider": "Counts of our sampled routes. Sample size is not a reliability or quality ranking.",
}


def catalogue_summary(topic):
    if topic not in SUMMARIES:
        raise ToolInputError("topic must be one of: " + ", ".join(SUMMARIES))
    sql, names = SUMMARIES[topic]
    rows = catalogue._select(sql) if topic == "counts" else catalogue._select(sql, (MAX_ROWS + 1,))
    truncated = len(rows) > MAX_ROWS
    rows = rows[:MAX_ROWS]
    out = []
    for row in rows:
        item = {}
        for name, value in zip(names, row):
            if hasattr(value, "tzinfo"):
                value = _iso(value)
            elif hasattr(value, "as_integer_ratio") and not isinstance(value, int):
                value = float(value)
            item[name] = value
        if topic == "endpoint_coverage" and item["catalog_entries"]:
            item["coverage_percent"] = round(100 * item["entries_with_collected_routes"] / item["catalog_entries"], 2)
        out.append(item)
    if topic == "shared_identities":
        ids = [f"model:{m}" for r in out for m in r["catalog_ids"]]
    elif topic == "recent_additions":
        ids = [f"model:{r['catalog_id']}" for r in out]
    else:
        ids = []
    result = _result(out, ids, note=SUMMARY_NOTES[topic])
    if truncated:
        result["truncated"] = True
        result["note"] += f" Only the first {MAX_ROWS} rows are shown."
    return result


TOOLS = {
    "get_data_freshness": get_data_freshness,
    "shortlist_models": shortlist_models,
    "lookup_models": lookup_models,
    "get_provider_routes": get_provider_routes,
    "catalogue_summary": catalogue_summary,
}

SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_data_freshness",
        "description": "When the catalogue last synced successfully, how many hours ago, whether that is over "
                       "the 24-hour freshness target, and the five most recent sync runs with rows inserted "
                       "and updated. Use for any question about freshness, sync history or recent changes.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "shortlist_models",
        "description": "Text models that advertise tool use and meet a minimum context window. Ranked by the "
                       "example cost of 1M input plus 250k output tokens (cheapest first) unless sort says "
                       "otherwise. For 'best/smart/frontier/latest' requests use sort='newest' with providers "
                       "set to major labs and exclude_variants=true; highest_price tends to surface older, "
                       "legacy-priced models. Proxies are not quality scores.",
        "parameters": {"type": "object", "properties": {
            "min_context": {"type": "integer", "description": "Minimum context window in tokens, 1000-10000000. 128k = 128000."},
            "sampled_routes_only": {"type": "boolean", "description": "Only models with at least one sampled provider route that advertises tools. Leave false unless routes matter."},
            "max_example_cost_usd": {"type": ["number", "null"], "description": "Optional upper limit on the example cost in US dollars."},
            "max_results": {"type": "integer", "description": "How many models to return, 1-25."},
            "sort": {"type": "string", "enum": ["cheapest", "highest_price", "newest", "largest_context"], "description": "Ranking order. Default cheapest."},
            "providers": {"type": ["array", "null"], "items": {"type": "string"}, "description": "Optional lab names (the part of the ID before '/'), e.g. ['anthropic', 'openai', 'google', 'x-ai']."},
            "reasoning_only": {"type": "boolean", "description": "Only models that advertise a reasoning option."},
            "exclude_variants": {"type": "boolean", "description": "Hide '~...-latest' aliases and ':batch' copies, which duplicate other entries. Use true for recommendations."}},
            "required": ["min_context"], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "lookup_models",
        "description": "Look up catalogue entries by part of their ID or name (for example 'claude' or "
                       "'qwen3'), or with no search to list the first entries in catalogue-ID order. Returns "
                       "context, max output, base prices, tool support, when it was added and how many "
                       "provider routes we collected.",
        "parameters": {"type": "object", "properties": {
            "search": {"type": ["string", "null"], "description": "2-60 characters of a model ID or name. Omit to list in ID order."},
            "max_results": {"type": "integer", "description": "How many entries to return, 1-25."}},
            "required": [], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "get_provider_routes",
        "description": "Sampled provider routes (provider, tag, tier, context, max output, prices) for one "
                       "exact catalogue ID, or for all sampled tool-capable models when catalog_id is omitted. "
                       "Use lookup_models first if you are unsure of the exact ID.",
        "parameters": {"type": "object", "properties": {
            "catalog_id": {"type": ["string", "null"], "description": "Exact catalogue ID, e.g. 'tencent/hy4-flash'."},
            "max_results": {"type": "integer", "description": "How many routes to return, 1-50."}},
            "required": [], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "catalogue_summary",
        "description": "Fixed catalogue-wide summaries. topic='counts': totals of catalogue IDs, canonical "
                       "identities, tool-advertised entries, missing prices, providers and routes. "
                       "'shared_identities': catalogue IDs that share one canonical identity. "
                       "'recent_additions': tool-capable text entries added in the 30 days before the latest "
                       "observation. 'endpoint_coverage': route coverage by output type. "
                       "'routes_by_provider': sampled routes per provider.",
        "parameters": {"type": "object", "properties": {
            "topic": {"type": "string", "enum": list(SUMMARIES)}},
            "required": ["topic"], "additionalProperties": False}}},
]
