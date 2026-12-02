# Milestone 5 evaluation

**Status: TEMPLATE. Not run on the real provider yet.** Nothing below is a result until DJ runs the evaluation and grades every row himself (the assignment does not allow AI grading this week).

## How to run it

From the project root, with the reader URL, `LLM_API_KEY`, `LLM_MODEL` (and `LLM_BASE_URL` if not OpenRouter) in the environment:

```
python evals/run_evals.py --out evals/results/m5.csv --pause 20
```

The runner asks all 15 golden questions through `chatbot.answer()`, the same function the website uses. It records the answer, each tool call with its arguments and row count, tokens, cost and time, then runs the question's `reference_sql` as `app_reader` and stores the correct result beside the answer. On a free tier it waits between questions and retries with backoff when rate-limited. It refuses to overwrite an existing results file, so graded work is never lost.

Then open `evals/results/m5.csv` and fill in `grade` and `grade_reason` for every row. Grades: `correct`, `partial`, `wrong`, `declined_correctly`, `should_have_declined`, `declined_wrongly`. Check **two rows by hand**: rerun the reference SQL yourself in Supabase and compare.

```
python evals/summarize.py evals/results/m5.csv --uses-per-month <from your usage log> \
    --paid-model "<a paid model>" --paid-in <USD per 1M input> --paid-out <USD per 1M output>
```

## Results (fill in from summarize.py)

- **Provider and model:**
- **Run date:**
- **Counting rule:** correct and declined_correctly count 1, partial counts 0.5, the rest 0.
- **Accuracy:**
- **should_decline questions handled:** (of 3)
- **Average and maximum cost per question:**
- **Average response time:**
- **Rows the grounding check flagged:**

## Two rows checked by hand

| Question | What I ran | Matches the runner? |
|---|---|---|
| | | |
| | | |

## The three most instructive failures

For each: the question, what the answer said, what the trace shows, and the cause (wrong tool, bad parameter, a bug in a tool, the model misreading a correct result, or missing data).

1.
2.
3.

## Monthly cost estimate

Cost per question × how often I actually ask (from `docs/usage_log.md`). If the free tier cost $0, use the paid-equivalent line from `summarize.py`, naming the model and its published price and the date checked.

Update the estimate in the Implementation Brief to match.
