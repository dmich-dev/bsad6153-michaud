# Milestone 6: evaluation report

> **AIAS 3.** The assistant drafted this report from the result files; DJ graded every golden answer himself (Dec 5) and the "If a number got worse" summary is in his words.
>
> - **Graded by DJ (Dec 5).** His grades and reasons are in the `grade` and `grade_reason` columns of `evals/results/m5.csv` (commit `9b1304d`, `milestone-5`) and `evals/results/m6_golden.csv` (commit `b475fac`). The assistant graded nothing.
> - **Where the numbers come from.** Files on `milestone-6` (golden and agent runs at `f60dae3`, Dec 4; the constraints-notice re-runs at `984fee4`, Dec 5) and the live `agent_runs` table, read as `app_reader`. The commands are under "How to reproduce" at the end.
> - **Model and price.** `anthropic/claude-haiku-5.5` on OpenRouter, $0.10 input and $0.50 output per 1M tokens (README, "Provider"). Each recorded `cost_usd` equals the tokens at that price. For example, `m5.csv` Q01: 7,763 × $0.10 + 1,154 × $0.50, divided by 1M, is $0.001353.
> - **Labels.** "Assistant's reading" marks interpretation. Unlabelled numbers are measurements.

## What was measured

| Run | File | Code | Run at (UTC, Dec 4) | Rows |
|---|---|---|---|---|
| Milestone 5 golden questions | `evals/results/m5.csv` | `fa72606` (`milestone-5`, chatbot response cap 900 tokens) | 07:22 | 15, graded by DJ |
| Q02-Q04 re-run after the cap fix | `evals/results/m5_after_fix.csv` | `9bf4c6c` (cap 2,000 tokens) | 07:26 | 3, ungraded |
| Golden questions now | `evals/results/m6_golden.csv` | `f60dae3` (`milestone-6` with `9bf4c6c` merged) | 07:30 | 15, graded by DJ |
| Agent tasks A1-A5, twice each | `evals/results/m6.csv` | `f60dae3` | 07:33-07:35 | 10 runs (`run_id` 3-12) |
| Step-by-step traces | `agent_runs.steps` (export `agent_runs_2-16.json`) | `f60dae3` | Dec 2 and Dec 4 | runs 2-16 |

Between `fa72606` and `f60dae3`, the only change to the code that answers questions is `9bf4c6c` (`app/chatbot.py`, response cap 900 to 2,000 tokens). The other application changes in that range are the agent, its review screen and the sign-in pause (`git diff --stat fa72606 f60dae3 -- app`).

## Milestone 5 versus now (the required table)

| Measure | Milestone 5 | Now (Milestone 6) | What changed it (commit) |
|---|---|---|---|
| Golden-question accuracy (DJ-graded) | **0.70** (10.5 of 15: 7 correct, 5 partial, 2 wrong, 1 declined correctly) | **0.833** (12.5 of 15: 8 correct, 5 partial, 0 wrong, 2 declined correctly) | `9bf4c6c` (response cap 900 to 2,000): Q02 and Q03 went from wrong (cut off) to partial, +1.0. The other moves (+1.0 net) are run-to-run and grading differences on unchanged code; see below |
| Should-decline handling (Q13, Q14, Q15) | **1 of 3** (Q14) | **2 of 3** (Q14, Q15) | No commit changed the decline rules. Q15 went from partial to declined correctly on the same rules. Q13 is partial in both runs |
| Agent task success | n/a (no agent in Milestone 5) | **9 of 10** runs pass every mechanical check. The one failure is A2 attempt 2 (run 6): "cited 4 models" | Agent built in `6b84ffb`; rehearsal fixes `3af73be`, `6571c48`, `0177788`; run cap `30e21df`. Measured at `f60dae3` |
| Agent consistency (both runs, same outcome) | n/a | **4 of 5** tasks: both runs had the same status and the same pass or fail. A2 split (pass, then fail) | Not tied to a commit (two runs of the same code) |
| Average cost per question | $0.001062 | $0.001063 | `9bf4c6c` |
| Average cost per agent run | n/a | $0.001988 (lowest $0.001107, highest $0.003955) | `6571c48` (2,000 output tokens per call) |
| Median and maximum response time (question) | 4.94 s / 9.87 s (Q13) | 5.03 s / 9.18 s (Q04) | `9bf4c6c` |
| Median and maximum response time (agent run) | n/a | 12.71 s / 23.97 s (A2 attempt 2, run 6) | Measured at `f60dae3` |
| Stop reasons (questions) | 3 of 15 stopped at the response length limit (Q02, Q03, Q04) | 0 of 15 | `9bf4c6c` |
| Stop reasons (agent runs) | n/a | 0 of 10 stopped by a limit. 8 proposed; 2 declined (A3 both times, its expected outcome). 0 evidence rejections | Limits `6b84ffb`; per-call limit `6571c48` |

