"""Prove the Milestone 6 permissions with the real roles. Every test runs in a transaction that is rolled back.

    python db/prove_m6_permissions.py            # uses AGENT_DATABASE_URL and APP_DATABASE_URL

Prints each command and the database's answer (SQLSTATE and message only, never connection details).
Expected: the four forbidden actions fail with 42501 (insufficient_privilege); the two allowed ones succeed.
"""
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import agent_db  # noqa: E402
import catalogue  # noqa: E402

AGENT_CASES = [
    ("allowed: record a run and a pending proposal (only run_id, content, evidence)",
     "WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) "
     "INSERT INTO public.agent_proposals (run_id, content, evidence) SELECT run_id, 'proof', '{}'::jsonb FROM r "
     "RETURNING proposal_id, status", True),
    ("forbidden: DELETE on a data table",
     "DELETE FROM public.catalog_entries WHERE catalog_id = 'proof/none'", False),
    ("forbidden: approve a proposal by updating its status",
     "UPDATE public.agent_proposals SET status = 'accepted', reviewed_at = now() "
     "WHERE proposal_id = (SELECT max(proposal_id) FROM public.agent_proposals)", False),
    ("forbidden: insert a proposal that is already accepted",
     "WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) "
     "INSERT INTO public.agent_proposals (run_id, content, evidence, status, reviewed_at) "
     "SELECT run_id, 'proof', '{}'::jsonb, 'accepted', now() FROM r", False),
]
READER_CASES = [
    ("forbidden: change a proposal's content",
     "UPDATE public.agent_proposals SET content = 'changed by the reviewer' WHERE proposal_id = -1", False),
    ("allowed: the three review columns (no matching row, so nothing changes)",
     "UPDATE public.agent_proposals SET status = 'rejected', reviewed_at = now(), reviewer_note = 'proof' "
     "WHERE proposal_id = -1", True),
]


def prove(options, expected_role, cases, out=print):
    results = []
    with psycopg.connect(**options) as conn:
        who = conn.execute("SELECT session_user, current_user").fetchone()
        out(f"-- connected as session_user={who[0]}, current_user={who[1]}")
        if who != (expected_role, expected_role):
            raise SystemExit(f"expected {expected_role}; refusing to continue")
        conn.rollback()
        for label, sql, should_succeed in cases:
            out(f"\n-- {label}\nBEGIN;\n{sql};")
            try:
                cursor = conn.execute(sql)
                rows = cursor.fetchall() if cursor.description else []
                outcome = f"OK ({cursor.rowcount} row(s)){' ' + str(rows) if rows else ''}"
                succeeded = True
            except psycopg.errors.InsufficientPrivilege as error:
                outcome = f"ERROR {error.sqlstate}: {error.diag.message_primary}"
                succeeded = False
            except psycopg.Error as error:
                outcome = f"ERROR {error.sqlstate}: {error.diag.message_primary}"
                succeeded = None
            finally:
                conn.rollback()
            out(outcome + "\nROLLBACK;")
            results.append((label, succeeded is should_succeed, outcome))
    return results


def main():
    results = prove(agent_db._writer_options(), "agent_writer", AGENT_CASES)
    print()
    results += prove(catalogue._reader_options(), "app_reader", READER_CASES)
    failed = [label for label, ok, _ in results if not ok]
    print("\nAll six checks behaved as designed." if not failed else "\nUNEXPECTED: " + "; ".join(failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
