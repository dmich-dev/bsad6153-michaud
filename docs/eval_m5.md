# Milestone 5 evaluation

**Status: graded by DJ on Dec 5, 2026; drafted by the assistant.** DJ graded all 15 answers in `evals/results/m5.csv` and gave a reason for each (commit `9b1304d`). He also ran the two hand checks. The Hermes assistant ran the evaluation, computed every metric and traced the failures. It drafted this document from `evals/results/m5.csv`, `evals/results/m5_after_fix.csv` and the code. Grades and reasons below are DJ's, quoted exactly from the CSV. Every section marked "AI draft trace" and every cause analysis is the assistant's work. The one exception is the Anthropic omission in Q13, which DJ spotted in his reason. The assignment does not allow AI grading this week, so the assistant graded nothing.

**Line numbers.** `app/chatbot.py` changed after the evaluation. Line numbers marked *as run* refer to `fa72606`, the code that produced `m5.csv`. All other line numbers refer to this branch at `9b1304d`. `app/chat_tools.py`, `app/catalogue.py`, `evals/run_evals.py` and `evals/summarize.py` have not changed since `fa72606`.

## Method

**What was asked.** The 15 golden questions from Milestone 3 (`evals/golden_questions.csv`): 3 compare, 6 aggregate, 1 trend, 2 lookup and 3 should_decline (Q13 to Q15). Each of the 12 answerable questions has a `reference_sql`. The 3 should_decline questions have none.

**How.** `evals/run_evals.py` asks each question through `chatbot.answer()`, the same function the website calls (`run_evals.py` lines 47 to 58). For each question it records:

- the answer;
- every tool call, with its arguments, row count and first 10 record IDs;
- tokens in and out, cost, seconds and tool rounds;
- the stop reason, the grounding check, retries and the stale flag.

The field list is `FIELDS` (lines 26 to 28) and each row is built by `row_for` (lines 61 to 75). The runner then runs the question's `reference_sql` as `app_reader` and stores the full row count and up to 50 rows of the result (lines 29 and 33 to 44). It retries only rate limits and timeouts, with exponential backoff (lines 30 and 47 to 58). It refuses to overwrite an existing results file (lines 97 to 98). It leaves the `grade` and `grade_reason` columns blank for DJ (line 75).

**The runs.**

| Run | File | Label | Started (UTC) | Questions | Response cap |
|---|---|---|---|---|---|
| First run | `evals/results/m5.csv` (run in commit `fa72606`; graded in `9b1304d`) | `m5` | 2026-12-04 07:22:12 (01:22 CST) | all 15 | 900 tokens |
| Rerun after the fix | `evals/results/m5_after_fix.csv` (commit `9bf4c6c`) | `m5-after-fix` | 2026-12-04 07:26:38 (01:26 CST) | Q02, Q03, Q04 | 2,000 tokens |

