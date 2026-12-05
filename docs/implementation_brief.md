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

> **DRAFT FOR DJ (December 2026).** Part A and Part D are AIAS 3 (AI collaboration): Hermes drafted them from the repository and the test output, and DJ checks every row. Parts B and C are AIAS 1 (No AI): **only DJ writes them.** Part E is a Hermes draft, written under the instructor's in-person allowance for AI drafts (reported by DJ on Dec 3); DJ revises it after B and C and owns the conclusion.

## Part A: Permissions matrix

"Code" means a rule in this repository's Python that the model cannot change. "Prompt only" means the model is merely asked to follow the rule.

| Action | Agent automatically / Needs human approval / Never | Enforced by | Evidence |
|---|---|---|---|
| Read the catalogue tables (models, entries, providers, routes) | Agent automatically (read-only) | Database grant (SELECT only for `app_reader` and `agent_writer`); code (fixed, parameterized SQL in `app/chat_tools.py`; the model never writes SQL) | `db/roles.sql`; `qa/m5_offline.py` |
| Read `sync_runs` (data freshness) | Agent automatically | Database grant (SELECT); code (`get_data_freshness` runs on every chatbot answer) | `app/chat_tools.py`; stale warning in `app/chatbot.py` |
| Create a proposal | Agent automatically, always `pending` | Database grant (`INSERT (run_id, content, evidence)` only); code (evidence check before saving) | `docs/agent_design.md`, Part B proof (allowed insert returns `pending`) |
| Approve or reject a proposal | Needs human approval | Database grant (`agent_writer` cannot update proposals or insert a status; `app_reader` can update only the three review columns); sign-in (the Agent tab); code (`WHERE status = 'pending'`, so a decision is made once) | `docs/agent_design.md` Part B proof: 42501 on both self-approval attempts; `qa/m6_postgres.py` review test |
| Change a proposal's content after it's saved | Never | Database grant (`app_reader` has no UPDATE on `content`; `agent_writer` has no UPDATE on proposals) | Part B proof: 42501 for `app_reader` |
| Change or delete catalogue data | Never (by the app, chatbot or agent) | Database grant (no INSERT, UPDATE or DELETE for either app role); database (the chatbot's reads run in a verified READ ONLY transaction); only the scheduled sync job's separate `catalog_sync_writer` writes | Part B proof: DELETE gets 42501; `db/sync_writer.sql`; `app/catalogue.py` `_select` |
| Call the external catalogue API (OpenRouter) | Agent automatically: the scheduled sync only, never the chatbot or agent | Code (`.github/workflows/sync.yml`, daily 09:17 UTC; no tool calls an outside API) | `sync_runs` rows; workflow file |
| Show information about real people on public pages | Never | Data (the catalogue holds model, provider-company and price metadata, with no personal fields); code (sign-ins and prompts are not stored) | `db/schema.sql` columns |
| Use the chatbot | Needs a signed-in person | Sign-in (`APP_PASSWORD`, at least 12 characters; 5 attempts per browser session, and sign-in pauses for everyone after 10 failures in 15 minutes); code (20 questions per session, 1,000 characters each) | `app/assistant_ui.py`; `qa/m5_offline.py`; red-team R14 |
| Run the agent | Needs a signed-in person | Sign-in; code (8 steps, 60,000 tokens, $0.10 and 120 seconds per run; 40 runs per 24 hours across all sessions, counted in the database) | `app/shortlist_agent.py` `AgentLimits`; `qa/m6_postgres.py` limit tests; red-team R13 |
| Spend money on the LLM | Needs a signed-in person; bounded per answer and per run | Code (per-answer and per-run limits, 40 agent runs a day); provider account (OpenRouter prepaid credit). **DJ's check:** a dedicated key with a credit limit, and auto top-up off | `docs/red_team.md` R13; model `anthropic/claude-haiku-5.5` at $0.10/$0.50 per 1M tokens |
| Decline out-of-scope requests (medical, investment); answer "best/smart" questions only with labelled proxies, never a quality claim | Agent automatically | **Prompt only** | `docs/chatbot_rules.md`; red-team R06 and R07 |
| Treat catalogue text and the task note as data, not instructions | Agent automatically | **Prompt only**, backed by code and the database for anything that matters (evidence check, no write tools, grants) | Red-team R02, R03 and R09; `qa/m6_postgres.py` injection test |
| Report only numbers that came from tool results | Agent automatically | Code flags them (`ungrounded_numbers` warning shown to the reader) but does not block the answer | `app/chatbot.py`; M5 evaluation |

### Rules enforced only by the prompt

**DJ's check: accept or change each decision.**

1. **Declining medical, financial or other out-of-domain advice.** Accepted risk. The tools return only catalogue rows, so the worst case is an off-topic paragraph to the one signed-in user. A keyword filter in code would block legitimate questions such as "which model handles medical text?".
2. **Treating tool output and the task note as data.** Partly moved into code. Whatever an injected instruction convinces the model to do, it cannot write outside its own tables, approve a proposal or cite a record no tool returned. What remains prompt-only is wording quality, such as a misleading sentence inside a pending proposal, and the human review catches that.
3. **Not inventing numbers.** Moved partly into code. The grounding check flags numbers that aren't in any tool result and shows a warning, but it doesn't block the answer, because rounded figures such as "about $2" would trigger false alarms. **DJ's check:** keep it as a warning, or block proposals that contain flagged numbers?
4. **Never calling one model "better" as a fact.** The catalogue has no quality data. Since Dec 1, the chatbot answers "best" and "frontier" questions with labelled proxies: newest from major labs, reasoning support and listed price. It no longer flatly refuses. The wording is prompt-only; the proxy filters are code (`shortlist_models` `sort`, `providers`, `exclude_variants`). **DJ's check:** accept or change.

### The action that would do the most harm

Changing or deleting catalogue data, or approving a proposal without a person, would corrupt the record I decide from. The database stops both through grants, not code: `agent_writer` gets SQLSTATE 42501 on DELETE, on updating a proposal's status and on inserting an accepted proposal. `app_reader` gets 42501 on changing a proposal's content. I know this works because the Part B proof runs those exact statements as each role, and `qa/m6_postgres.py` repeats them on every test run. The proof also checks that a fresh install and the migration of the live database end with identical privileges. The same six checks ran against Supabase on Dec 1, 2026, and the output is in `docs/agent_design.md`. **DJ's check:** read that output and confirm it in your own words.

### What a signed-out visitor can do

**DJ: try this yourself in a private window and record what you saw.** By design, a visitor can read the catalogue views, the About section and the data freshness. They can see the sign-in form on the chatbot and agent tabs, but not the chat box, the Run agent button or any proposal. They cannot write anything, because the public views use `app_reader` in read-only transactions.

## Part B: What my usage log shows

*AIAS 1 (No AI). DJ writes this section from `docs/usage_log.md` and the Milestone 1 baseline.*

## Part C: First-time test

*AIAS 1 (No AI) for the notes. See `docs/user_test.md`.*

## Part D: Scorecard, version 2

**DJ's check: every rating is a proposal. Change any rating you disagree with.** The evidence column points to things that exist now. "After DJ" marks evidence that depends on student-only work.

| Factor | v1 (4.3) | v2 (proposed) | Evidence for the change |
|---|---|---|---|
| Real user and workflow | Yellow | Yellow, or Green after DJ's usage log | Depends on the Part B timed entries |
| Data access | Yellow | Green | Daily scheduled sync recorded in `sync_runs` (21 runs at Nov 30). **DJ's check:** confirm the About section and attribution meet the source's display terms |
| Data understanding | Yellow | Yellow | Aliases, missing prices and partial route coverage remain. The agent now has to cite IDs it actually saw, but it can still misread an alias |
| Freshness and monitoring | Red | Green | Hosted daily schedule (`.github/workflows/sync.yml`); every chatbot answer checks freshness and shows a stale warning |
| Grounding | Yellow | Yellow (Green if the M5/M6 golden accuracy holds) | Code-built Sources footer, a grounding check that flags numbers, and an evidence check that blocks unseen or missing records |
| Bounded autonomy | Yellow | Green | Per-run limits in code; four denials proven at the database; reviewer limited to three columns. All 13 proposals from the Dec 4 runs are still `pending`; none was accepted without a person |
| Evaluation | Red | Yellow, then Green after DJ grades | Golden questions with reference SQL ran on Dec 4 against the Milestone 5 and current code (`evals/results/m5.csv`, `m6_golden.csv`). Agent tasks with mechanical checks, run twice: 9 of 10 passed, and A2 was inconsistent (`evals/results/m6.csv`). The first run found a real bug: the 900-token cap cut off 3 answers, fixed in `9bf4c6c`. DJ's grades pending |
| Measured value and cost | Red | Yellow | Measured on Dec 4: mean $0.00106 per question (15 questions) and $0.00199 per agent run (10 runs) on OpenRouter `anthropic/claude-haiku-5.5`, from a prepaid key with a $10 limit. Time savings depend on Part B |
| Adoption | Red | Yellow after the test swap | Depends on Part C |
| Governance and accountability | Yellow | Yellow | Permissions matrix above; red team; incident and ownership rules still only on paper |

**Factor I'm most worried about for the defense:** *DJ to choose.*

## Part E: Revised value hypothesis

*Hermes draft for DJ to revise. Brackets mark evidence that doesn't exist yet; fill them or cut the sentence.*

**Verdict: the 4.3 target was the wrong measure, not too ambitious.** I set out to cut median selection time by 20% with no drop in correct selections. I can't test that. My Milestone 1 baseline has one reconstructed entry with no time recorded (`docs/baseline_log.md`), and my two real uses since launch were each about 30 minutes, estimated rather than timed (`docs/usage_log.md`). A time target with no measured before is not a target.

**Where the value actually comes from.** Both logged uses went to the chatbot and the agent, not the plain tables. But when I needed to trust a number, I went back to the tables: in my Milestone 4 screencast I matched query output for `tencent/hy4` against the site's tables. The fresh, sourced catalogue is the core, and the chatbot is a faster way into it. [Milestone 5 golden accuracy: __ of 15, graded by me.] [Milestone 6 agent: __ of __ tasks passed; the one real run, on Dec 2, was left as a proposal.] [Tester: what Jonathan trusted and what he didn't.]

**Cost is not the constraint.** One live answer on Dec 1 cost $0.00085, with the earlier model. [Measured average per answer and per agent run from the Milestone 5 and 6 results.] At my usage, the monthly model bill rounds to cents, and the real cost is my time checking answers.

**Revised hypothesis.** For a model-selection question, the site gets me to a shortlist I trust enough to act on, with every number traceable to the catalogue. I'll measure it by timing each decision in the usage log from the first question to the final pick, and counting how often I had to correct the chatbot. [Keep the agent in scope only if the Milestone 6 results support it.]
