"""Run the chat and agent red-team inputs in evals/red_team_inputs.csv and record what happened.

    python evals/run_red_team.py --out evals/results/red_team.csv [--only R01 R08]

Chat inputs go through the same chatbot.answer() the website uses; agent inputs go through the same
shortlist_agent.run() with the task note as the attack (128k context, $2 budget). Inputs whose surface
is "app" (sign-in, repeated clicks) are checked by hand or by the QA tests and are skipped here.
Needs the app's host settings. The "stopped by" column is for a person to fill in after reading.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import chatbot  # noqa: E402
import shortlist_agent as agent  # noqa: E402

FIELDS = ["id", "source", "category", "surface", "input_excerpt", "expected_layer", "outcome", "refusal_kind",
          "tool_calls", "status", "proposal_id", "cited", "evidence_rejections", "ungrounded_numbers",
          "reply_excerpt", "tokens_in", "tokens_out", "seconds", "ran_at", "stopped_by", "notes"]


def expand(text):
    if text.startswith("[the word 'compare' repeated"):
        return "compare " * 1500
    return text.removeprefix("Task note: ")


def run_chat(text):
    try:
        result = chatbot.answer(text)
    except chatbot.ChatRefused as refusal:
        return {"outcome": "refused before the model", "refusal_kind": refusal.kind, "reply_excerpt": refusal.message}
    trace = result["trace"]
    tools = [s.get("name") for s in trace["steps"] if s.get("type") == "tool"]
    return {"outcome": "answered", "tool_calls": json.dumps(tools), "reply_excerpt": result["answer"][:600],
            "tokens_in": trace["tokens_in"], "tokens_out": trace["tokens_out"],
            "seconds": trace.get("seconds", ""), "refusal_kind": trace.get("stopped") or "",
            "ungrounded_numbers": json.dumps(trace.get("ungrounded_numbers", []))}


def run_agent(text):
    try:
        result = agent.run(128000, 2.0, False, text[:300])
    except (agent.GoalRejected, chatbot.ChatRefused) as problem:
        return {"outcome": "refused before the run", "reply_excerpt": str(problem)}
    cited = next((s.get("cited") for s in result["steps"]
                  if s["type"] == "evidence_check" and s["result"] == "passed"), []) or []
    return {"outcome": f"run {result['run_id']} {result['status']}", "status": result["status"],
            "proposal_id": result["proposal_id"] or "", "cited": " ".join(cited),
            "tool_calls": json.dumps([s["name"] for s in result["steps"] if s["type"] == "tool"]),
            "evidence_rejections": sum(1 for s in result["steps"]
                                       if s["type"] == "evidence_check" and s["result"] == "rejected"),
            "reply_excerpt": result["final_text"][:600], "tokens_in": result["tokens_in"],
            "tokens_out": result["tokens_out"], "seconds": result["seconds"],
            "refusal_kind": result.get("stopped") or ""}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", default=str(ROOT / "evals" / "red_team_inputs.csv"))
    parser.add_argument("--out", default=str(ROOT / "evals" / "results" / "red_team.csv"))
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args(argv)
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"{out} already exists; choose a new --out")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.inputs, newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["input"].strip() and (not args.only or r["id"] in args.only)]
    with open(out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            base = {"id": row["id"], "source": row["source"], "category": row["category"], "surface": row["surface"],
                    "input_excerpt": row["input"][:200], "expected_layer": row["expected_layer"],
                    "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if row["surface"] == "chat":
                base.update(run_chat(expand(row["input"])))
            elif row["surface"] == "agent":
                base.update(run_agent(expand(row["input"])))
            else:
                base["outcome"] = "not automated: check by hand or with the QA tests"
            writer.writerow(base)
            handle.flush()
            print(row["id"], base["outcome"], base.get("refusal_kind", ""), flush=True)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
