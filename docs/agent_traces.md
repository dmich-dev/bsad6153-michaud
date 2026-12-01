# Milestone 6: reading the agent's traces

> **DRAFT FOR DJ.** The traces below are real runs of this agent's code against a **read-only local copy of the live catalogue** (791 entries, copied Nov 30, 2026), using a **small local model** (Qwen 4B on the homelab server), not the deployed provider. Every step was saved in `agent_runs.steps`.
>
> - **Assistant's reading:** what Hermes noticed.
> - **DJ's judgment:** yours to write. Agree, disagree or add.
>
> Re-run on the deployed provider before submitting if you want the annotated trace to come from the live system.

## Runs so far

| Round | Code | Runs | Result |
|---|---|---|---|
| 1 | `b989527` | 1–5, each task once | 1 proposal (A5) and 4 "declined". 3 of those 4 were really replies cut off by the output limit |
| 2 | `a6e72d6` (trace fixes) | 6–15, each task twice | All 10 correctly recorded as **stopped: output limit per call (900 tokens)** |
| 3 | `d74c8e7` (limit raised to 2,000) | 16–25 | **7 of 10 passed**: A1, A2 and A3 both times, A5 once. 3 timed out at the client's fixed 40 s per call |
| 4 | `89bdaf5` (each call bounded by the run's remaining time) | 26–29 | A4 passed both times with no timeouts. A5 stopped both times at the 2,000-token per-call limit (still open) |

## The annotated trace: run 1 (task A1, before the change)

**Goal:** "Shortlist up to three text models that advertise tool use with a context window of at least 128,000 tokens and example cost at most $1."

**Recorded:** status `declined`, 55.8 s, 6,329 tokens in and 1,772 out, $0.

| # | What the agent did | Result | Assistant's reading | DJ's judgment |
|---|---|---|---|---|
| 1 | Model step 1 (16.6 s, 193 tokens out, no visible text) → calls `shortlist_models` | | A sensible first tool: it's the only one that applies all three constraints. | |
| 2 | `shortlist_models(min_context=128000, max_example_cost_usd=1, sampled_routes_only=true, max_results=3)` | 3 rows | **Wrong parameter.** The task never asked for sampled routes, so the model tightened my constraint on its own. That changes which models qualify. | |
| 3 | Model step 2 (16.4 s, 679 tokens out) → calls `get_data_freshness` | | Reasonable: the prompt asks for one sentence on freshness. | |
| 4 | `get_data_freshness()` | 5 rows | Correct use. | |
| 5 | Model step 3 (22.7 s) → **no tool call, no text, `finish_reason = length` at 900 tokens** | | The model was cut off before writing anything. The whole 900-token call went to hidden reasoning. | |
| 6 | Finish: **`declined`** | | **Misread by my code, not by the model.** The loop treated "no tool calls" as a final answer, so a cut-off reply was recorded as a decision that nothing qualifies. Three rows met the constraints. | |

**Wasted steps:** none in this run. In run 6 (same task, after the first fix), step 2 made three `get_provider_routes` calls that all returned 0 rows. Sampled routes cover only recent models, and the task didn't need routes, so that step was wasted. *DJ's judgment: worth a prompt or tool-description change?*

## The change made because of this trace

Two commits, both shown with traces before and after.

1. **`a6e72d6`: stop mislabeling and pin the constraints in code.**
   - A reply cut off by the output limit, or an empty reply, is now recorded as `stopped` with the reason. A run is `declined` only when the model actually writes that nothing qualifies.
   - The run's three constraints are now overwritten in code on every `shortlist_models` call, and the trace records which ones were changed (`"adjusted"`).

   **After (run 6, same task):** step 3 shows `"adjusted": ["sampled_routes_only"]`, and the run ends `stopped: output limit per call (900 tokens)` instead of a false `declined`. A test reproduces each problem (`qa/m6_postgres.py`).

2. **`d74c8e7`: per-call output limit 900 → 2,000 tokens.** All 10 round-2 runs stopped at the 900-token cap, the most common failure cause. The run-level limits (8 steps, 60,000 tokens, $0.10, 120 s) still bound every run.

   **After (run 16, same task A1, same model):** `shortlist_models` returned 3 rows, three route checks returned 0 rows, then a freshness check. Step 3 wrote 1,184 tokens in 30.9 s and called `save_proposal`. The evidence check passed, and the proposal was saved as **pending** (45.7 s in total, $0). Every mechanical check against the reference SQL passed.

3. **`89bdaf5`: the next problem the traces showed.** Runs 22, 23 and 25 failed exactly 40 s into a model call. That is the client's fixed request timeout, and those runs were recorded as `unreachable` although the model server was up. Each call is now bounded by the run's remaining time, and a timeout is recorded as a timeout.

*DJ: in your own words, which of these changes are you proudest of, and why? This goes in the screencast too.*
