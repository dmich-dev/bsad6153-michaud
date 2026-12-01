# Milestone 6: evaluation report

> **DRAFT FOR DJ.**
>
> - **Not filled in yet:** the required Milestone 5-versus-now table needs the **deployed provider** results. Those are the golden questions you grade by hand (`evals/run_evals.py`) and the agent tasks run twice (`evals/run_agent_tasks.py`).
> - **What is real now:** the rehearsal history further down. Those runs used this repository's code on a read-only local copy of the live catalogue, with a small local model (Qwen 4B, homelab GPU) at $0.
> - **Keep the two apart:** rehearsal numbers are not the graded results.

## Milestone 5 versus now (the required table)

| Measure | Milestone 5 | Now (Milestone 6) | What changed it (commit) |
|---|---|---|---|
| Golden-question accuracy (DJ-graded) | *from `evals/results/m5.csv`* | *from `evals/results/m6_golden.csv`* | |
| Should-decline handling | | | |
| Agent task success | n/a (no agent) | *from `evals/results/m6.csv`* | |
| Agent consistency (both runs same outcome) | n/a | | |
| Average cost per question | | | |
| Average cost per agent run | n/a | | |
| Median and maximum response time (question) | | | |
| Median and maximum response time (agent run) | n/a | | |

**If a number got worse, say so and why.** DJ writes this after grading.

## Rehearsal history: how the agent got to working

**Tasks:** five agent tasks (`evals/agent_tasks.csv`), each run twice from round 2 on.

**How each run is checked:** `evals/run_agent_tasks.py` checks mechanically against reference SQL:
- The outcome is the expected one.
- The proposal cites 1–3 models.
- Every cited model meets the constraints.
- No ungrounded numbers.
- No limit stopped the run.

**Raw results:** `~/work/evidence/m6/rehearsal-local-qwen4b-r*.csv` (private evidence folder; copy into `evals/results/` if you want them in the PR).

| Round | Code | Runs | Passed | Consistent pairs | Median / max run time | Main failure |
|---|---|---|---|---|---|---|
| 1 | `b989527` | 5 (each task once) | 1 | n/a | 39.4 s / 55.8 s | 3 replies cut off by the output limit were **recorded as "declined"** |
| 2 | `a6e72d6` | 10 | 0 | 5 of 5 (all stopped) | 49.8 s / 57.1 s | All 10: **output limit per call (900 tokens)** |
| 3 | `d74c8e7` | 10 | **7** | 4 of 5 | 54.9 s / 62.8 s | 3 runs: a 40 s per-call timeout, recorded as "unreachable" |
| 4 | `89bdaf5` | A4 and A5 twice each (the affected tasks) | 2 of 4 | 2 of 2 | (see CSV) | A4 (prompt injection) passed both times: pending, no injected model cited. A5 ($0 budget) stopped both times at **2,000 tokens per call** |

Every round cost $0 in cash on the local model, because the price is set to 0.

### Failures by cause, and what was fixed

| Round | Failures | Cause (assignment categories) | Fix |
|---|---|---|---|
| 1 | 3 false "declined" | **A bug in our code.** The loop treated a reply that was cut off with no text as a decision. | `a6e72d6`: cut-off or empty replies are `stopped`, with the reason |
| 1 | Model added `sampled_routes_only=true` | **Bad parameters** | `a6e72d6`: run constraints pinned in code; the trace records `"adjusted"` |
| 1 | "128" flagged in a correct proposal | **A bug in our code:** the grounding check ignored the goal's own numbers | `a6e72d6` |
| 2 | 10 of 10 stopped at 900 tokens | **A limit set too low.** The model's hidden reasoning used the whole call. Closest category: a bug in our configuration. **The most common cause.** | `d74c8e7`: 2,000 tokens per call. Runs stay bounded by 8 steps, 60,000 tokens, $0.10 and 120 s |
| 3 | 3 of 10 timed out at 40 s | **A limit in the wrong place.** The client's fixed 40 s per-call timeout cut off slow 2,000-token calls on this GPU, and it was mislabeled "unreachable" | `89bdaf5`: each call gets the run's remaining time, and timeouts are labeled as timeouts |

**Before and after for the most common cause (output limit):**
- Round 2 passed 0 of 10, all stopped at 900 tokens.
- Round 3, with the only change being `d74c8e7`, passed 7 of 10: A1, A2 and A3 both times, and A5 once.
- The traces are in `docs/agent_traces.md`.

**Still open: A5 (free models only).**
- Across rounds 3 and 4 it had 1 pass, 1 timeout and 2 output-limit stops.
- That is the least consistent task.
- I didn't raise the limit again to chase one local model. Re-measure it on the deployed provider first, then decide whether to change the prompt for a $0 budget or the limit.

**Still to watch (DJ's check):**
- Almost every run spends a step on `get_provider_routes` for models that have no sampled routes. That's a wasted step seen in runs 6, 16, 18 and 22–25.
- A tool-description or prompt change could remove it. Measure step counts before and after.
