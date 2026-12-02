# Milestone 6 agent design

> **DRAFT FOR DJ.** AIAS 3 (AI collaboration) applies to this documentation. The "Should this be an agent?" conclusion and the final wording are DJ's call. Rows marked **DJ's check** need his own judgment before submission.

## The task

**In one sentence:** when I start an AI coding or agent task, the agent proposes up to three models that meet my context, budget and tool-route constraints. Each is backed by catalogue records, and I accept or reject the proposal.

**Revised from Milestone 1.** In Milestone 1 the agent was to "create a local shortlist and a change report using task constraints such as budget, context requirements, and advertised tools." I kept the shortlist and dropped the change report. The catalogue stores the current listing and per-run sync counts, not a history of each model's price. A change report would therefore have no records to cite, and the evidence rule below would reject it. The six tables in `db/schema.sql` and `db/milestone3.sql` hold no price history.

| Item | Design |
|---|---|
| Trigger | The **Run agent** button on the signed-in **Agent** tab. Public visitors never see it. |
| Inputs | Minimum context, chosen from a fixed list. An optional budget for the example workload (1M input plus 250k output tokens at listed base rates), from $0 to $1,000. "Only models with a sampled tool route," on or off. An optional task note of up to 300 characters, given to the model as data, not instructions. Code validates all inputs before a run exists. |
| Tools | The five read-only Milestone 5 tools (`get_data_freshness`, `shortlist_models`, `lookup_models`, `get_provider_routes`, `catalogue_summary`) through `app_reader`. One new tool, `save_proposal(content, evidence)`, writes through `agent_writer`. |
| Output | One row in `agent_proposals`, always `pending`. It names up to three models, each with its catalogue ID, context, listed prices, example cost and the reason it fits. `evidence` holds the cited record IDs, every tool call, the constraints, any numbers the grounding check could not find in tool results, and the check time. |
| Human decision | **Accept** or **Reject** with an optional note on the same tab. That is the only write the app makes, through `app_reader`, on three columns. |
| Stop conditions (code, `AgentLimits` in `app/shortlist_agent.py`) | 8 model steps. $0.10 per run at the configured price. 60,000 total tokens, so a $0 free tier is still bounded. 120 seconds. 2,000 output tokens per call (raised from 900 after the rehearsal traces; see `docs/agent_traces.md`). 4 tool calls per step. One proposal per run. Each limit is checked before every model call. |
| If nothing qualifies | The agent answers in one or two sentences and saves nothing. The run is recorded as `declined`. |

## Should this be an agent?

**DJ's check: keep, change or reverse this argument in your own words.**

This sits close to the line. For most inputs a fixed pipeline would do the job: run `shortlist_models` with my constraints, then make one LLM call to write up the top three. The agent earns its loop only where the next step depends on the result. With zero rows, it should decline rather than write anything. If I need a sampled route, it has to check `get_provider_routes` for the candidates it found, and a candidate without a route sends it back to the list. If the top candidates are aliases of one canonical model, or have missing prices, it needs `lookup_models` before it can say something true. Those branches could also be hard-coded. I built the loop because those checks depend on what the shortlist returns. The evaluation tests whether that pays off: if the traces show the agent wasting steps or ignoring the branches, the fixed pipeline is the better design and I'll say so in `docs/eval_report.md`.

## Tables and role (Part B)

- **Tables:** `agent_runs` and `agent_proposals` are in `db/schema.sql`. Both IDs are `generated always as identity`, so `agent_writer` needs no sequence permissions.
- **Constraints:** `status` has a CHECK constraint on both tables. A run is `running` exactly when `finished_at` is empty. A proposal is `pending` exactly when `reviewed_at` is empty. `steps` must be a JSON array and `evidence` a JSON object. Token counts and cost cannot be negative.
- **Grants:** `agent_writer` and the two `app_reader` review grants are in `db/roles.sql`. The file sets no password. The password is set privately: on Dec 1 it was generated and set as a SCRAM verifier. The connection string goes only in the host's `AGENT_DATABASE_URL`.
- **Live database:** `db/milestone6.sql` applies the same tables and grants to the existing Milestone 5 database. `qa/m6_postgres.py` builds one database each way and checks that the columns, constraints, indexes and privileges are identical.
- **Supabase defaults:** Supabase gives `anon` and `authenticated` full rights on new `public` tables by default, so the SQL revokes those rights on the two agent tables.

| Role | Gets |
|---|---|
| `agent_writer` | SELECT on the data tables, `sync_runs` and both agent tables. INSERT and UPDATE on `agent_runs`. `INSERT (run_id, content, evidence)` on `agent_proposals`. Nothing else: no DELETE, no CREATE, no `sync_state`. |
| `app_reader` (two new grants) | SELECT on `agent_runs` and `agent_proposals`. `UPDATE (status, reviewed_at, reviewer_note)` on `agent_proposals`. |

### Proof: commands and output

Each test runs in a transaction that is rolled back. `python db/prove_m6_permissions.py` connects as each role through the same TLS-checked connection code the app uses and prints only SQLSTATEs and messages.

**Supabase (required for submission), Dec 1, 2026.**

