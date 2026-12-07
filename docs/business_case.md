# Final Business Case: Model Catalogue

David Michaud | BSAD 6153 | December 2026 | AI use (AIAS 3): drafted by Hermes Agent from commit `456df52` and my answers; my corrections are in `docs/business_case_ai_review_log.md`.

## Executive summary

Picking a coding or agent model means comparing price, context and tools across a catalogue that grew from 773 to 817 entries in 11 days. catalog.dmich.dev syncs it twice a day into a public dashboard, plus a signed-in chatbot and shortlist agent. On 15 golden questions I graded, accuracy rose from 0.70 to 0.833 with no wrong answers and the agent passed 9 of 10 checked runs, though my usage log has no timed decision (my verdict: "I think it did save me time"). Model calls cost about $0.001 a question ($0.10 to $0.13 a month for me); hosting costs about $5 a month. I recommend I keep using and improving it locally, stop hosting it, add benchmark data and replace the agent loop with a fixed pipeline.

## Problem and workflow

My brief described a daily model choice for coding and homelab automation, with no timed baseline. The problem is churn: 50 tool-capable text entries were added in the 30 days before December 4.

## "Should this use AI?" revisited

The brief chose data and SQL first and AI only where filters fall short; a checklist would mean checking 50 new entries a month by hand.

- **Data and SQL supply every fact.** The dashboard makes no model call; the AI features read only through five fixed queries. Without the data, ChatGPT declined all five catalogue questions, four of which the database answers.
- **The chatbot adds a plain-language way in:** 0.833, no wrong answers, about five seconds a question.
- **The agent loop added little.** In 6 of 10 runs it took the same fixed path, and the loop caused the failures (run 6 cited a model it had excluded). A fixed pipeline with one LLM call would do better. In my words: "For sure there isn't really much of a need for an agent proposal most people just need a quick question answered."

## Measured results

| Measure | Milestone 5 | Milestone 6 | Cause |
|---|---|---|---|
| Golden accuracy (my grades) | 0.70, 2 wrong | 0.833, 0 wrong | Half from `9bf4c6c` |
| Should-decline handled | 1 of 3 | 2 of 3 | No code change |
| Answers cut off | 3 of 15 | 0 of 15 | `9bf4c6c` |
| Cost per question | $0.001062 | $0.001063 | Longer answers |
| Agent runs passing | n/a | 9 of 10 | Run 6 cited 4 models |

Raising the response cap (900 to 2,000 tokens) gave half the gain; the rest is run-to-run variation. **Against the value hypothesis** (20% less median selection time): untested, because my baseline time was "Not measured" and no real decision has been timed since; I still rate the target realistic. **First-time test (Dec 7):** a new user finished all three tasks alone (the agent task in the chatbot) and wanted benchmarks and more exact figures.

## Measured cost

| Item | Amount |
|---|---|
| Per question; per agent run | $0.001063; $0.001988 (averages of 15 questions and 10 runs) |
| A month, my usage | $0.10 to $0.13 (96 to 120 questions) |
| Hosting, Railway Hobby plan | About $5 included usage, plus extra usage (billing page, Dec 5) |
| Database, domain, sync | $0 (Supabase Free; dmich.dev free for the first year; GitHub Actions) |
| My time | About 20 to 30 hours to build (estimate) |

**100 users** at my usage: 9,600 to 12,000 questions × $0.001063 = $10.20 to $12.76 a month, plus $2.39 for agent runs; the $10 key limit (auto top-up off) would last 20 to 24 days. A question costs 15% to 30% of the brief's estimate ($0.0035 to $0.007). Hosting, about $5 a month, is roughly 40 to 50 times my model cost, and running locally removes it.

## Risks and monitoring

**Permissions and red team.** The database enforces what matters: no app role can change or delete catalogue data, and the agent can write only its run records and pending proposals; all six permission checks behaved as designed. Off-topic declines and ignoring injections rely on the prompt. Of 16 red-team inputs, two got through and were fixed test-first (unlimited agent runs, a sign-in limit that reset on reload). Signed out, a visitor sees only the catalogue; anyone with the password can do everything I can, untraceably.

**Harm at scale** falls on users acting on a stale price, reviewers accepting a flawed proposal, and the project (display permission unverified). No alerts exist yet, and I am the only owner. I propose:

| Metric | Alert me when | Source |
|---|---|---|
| Freshness | No successful sync in 24 hours | `sync_runs` |
| Spend | Over $1 a day, or under $2 left on the key | OpenRouter key |
| Agent runs | 30 a day, or 1 in 10 stopped or failed | `agent_runs` |
| Weekly quality | Rerun under 0.70, any wrong, under 2 of 3 declines | `run_evals.py` |

## Adoption plan

**Who else:** several engineer friends, mostly software engineers newer to AI, who could find some use out of it. **Trust:** they would need benchmark data and their own accounts. **What would make a new user stop:** no benchmark data; my tester would use it once that is added. **Rollout:** confirm display rights; add the pipeline, accounts and per-user caps; run a one-month pilot with those friends under these alerts.

## Measured verdict

*My own words (No AI); spelling fixed only.*

- **Real uses and time:** baseline time "Not measured"; log entries Nov 30 and Dec 2 "about 30 (not timed)". "It was 15 minutes I spent testing the agent and looking at its tracing capabilities."
- **Confidence:** "My confidence before was low because I wasn't sure how well the system would come together but after my confidence is much higher I think the system is coming together quite nicely."
- **Did it save time or change decisions:** "I think it did save me time it showed me how many models are actually out there. It showed me that you don't always need frontier intelligence to get 1M context or get genuinely good answers out of a model."
- **What I used:** "I used all 3 and yes I directly compared the database with what it was telling me."
- **Will I keep using it after the course, and why:** "I think I will continue to use it but I likely won't host it as I won't need it on a daily basis and I want to improve upon it. I want to add in benchmarks from artificial analysis.ai if possible and direct links to model benchmarks and data within open router and things like that to enrich the experience instead of solely relying on the chatbot or the database."

## Scorecard, final version

| Factor | 4.3 | 7.3 | Final | Evidence |
|---|---|---|---|---|
| Real user and workflow | Yellow | Yellow | Yellow | No timed decisions |
| Data access | Yellow | Yellow | Yellow | Display rights open |
| Data understanding | Yellow | Yellow | Yellow | Routes for 26 of 504 entries |
| Freshness and monitoring | Red | Green | Green | Twice-daily sync, 24-hour warning |
| Grounding | Yellow | Green | Green | 0.833, 0 wrong |
| Bounded autonomy | Yellow | Green | Green | Six database checks, caps |
| Evaluation | Red | Green | Green | Two graded runs, red team |
| Measured value and cost | Red | Yellow | Yellow | Cost measured, time not |
| Adoption | Red | Yellow | Yellow | One first-time tester |
| Governance | Yellow | Yellow | Yellow | One owner, shared password |

The change that matters most is Bounded autonomy (Yellow to Green). In my words, it is important "since we are dealing with real money so someone couldn't prompt inject the agent." The database, not the prompt, stops the agent from approving its own proposals or changing catalogue data.

## Recommendation

**Keep using it, but stop hosting it publicly.** I "will continue to use it and improve it over time but likely won't need to host it since it's part of my job to research AI daily outside of just their basic attributes." Run it locally; keep the dashboard and grounded chatbot; replace the agent loop with a fixed pipeline; add benchmark data (Artificial Analysis, if its terms allow) and links to each model's OpenRouter page. Host it for others only after per-user accounts, spend alerts, a rerun at 0.833 or better with none wrong, OpenRouter's display permission, and timed decisions showing "better picks in less time."
