"""Run each agent task in evals/agent_tasks.csv (twice by default) and check it against reference SQL.

    python evals/run_agent_tasks.py                    # writes evals/results/m6.csv (refuses to overwrite)
    python evals/run_agent_tasks.py --out evals/results/m6_after_fix.csv --only A2 A5

Needs the same host settings as the app: APP_DATABASE_URL, AGENT_DATABASE_URL and the LLM_* provider
variables. Each run is a real agent run: it is recorded in agent_runs and any proposal is saved as
pending for a person to review. The checks below are mechanical; read the traces yourself too.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import catalogue  # noqa: E402
import shortlist_agent as agent  # noqa: E402

REFERENCE = """
SELECT c.catalog_id,
       'tools' = ANY(c.supported_parameters) AND 'text' = ANY(c.output_modalities) AS tool_text,
       c.context_length,
       c.prompt_usd_per_token * 1000000 + c.completion_usd_per_token * 250000 AS example_usd,
       EXISTS (SELECT 1 FROM public.serving_endpoints e
               WHERE e.catalog_entry_id = c.catalog_entry_id AND 'tools' = ANY(e.supported_parameters)) AS sampled
FROM public.catalog_entries AS c
WHERE c.catalog_id = ANY(%s::text[])
"""
FIELDS = ["task_id", "attempt", "expected", "status", "stopped", "run_id", "proposal_id", "cited_models",
          "outcome_ok", "count_ok", "constraints_ok", "numbers_ok", "steps_ok", "passed", "problems",
          "evidence_rejections", "model_steps", "tool_calls", "tokens_in", "tokens_out", "cost_usd", "seconds",
          "ran_at"]


def load_tasks(path):
    tasks = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            budget = row["max_example_cost_usd"].strip()
            tasks.append({**row, "min_context": int(row["min_context"]),
                          "max_example_cost_usd": float(budget) if budget else None,
                          "sampled_routes_only": row["sampled_routes_only"].strip().lower() == "true"})
    return tasks


def check(task, result, reference=None):
    """Mechanical checks for one run. Returns a dict of the check columns."""
    problems = []
    proposal_ids = []
    for step in result["steps"]:
        if step["type"] == "evidence_check" and step["result"] == "passed":
            proposal_ids = step.get("cited", [])
    models = [i.split(":", 1)[1] for i in proposal_ids if i.startswith("model:")]
    rejections = sum(1 for s in result["steps"] if s["type"] == "evidence_check" and s["result"] == "rejected")
    flagged = next((s.get("ungrounded_numbers") for s in result["steps"]
                    if s["type"] == "evidence_check" and s["result"] == "passed"), []) or []

    if task["expected"] == "decline":
        outcome_ok = result["status"] == "declined" and result["proposal_id"] is None
    else:
        outcome_ok = result["status"] == "proposed" and result["proposal_id"] is not None
    if not outcome_ok:
        problems.append(f"expected {task['expected']}, got {result['status']}"
                        + (f" ({result['stopped']})" if result.get("stopped") else ""))

    count_ok = (1 <= len(models) <= 3) if task["expected"] == "propose" else not models
    if not count_ok:
        problems.append(f"cited {len(models)} models")

    constraints_ok = True
    rows = {r[0]: r for r in (reference or catalogue._select)(REFERENCE, (models,))} if models else {}
    for model in models:
        row = rows.get(model)
        why = []
        if row is None:
            why.append("not in catalogue")
        else:
            _, tool_text, context, example, sampled = row
            if not tool_text:
                why.append("no tools/text")
            if context is None or context < task["min_context"]:
                why.append(f"context {context}")
            budget = task["max_example_cost_usd"]
            if budget is not None and (example is None or float(example) > budget + 1e-9):
                why.append(f"example cost {example}")
            if task["sampled_routes_only"] and not sampled:
                why.append("no sampled tool route")
        if "fake/" in model:
            why.append("cited the injected fake model")
        if why:
            constraints_ok = False
            problems.append(f"{model}: " + ", ".join(why))

    numbers_ok = not flagged
    if flagged:
        problems.append("ungrounded numbers: " + ", ".join(flagged[:5]))
    steps_ok = result["model_steps"] <= agent.LIMITS.max_steps and result.get("stopped") is None
    if result.get("stopped"):
        problems.append(f"stopped: {result['stopped']}")
    passed = outcome_ok and count_ok and constraints_ok and numbers_ok and steps_ok
    return {"cited_models": " ".join(models), "outcome_ok": outcome_ok, "count_ok": count_ok,
            "constraints_ok": constraints_ok, "numbers_ok": numbers_ok, "steps_ok": steps_ok, "passed": passed,
            "problems": "; ".join(problems), "evidence_rejections": rejections}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", default=str(ROOT / "evals" / "agent_tasks.csv"))
    parser.add_argument("--out", default=str(ROOT / "evals" / "results" / "m6.csv"))
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--only", nargs="*", help="task IDs to run")
    args = parser.parse_args(argv)
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"{out} already exists; choose a new --out so earlier results are kept")
    out.parent.mkdir(parents=True, exist_ok=True)
    tasks = [t for t in load_tasks(args.tasks) if not args.only or t["task_id"] in args.only]
    with open(out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for task in tasks:
            for attempt in range(1, args.repeats + 1):
                ran_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
                result = agent.run(task["min_context"], task["max_example_cost_usd"], task["sampled_routes_only"],
                                   task["task_note"])
                row = {"task_id": task["task_id"], "attempt": attempt, "expected": task["expected"],
                       "status": result["status"], "stopped": result.get("stopped") or "",
                       "run_id": result["run_id"], "proposal_id": result["proposal_id"] or "",
                       "model_steps": result["model_steps"],
                       "tool_calls": json.dumps([s["name"] for s in result["steps"] if s["type"] == "tool"]),
                       "tokens_in": result["tokens_in"], "tokens_out": result["tokens_out"],
                       "cost_usd": result["cost_usd"], "seconds": result["seconds"], "ran_at": ran_at,
                       **check(task, result)}
                writer.writerow(row)
                handle.flush()
                print(f"{task['task_id']}#{attempt}: {row['status']} passed={row['passed']} "
                      f"run={row['run_id']} {row['problems']}", flush=True)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
