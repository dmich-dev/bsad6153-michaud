# Milestone 6 | AI review log (in progress)

**Direct.** DJ asked the assistant to prepare every part of the coursework except recordings, his own judgments and anything marked No AI, without submitting anything. The assistant:
- read the 7.2 assignment and rubric
- revised the Milestone 1 agent idea to a shortlist-only task (see `docs/agent_design.md`)
- built the agent, its tables, its role and the review screen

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

**Still DJ's:**
- run the agent tasks twice on the deployed provider and grade the golden questions himself
- fill in the "DJ's judgment" column in `docs/agent_traces.md`
- write "Should this be an agent?" in his own words
- add two red-team inputs of his own and record the results on the live site
- record the screencast
- write his sign-off at the end of this log
