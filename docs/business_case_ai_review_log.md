# Final Business Case (8.1) | AI review log

**Direct.** DJ asked Hermes to draft `docs/business_case.md` from the repository and his own answers (drafts v1 to v5, Dec 5 to 7), and to keep his measured verdict in his own words (No AI; spelling fixed only).

**Checked.**
- **Every number against the repository.** Hermes checked each claim line by line on Dec 5 (at `456df52`) and recomputed the main figures from the raw results on Dec 7 (`evals/results/m5.csv`, `evals/results/m6_golden.csv`, `evals/results/m6.csv`, `docs/eval_report.md`). DJ reviewed the results.
- **Hosting cost** against DJ's Railway billing page (Hobby plan, about $5 a month in included usage, Dec 5).
- **User test** against Kelly Lotsu-Morgan's notes (`docs/user_test.md`, Dec 7).

**What DJ corrected or decided, against the AI draft.**
1. **Recommendation.** The draft said "Keep piloting" and widen access once conditions were met. DJ changed it to keep using it himself and stop hosting it publicly: "I will continue to use it and improve it over time but likely won't need to host it since it's part of my job to research AI daily outside of just their basic attributes."
2. **Next improvements.** DJ added Artificial Analysis benchmarks and links to each model's OpenRouter page, which the draft did not have.
3. **Data access rating.** The v3 draft proposed Green for 7.3. DJ kept it Yellow, because OpenRouter's permission for a public comparison site is still unconfirmed.
4. **Adoption rating.** Red to Yellow, decided after the Dec 7 first-time test.
5. **Biggest change.** DJ chose Bounded autonomy and gave the reason in his own words.
6. **Costs the draft left open.** DJ supplied them: Supabase free, the domain free for the first year, and about 20 to 30 hours of his time (an estimate).

**Corrections from the number check (found by Hermes, reviewed by DJ).**
- "Synced daily" was wrong: the sync runs twice a day (`.github/workflows/sync.yml`, 09:17 and 00:17 UTC).
- Hosting "40 to 50 times my model cost" became "roughly 40 to 50 times", because the low end is 39 times.
- "An unaided first-time success" came out of the hosting conditions, because the Dec 7 test already happened.

**DJ's sign-off (Dec 7).** "I take ownership of this milestone"
