"""Ask every golden question through the same chatbot.answer() the website uses.

    python evals/run_evals.py                      # all questions -> evals/results/m5.csv
    python evals/run_evals.py --out evals/results/m6.csv --only Q01,Q13

For each question it records the answer, tool calls, tokens, cost and time, then runs the
question's reference_sql as app_reader (read-only) and records the correct result next to it.
The grade and grade_reason columns are left blank: DJ grades every answer by hand.
On a free tier it pauses between questions and retries with backoff when rate-limited.
Needs APP_DATABASE_URL (reader) and LLM_API_KEY / LLM_MODEL (and LLM_BASE_URL if not OpenRouter).
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import catalogue  # noqa: E402
import chatbot  # noqa: E402

GOLDEN = ROOT / "evals" / "golden_questions.csv"
FIELDS = ["run_at", "label", "model", "id", "category", "question", "answer", "tools_used", "tool_calls",
          "tokens_in", "tokens_out", "cost_usd", "seconds", "tool_rounds", "stopped", "ungrounded_numbers",
          "retries", "data_stale", "reference_result", "reference_rows", "correct_behavior", "grade", "grade_reason"]
REFERENCE_CAP = 50
RETRYABLE = {"rate_limit", "unreachable"}


def reference(sql):
    """Run the question's fixed reference SQL as the read-only reader. Returns (text, row_count)."""
    if not sql.strip():
        return "n/a: should_decline question has no reference query", 0
    try:
        rows = catalogue._select(sql)
    except catalogue.CatalogueUnavailable:
        return "reference query failed: catalogue unavailable", 0
    text = json.dumps([list(row) for row in rows[:REFERENCE_CAP]], default=str)
    if len(rows) > REFERENCE_CAP:
        text += f" ... (+{len(rows) - REFERENCE_CAP} more rows)"
    return text, len(rows)


def ask(question, pause, retries, answer=chatbot.answer, sleep=time.sleep):
    """Call the chatbot, retrying only rate limits and timeouts with exponential backoff."""
    for attempt in range(retries + 1):
        try:
            return answer(question), attempt
        except chatbot.ChatRefused as refusal:
            if refusal.kind in RETRYABLE and attempt < retries:
                sleep(pause * (2 ** attempt))
                continue
            return {"answer": f"[refused by the app: {refusal.kind}] {refusal.message}",
                    "trace": {"stopped": f"refused: {refusal.kind}", "steps": []}}, attempt
    raise AssertionError("unreachable")


def row_for(question, result, retries, label, model, run_at, ref_text, ref_rows):
    trace = result.get("trace") or {}
    tools = [s for s in trace.get("steps", []) if s.get("type") == "tool"]
    calls = [{"name": s["name"], "arguments": s.get("arguments", {}), "rows": s.get("row_count"),
              "error": s.get("error"), "record_ids": (s.get("record_ids") or [])[:10]} for s in tools]
    return {"run_at": run_at, "label": label, "model": model, "id": question["id"],
            "category": question["category"], "question": question["question"], "answer": result["answer"],
            "tools_used": " ".join(s["name"] for s in tools), "tool_calls": json.dumps(calls),
            "tokens_in": trace.get("tokens_in", 0), "tokens_out": trace.get("tokens_out", 0),
            "cost_usd": trace.get("cost_usd", 0.0), "seconds": trace.get("seconds", ""),
            "tool_rounds": trace.get("tool_rounds", 0), "stopped": trace.get("stopped") or "",
            "ungrounded_numbers": " ".join(trace.get("ungrounded_numbers") or []), "retries": retries,
            "data_stale": (trace.get("freshness") or {}).get("stale", ""),
            "reference_result": ref_text, "reference_rows": ref_rows,
            "correct_behavior": question["correct_behavior"], "grade": "", "grade_reason": ""}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "evals" / "results" / "m5.csv"))
    parser.add_argument("--only", default="", help="comma-separated question IDs, e.g. Q01,Q13")
    parser.add_argument("--label", default="m5")
    parser.add_argument("--pause", type=float, default=4.0, help="seconds between questions (free tiers)")
    parser.add_argument("--retries", type=int, default=4)
    args = parser.parse_args(argv)

    with GOLDEN.open(newline="", encoding="utf-8") as f:
        questions = list(csv.DictReader(f))
    wanted = {q.strip() for q in args.only.split(",") if q.strip()}
    if wanted:
        questions = [q for q in questions if q["id"] in wanted]
    provider = chatbot.Provider.from_env()
    if not provider.configured:
        sys.exit("Set LLM_API_KEY and LLM_MODEL (and LLM_BASE_URL if not OpenRouter) first.")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        sys.exit(f"{out} already exists; graded results are never overwritten. Choose another --out.")
    run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for number, question in enumerate(questions, 1):
            result, retries = ask(question["question"], args.pause, args.retries)
            ref_text, ref_rows = reference(question["reference_sql"])
            writer.writerow(row_for(question, result, retries, args.label, provider.model, run_at, ref_text, ref_rows))
            f.flush()
            trace = result.get("trace") or {}
            print(f"[{number}/{len(questions)}] {question['id']}: {trace.get('seconds', '?')} s, "
                  f"tokens {trace.get('tokens_in', 0)}/{trace.get('tokens_out', 0)}, retries {retries}"
                  + (f", stopped: {trace['stopped']}" if trace.get("stopped") else ""))
            if number < len(questions):
                time.sleep(args.pause)
    print(f"Saved {len(questions)} rows to {out}. Now grade each row by hand (grade, grade_reason).")


if __name__ == "__main__":
    main()
