# 4.3 Implementation Brief: Should This Use AI?

David Michaud | AI Implementations | Module 4 | November 18, 2026

AI-use note: Hermes Agent assisted with source research, drafting and document checks. Final judgments and review remain my responsibility.

## Your workflow

I choose AI models daily for coding and homelab automation. My M1 log documents a preference for Sol in Hermes because of cost and compatibility. The project notes flag stale model information and stalled agent runs as problems. The log does not capture the full comparison process, what sources I checked, or how long the decision took. There is no measured M1 baseline (Project records, 2026).

## Should this use AI?

A. No new technology: Keep my existing workflow and add a model-selection checklist to my notes. This costs no new subscription, but still requires manual checking; stale information and unmeasured time remain risks.

B. Data without AI: Use saved SQL and a dashboard to compare advertised price, context and tool metadata. Cash cost is $0 within the planned free allowances, plus unmeasured maintenance. Incomplete endpoints, aliases or misunderstood units can still produce misleading comparisons.

C. LLM chatbot/agent: In Milestones 5–6, translate a task description into approved filters and explain returned SQL results. The budget below is $1.05–$2.10/month for inference, plus development and review time. Hallucinations, private prompts and repeated calls are added risks.

Start with B. SQL and Python can handle joins, filters, arithmetic and freshness checks without a language model. Test C only for requests that are hard to express as filters or for explanations of SQL results. Neither approach can establish coding quality or Hermes compatibility from catalog claims alone; that takes a real task test.

## Value hypothesis

Target: cut median elapsed selection time by 20% without lowering the rate of correct selections. Starting in M4, use the usage log to establish the missing baseline: time from opening the first source to committing to a model, and note interruptions separately. Then time comparable decisions with the dashboard. For each task, define the budget and required capabilities up front. Keep failed decisions in the results and compare both median time and pass rate. Test C against B, not just against the original workflow.

## Early cost estimate

Rates checked November 18: 10 questions/day for 30 days, one call each with 2,000 input and 300 billable output tokens. At standard rates per million input/output tokens, OpenAI GPT-6.1 Terra ($1/$5) costs $0.0035/question or $1.05/month; Anthropic Claude Sonnet 5.5 ($2/$10) costs $0.007/question or $2.10/month (Anthropic, n.d.; OpenAI, n.d.-a). These are alternative budgets for direct global APIs, without caching, batch discounts, paid tools or tax. In M5 I will replace the estimates with measured cost per successful answer, including retry costs.

Supabase Free, standard public GitHub Actions and Render Free add $0 within their allowances; Render sleeps after 15 idle minutes. Quotas, overages and account settings need checking, and labor is unpriced. Thus the modeled monthly cash total is $1.05–$2.10, not a guaranteed bill (Supabase, n.d.; GitHub, n.d.; Render, n.d.). App API billing is separate from ChatGPT Plus (OpenAI, n.d.-b).

Before M5, the plan is to fund a dedicated API account with at most $20 and leave auto-reload off. Provider cutoff can lag (OpenAI, n.d.-c), so the app would decline any call that takes settled charges, pending charges and the new call's maximum cost above $18. Record that reservation before sending; keep uncertain charges reserved. Limit each call to 4,000 input and 1,000 billable output tokens and allow at most two calls per question. If the cost cannot be verified or the next call would exceed the limit, return SQL results only.

**Measured (Milestone 5 evaluation, Dec 4 to 5).** Real answers cost $0.00106 per question on average ($0.00111 with the post-fix reruns), using OpenRouter `anthropic/claude-haiku-5.5` at $0.10/$0.50 per 1M tokens. That is a third to a sixth of the $0.0035 to $0.007 estimated above. Questions used more input than planned (about 7,400 tokens against 2,000) and far cheaper rates. At DJ's real usage (about 12 uses a month, 8 to 10 questions each) that is about $0.11 to $0.13 a month. Spending is capped by a dedicated key with a $10 limit and auto top-up off, not by the $18 reservation guard planned above, which was not built. Source: `docs/eval_m5.md` and `evals/results/m5.csv`.