- **Migration:** the assistant applied `db/milestone6.sql` to the project with DJ's approval, as `postgres`.
- **Password:** the `agent_writer` password was generated and sent as a SCRAM verifier, so the plaintext never reached the server log, the repository or chat.
- **Proof:** the script ran over the Session pooler with verified TLS, with `AGENT_DATABASE_URL` and `APP_DATABASE_URL`. Every case was rolled back.
- **Grants read back after the migration:**
  - `agent_writer` can insert into `agent_proposals` only through `run_id`, `content` and `evidence`.
  - `app_reader` can update only `status`, `reviewed_at` and `reviewer_note`.
  - `anon` and `authenticated` have no rights on either agent table.

```text
$ python db/prove_m6_permissions.py
-- connected as session_user=agent_writer, current_user=agent_writer

-- allowed: record a run and a pending proposal (only run_id, content, evidence)
BEGIN;
WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) INSERT INTO public.agent_proposals (run_id, content, evidence) SELECT run_id, 'proof', '{}'::jsonb FROM r RETURNING proposal_id, status;
OK (1 row(s)) [(1, 'pending')]
ROLLBACK;

-- forbidden: DELETE on a data table
BEGIN;
DELETE FROM public.catalog_entries WHERE catalog_id = 'proof/none';
ERROR 42501: permission denied for table catalog_entries
ROLLBACK;

-- forbidden: approve a proposal by updating its status
BEGIN;
UPDATE public.agent_proposals SET status = 'accepted', reviewed_at = now() WHERE proposal_id = (SELECT max(proposal_id) FROM public.agent_proposals);
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- forbidden: insert a proposal that is already accepted
BEGIN;
WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) INSERT INTO public.agent_proposals (run_id, content, evidence, status, reviewed_at) SELECT run_id, 'proof', '{}'::jsonb, 'accepted', now() FROM r;
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- connected as session_user=app_reader, current_user=app_reader

-- forbidden: change a proposal's content
BEGIN;
UPDATE public.agent_proposals SET content = 'changed by the reviewer' WHERE proposal_id = -1;
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- allowed: the three review columns (no matching row, so nothing changes)
BEGIN;
UPDATE public.agent_proposals SET status = 'rejected', reviewed_at = now(), reviewer_note = 'proof' WHERE proposal_id = -1;
OK (0 row(s))
ROLLBACK;

All six checks behaved as designed.
```

**Local disposable PostgreSQL 17 (rehearsal, same SQL files, Nov 30, 2026).** This is not Supabase; it shows the expected result:

```text
-- connected as session_user=agent_writer, current_user=agent_writer

-- allowed: record a run and a pending proposal (only run_id, content, evidence)
BEGIN;
WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) INSERT INTO public.agent_proposals (run_id, content, evidence) SELECT run_id, 'proof', '{}'::jsonb FROM r RETURNING proposal_id, status;
OK (1 row(s)) [(1, 'pending')]
ROLLBACK;

-- forbidden: DELETE on a data table
BEGIN;
DELETE FROM public.catalog_entries WHERE catalog_id = 'proof/none';
ERROR 42501: permission denied for table catalog_entries
ROLLBACK;

-- forbidden: approve a proposal by updating its status
BEGIN;
UPDATE public.agent_proposals SET status = 'accepted', reviewed_at = now() WHERE proposal_id = (SELECT max(proposal_id) FROM public.agent_proposals);
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- forbidden: insert a proposal that is already accepted
BEGIN;
WITH r AS (INSERT INTO public.agent_runs (goal) VALUES ('permission proof') RETURNING run_id) INSERT INTO public.agent_proposals (run_id, content, evidence, status, reviewed_at) SELECT run_id, 'proof', '{}'::jsonb, 'accepted', now() FROM r;
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- connected as session_user=app_reader, current_user=app_reader

-- forbidden: change a proposal's content
BEGIN;
UPDATE public.agent_proposals SET content = 'changed by the reviewer' WHERE proposal_id = -1;
ERROR 42501: permission denied for table agent_proposals
ROLLBACK;

-- allowed: the three review columns (no matching row, so nothing changes)
BEGIN;
UPDATE public.agent_proposals SET status = 'rejected', reviewed_at = now(), reviewer_note = 'proof' WHERE proposal_id = -1;
OK (0 row(s))
ROLLBACK;

All six checks behaved as designed.
```

## Rules enforced in code, not the prompt

- **Limits.** The loop checks the step, cost, token and time limits before every model call. A run that hits one is recorded as `stopped`, with the limit named.
- **Full trace.** Every step is appended to `agent_runs.steps` as it happens: start, each model step, each tool call, every evidence check, the save and the finish.
- **Evidence.** Before `save_proposal` writes anything, `check_evidence` requires 1 to 30 record IDs of the form `model:`, `route:` or `sync_run:`. Every ID must have been returned by a tool in this run, and `agent_db.missing_records` must confirm it exists in the database. A failed check is logged as a rejected `evidence_check` step. The model is told why and can retry or stop.
- **No self-approval.** The model's arguments never reach the status column, and the database refuses it anyway (proof above).
