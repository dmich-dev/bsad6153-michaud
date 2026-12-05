# Milestone 6 | AI review log

**Direct.** DJ asked the assistant to prepare every part of the coursework except recordings, his own judgments and anything marked No AI, without submitting anything. The assistant:
- read the 7.2 assignment and rubric
- revised the Milestone 1 agent idea to a shortlist-only task (see `docs/agent_design.md`)
- built the agent, its tables, its role and the review screen

**Plan step.** DJ did not ask the assistant for a plan before code. In his words: "I didn't really ask the agent for a plan i more so wrote a goal to opus 5.5 and gave it the parameters as to how i wanted the agent to run and what i wanted it to be able to do then iterated and tested from there."

DJ chose OpenRouter as the provider, approved applying the SQL to Supabase and approved pushing and deploying. On Dec 1 he changed the model to Claude Haiku 5.5 after finding the first model too literal.

**Read.** Files for DJ to read before the screencast and defense:
- `app/shortlist_agent.py`: the loop, limits, pinned constraints, evidence check and run cap
- `app/agent_db.py`: the only write path, as `agent_writer`
- `app/agent_ui.py`: the run form, step display and review buttons
- `db/milestone6.sql`: tables, role and grants
- `db/prove_m6_permissions.py`

**Verify (assistant checks so far).**
- **Tests.** 20 tests in `qa/m6_postgres.py` run against a disposable local PostgreSQL 17. They cover:
  - the agent can create runs and pending proposals but cannot approve, insert an accepted proposal or delete catalogue rows
  - the reviewer can change only status, review time and note, and only on pending rows
  - the migration file and the fresh-install files end in the same tables and grants
  - cut-off and empty replies are recorded as stopped, not declined
  - constraints are pinned in code
  - cited records must come from this run's tools and exist in the database
  - the 40-runs-per-day cap and per-call time limits
  - the Agent tab end to end in Streamlit's test runner
- **Test order.** Several tests were written before their fixes; `docs/eval_report.md` and `docs/red_team.md` say which.
- **Supabase.** On Dec 1 the assistant applied `db/milestone6.sql` as `postgres` with DJ's approval. The `agent_writer` password was generated and set as a SCRAM verifier, so the plaintext never reached the server, the repository or chat. All six permission checks then behaved as designed on Supabase over verified TLS. The output is in `docs/agent_design.md`, and every case was rolled back.
- **Rehearsal.** Rehearsal runs used a small local model (Qwen 4B) on a read-only copy of the live catalogue. They found the problems behind four commits: mislabeled cut-offs, an output limit that was too low, a fixed client timeout, and the model changing constraints on its own. These are rehearsal results, not the graded evaluation.
- **Red team.** Two weaknesses were fixed with before-and-after tests: R13, unlimited agent runs, and R14, the sign-in attempt cap resetting on reload.

**Decide.** Assistant decisions for DJ to accept or change:
- **Approval is impossible at the database level, not only in code.** `agent_writer` has no UPDATE on `status`, and its INSERT is limited to `run_id`, `content` and `evidence`.
- **Limits per run:** 8 steps, 60,000 tokens, $0.10, 120 seconds and 2,000 output tokens per call.
- **Limits per day:** 40 runs, counted in the database.
- **Evidence:** a proposal may cite only records that this run's tools returned.
- **Sign-in:** pauses for everyone after 10 failures in 15 minutes. The trade-off is a possible 15-minute lockout of the owner.

**Corrections DJ should know about.** These are places where the assistant's first version was wrong:
- **Cut-off replies.** Replies cut off by the output limit were first recorded as "declined": nothing qualifies. Three of five first-round rehearsal runs were mislabeled this way.
- **Changed constraints.** The model added `sampled_routes_only=true` on its own, and the first version allowed it.
- **900-token limit.** The per-call output limit was too low for a reasoning model, and every second-round run stopped there.
- **Fixed timeout.** The client's 40-second timeout was reported as "provider unreachable" even though the server was up.

**What DJ did (Dec 5).**
- **Graded** all 15 golden answers in both runs himself (`evals/results/m5.csv`, `evals/results/m6_golden.csv`). Accuracy 0.70 before, 0.833 now.
- **Read the traces** and wrote the "DJ's judgment" column in `docs/agent_traces.md`. He questioned the agent re-checking routes the shortlist had already filtered.
- **Chose the change** made because of the traces: tell the model when code pins its constraints.
- **Decided "Should this be an agent?"**: no, a fixed pipeline would do the job better (`docs/agent_design.md`).
- **Red team:** wrote D01 and D02 himself and kept all fourteen of the assistant's inputs.
- **Approved** the deploy of `a371a90` and recorded the screencast: https://www.loom.com/share/c61eaa2bfa684409bdb2861b2feaf51d

**What the assistant did (Dec 5).**
- Built the constraints notice test-first (`984fee4`; 2 new tests, 22 of 22 in `qa/m6_postgres.py`) and re-ran A3 twice and R12 (`b73fe91`). The result is mixed: no false claims about searches afterwards, but no clear saving in steps or cost (`docs/agent_traces.md`).
- Applied DJ's grades verbatim with `grading.py`, which refuses unknown grades, and computed the tables in `docs/eval_report.md` with `evals/summarize.py`.
- Ran D01 and D02 through the same runner as R01-R12 (`evals/results/red_team_dj.csv`).
- Wrote `docs/agent_traces.md`, `docs/red_team.md` and `docs/eval_report.md` from the result files. Causes and stopping layers are labelled as its reading.

**DJ's sign-off (Dec 5).** "I reviewed all grades and red team results and take ownership of this milestone"
