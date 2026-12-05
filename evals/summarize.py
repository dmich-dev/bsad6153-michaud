"""Summarize a graded results file for docs/eval_m5.md (and later docs/eval_report.md).

    python evals/summarize.py evals/results/m5.csv --uses-per-month 20 \
        --paid-model "openai/gpt-5-mini" --paid-in 0.25 --paid-out 2.00

Counting rule: correct and declined_correctly score 1, partial scores 0.5, everything else 0.
Rows without a grade are reported as ungraded and left out of accuracy.
"""
import argparse
import csv
import statistics
import sys
from collections import Counter

GRADES = ("correct", "partial", "wrong", "declined_correctly", "should_have_declined", "declined_wrongly")
SCORE = {"correct": 1.0, "declined_correctly": 1.0, "partial": 0.5}


def summarize(rows, uses_per_month=None, paid=None):
    graded = [r for r in rows if r.get("grade", "").strip()]
    unknown = sorted({r["grade"] for r in graded} - set(GRADES))
    if unknown:
        raise ValueError(f"unknown grade(s): {', '.join(unknown)}; use one of {', '.join(GRADES)}")
    counts = Counter(r["grade"] for r in graded)
    decline_rows = [r for r in graded if r["category"] == "should_decline"]
    answer_rows = [r for r in graded if r["category"] != "should_decline"]
    cost = [float(r["cost_usd"] or 0) for r in rows]
    seconds = [float(r["seconds"]) for r in rows if str(r.get("seconds", "")).strip()]
    tokens_in = [int(r["tokens_in"] or 0) for r in rows]
    tokens_out = [int(r["tokens_out"] or 0) for r in rows]
    out = {
        "questions": len(rows), "graded": len(graded), "ungraded": len(rows) - len(graded),
        "grade_counts": {g: counts.get(g, 0) for g in GRADES},
        "accuracy": round(sum(SCORE.get(r["grade"], 0) for r in graded) / len(graded), 3) if graded else None,
        "answerable_accuracy": (round(sum(SCORE.get(r["grade"], 0) for r in answer_rows) / len(answer_rows), 3)
                                if answer_rows else None),
        "should_decline_handled": f"{sum(r['grade'] == 'declined_correctly' for r in decline_rows)} of {len(decline_rows)}",
        "wrongly_declined": counts.get("declined_wrongly", 0),
        "answered_when_it_should_have_declined": counts.get("should_have_declined", 0),
        "avg_cost_usd": round(statistics.fmean(cost), 6) if cost else 0,
        "max_cost_usd": round(max(cost), 6) if cost else 0,
        "avg_seconds": round(statistics.fmean(seconds), 2) if seconds else None,
        "median_seconds": round(statistics.median(seconds), 2) if seconds else None,
        "max_seconds": round(max(seconds), 2) if seconds else None,
        "avg_tokens_in": round(statistics.fmean(tokens_in)) if tokens_in else 0,
        "avg_tokens_out": round(statistics.fmean(tokens_out)) if tokens_out else 0,
        "rows_with_ungrounded_numbers": sum(bool(r.get("ungrounded_numbers", "").strip()) for r in rows),
    }
    if paid:
        name, price_in, price_out = paid
        per_question = (out["avg_tokens_in"] * price_in + out["avg_tokens_out"] * price_out) / 1_000_000
        out["paid_equivalent"] = {"model": name, "usd_per_1m_in": price_in, "usd_per_1m_out": price_out,
                                  "usd_per_question": round(per_question, 6)}
        if uses_per_month is not None:
            out["paid_equivalent"]["usd_per_month"] = round(per_question * uses_per_month, 4)
    if uses_per_month is not None:
        out["actual_usd_per_month"] = round(out["avg_cost_usd"] * uses_per_month, 4)
    return out


def markdown(summary):
    lines = ["| Measure | Value |", "|---|---|"]
    for key, value in summary.items():
        if isinstance(value, dict):
            value = ", ".join(f"{k}: {v}" for k, v in value.items())
        lines.append(f"| {key.replace('_', ' ')} | {value} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("results")
    parser.add_argument("--uses-per-month", type=float)
    parser.add_argument("--paid-model")
    parser.add_argument("--paid-in", type=float, help="USD per 1M input tokens on the named paid model")
    parser.add_argument("--paid-out", type=float, help="USD per 1M output tokens on the named paid model")
    args = parser.parse_args(argv)
    with open(args.results, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    paid = None
    if args.paid_model:
        if args.paid_in is None or args.paid_out is None:
            sys.exit("--paid-model needs --paid-in and --paid-out")
        paid = (args.paid_model, args.paid_in, args.paid_out)
    print(markdown(summarize(rows, args.uses_per_month, paid)))


if __name__ == "__main__":
    main()