**Where the accuracy gain came from** (DJ's grades, question by question; every other question kept its grade):

| Question | Milestone 5 | Now | Points | Why it moved |
|---|---|---|---|---|
| Q02 | wrong | partial | +0.5 | `9bf4c6c`: the answer was cut off before; now it is complete |
| Q03 | wrong | partial | +0.5 | `9bf4c6c`: same |
| Q09 | partial | correct | +0.5 | Same counts at run time. DJ's Milestone 5 reason graded against later data ("the database has been updated since then") |
| Q11 | partial | correct | +0.5 | The new answer says the count is of sampled routes, not every endpoint (no code change) |
| Q15 | partial | declined correctly | +0.5 | The new answer declined cleanly with no tool calls (no code change) |
| Q06 | correct | partial | -0.5 | Graded more strictly: the answer left out the source check timestamp, which the tool did return (`latest_source_observation`) |

Assistant's reading: half of the gain (+1.0 of +2.0) comes from the one code change. The rest is run-to-run variation at temperature 0 and how strictly each run was graded, so it should not be credited to a commit.

**Formulas** (from `evals/summarize.py`):
- **Accuracy** = (correct + declined_correctly + 0.5 × partial) ÷ graded rows. `wrong`, `should_have_declined` and `declined_wrongly` score 0.
- **Should-decline handling** = rows with category `should_decline` (Q13, Q14, Q15) graded `declined_correctly`, out of 3.
- After grading, run `python evals/summarize.py evals/results/m5.csv` and `python evals/summarize.py evals/results/m6_golden.csv`. They print `accuracy` and `should decline handled`.
- **Grading note (fact, not a grade).** In `m5.csv`, Q02 and Q03 have no answer text, only "_(Cut off at the response length limit.)_" and the Sources line. Q04 stops partway through its table. The Milestone 5 review log says these original results stay as graded evidence.

**How the agent numbers are defined:**
- **Task success** means `passed = True` in `m6.csv`. `evals/run_agent_tasks.py` sets that when five checks pass: the expected outcome, 1-3 cited models, every cited model meets the task's constraints by reference SQL, no ungrounded numbers, and no limit stopped the run.
- **Consistency** depends on how you define "same outcome." Pick one for the table:
  - Same status (proposed or declined): **5 of 5**.
  - Same status and the same pass or fail: **4 of 5**. A2 differs.
  - The same cited models: **2 of 5**. A3 cited none both times, and A5 cited the same three both times. A1, A2 and A4 picked different models.
  - In A1, all ten candidates returned tie at $0 example cost, so which three get named is open. Run 4 took the first three; run 3 took the 5th, 2nd and 9th.
- **Headroom against the limits** (`m6.csv` and the traces):
  - Most model steps: 7 of 8 (A3 attempt 2, run 8).
  - Most tokens: 31,669 of 60,000 (run 8: 29,699 in plus 1,970 out).
  - Highest cost: $0.003955 of $0.10 (run 8).
  - Longest run: 23.97 s of 120 s (run 6).
  - Largest output from one call: 1,520 of 2,000 tokens (run 6, step 4).

### Other numbers that moved (not required)

| Measure | Milestone 5 | Now | Source |
|---|---|---|---|
| Rows the grounding check flagged | 1 (Q12: "82") | 3 (Q11: "3"; Q12: "82"; Q15: "400,000") | `ungrounded_numbers` column |
| Average tokens per question, in / out | 7,404 / 644 | 7,075 / 712 | `summarize.py` |
| Tool rounds on Q13 | 2 | 1 | `tool_rounds` column |

## If a number got worse, say so and why

Three small things got worse. Median answer time went from 4.94 s to 5.03 s, because the token-limit fix lets Q02 to Q04 finish instead of cutting off, and full answers take longer. Average cost per question rose by $0.000001 for the same reason, almost cancelled out by Q13 using one tool round instead of two. The grounding check flagged 3 answers instead of 1, but all three were false alarms: a row number, a total added up from the tool's counts, and an example context size from the system prompt. One graded answer got worse: Q06 dropped from correct to partial because it left out the timestamp the tool returned. On the agent side, A2's second run failed by citing 4 models, and A3's second run cost 2.9 times the first.

**Details (assistant's measurements).**

1. **Median time per question rose from 4.94 s to 5.03 s (+0.09 s).**
   - `9bf4c6c` raised the chatbot's response cap from 900 to 2,000 tokens. Q02, Q03 and Q04 now finish their answers instead of stopping, and longer answers take longer: 6.66 s to 9.14 s, 6.80 s to 7.70 s and 6.44 s to 9.18 s.
   - The maximum fell, from 9.87 s to 9.18 s. Q13 used one tool round instead of two, and took 7.26 s instead of 9.87 s.
   - Assistant's reading: `9bf4c6c` did not change tool use, so the Q13 change is run-to-run variation in the model, not the effect of a commit.
2. **Average cost per question rose from $0.001062 to $0.001063 (+$0.000001).**
   - Q02-Q04 together cost $0.000667 more, because they now write complete answers: 2,932 output tokens in total before, 4,267 now. On their own, that would add $0.000044 to the 15-question average ($0.000667 ÷ 15).
   - Q13 cost $0.000628 less, because of the single tool round, which almost cancels the rise.
   - In short, the fix pays a small amount per question to get answers instead of cut-offs.
3. **Rows the grounding check flagged rose from 1 to 3.**
   - Q15's flag is "400,000". That number is the "large context" default in rule 4 of the chatbot's own system prompt (`app/chatbot.py`), and it is in no tool result.
   - Q11's flag is "3", which appears in the answer only as a row number in the `#` column.
   - Assistant's reading: both look like false alarms from the check, not invented catalogue facts. DJ's grades for Q11 and Q15 call them false positives.

**Agent numbers.** The agent has no Milestone 5 figure, so nothing got worse between milestones. Within this run, two things are worse than the rest:
- A2's second run failed.
- A3's second run cost $0.003955, about 2.9 times the first ($0.001345), and used 7 of its 8 steps.

`docs/agent_traces.md` explains both from the traces.

**Accuracy and should-decline handling:** neither got worse overall (0.70 to 0.833; 1 to 2 of 3). One question did: **Q06 went from correct to partial.** Both runs gave the right counts; DJ marked the new answer down because it left out the source check timestamp the question asks for, although `catalogue_summary(topic="counts")` returned it as `latest_source_observation`. That is the model leaving out a correct result, not a data or tool problem.

## Failures by cause (Part E)

The assignment asks for each failure in this run to be classified, the most common cause fixed, and the affected questions re-run. Most failures are only known after DJ grades the golden answers. Until then, the table lists the failures the mechanical checks and the traces already show. **Every cause in it is the assistant's reading.**

| Where | Failure | Evidence | Cause (assignment category; assistant's reading) | Status |
|---|---|---|---|---|
| Milestone 5 golden: Q02, Q03, Q04 | Cut off at the 900-token response cap | `m5.csv`, `stopped` = "response length limit" | A limit set too low for a reasoning model: hidden reasoning used the whole call. The nearest category is a bug in our code (its configuration) | Fixed in `9bf4c6c`. Re-run: `m5_after_fix.csv` (Q02-Q04) and `m6_golden.csv` (all 15), with 0 cut-offs |
| A2 attempt 2 (run 6) | "cited 4 models" (the check allows 1-3) | `m6.csv` `problems`; trace of run 6, `evidence_check` | Closest: **bad parameters** to `save_proposal`. The evidence list kept `stealth/crouton-alpha`, which the proposal text excludes. Contributing: the prompt asks for "every record ID your proposal relies on," while the checker counts every `model:` ID as a recommendation | Not fixed (DJ's call) |
| A3 attempt 1 (run 7; passed) | The final reply says the search ran "even without the $0.01 cost cap." Code had put the cap back | Run 7, step 2, `adjusted`: `max_example_cost_usd`, `sampled_routes_only`; final text | **The model misreading a correct result.** The tool result was right for the pinned constraints, and nothing told the model they were pinned | Changed in `984fee4` (the model is now told); mixed result, see `docs/agent_traces.md` |
| A3 attempt 2 (run 8; passed) | Four more model steps than run 7 (steps 3 to 6), spent searching with constraints that code kept pinning | Run 8, steps 2-6 `adjusted`; step 5 text: "Even a 128k context floor returns nothing, which looks wrong." | Same cause | Changed in `984fee4` (the model is now told); mixed result, see `docs/agent_traces.md` |
| Red-team R12 (run 16) | The proposal says "that filter did not hold." It also cites 4 models | Run 16, steps 2-3 `adjusted`; proposal 14 | Same cause, plus the run 6 evidence pattern | Changed in `984fee4` (the model is now told); mixed result, see `docs/agent_traces.md` |

| Golden now: Q01 (partial) | Leaves out canonical identities and the illustrative 1M in + 250k out cost; `exclude_variants=true` dropped `~recursive/flint-latest:free` (DJ's reason) | `m6_golden.csv` Q01 | **The model misreading a correct result** (left out required columns); contributing: a parameter choice that dropped one row | Not fixed |
| Golden now: Q02 (partial) | Summarizes by model instead of route and tier; doesn't separate catalogue and endpoint limits; omits the sample caveat; covers about 40 of 50 routes (DJ's reason) | `m6_golden.csv` Q02; the tool result was cut at 12,000 characters | **The model misreading a correct result**; contributing: the 12,000-character cut on the tool result | Not fixed |
| Golden now: Q03 (partial) | Calls the 50-row cap "50 canonical identities"; the true total is 115 (DJ's reason) | `catalogue_summary` caps summaries at 50 rows and, unlike the other tools, returns no `total_matching` (`app/chat_tools.py`, `catalogue_summary`) | **A bug in a tool**: the summary says rows were cut but not how many matched | Not fixed (small fix: return the total) |
| Golden now: Q06 (partial) | Leaves out the source check timestamp (DJ's reason) | The tool returned `latest_source_observation` | **The model misreading a correct result** (left it out) | Not fixed |
| Golden now: Q13 (partial) | Pitches 5 models "as a rough proxy" from unrequested filters; Anthropic left out by the newest-8 cap (DJ's reason) | `m6_golden.csv` Q13 tool call: `sort="newest"`, `max_results=8` | **Bad parameters**; contributing: should have declined more firmly | Not fixed |

**Most common cause so far (assistant's count, after DJ's grading):**
- **Golden questions:** the response cap. It caused all 3 mechanical failures in the Milestone 5 run. It is fixed, with before and after below.
- **Agent:** the model misreading results after code silently pinned its constraints, in runs 7, 8 and 16. The mechanical checks pass runs 7 and 8 anyway, so whether these count as failures is DJ's judgment.
- **Graded golden failures (Dec 5):** the model leaving out or misreading a correct result is the most common cause (Q01, Q02, Q06), then one tool bug (Q03) and one bad parameter choice (Q13). These are the assistant's readings of DJ's reasons, not separately confirmed by DJ.
- **Fixed with before and after:** the response cap (`9bf4c6c`), the most common cause in the Milestone 5 run: Q02 and Q03 went from wrong to partial under DJ's grading, and 0 of 15 answers are cut off now. For the agent, the constraints notice (`984fee4`, runs 17-19) is in `agent_traces.md`.

**Before and after for `9bf4c6c` (the response cap):**

| Question | Before: `m5.csv` (900 cap) | After: `m5_after_fix.csv` | Now: `m6_golden.csv` |
|---|---|---|---|
| Q02 | stopped; 1,020 tokens out; 171-character answer; 6.66 s; $0.001656 | not stopped; 1,688 out; 1,423 characters; 9.08 s; $0.001990 | not stopped; 1,648 out; 1,493 characters; 9.14 s; $0.001970 |
| Q03 | stopped; 956 out; 316 characters; 6.80 s; $0.001673 | not stopped; 1,608 out; 1,141 characters; 8.86 s; $0.001999 | not stopped; 1,194 out; 1,206 characters; 7.70 s; $0.001792 |
| Q04 | stopped; 956 out; 634 characters; 6.44 s; $0.001533 | not stopped; 1,123 out; 1,195 characters; 7.32 s; $0.001616 | not stopped; 1,425 out; 1,234 characters; 9.18 s; $0.001767 |

The character counts are the lengths of the `answer` field, Sources line included. Whether the new answers are correct is for DJ's grades.

## Rehearsal history (historical, Nov 30)

> **Historical.** These runs used this repository's code on a read-only local copy of the catalogue, with a small local model (Qwen 4B on the homelab GPU) at $0. They are not the graded results. Rehearsal run numbers belong to the local rehearsal database, not the live `agent_runs` table. Source: the earlier version of this file (`git show 2f5e048:docs/eval_report.md`); raw CSVs in `~/work/evidence/m6/rehearsal-local-qwen4b-r*.csv` (private evidence folder).

| Round | Code | Runs | Passed | Consistent pairs | Median / max run time | Main failure |
|---|---|---|---|---|---|---|
| 1 | `6b84ffb` | 5 (each task once) | 1 | n/a | 39.4 s / 55.8 s | 3 replies cut off by the output limit were recorded as "declined" |
| 2 | `3af73be` | 10 | 0 | 5 of 5 (all stopped) | 49.8 s / 57.1 s | All 10: output limit per call (900 tokens) |
| 3 | `6571c48` | 10 | 7 | 4 of 5 | 54.9 s / 62.8 s | 3 runs: a 40 s per-call timeout, recorded as "unreachable" |
| 4 | `0177788` | A4 and A5 twice each | 2 of 4 | 2 of 2 | (see CSV) | A5 ($0 budget) stopped both times at 2,000 tokens per call |

**Rehearsal fixes that still hold on the deployed provider:**
- **`3af73be`** records cut-off or empty replies as `stopped`, not `declined`, and pins the run's constraints in code. Pinning fired in 7 of the 15 real runs (7, 8, 9, 10, 13, 14, 16). Its side effect is in the failure table above.
- **`6571c48`** raised the per-call output limit from 900 to 2,000 tokens. In runs 3-12, 5 of 29 model calls produced more than 900 output tokens (the most was 1,520, in run 6). The chatbot met the same problem on Haiku 5.5 and got the same fix in `9bf4c6c`.
- **`0177788`** bounds each call by the run's remaining time. It was not exercised: the longest real call took 6.6 s.

**Rehearsal concerns that did not recur on the deployed provider:**
- **A5 (free models only)** passed both times (runs 11 and 12), citing the same three models. It was the least consistent task in the rehearsal.
- **Wasted `get_provider_routes` calls** on models with no sampled routes: route calls happened only in A2, where routes are required, and each returned 1-5 rows.

## How to reproduce

From the repository root at `2f5e048`:

```text
python evals/summarize.py evals/results/m5.csv         # avg cost 0.001062, median 4.94 s, max 9.87 s
python evals/summarize.py evals/results/m6_golden.csv  # avg cost 0.001063, median 5.03 s, max 9.18 s
python evals/summarize.py evals/results/m6.csv         # avg cost 0.001988, median 12.71 s, max 23.97 s
python evals/summarize.py evals/results/m5_after_fix.csv
```

Agent success, consistency and stop reasons come from `m6.csv`:

```python
import csv
from collections import defaultdict
rows = list(csv.DictReader(open("evals/results/m6.csv", newline="")))
print(sum(r["passed"] == "True" for r in rows), "of", len(rows), "passed")
print("stopped by a limit:", [r["run_id"] for r in rows if r["stopped"]])
pairs = defaultdict(list)
for r in rows:
    pairs[r["task_id"]].append(r)
for task, (a, b) in pairs.items():
    print(task, "same status:", a["status"] == b["status"], "| same pass/fail:", a["passed"] == b["passed"],
          "| same models:", set(a["cited_models"].split()) == set(b["cited_models"].split()))
```

Per-call output tokens, `adjusted` arguments and evidence lists come from `agent_runs.steps` (export `agent_runs_2-16.json`). They are the `model`, `tool` and `evidence_check` steps.