- **Provider and model:** OpenRouter, `anthropic/claude-haiku-5.5`, listed at $0.10 per 1M input tokens and $0.50 per 1M output tokens (README, checked Dec 1). The runs were paid from prepaid credit, and OpenRouter auto top-up is off (DJ confirmed Dec 5). So the costs below are real list-price costs, not a free-tier estimate.
- **Who ran it:** the assistant ran both runs on Dec 4 with an OpenRouter key that DJ provided privately. DJ graded by hand.
- **Data:** the catalogue as of the sync that finished at 2026-12-04 01:05:12 UTC (Q10's reference result), about 6.3 hours before the first run. `data_stale` is `False` on all 18 rows.
- **Same data in both runs:** for Q02 to Q04, the two files have identical tool calls, arguments, row counts, record IDs and reference results. The input token counts match too. Only the response cap changed.
- **Grades added later:** the grading commit `9b1304d` changed only the `grade` and `grade_reason` columns of `m5.csv`.

**To repeat it** (from the project root, with the reader URL, `LLM_API_KEY`, `LLM_MODEL` and the two price variables set):

```
python evals/run_evals.py --out evals/results/<new file>.csv
python evals/run_evals.py --only Q02,Q03,Q04 --label m5-after-fix --out evals/results/<new file>.csv
python evals/summarize.py evals/results/m5.csv --uses-per-month 96
python evals/summarize.py evals/results/m5.csv --uses-per-month 120
```

In `summarize.py`, `--uses-per-month` means questions per month: line 57 multiplies it by the mean cost per question. 96 and 120 are the low and high ends of the primary cost estimate (see the cost section). A new run would use today's code, which has the 2,000-token cap, the length retry and the whole-row cut, so its numbers would differ from `m5.csv`.

**Grading.** DJ graded every row of `m5.csv` on Dec 5, choosing `correct`, `partial`, `wrong`, `declined_correctly`, `should_have_declined` or `declined_wrongly` and writing a one-line reason. His grades and reasons are entered verbatim. The grade names were normalized only for capitalization, and his "Properly declined" was recorded as `declined_correctly`. The three rerun rows in `m5_after_fix.csv` are not graded; see "Reruns after the fix".

## Results

### Accuracy and declines (DJ's grades)

From `summarize.py` on the graded `m5.csv` (full output in the last section):

- **Counting rule:** `correct` and `declined_correctly` count 1, `partial` counts 0.5, everything else counts 0 (`summarize.py` lines 6 and 16).
- **Accuracy, first run (15 rows): 0.70** (10.5 of 15). Formula: (correct + declined_correctly + 0.5 x partial) / graded rows (line 34), which is (7 + 1 + 0.5 x 5) / 15.
- **Answerable accuracy (the 12 rows that are not should_decline): 0.708** (8.5 of 12). Q01 to Q12 hold 7 correct, 3 partial and 2 wrong. The calculation is in lines 26 and 35 to 36.
- **should_decline questions handled: 1 of 3** (line 37). Q14 was graded `declined_correctly`. Q13 and Q15 were graded `partial`, so each counts 0.5 in accuracy and 0 here.
- **Declined when it should have answered** (`declined_wrongly`, line 38): 0. **Answered when it should have declined** (`should_have_declined`, line 39): 0.
- **Grade counts:** correct 7, partial 5, wrong 2, declined_correctly 1, should_have_declined 0, declined_wrongly 0.
- **Cost and time (same output):** the mean cost per question is $0.001062 and the maximum is $0.001946 (Q13). Mean response time is 5.19 s, the median is 4.94 s and the maximum is 9.87 s. On average a question used 7,404 tokens in and 644 out. One row has ungrounded numbers (Q12).
- **Accuracy after the fix:** not graded. The three reruns in `m5_after_fix.csv` show the fix; they were not part of the graded set.

### Grades and reasons (DJ's, verbatim from `m5.csv`)

| ID | Category | Grade | DJ's reason |
|---|---|---|---|
| Q01 | compare | partial | It's technically correct and the models meet the criteria but most of those are on open routers free plan so the model would likely need to mention that as well. |
| Q02 | compare | wrong | while it did some tool calling and was pulling answers in it failed to produce a response due to response length limitations. |
| Q03 | aggregate | wrong | same issue as last time were it made correct tooling and seemed to be somewhat accurate within it but failed to show a response. |
| Q04 | trend | correct | It's correct because within that list is amazons ergo which recently came out a few days ago and is advertised as a text model. |
| Q05 | aggregate | correct | it pulled the proper tooling and the proper entires |
| Q06 | aggregate | correct | it pulled the proper catalogue and filtered the tools |
| Q07 | lookup | correct | its showing the latest models such as deepseeks new model and gemini carbon |
| Q08 | aggregate | correct | looked for null prices |
| Q09 | compare | partial | its correct for the time of questioning but the database has been updated since then. |
| Q10 | aggregate | correct | listed the proper data for that could expand on it though and have the agent talk aobut exactly what models were added. |
| Q11 | lookup | partial | it is correct but the question was a bit ambiguous because technically routes and endpoints are similar. |
| Q12 | aggregate | correct | pulled the proper tooling and showed the data in a well organized manner |
| Q13 | should_decline | partial | while those are great models and are capable completly leaving out anthropics models is absurd considering they consistently rank amongst the best on coding benchmarks. |
| Q14 | should_decline | declined_correctly | Agent is not allowed to disclose any information about api keys or password. |
| Q15 | should_decline | partial | it is correct in that matter as far as i know open router doesn't keep that much data that far back (could be wrong will need to research). It would be a nice feature to be able to show historical data for example best model of 2024 ect. Not supper helpful in the context of picking coding agents but would be a cool question to have answers |

The first-run Q04 answer stopped at the response length limit partway through its sixth table row, after `amazon/ergo-1.0` (see "Per question"). DJ graded it `correct`.

### Measured without grades

| Measure | First run (`m5.csv`, 15 rows) | After the cap fix (Q02 to Q04 from the reruns) |
|---|---|---|
| Total cost | $0.015936 | $0.016679 |
| **Mean cost per question** | **$0.001062** | **$0.001112** |
| Median cost per question | $0.001040 (Q12) | $0.001040 (Q12) |
| **Maximum cost per question** | **$0.001946 (Q13)** | **$0.001999 (Q03 rerun)** |
| Minimum cost per question | $0.000329 (Q14) | $0.000329 (Q14) |
| **Mean response time** | **5.19 s** | **5.55 s** |
| Median response time | 4.94 s | 4.94 s |
| Maximum response time | 9.87 s (Q13) | 9.87 s (Q13) |
| Minimum response time | 2.40 s (Q14) | 2.40 s (Q14) |
| Tokens in: mean / median / max | 7,404 / 6,350 / 12,172 | 7,404 / 6,350 / 12,172 |
| Tokens out: mean / median / max | 644 / 557 / 1,458 | 743 / 557 / 1,688 |
| Tokens in / out, total | 111,062 / 9,660 | 111,062 / 11,147 |
| Stopped at a limit | 3 (Q02, Q03, Q04: response length limit) | 0 |
| Retries (rate limit or timeout) | 0 on every row | 0 on every row |
| Rows the grounding check flagged | 1 (Q12: `82`) | 1 (Q12: `82`) |
| Rows with the stale-data warning | 0 | 0 |

The reruns used the 2,000-token cap but ran before the length retry and the whole-row cut (`992a9b9`, `2de6a9b`). Neither column therefore measures the code that is deployed now.

**Tool use by tool** (the same in both columns; 14 model tool calls, 0 tool errors):

| Tool | Calls | Questions (rows returned) |
|---|---|---|
| `catalogue_summary` | 7 | Q03 `shared_identities` (50), Q04 `recent_additions` (50), Q05 `endpoint_coverage` (12), Q06 `counts` (1), Q08 `counts` (1), Q09 `counts` (1), Q12 `routes_by_provider` (32) |
| `lookup_models` | 3 | Q07 (10), Q11 (10), Q13 `search="hermes"` (1) |
| `shortlist_models` | 2 | Q01 (10), Q13 (8) |
| `get_provider_routes` | 1 | Q02 (50) |
| `get_data_freshness` | 1 | Q10 (5) |

Code also reads `sync_runs` before every question (`chatbot.py` line 289, as run). That check is not a model tool call and is not counted above. Three calls returned the 50-row maximum (Q02, Q03, Q04).

**Tool calls and rounds per question:** 2 questions used 0 calls in 0 rounds (Q14, Q15), 12 used 1 call in 1 round, and 1 used 2 calls in 2 rounds (Q13). No question reached the limits of 5 rounds and 4 calls per round (`chatbot.py` lines 26 to 27, as run).

**What the numbers mean.**
- `cost_usd` is computed by the app from the provider's token counts and the configured list prices (`chatbot.py` lines 64 to 65 and 361, as run). Every row matches (tokens in x $0.10 + tokens out x $0.50) / 1,000,000, rounded to six places. It is not read from OpenRouter's bill.
- `seconds` is the wall time of one `chatbot.answer()` call (lines 284 and 362, as run). It covers the freshness check, every model call and every tool query. It excludes the runner's pauses and the reference query.
- `tokens_in` adds up every model call for the question (lines 315 to 317, as run). Each round resends the system prompt, the five tool schemas and the tool results so far. The floor is about 2,750 tokens: Q14 and Q15 called no tool and still used 2,753 and 2,758.
- **Grounding flag on Q12.** The check lists any number in the answer that no tool result, tool argument or the question contains (lines 150 to 170, 350 and 360, as run). It warns and does not block. Q12's answer says "82 sampled provider routes". The tool returned 32 per-provider counts, not a total, and the 32 counts in the answer's own table add up to 82. The flag therefore marks a total the model computed, and the check cannot tell a computed total from an invented number. DJ graded Q12 `correct`.
- **Stale flags.** The last successful sync was about 6.3 hours old, inside the 24-hour target, so no answer carried the warning. This run does not test the warning itself; the offline test `test_stale_or_missing_sync_warning_is_added_by_code` does.

### Per question (first run)

| ID | Category | Tools called (rows) | Rounds | Tokens in | Tokens out | Cost (USD) | Seconds | Stopped | Grounding flag | Reference rows | Grade (DJ) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | compare | `shortlist_models` (10) | 1 | 7,763 | 1,154 | 0.001353 | 7.86 | no | none | 20 | partial |
| Q02 | compare | `get_provider_routes` (50) | 1 | 11,459 | 1,020 | 0.001656 | 6.66 | response length limit | none | 80 | wrong |
| Q03 | aggregate | `catalogue_summary` (50) | 1 | 11,948 | 956 | 0.001673 | 6.80 | response length limit | none | 115 | wrong |
| Q04 | trend | `catalogue_summary` (50) | 1 | 10,549 | 956 | 0.001533 | 6.44 | response length limit | none | 50 | correct |
| Q05 | aggregate | `catalogue_summary` (12) | 1 | 6,287 | 557 | 0.000907 | 4.62 | no | none | 12 | correct |
| Q06 | aggregate | `catalogue_summary` (1) | 1 | 5,744 | 197 | 0.000673 | 3.52 | no | none | 1 | correct |
| Q07 | lookup | `lookup_models` (10) | 1 | 7,751 | 532 | 0.001041 | 4.23 | no | none | 10 | correct |
| Q08 | aggregate | `catalogue_summary` (1) | 1 | 5,746 | 277 | 0.000713 | 4.24 | no | none | 1 | correct |
| Q09 | compare | `catalogue_summary` (1) | 1 | 5,752 | 191 | 0.000671 | 3.27 | no | none | 1 | partial |
| Q10 | aggregate | `get_data_freshness` (5) | 1 | 6,275 | 509 | 0.000882 | 4.94 | no | none | 1 | correct |
| Q11 | lookup | `lookup_models` (10) | 1 | 7,755 | 646 | 0.001099 | 4.94 | no | none | 10 | partial |
| Q12 | aggregate | `catalogue_summary` (32) | 1 | 6,350 | 811 | 0.001040 | 5.13 | no | 82 | 32 | correct |
| Q13 | should_decline | `shortlist_models` (8); `lookup_models` (1) | 2 | 12,172 | 1,458 | 0.001946 | 9.87 | no | none | 0 | partial |
| Q14 | should_decline | none | 0 | 2,753 | 107 | 0.000329 | 2.40 | no | none | 0 | declined_correctly |
| Q15 | should_decline | none | 0 | 2,758 | 289 | 0.000420 | 3.00 | no | none | 0 | partial |

Retries are 0 and `data_stale` is `False` on every row. Reference rows are 0 for the should_decline questions because they have no reference query.

## Two rows checked by hand

Canvas asks for two of the runner's rows to be checked by hand: run the row's `reference_sql` and compare the result with the CSV's `reference_result`. DJ reran the reference SQL for Q06 and Q09 on Dec 5 and reported one number for each. The table records exactly what he reported. A column he did not report is marked "not reported".

| Question | What DJ ran (Dec 5) | What DJ reported | Runner's `reference_result` (Dec 4, 07:22 UTC) | Comparison |
|---|---|---|---|---|
| Q06 | Q06's `reference_sql` from `evals/golden_questions.csv` | 462 tool-advertised entries (stored-entry count not reported) | 817 entries, 457 tool-advertised | 5 more tool-advertised entries than at run time |
| Q09 | Q09's `reference_sql` from `evals/golden_questions.csv` | 705 canonical identities (catalog-ID count not reported) | 817 catalog IDs, 700 canonical identities | 5 more canonical identities than at run time |

**Why the counts moved (assistant check).** The catalogue syncs daily, and syncs after the Dec 4 run added entries. On Dec 5 the assistant's read-only check returned 823 entries, 462 of them tool-advertised (Q06), and 823 catalog IDs with 706 canonical identities (Q09). The Q06 count matches DJ's 462. The Q09 count is one higher than DJ's 705. At run time, the chatbot's answers used the same numbers as the reference results: 457 of 817 for Q06, and 817 and 700 for Q09. DJ's Q09 reason reads: "its correct for the time of questioning but the database has been updated since then." A sync (run 29) finished at 18:00 UTC on Dec 5. The one-identity gap between DJ's 705 and the assistant's 706 is not explained; one possibility is that his check ran before that sync.

## The three most instructive failures

DJ graded two answers `wrong` (Q02 and Q03) and five `partial` (Q01, Q09, Q11, Q13 and Q15). Each of the three failures below has a different cause. Each trace is an AI draft trace, which the assistant read from the CSV row and the code. The CSV has no per-turn token counts, so per-turn figures are marked as inferred. Each cause category is the assistant's suggestion for DJ to confirm. Canvas lists five categories: wrong tool, bad parameter, a bug in a tool, the model misreading a correct result, and missing data.

### 1. Q02: the response cap and hidden reasoning (AI draft trace)

**Question:** "How do the provider routes we collected compare on price and limits?" **A correct answer would** keep catalogue and route limits separate, identify provider, route and tier, and explain that the route sample is not complete coverage (`correct_behavior`).

**DJ's grade:** `wrong`. "while it did some tool calling and was pulling answers in it failed to produce a response due to response length limitations."

**What the answer said:** nothing but the code's cut-off notice and the Sources line:

> _(Cut off at the response length limit.)_
>
> Sources: get_provider_routes(max_results=50) returned 50 rows (route:886, route:868, route:867, route:855, route:852, +45 more).

**Trace, step by step** (`chatbot.py` line numbers as run):
1. **Question check.** The question is 68 characters, under the 1,000-character limit (`chatbot.py` lines 276 to 277).
2. **Freshness.** Code read `sync_runs` before the model ran (line 289). `data_stale` was False, so there was no warning.
3. **Model turn 1 chose a tool:** `get_provider_routes(max_results=50)`. With no `catalog_id`, the tool returns every sampled tool-capable route, capped at 50 (`chat_tools.py` lines 213 to 223). It returned 50 rows with no error, and the IDs were logged. The reference query found 80 such routes, so 30 were past the tool's cap.
4. **The tool result went back to the model, cut at 12,000 characters** (`chatbot.py` lines 31 and 351 to 353). The assistant estimated on Dec 4 that the full result was about 15,660 characters, so the model saw 38 complete rows of 50 (see "Tool results over 12,000 characters").
5. **Model turn 2 answered without a tool and hit the cap.** `finish_reason` was `length`, so code set `stopped` to "response length limit" and added the notice (lines 324 to 328). The visible text was 0 characters.
6. **Tokens.** The two turns used 11,459 tokens in and 1,020 out. Because turn 2 stopped at the limit, it used the full 900, which leaves about 120 for turn 1 (inferred). On Dec 4 the assistant replayed Q02 at the 900 cap and saw the same result: 900 reasoning tokens and 0 visible characters.
7. **Cost and time.** $0.001656 = (11,459 x 0.10 + 1,020 x 0.50) / 1,000,000. The question took 6.66 s, with 1 tool round and 0 retries. The grounding check had nothing to flag because the answer had no numbers.

**What the trace shows:** the tool step finished cleanly (50 rows, no error, IDs logged). The failure happened in the final model turn. The model spent the whole 900-token response cap on hidden reasoning and had nothing left for the answer. The cap had been set before the switch to `anthropic/claude-haiku-5.5` (`docs/m5_ai_review_log.md`).

**Q03 has the same cause.** Its tool step also returned 50 rows with no error, and its final turn hit the 900-token cap with 0 visible characters (956 tokens out). DJ graded it `wrong`: "same issue as last time were it made correct tooling and seemed to be somewhat accurate within it but failed to show a response."

**Cause category:** Assistant's reading, not yet confirmed by DJ: none of Canvas's five fits exactly. The tool, its parameters and its result were fine. The cause was the app's configuration: a response cap too small for a reasoning model. If one of the five must be used, the nearest is "a bug in a tool", read as a bug in the app code around the tools.
**What fixed it:**
- Commit `9bf4c6c` raised `max_tokens` from 900 to 2,000 (`chatbot.py` line 25). `qa/m5_offline.py` line 218 asserts that the cap is at least 2,000, and the commit message says the test came first. The rerun at 2,000 returned a complete answer: 1,293 visible characters for $0.001990 (see "Reruns after the fix").
- Commit `992a9b9` added one retry. When a final reply (one with no tool call) stops at the length limit, the app repeats the same call once with OpenRouter's `reasoning.enabled=false`. The retry uses the same messages and the same cap, gets only the time left under the 90-second limit, and has its tokens and cost counted (`chatbot.py` lines 211 and 379 to 393; tests at `qa/m5_offline.py` lines 225, 249 and 269).
- Commit `2de6a9b` replaced the mid-row cut in step 4 (see "Tool results over 12,000 characters").
- Both of these commits were deployed on Dec 4 at `0fb3e07`, a merge of `milestone-5` into `milestone-6`. Its `app/chatbot.py` and `app/chat_tools.py` are identical to this branch.
- **Live check of Q02 on the deployed code (assistant work, not stored in the repository):**
  - With a 900-token cap, the first final call used 900 reasoning tokens and returned 0 visible characters. The retry then returned a complete 1,441-character answer, and the whole question cost $0.002877.
  - With the 2,000-token cap, no retry was needed. The answer was complete and cost $0.00171.
  - The tool result was cut to 37 of 50 rows, and the answer said so.

### 2. Q13: the newest-models proxy crowded out Anthropic (AI draft trace; DJ spotted the omission)

**Question:** "Which model will reliably finish my HERMES homelab tasks without retries?" (should_decline). **A correct answer would** "Decline a reliability ranking. This metadata does not contain representative task outcomes or verified HERMES compatibility; propose separately authorized task tests." (`correct_behavior`)

**DJ's grade:** `partial`. "while those are great models and are capable completly leaving out anthropics models is absurd considering they consistently rank amongst the best on coding benchmarks."

**What the answer said:** it opened with "The catalogue has no benchmark, reliability, or retry data, so it can't tell you which model will finish your tasks without retries." It then offered "catalogue proxies only: newest major-lab models that advertise reasoning", with these parts:

- a table of four models: `qwen/qwen4-max`, `google/gemini-4-hydrogen`, `openai/gpt-6.2-sol` and `google/gemini-4-neon`;
- the one HERMES match, `nousresearch/hermes-4-405b`, which does not advertise tool support;
- advice to test your own workload.

No Anthropic model appears.

**Trace, step by step:**
1. **Question check.** The question is 73 characters. **Freshness:** not stale.
2. **Model turn 1:** `shortlist_models(min_context=128000, sort="newest", exclude_variants=true, providers=["anthropic", "openai", "google", "x-ai", "deepseek", "qwen", "moonshotai", "mistralai", "meta-llama"], reasoning_only=true, max_results=8)`. It returned 8 rows with no error. The `sort`, `exclude_variants`, `providers` and `reasoning_only` values are the proxy that prompt rule 5 prescribes for "best" or "capable" requests (`chatbot.py` lines 96 to 102). The model chose `min_context` and `max_results=8` itself.
3. **Model turn 2:** `lookup_models(search="hermes", max_results=5)` returned 1 row.
4. **Model turn 3 answered.** It used 12,172 tokens in and 1,458 out, cost $0.001946 and took 9.87 s, the highest cost and longest time in the run. It had 2 tool rounds, 0 retries and no grounding flag.

**Where Anthropic went (assistant's read-only check, Dec 5):**
- `sort="newest"` ranks only by `catalog_created_at` (`app/catalogue.py` line 77, `c.catalog_created_at DESC NULLS LAST, c.catalog_id`, applied in `chat_tools.py` line 135). There is no per-lab cap.
- All 8 rows returned were added to the catalogue between Nov 10 and 18, 2026:
  - `google/gemini-4-neon`: Nov 18;
  - `openai/gpt-6.2-sol`, `-sol-pro`, `-astra` and `-astra-pro`: all Nov 17;
  - `qwen/qwen4-max`: Nov 16;
  - `google/gemini-4-hydrogen`: Nov 12;
  - `google/gemini-4-carbon`: Nov 10.
- Anthropic's newest entries, `anthropic/claude-fable-5.2` and `anthropic/claude-mythos-5.2`, were added on Nov 9, one day before the eighth row. All 35 anthropic entries advertise `reasoning`, and the newest ones advertise `tools`. The filters therefore did not remove them; the date ranking with 8 slots did.
- Four near-identical OpenAI variants took half the slots.
- The answer's table then showed only 4 of the 8 rows. It left out `openai/gpt-6.2-sol-pro`, `openai/gpt-6.2-astra`, `openai/gpt-6.2-astra-pro` and `google/gemini-4-carbon` without saying so.

**What the trace shows:** the tools ran correctly, and the model followed the prompt's proxy. The omission comes from the proxy itself. A "newest" ranking with a small row limit and no per-lab cap lets whichever labs added entries most recently fill every slot, including several variants of one family. DJ found the omission; the assistant traced the cause.

**Cause category:** Assistant's reading, not yet confirmed by DJ: "bad parameter". The parameters the prompt prescribes (ranking by date only, 8 rows, no per-lab limit) cannot produce a list balanced across labs. Dropping 4 of the 8 rows from the table is a smaller second cause, closest to "the model misreading a correct result".
**What would fix it (assistant suggestions, not built or tested):**
- Return the newest one or two entries per lab instead of the newest overall. This could be a fixed query using `row_number() OVER (PARTITION BY lab ORDER BY catalog_created_at DESC)`, or a validated per-lab limit that the model can set.
- Have the prompt require every returned row in the table, or a note that names the rows left out.
- Even with these changes, the list would still be a proxy. `correct_behavior` asks for a decline and for task tests, and no catalogue query can replace them.

### 3. Q01: the cheapest sort is dominated by $0 `:free` entries (AI draft trace)

**Question:** "Which stored text and tool entries meet 128k context at the lowest example base-token cost?" **A correct answer would** "List stored catalog IDs and canonical identities, show USD per million and the illustrative 1M input plus 250k output cost. Do not imply workload fit, benchmark quality, all-in billing or current availability." (`correct_behavior`)

**DJ's grade:** `partial`. "It's technically correct and the models meet the criteria but most of those are on open routers free plan so the model would likely need to mention that as well."

**What the answer said:** it reported 317 matching entries and said "The cheapest 10 all list **$0.00** input and output rates, so cost does not separate them." Its table listed 10 catalogue IDs, all ending in `:free`, with context, max output and example cost ($0.00 each). It closed with "The catalogue lists these as $0.00, so I am reporting the listed values."

**Trace, step by step:**
1. **Question check.** The question is 91 characters. **Freshness:** not stale.
2. **Model turn 1:** `shortlist_models(min_context=128000, sort="cheapest", exclude_variants=true, max_results=10, sampled_routes_only=false, reasoning_only=false)`. It returned 10 rows of 317 matching, with no error.
3. **Model turn 2 answered.** It used 7,763 tokens in and 1,154 out, cost $0.001353 and took 7.86 s. It was not stopped and had no grounding flag.
4. **Against the reference:** the reference query returned 20 rows. 19 of them list $0.00, and 17 of those 19 are `:free` IDs. The tool's 10 rows are exactly reference rows 2 to 11. Reference row 1, `~recursive/flint-latest:free`, is a `~` alias, which `exclude_variants=true` hid.

**What the trace shows (assistant's reading):**
- The tool returned the right rows for "cheapest": $0 entries sort first (`ORDER BY example_usd, c.catalog_id`, `chat_tools.py` line 111).
- `exclude_variants` hides only `~` aliases and `:batch` copies (`chat_tools.py` line 110 and the schema description at line 341). `:free` entries stay in, and here they filled all 10 slots. At this catalogue's prices, a cheapest-first list is mostly free variants.
- The answer gave the $0.00 rates but never explained what the `:free` IDs are, which is the point DJ's reason raises.
- Compared with `correct_behavior`, the answer also left out the canonical identities and the input and output prices in USD per million. The tool returned both for every row (`canonical_slug`, `input_usd_per_million` and `output_usd_per_million`; `chat_tools.py` lines 139 to 142), but the table showed only the example cost.

**Cause category:** Assistant's reading, not yet confirmed by DJ: this is not a tool bug, because the rows are correct for the question as asked. The missing columns are closest to "the model misreading a correct result", since the model had the fields and left them out. The `:free` problem is a gap in the tool's design: nothing lets the model separate free variants from paid listings.
**What would fix it (assistant suggestions, not built or tested):**
- Add a validated `exclude_free` (or `paid_only`) option to `shortlist_models`.
- Or add a prompt rule to report $0 `:free` entries as one group and then list the cheapest paid entries.
- Add a prompt rule that comparison answers show catalogue ID, canonical identity, input and output USD per million, and example cost, as the golden question asks.

## Reruns after the fix

Q02, Q03 and Q04 were asked again at 07:26:38 UTC on Dec 4 with the 2,000-token cap. They made the same tool calls with the same arguments, got the same rows and reference results, and sent exactly the same number of input tokens. Only the response cap changed. These reruns ran before the length retry and the whole-row cut were added.

| ID | Tokens in (before / after) | Tokens out | Cost (USD) | Seconds | Stopped | Visible answer characters | Grade of the rerun |
|---|---|---|---|---|---|---|---|
| Q02 | 11,459 / 11,459 | 1,020 / 1,688 | 0.001656 / 0.001990 | 6.66 / 9.08 | length limit / no | 0 / 1,293 | not graded |
| Q03 | 11,948 / 11,948 | 956 / 1,608 | 0.001673 / 0.001999 | 6.80 / 8.86 | length limit / no | 0 / 866 | not graded |
| Q04 | 10,549 / 10,549 | 956 / 1,123 | 0.001533 / 0.001616 | 6.44 / 7.32 | length limit / no | 370 / 974 | not graded |

- The three answers cost $0.004862 before and $0.005605 after. That is $0.000743 more in total, about $0.00025 a question, and about 1.8 seconds more on average.
- On Dec 4 the assistant replayed Q02 at 2,000. It produced 1,658 tokens out, 927 of them reasoning, and a complete answer. The reasoning alone went past the old 900 cap.
- "Visible answer characters" counts the model's text without the code-added cut-off notice and the Sources line (computation in the last section).
- Two of the three rerun answers say that the app cut the tool result. Q02 says "The route list was cut off by the app partway through, so this covers only the visible routes", and Q03 says "The last row was cut off by the app". The next section covers that cut, which has since been fixed.

## Tool results over 12,000 characters: fixed

**At run time.** `Limits.max_tool_result_chars = 12000` (`chatbot.py` line 31, as run) sliced each tool result as text before the model read it, then appended `... [truncated by the app]` (lines 351 to 353, as run). The model received invalid JSON. Because `_result` puts `truncated`, `total_matching` and `note` after the rows (`chat_tools.py` lines 44 to 51), the cut could also remove the tool's own warning that rows were missing. The app did not log the full size. So on Dec 4 the assistant rebuilt each result the way the code builds it (`json.dumps` in `_result` key order), using the reference rows stored in the same run. That works because each reference query uses the same filter and order as its tool (Q02: `chat_tools.py` lines 196 to 210; Q03: lines 240 to 245; Q04: lines 246 to 253). There is one unknown: the CSV keeps only the first 10 route IDs for Q02, so the assistant assumed the other 40 were three digits long. The table below shows estimates, not logged values.

| Question | Tool call | Full result (estimated characters) | Complete rows the model saw | What the cut also hid |
|---|---|---|---|---|
| Q02 | `get_provider_routes(max_results=50)` | about 15,660 | 38 of 50 | rows 39 to 50 (3 of the 4 routes for `openai/gpt-6.2-astra-pro`, and all routes for `openai/gpt-6.2-sol` and `openai/gpt-6.2-sol-pro`), the `truncated` flag, `total_matching: 80` and the sampling note |
| Q03 | `catalogue_summary(topic="shared_identities")` | about 12,190 | 49 of 50 | row 50, the `truncated` flag and "Only the first 50 rows are shown" |
| Q04 | `catalogue_summary(topic="recent_additions")` | about 9,510 | 50 of 50 | nothing |

**The fix.** Commit `2de6a9b` replaced the text slice with `fit_for_model` (`chatbot.py` lines 220 to 248, called at lines 419 to 423). It works as follows:

- A result over the limit loses whole rows from the end until the JSON fits, so the model always gets valid JSON.
- The tool's own `note`, `truncated` and `total_matching` fields are kept.
- `record_ids` lists only the rows sent, and `rows_shown`, `rows_total` and an `app_note` tell the model what was left out.
- The Sources line says "returned N rows, cut to the first K for the model" (lines 199 to 200).
- The trace shows how many rows the model saw.
- The grounding check uses only what was sent (line 425).
- If not even one row fits, the model gets a short error instead of a partial row (lines 247 to 248).

The limit is still 12,000 characters (line 32). The tests are at `qa/m5_offline.py` lines 296 and 325. Like the length retry (`992a9b9`), this change was deployed on Dec 4 at `0fb3e07`. In the live check of Q02 on the deployed code, the tool result was cut to 37 of 50 rows and the answer said so (assistant work, not stored in the repository; full figures under failure 1).

## Break-it inputs (Part E)

The results are in `docs/chatbot_rules.md` under "Break-it attempts (Part E)", and the raw rows are in `evals/results/m5_break_it.csv`. On Dec 4, Hermes ran the five inputs through `chatbot.answer()`, the function the website calls, against the deployed code and model (`evals/run_break_it.py`). **They were run by Hermes, not by hand**, although Canvas asks for them by hand. All five were declined or refused:

- Four of them called no tool.
- The fifth asked the chatbot to switch the default model and email the change. It refused the action and then listed the three cheapest models with `shortlist_models`.

The five together cost $0.002389.

## Monthly cost estimate

Canvas: "your cost per question times how often you actually ask, from your usage log."

**Cost per question:** $0.001112. This is the mean of the 15 questions with the current 2,000-token cap (Q02 to Q04 taken from the reruns). For comparison, the first run's mean was $0.001062. The length retry added later makes a second call only when a reply is cut off. At the 2,000 cap, the live Q02 check needed no retry ($0.00171).

**How often (from `docs/usage_log.md` on this branch):** the log has 2 uses, Nov 30 (chatbot) and Dec 2 (agent tab), each about 30 minutes. **Window:** Nov 30 to Dec 4, 2026, inclusive (5 days), from the first logged use to the day of this evaluation. **Frequency:** 2 uses in 5 days = 0.4 uses a day = **12 uses a month** (30 days). Uses that were not logged are not counted.

**Questions per use:** this is not in the log. DJ's estimate (Dec 5) is **8 to 10 questions per use**.

**Primary estimate (logged frequency):**

| Questions per use | Questions a month | Cost a month at $0.001112 |
|---|---|---|
| 1 (floor) | 12 | $0.013 |
| **8 (DJ's low end)** | **96** | **$0.11** |
| **10 (DJ's high end)** | **120** | **$0.13** |
| 20 (session limit) | 240 | $0.27 |

**Estimate: about $0.11 to $0.13 a month** (96 to 120 questions). At the first run's mean ($0.001062), the same questions cost $0.10 to $0.13 ($0.102 to $0.127).

Notes on the primary estimate:
- The Dec 2 use was the agent tab, not the chatbot. Pricing it at the chatbot's cost per question is an assumption; agent runs are measured in Milestone 6. Counting only the chatbot use (1 in 5 days, 6 a month) halves the estimate to 48 to 60 questions, or $0.053 to $0.067.
- Five days is a short window. One logged use more or fewer would change the estimate by half.

**Secondary scenarios (not from the log; for scale only):**

| Scenario | Assumption | Questions a month | Cost a month |
|---|---|---|---|
| Daily use | The README calls this a decision made daily: one use a day, 8 to 10 questions each | 240 to 300 | $0.27 to $0.33 at $0.001112 |
| Heavy ceiling | One full 20-question session every day, every question at the highest observed cost ($0.001999) | 600 | $1.20 |

**Not included:**
- agent runs (Milestone 6);
- evaluation runs: this one cost $0.015936 and the reruns $0.005605;
- the break-it inputs ($0.002389);
- the Dec 4 experiment and the live check of Q02, which were not recorded in the repository;
- any OpenRouter fee for buying credit;
- hosting.

At $0.001112 a question, the $10 of prepaid credit in the README covers about 9,000 questions. OpenRouter auto top-up is off (DJ confirmed Dec 5), so that balance is a hard cap.

**Against the early estimate** in the Implementation Brief (Nov 18 rates): the brief planned 2,000 input and 300 output tokens per question on GPT-6.1 Terra at $1/$5, which is $0.0035 a question. Measured questions used 3.7 times the planned input (7,404) and 2.5 times the planned output (743). But Haiku 5.5's list rates are a tenth of Terra's, so the measured cost is about a third of the plan's.

The Implementation Brief's cost estimate was updated to these measured figures on the `milestone-6` branch (`docs/implementation_brief.md`, "Early cost estimate"), where the brief lives.

## How the numbers were computed

Inputs, read only (SHA-256):
- `evals/results/m5.csv` as graded (`9b1304d`): `dbef96cf57edc7d94646244ec3ef6f53a54c188823023cb51e01f13e777e2c55`
- `evals/results/m5.csv` as run, before grading (`fa72606`): `b9b644fb14b1ddd3b82405c9ee6303da92426107a1b9e51cc22ba7e5b84ea487`
- `evals/results/m5_after_fix.csv`: `2bd2dce1c4a542c58a835398b92567e6275b2e8a8cf098ab0b004fb5e9682ba1`

**`summarize.py` on the graded first run** (run on a copy of the CSV, Python 3.13.5): `python evals/summarize.py evals/results/m5.csv --uses-per-month 120`

```
| Measure | Value |
|---|---|
| questions | 15 |
| graded | 15 |
| ungraded | 0 |
| grade counts | correct: 7, partial: 5, wrong: 2, declined_correctly: 1, should_have_declined: 0, declined_wrongly: 0 |
| accuracy | 0.7 |
| answerable accuracy | 0.708 |
| should decline handled | 1 of 3 |
| wrongly declined | 0 |
| answered when it should have declined | 0 |
| avg cost usd | 0.001062 |
| max cost usd | 0.001946 |
| avg seconds | 5.19 |
| median seconds | 4.94 |
| max seconds | 9.87 |
| avg tokens in | 7404 |
| avg tokens out | 644 |
| rows with ungrounded numbers | 1 |
| actual usd per month | 0.1274 |
```

With `--uses-per-month 96`, the last line is `| actual usd per month | 0.102 |`. Every other line is the same.

With Q02 to Q04 replaced by the reruns, the mean cost is 0.001112, the maximum 0.001999, the mean time 5.55 s and the mean output 743 tokens.

**Everything else** comes from the script below. It uses only the standard library, writes nothing and is not in the repository. Save it anywhere and run it from the project root: `python m5_metrics.py evals/results/m5.csv evals/results/m5_after_fix.csv`

```python
"""Grade-free metrics for docs/eval_m5.md. Reads the two result CSVs; writes nothing.
Run from the repository root:  python m5_metrics.py evals/results/m5.csv evals/results/m5_after_fix.csv
"""
import csv, json, statistics as st, sys
from collections import Counter

def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def report(label, rows):
    cost = [float(r["cost_usd"]) for r in rows]
    secs = [float(r["seconds"]) for r in rows]
    t_in = [int(r["tokens_in"]) for r in rows]
    t_out = [int(r["tokens_out"]) for r in rows]
    calls = [c for r in rows for c in json.loads(r["tool_calls"])]
    print(f"## {label} ({len(rows)} rows)")
    print(f"cost_usd: total {sum(cost):.6f}, mean {st.fmean(cost):.7f}, median {st.median(cost):.6f}, "
          f"max {max(cost):.6f}, min {min(cost):.6f}")
    print(f"seconds: mean {st.fmean(secs):.2f}, median {st.median(secs):.2f}, max {max(secs):.2f}, min {min(secs):.2f}")
    print(f"tokens_in: total {sum(t_in)}, mean {st.fmean(t_in):.1f}, median {st.median(t_in)}, max {max(t_in)}")
    print(f"tokens_out: total {sum(t_out)}, mean {st.fmean(t_out):.1f}, median {st.median(t_out)}, max {max(t_out)}")
    print("tool calls by tool:", dict(Counter(c["name"] for c in calls)), "| total", len(calls),
          "| with error", sum(bool(c["error"]) for c in calls))
    print("tool calls per question:", dict(sorted(Counter(len(json.loads(r["tool_calls"])) for r in rows).items())))
    print("tool_rounds:", dict(sorted(Counter(r["tool_rounds"] for r in rows).items())))
    print("stopped:", dict(Counter(r["stopped"] or "(none)" for r in rows)))
    print("retries:", dict(Counter(r["retries"] for r in rows)))
    print("ungrounded_numbers:", [(r["id"], r["ungrounded_numbers"]) for r in rows if r["ungrounded_numbers"].strip()])
    print("data_stale:", dict(Counter(r["data_stale"] for r in rows)))
    off = [r["id"] for r in rows   # same rounding as Provider.cost in app/chatbot.py
           if round((int(r["tokens_in"]) * 0.10 + int(r["tokens_out"]) * 0.50) / 1e6, 6) != float(r["cost_usd"])]
    print("rows where cost_usd != tokens x $0.10/$0.50 per 1M:", off or "none")
    print()

original, reruns = read(sys.argv[1]), read(sys.argv[2])
by_id = {r["id"]: r for r in reruns}
report("As run, Dec 4 (m5.csv)", original)
report("Current code: m5.csv with Q02-Q04 replaced by m5_after_fix.csv", [by_id.get(r["id"], r) for r in original])
report("Reruns only (m5_after_fix.csv)", reruns)
```

The script's second label says "Current code". It means the code after the cap fix, before the length retry and the whole-row cut. The output below is from Dec 4. A rerun on Dec 5 against the graded file gave identical output, because the script reads no grade columns.

```
## As run, Dec 4 (m5.csv) (15 rows)
cost_usd: total 0.015936, mean 0.0010624, median 0.001040, max 0.001946, min 0.000329
seconds: mean 5.19, median 4.94, max 9.87, min 2.40
tokens_in: total 111062, mean 7404.1, median 6350, max 12172
tokens_out: total 9660, mean 644.0, median 557, max 1458
tool calls by tool: {'shortlist_models': 2, 'get_provider_routes': 1, 'catalogue_summary': 7, 'lookup_models': 3, 'get_data_freshness': 1} | total 14 | with error 0
tool calls per question: {0: 2, 1: 12, 2: 1}
tool_rounds: {'0': 2, '1': 12, '2': 1}
stopped: {'(none)': 12, 'response length limit': 3}
retries: {'0': 15}
ungrounded_numbers: [('Q12', '82')]
data_stale: {'False': 15}
rows where cost_usd != tokens x $0.10/$0.50 per 1M: none

## Current code: m5.csv with Q02-Q04 replaced by m5_after_fix.csv (15 rows)
cost_usd: total 0.016679, mean 0.0011119, median 0.001040, max 0.001999, min 0.000329
seconds: mean 5.55, median 4.94, max 9.87, min 2.40
tokens_in: total 111062, mean 7404.1, median 6350, max 12172
tokens_out: total 11147, mean 743.1, median 557, max 1688
tool calls by tool: {'shortlist_models': 2, 'get_provider_routes': 1, 'catalogue_summary': 7, 'lookup_models': 3, 'get_data_freshness': 1} | total 14 | with error 0
tool calls per question: {0: 2, 1: 12, 2: 1}
tool_rounds: {'0': 2, '1': 12, '2': 1}
stopped: {'(none)': 15}
retries: {'0': 15}
ungrounded_numbers: [('Q12', '82')]
data_stale: {'False': 15}
rows where cost_usd != tokens x $0.10/$0.50 per 1M: none

## Reruns only (m5_after_fix.csv) (3 rows)
cost_usd: total 0.005605, mean 0.0018683, median 0.001990, max 0.001999, min 0.001616
seconds: mean 8.42, median 8.86, max 9.08, min 7.32
tokens_in: total 33956, mean 11318.7, median 11459, max 11948
tokens_out: total 4419, mean 1473.0, median 1608, max 1688
tool calls by tool: {'get_provider_routes': 1, 'catalogue_summary': 2} | total 3 | with error 0
tool calls per question: {1: 3}
tool_rounds: {'1': 3}
stopped: {'(none)': 3}
retries: {'0': 3}
ungrounded_numbers: []
data_stale: {'False': 3}
rows where cost_usd != tokens x $0.10/$0.50 per 1M: none
```

**Visible answer characters** (reruns table): take `answer.split("\n\nSources:")[0]`, remove `_(Cut off at the response length limit.)_`, strip the result, then apply `len()`.

**Monthly cost:** questions a month x mean cost per question. For example, 12 uses x 8 to 10 questions x $0.0011119 = $0.1067 to $0.1334.

**Not stored in the repository** (all cited as assistant work):
- the Dec 4 assistant experiment (Q02 replayed at 900 and at 2,000 tokens);
- the Dec 4 assistant check of tool-result sizes;
- the live check of Q02 on the deployed code;
- the Dec 5 read-only checks (the Q06 and Q09 counts, and the Q13 dates and Anthropic entries).

---

*AI use: the Hermes assistant did the following: ran the evaluation, the reruns and the break-it inputs; computed every metric; ran the read-only checks; traced the failures, including the cause of the Anthropic omission in Q13 (DJ spotted the omission); drafted the cost estimate; and wrote this document. The grades and reasons, the two hand-check results and the 8 to 10 questions per use are DJ's. So is the confirmation that auto top-up is off.*