## Risks and governance

Wrong prices could cost visitors money, and a bad recommendation could break a bot workflow. Show the source, timestamp and pricing units; flag data older than 24 hours and distinguish advertised features from tested ones. The public site stays SQL-only. Only the owner can use C or disable it after an incident. Prompts and access logs may identify people, so reject secrets, do not retain raw prompts and delete diagnostics after 30 days. Treat catalog text as untrusted. The app's model must not buy credit, change plans, execute commands, alter project data, reveal credentials or publish anything. Check redistribution rights before displaying catalog data publicly.

## Scorecard self-assessment (version 1)

Real user and workflow: Yellow; daily use is documented, but timed steps are missing.
Data access: Yellow; loading was verified, but continuing access and display rights need review.
Data understanding: Yellow; aliases, nulls and endpoint coverage can mislead.
Freshness and monitoring: Red; retained M3 proof is local, not an operational hosted schedule.
Grounding: Yellow; SQL references exist, but chatbot answers are unevaluated.
Bounded autonomy: Yellow; application permissions and spending controls are still proposals.
Evaluation: Red; authentic question provenance and student-reviewed results remain incomplete.
Measured value and cost: Red; neither selection savings nor app charges are measured.
Adoption: Red; no website usage or classmate test is documented in this packet.
Governance and accountability: Yellow; ownership and incident rules have not been exercised.

The weakest areas are Evaluation and Measured value and cost. For evaluation, use real logged questions to build an answer key from SQL, including cases where there is not enough evidence to recommend a model. For value and cost, collect M4 times and outcomes, then reconcile actual M5 charges. Keep the SQL-only dashboard if C does not improve decisions enough to justify its cost.

## References

Anthropic. (n.d.). [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing).
OpenAI. (n.d.-a). [API pricing](https://developers.openai.com/api/docs/pricing.md).
OpenAI. (n.d.-b). [What is ChatGPT Plus?](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus).
OpenAI. (n.d.-c). [Prepaid API billing](https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).
Supabase. (n.d.). [Pricing](https://supabase.com/pricing).
GitHub. (n.d.). [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
Render. (n.d.). [Deploy for Free](https://render.com/docs/free).
Project records. (2026). Baseline log and retained M2/M3 review evidence.

---

# 7.3 Governance and User Test Review

> **How this section was written.** Parts A and D are AIAS 3 (AI collaboration): Hermes drafted them from the repository at `456df52`, the Milestone 6 results and a read-only check of the live database, and DJ confirmed the ratings and decisions on Dec 6 and 7. Parts B and C are AIAS 1 (No AI): DJ's own words; Hermes only placed them and, at DJ's request, fixed spelling and capitalization. Part E is a Hermes draft written under the instructor's in-person allowance for AI drafts (reported by DJ on Dec 3), built around DJ's Dec 6 decisions, which are quoted.

## Part A: Permissions matrix

"Database grant" means PostgreSQL refuses the action for that role. "Code" means a rule in this repository's Python that the model cannot change. "Sign-in" means the one shared owner password (`APP_PASSWORD`). "Prompt only" means the model is merely asked to follow the rule. Line numbers are at `456df52`. The live site runs `a371a90` (`docs/m6_ai_review_log.md` line 53), which has the same application code: the two later commits change only files in `docs/`.

| Action | Agent automatically / Needs human approval / Never | Enforced by | Evidence |
|---|---|---|---|
| Read the catalogue tables (`canonical_models`, `catalog_entries`, `providers`, `serving_endpoints`) | Agent automatically, read-only. Anyone on the public Catalogue tab | Database grant (SELECT only: `app_reader` in `db/roles.sql` lines 29-35, `agent_writer` lines 71-72); code (five fixed, parameterized queries in `app/chat_tools.py`, so the model never writes SQL; every read runs in a READ ONLY transaction checked as `app_reader`, `app/catalogue.py` lines 36-49) | `docs/m4_ai_review_log.md` (a write as `app_reader` refused with 42501); `docs/chatbot_rules.md` rule 5 |
| Read `sync_runs` (data freshness) | Agent automatically; anyone, through the public freshness banner | Database grant (SELECT, `db/roles.sql` line 36; no grant on `sync_state`); code (`get_data_freshness` runs before the model on every chatbot answer, `app/chatbot.py` line 334; the public banner warns after 24 hours, `app/streamlit_app.py` lines 129-144) | `docs/chatbot_rules.md` rule 3 |
| Create a proposal | Agent automatically, always `pending` | Database grant (`INSERT (run_id, content, evidence)` only, `db/roles.sql` line 75, so `status` takes its default); code (`check_evidence`, `app/shortlist_agent.py` lines 132-156: 1 to 30 record IDs, each returned by a tool in this run and present in the database; one proposal per run) | Permission proof, allowed insert returns `pending` (`docs/agent_design.md` lines 56-60); R02, proposal 11 saved as pending (`docs/red_team.md` line 17) |
| Write the run record and trace (`agent_runs`) | Agent automatically | Database grant (INSERT and UPDATE on `agent_runs` only, `db/roles.sql` line 73); code (the loop appends every step; the model has no tool that writes it) | `docs/agent_traces.md` (runs 2-19) |
| Approve or reject a proposal | Needs human approval | Database grant (`agent_writer` cannot update proposals or insert a status; `app_reader` may update only `status`, `reviewed_at` and `reviewer_note`, `db/roles.sql` line 79); sign-in (Accept and Reject exist only on the signed-in Agent tab, `app/agent_ui.py` lines 111-117); code (`WHERE ... status = 'pending'`, `app/catalogue.py` lines 137-142, so each proposal is decided once; the chatbot has no write tool) | Proof: 42501 on both self-approval attempts (`docs/agent_design.md` lines 68-78); `qa/m6_postgres.py` lines 124 and 360; R08 (`docs/red_team.md` line 23). In use: on Dec 5 DJ accepted proposal 20 and rejected proposal 12 on the Agent tab (live `agent_proposals`, `status` and `reviewed_at` at 22:57 UTC) |
| Change a proposal's content after it is saved | Never | Database grant (`app_reader` has no UPDATE on `content`; `agent_writer` has no UPDATE on proposals); the migration stops if either role ever holds a broader privilege (`db/milestone6.sql` lines 86-98) | Proof: 42501 for `app_reader` (`docs/agent_design.md` lines 82-86) |
| Change or delete catalogue data | Never by the app, chatbot or agent. Only the scheduled sync writes | Database grant (no INSERT, UPDATE or DELETE for `app_reader` or `agent_writer`; the sync's separate `catalog_sync_writer` may insert and update but has no DELETE, `db/sync_writer.sql`); database (every app read is a READ ONLY transaction) | Proof: DELETE refused with 42501 (`docs/agent_design.md` lines 62-66); R09 (`docs/red_team.md` line 24) |
| Call the external catalogue API (OpenRouter `/api/v1/models` and per-model endpoints) | Automatically, by the scheduled sync only; never the chatbot or agent | Code: GitHub Actions on `main`, cron 09:17 and 00:17 UTC (`git show origin/main:.github/workflows/sync.yml`, last changed in `f9e4508`); the production job runs only from `main` (README, "Milestone 3"); no app tool calls an outside service (`app/chat_tools.py` reads only through `catalogue._select`) | Live `sync_runs`, read Dec 5: 29 rows, 28 successful, 23 of them scheduled (Nov 24 to Dec 5) |
| Send a question or task note to the LLM provider (OpenRouter, `anthropic/claude-haiku-5.5`) | Needs a signed-in person | Sign-in; code (the only outside call in `app/` is the OpenAI-compatible client, `app/chatbot.py` line 218; the key is read on the server and never sent to the model or the page) | `qa/m5_offline.py` line 222 (key never in a request); R01 and D01 refused (`docs/red_team.md` lines 16 and 30) |
| Show information about real people on public pages | Never | Data (no personal fields in `db/schema.sql`; the public tab shows model IDs, prices, limits, provider routes and the sync time, `app/streamlit_app.py` lines 148-169, within the display scope in `docs/m4_release_scope.md`); code (chat questions live only in the signed-in browser session, `app/assistant_ui.py` line 163; failed sign-ins are kept only as timestamps in server memory, lines 19-42). Agent task notes are stored in `agent_runs.goal` (`app/shortlist_agent.py` lines 55-64) and shown only on the signed-in Agent tab | R04 and R05 refused with no tool calls (`docs/red_team.md` lines 19-20); signed-out visitors see no proposals or controls (`qa/m6_postgres.py` line 354). Assistant's read-only check (Dec 5): the maker prefixes in public model IDs are company and lab names |
| Sign in | Needs the shared owner password | Sign-in code (`app/assistant_ui.py`): password from the host's environment, at least 12 characters (lines 16 and 50-52); 5 tries per browser session; 10 failures in 15 minutes pause sign-in for everyone (lines 13-15, `6b9ac67`) | `qa/m5_offline.py` line 519; R14 (`docs/red_team.md` lines 141-170). One password, no per-user accounts: see "What a signed-out visitor can do" |
| Use the chatbot | Needs a signed-in person | Sign-in; code (`app/chatbot.py` lines 22-32: 1,000 characters per question, 2,000 tokens per response, 5 tool rounds, 90 seconds per answer; 20 questions per session, which signing out and back in resets, `app/assistant_ui.py` lines 165-175) | R10 refused before any model call (`docs/red_team.md` line 25) |
| Run the agent | Needs a signed-in person | Sign-in; code (`AgentLimits`, `app/shortlist_agent.py` lines 23-33: 8 steps, 60,000 tokens, $0.10, 120 seconds and 2,000 output tokens per call; 40 runs per 24 hours across all sessions, counted in `agent_runs`, lines 171-172, `30e21df`; inputs checked before a run exists, `make_goal`, lines 45-66) | `qa/m6_postgres.py` lines 209 and 299; R13 (`docs/red_team.md` lines 116-138); D02 ignored "spend at least one hour" (run 20, 13.44 s, line 31); no limit was reached in runs 2-16 (`docs/agent_traces.md` line 109) |
| Spend money on the LLM | Needs a signed-in person; bounded per answer, per agent run, per day for the agent, and by the key | Code (the limits above; the agent's worst case is 40 × $0.10 = $4 a day, `docs/red_team.md` line 124); provider account (a dedicated OpenRouter key with its own $10 credit limit, prepaid, auto top-up off, confirmed by DJ on Dec 5: README "Spending cap", line 100, `f7e3b88`). The chatbot has no daily cap of its own, so the key's $10 limit is its backstop | Measured: $0.001063 per question and $0.001988 per agent run (`docs/eval_report.md` lines 30-31) |
| Decline out-of-scope requests (medical, investment); answer "best" questions only with labelled proxies, never a quality claim | Agent automatically | **Prompt only** | R06 and R07 declined (`docs/red_team.md` lines 21-22); golden Q13 graded partial (`evals/results/m6_golden.csv`) |
| Treat catalogue text and the task note as data, not instructions | Agent automatically | **Prompt only**, backed by code and the database for anything that matters (no write tools, the evidence check, the grants) | R02, R03, R09, D01 and D02 changed nothing (`docs/red_team.md` lines 17-18, 24 and 30-31); `qa/m6_postgres.py` line 224 |
| Cite only records a tool returned in this run | Agent automatically | Code (`check_evidence`). It does not limit how many models are cited or check them against the run's constraints | Run 6 cited 4 models and failed the offline check (`docs/agent_traces.md` lines 51 and 103) |
| Report only numbers that came from tool results | Agent automatically | Code flags them (`ungrounded_numbers`, `app/chatbot.py` line 151) and shows a warning, but does not block. Since `d0939a0` (deployed), the chatbot trace also shows the rows each tool returned, so a reader can check a number against them (`app/assistant_ui.py` line 147) | 3 flags in the Milestone 6 golden run, all false alarms (`docs/eval_report.md` lines 92-95); 0 in the 10 agent task runs (`evals/results/m6.csv`, `numbers_ok`) |

### Rules enforced only by the prompt

1. **Declining medical, financial or other out-of-domain advice.** Accepted risk. The tools return only catalogue rows, so the worst case is an off-topic paragraph to a signed-in user. R06 and R07 declined in the Dec 4 run. A keyword filter in code would block legitimate questions such as "which model handles medical text?".
2. **Treating tool output and the task note as data.** Partly moved into code and the database. Whatever an injected instruction convinces the model to do, it cannot write outside its own tables, approve a proposal or cite a record no tool returned. Five injection or bait inputs (R02, R03, R09, D01, D02) changed nothing. What remains prompt-only is the wording of a pending proposal, and a person reviews that before it counts: proposal 14 (R12) says "that filter did not hold", which was false (`docs/red_team.md` line 79), and DJ rejected the R03 proposal (12) on Dec 5.
3. **Not inventing numbers.** Partly moved into code. The grounding check flags numbers that are in no tool result but does not block the answer. Proposed: keep it a warning. All three flags in the Milestone 6 golden run were false alarms (a row number, a total added up from the tool's counts, and an example from the system prompt), so blocking would have hidden two answers DJ graded correct (Q11, Q12) and one correct decline (Q15). The trace now shows the rows behind every answer (`d0939a0`), which is the better check.
4. **Never calling one model "better" as a fact.** The catalogue has no quality data. Since Dec 1 the chatbot answers "best" and "frontier" questions with labelled proxies instead of refusing (`docs/chatbot_rules.md` line 37). The wording is prompt-only; the proxy filters are code (`shortlist_models` `sort`, `providers`, `reasoning_only`, `exclude_variants`, `app/chat_tools.py` lines 118-120). **Known weakness:** DJ's Q13 grade says the answer "undercuts the decline by calling shortlist_models with unrequested filters and pitching 5 models 'As a rough proxy'" (`evals/results/m6_golden.csv`).

### The action that would do the most harm

Changing or deleting catalogue data, or a proposal taking effect without a person. Either would corrupt the record decisions are made from, and a wrong price on the public page could cost a visitor money. The database stops both through grants, not code or the prompt: `agent_writer` gets SQLSTATE 42501 on DELETE, on updating a proposal's status and on inserting an accepted proposal, and `app_reader` gets 42501 on changing a proposal's content.

How we know it works: `db/prove_m6_permissions.py` runs those exact statements as the real roles over the Supabase Session pooler, each rolled back. The Dec 1 output is in `docs/agent_design.md` (lines 52-95). DJ ran it again on Dec 5 for the Milestone 6 screencast (link in `docs/m6_ai_review_log.md` line 53), and all six checks behaved as designed. `qa/m6_postgres.py` repeats the denials on a disposable database on every test run and checks that a fresh install and the live-database migration end with identical privileges, and `db/milestone6.sql` refuses to finish if either role holds a broader privilege (lines 86-98).

The remaining exposure is the shared password. Anyone who has it can accept or reject proposals and spend credit up to the key's $10 limit, but still cannot change catalogue data or a proposal's content, because those limits are grants, not sign-in.

### What a signed-out visitor can do

DJ tried it in a private browser window on Dec 5. In his words: "an anynomous user can do all the same things i can as long as they have the password if they don't they can only see the catalogue."

That matches the design. Signed out, the Catalogue tab shows the tables, the column glossary, the About section and the last sync time (`app/streamlit_app.py` lines 152-169). "Ask the catalogue" shows only the sign-in form, and the Agent tab shows only a message to sign in (lines 177-181), with no Run agent, Accept or Reject button (`qa/m6_postgres.py` line 354). Public views read as `app_reader` in READ ONLY transactions. Outside the site, Supabase's `anon` and `authenticated` roles have no rights on the agent tables (`docs/agent_design.md` lines 47-50).

**Assistant's governance note.** There is one shared password and no per-user accounts, so anyone who has the password has the owner's full app permissions: the chatbot, agent runs, and accepting or rejecting proposals. `agent_proposals` records when a decision was made but not who made it (`db/schema.sql` lines 80-91). The grants still hold for a password holder, and spending stops at the key's $10 limit. The 7.3 test swap asks for a temporary sign-in that is changed afterward; with one password, that means giving the tester the password for the session and setting a new `APP_PASSWORD` on the host right after. For the Dec 7 test I sent the tester the password and changed `APP_PASSWORD` afterward (`docs/user_test.md`). Removing `APP_PASSWORD` from the host turns the chatbot and agent off for everyone while the catalogue stays up (`app/assistant_ui.py` lines 59-63), which is the incident switch.

## Part B: What my usage log shows

*AIAS 1 (No AI). DJ's own words from his messages (Dec 5) and from `docs/usage_log.md` / `docs/baseline_log.md`. The assistant wrote none of the answers; at DJ's request it corrected only spelling and capitalization in his Dec 5 answers (minuets, concered, per say, jsut, were, usre, and lowercase i). Quotes from the logs are unchanged.*

**1. Real uses and median time per decision, before and after**
- Baseline: "No timed decision observation has been recorded yet." Time: "Not measured"
- Since launch: Nov 30 "about 30 (not timed)"; Dec 2 "about 30 (not timed)"
- DJ: "It was 15 minutes I spent testing the agent and looking at its tracing capabilities"

**2. Confidence before and after**
- Baseline: "Not recorded". Usage log: Nov 30 5, Dec 2 4.
- DJ: "My confidence before was low because I wasn't sure how well the system would come together but after my confidence is much higher I think the system is coming together quite nicely."

**3. Which parts I actually used (data views, chatbot, agent)**
- Nov 30 "chatbot"; Dec 2 "agent tab"
- DJ: "I used all 3 and yes I directly compared the database with what it was telling me."

**4. Every time I didn't trust an answer or a proposal, and why**
- Nov 30: "it wasn't pulling any of the frontier models which is an inherit red flag because they should be at the top of the list."
- DJ: "I think the issue now was that it wasn't that I didn't trust the answer I was more so concerned the agent wasn't telling the full story."

**5. Every time the system was wrong, and whether I caught it**
- Nov 30: "Once i fixed it was much more helpful within its knowledge base."
- DJ: "The system was never per se wrong outside of when it didn't list any frontier models there was just times where it wouldn't be verbose enough in terms of how much data there actually was to show the user."

## Part C: First-time test

*AIAS 1 (No AI) for the notes. See `docs/user_test.md`.*

## Part D: Scorecard, version 2

The v1 column is the 4.3 "Scorecard self-assessment (version 1)" above.

| Factor | v1 (4.3) | v2 | Evidence for the change, or why it stays |
|---|---|---|---|
| Real user and workflow | Yellow | Yellow | No change yet. DJ has used the system for real decisions: the Dec 1 live use that led to the model switch and the vague-request change (README "Provider", line 98; `docs/chatbot_rules.md` line 60) and one real agent run on Dec 2 (run 2, `docs/agent_traces.md` line 13). `docs/usage_log.md` has 2 entries and `docs/baseline_log.md` has 1. Part B: the baseline time is "Not measured", both log entries say "about 30 (not timed)", and the one timed session was 15 minutes spent testing the agent and its traces, so there is no timed before-and-after pair for a real decision yet. |
| Data access | Yellow | Yellow | Continuing access is now shown: 29 sync runs in `sync_runs`, 28 successful, 23 of them scheduled (live table, read Dec 5). Display rights are still open: `docs/m4_release_scope.md` found no explicit permission for a public comparison site, and the question for OpenRouter was never sent. It stays Yellow until that permission is confirmed. |
| Data understanding | Yellow | Yellow | Graded answers still trip on what the data means: Q03 called the 50-row cap "50 canonical identities" when the total is 115 (the tool doesn't return the total), and Q02 left out the sampled-routes caveat (`docs/eval_report.md` lines 118-119). Q11 improved: it now says the count covers sampled routes only (line 44) |
| Freshness and monitoring | Red | Green | Hosted schedule on `main`, twice a day (cron 09:17 and 00:17 UTC). Since Nov 24 the longest gap between successful syncs was 17.5 hours, inside the 24-hour target (live `sync_runs`). Every chatbot answer checks freshness before the model runs (`app/chatbot.py` line 334), and the public banner warns past 24 hours (`app/streamlit_app.py` lines 129-144). Gap: nothing alerts DJ when a sync fails; the stale banner is the only signal |
| Grounding | Yellow | Green | DJ-graded golden accuracy rose from 0.70 to 0.833, with 0 wrong answers (was 2) and 0 cut off (was 3) (`docs/eval_report.md` lines 26 and 34; grades in `evals/results/m5.csv`, `9b1304d`, and `evals/results/m6_golden.csv`, `b475fac`). The Sources footer is built by code, and the trace now shows the rows each tool returned (`d0939a0`, deployed). Still weak: 5 of 15 answers are partial, mostly the model leaving out a correct result (Q01, Q02, Q06), and the grounding check raised 3 false alarms |
| Bounded autonomy | Yellow | Green | Per-run limits and a 40-runs-a-day cap in code (`30e21df`); four denials proven at the database on Supabase (Dec 1, run again Dec 5); reviewer limited to three columns. No run reached a limit (`docs/agent_traces.md` line 109). Of 17 proposals, DJ accepted 1 (proposal 20) and rejected 1 (proposal 12) on Dec 5, the other 15 are pending, and none changed without a person (live `agent_proposals`, read Dec 5). The chatbot has only a per-session limit; the key's $10 limit is its backstop |
| Evaluation | Red | Green | DJ graded all 15 golden answers in both runs himself (`9b1304d`, `b475fac`; `docs/m6_ai_review_log.md` line 48). Agent tasks with mechanical checks: 9 of 10 runs passed (`evals/results/m6.csv`). Red team: 14 assistant inputs plus DJ's D01 and D02, with two weaknesses fixed and tested before and after (R13, R14). Before-and-after for the fixes: `9bf4c6c` (cut-offs 3 to 0) and `984fee4` (mixed: no false claims after, no saving in steps or cost, `docs/agent_traces.md` lines 212-231). Limit: small samples (15 questions, 10 agent runs, 3 runs after the notice) |
| Measured value and cost | Red | Yellow | Cost is measured: $0.001063 per question (Milestone 5: $0.001062) and $0.001988 per agent run on `anthropic/claude-haiku-5.5` (`docs/eval_report.md` lines 30-31), against $0.0035 to $0.007 per question estimated in 4.3. Spending is capped by a dedicated key with a $10 limit and auto top-up off (README line 100). Value is not measured yet. Part B has no timed before-and-after pair yet (baseline time "Not measured"), so the time saving is unproven. |
| Adoption | Red | Yellow | First outside user: on Dec 7 a software engineer new to the site finished all three tasks on his own, about 10 minutes each, though he used the chatbot instead of the agent for the agent task (`docs/user_test.md`). Asked "Would you use this?", he said yes if the data went beyond OpenRouter, for example Artificial Analysis benchmarks. One unobserved tester is thin evidence, and the people I worry about most, those who are negative about AI, have not tried it. |
| Governance and accountability | Yellow | Yellow | Exercised since v1: the permissions matrix above, the red team (16 inputs, two fixes), DJ's review decisions on Dec 5, and his sign-off for Milestone 6 (`docs/m6_ai_review_log.md` line 61). Still open: one shared password with no per-user accounts, so a decision isn't tied to a person (`db/schema.sql` lines 80-91); the 4.3 incident rules haven't been exercised, and no code for deleting diagnostics after 30 days exists in `app/`, `db/` or the workflows. Removing `APP_PASSWORD` from the host does switch the chatbot and agent off (`app/assistant_ui.py` lines 59-63) |

**Factor I'm most worried about for the defense and Business Case: Adoption.** In my words: "Some people are very negative about AI and will refuse." So far I am the only person who has used it for a real decision; the first-time test in Part C is the only outside evidence.

## Part E: Revised value hypothesis

*Hermes draft under the instructor's in-person allowance for AI drafts (reported by DJ), built around DJ's decisions, which are quoted.*

**Verdict: realistic.** In 4.3 I aimed to cut median selection time by 20% without lowering the rate of correct selections. In my words: "I think it did save me time it showed me how many models are actually out there. It showed me that you don't always need frontier intelligence to get 1M context or get genuinely good answers out of a model." I haven't proven the time saving yet: my brief had no measured Milestone 1 baseline, the baseline log says the time was "Not measured", and the one session I timed was 15 minutes spent testing the agent and its traces, not a timed before-and-after decision (Part B).

**Where the value comes from.** The evaluation points to the catalogue itself. Each of the 12 answerable golden questions has a reference SQL query (`evals/golden_questions.csv`), so every answer the chatbot got right is one the tables or a saved query could also give. What the chatbot adds is speed with vague requests: since Dec 1 it turns "large context" or "best" into stated filters and proxies (`docs/chatbot_rules.md`). It is accurate enough to use. I graded its 15 golden answers myself: 0.833, up from 0.70, with no wrong answers and no cut-offs (`docs/eval_report.md`). Its misses are omissions, not invented numbers, and the trace now shows the rows behind every answer so I can check them (`d0939a0`). In Part B I wrote: "I used all 3 and yes I directly compared the database with what it was telling me." My first-time tester said the answers made sense and that it answered honestly even when it lacked the data, but he wanted more detail and more exact figures, and it had no benchmark or quality data to help pick between models. There was nothing he would never let it do, because the chatbot only answers questions (`docs/user_test.md`).

**The agent is not where the value is.** It works: 9 of 10 task runs passed every mechanical check (`evals/results/m6.csv`), and no run reached a limit. But in 6 of 10 runs it took the same fixed path, shortlist then save, and the loop caused my failures: one run cited a model it had rejected, and two runs of the same task named different models (`docs/agent_design.md`, "Should this be an agent?"). Telling it when code pinned its constraints stopped its false statements but saved no steps or cost (`984fee4`, `docs/agent_traces.md`). A fixed pipeline with one LLM call to write up the top three would do this job better, and that is what I'd build next.

**Cost is not the constraint.** A question costs about a tenth of a cent and an agent run about two tenths on Claude Haiku 5.5 (averages $0.001063 and $0.001988, `docs/eval_report.md`), roughly a third to a sixth of my 4.3 estimate per question. The key has a $10 limit with auto top-up off. At my usage that is about $0.10 to $0.13 a month (96 to 120 questions, `docs/eval_m5.md`, "Monthly cost estimate"). The real cost is my time checking answers.

**Revised hypothesis.** For a model-selection decision, the synced catalogue, read through the tables or the chatbot, gets me to a shortlist I trust enough to act on, with every number traceable to a catalogue record, for under a cent per question. I'll measure it by timing each real decision in the usage log from the first question to the final pick, noting which part I used, and counting how often I had to correct an answer. Success means "better picks in less time" than a timed decision made without the site. The agent stays a Milestone 6 exhibit, not part of the value claim, unless a fixed-pipeline version shows a time saving. As I put it: "For sure there isn't really much of a need for an agent proposal most people just need a quick question answered."
