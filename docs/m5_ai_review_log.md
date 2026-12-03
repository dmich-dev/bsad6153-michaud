# Milestone 5 | AI review log (in progress)

**Direct.** DJ asked the assistant to prepare every part of the coursework except recordings, without submitting anything. The assistant read the 6.2 assignment page, the golden questions and their reference SQL, then designed five narrow tools covering the 12 answerable questions and a provider-neutral loop (any OpenAI-compatible API, Groq by default). The provider choice and the dedicated key are DJ's.

**Read.** Files for DJ to read before the screencast: `app/chat_tools.py` (the five queries and their input checks), `app/chatbot.py` (the loop, limits, stale warning, Sources footer and grounding check) and `app/assistant_ui.py` (sign-in and trace). `docs/chatbot_rules.md` maps each rule to the layer that enforces it.

**Verify (assistant checks so far).**
- 23 offline tests in `qa/m5_offline.py` with a fake model and no database: input validation happens before any query; user values travel only as SQL parameters; row caps and truncation flags; the loop stops at the tool-round limit whatever the model asks; bad tool calls come back as safe errors; provider rate-limit, spend-cap, sign-in and timeout errors become fixed messages; the stale warning and Sources line come from code; signed-out visitors get no chat box; five wrong passwords lock the session; the session question limit removes the chat box; the evaluation runner retries only rate limits and never overwrites a graded file. These tests were written after the first working version, not before it.
- All five tools ran against the live catalogue through `app_reader` on November 30, 2026.
- An end-to-end run used a small local model (Qwen 4B on the homelab server, not the course provider) to check the plumbing. It also produced useful failures: it computed example costs that were wrong, and the grounding check flagged them; it answered the should-decline HERMES reliability question instead of declining. These are plumbing observations, not the Milestone 5 evaluation.

**Decide.** Assistant decisions for DJ to accept or change: the Sources line is built by code rather than trusted to the model; the stale warning is checked by code on every question; the grounding check warns instead of blocking; limits are 900 tokens per response, 20 questions per session, 1,000 characters per question, 5 tool rounds and 90 seconds.

**Still DJ's:** create the provider key and set it, `APP_PASSWORD` and the model name privately on the host; run and grade the evaluation; try the five break-it inputs; record the screencast.

**Changed after a live miss (December 1).** On the deployed site, "where does opus5.5 rank in the catalogue?" got the answer that the catalogue has no such entry. That was wrong: `anthropic/claude-opus-5.5` is listed. The search matched the user's exact text, and `opus5.5` without the hyphen is not part of `claude-opus-5.5`. `lookup_models` now also compares letters and digits only, so `opus5.5`, `opus 5.5` and `claude-opus-5.5` all find it. A search containing no letters or digits still matches nothing. Tests in `qa/m5_offline.py` were written first and failed before the change.

**Changed after DJ's live use (December 1): vague questions and the model.** DJ used the deployed chatbot for real decisions and saw three problems: it refused "best coding agent" and "are they capable?" outright, called the five cheapest models "smart", and never surfaced frontier models. He asked for it to handle ambiguous requests with more reasoning, not literal matching, and chose to move from `openai/gpt-4.1-mini` to `anthropic/claude-haiku-5.5`. The assistant implemented his request in commit `4a5392e` (tests first in `qa/m5_offline.py`):

- `shortlist_models` gained four validated parameters: `sort` (only the fixed `catalogue.SHORTLIST_ORDER` choices), `providers` (1 to 12 lab names, pattern-checked and bound as a parameter), `reasoning_only` and `exclude_variants` (`app/chat_tools.py`, lines 118 to 146). The model still cannot write SQL.
- Prompt rules 4 and 5 turn vague words into stated filters ("large context" means at least 400,000 tokens) and answer "best" or "frontier" questions with labelled proxies after saying the catalogue has no quality data (`app/chatbot.py`, lines 91 to 101).
- Numbers the model chose as tool arguments now count as grounded, so a stated filter no longer triggers a false warning.

**Assistant mistake in that change.** The assistant first used `sort=highest_price` as the "frontier" proxy. Older models are often priced higher than newer ones, so it surfaced legacy models. Commit `6e56ffd` switched the proxy to the newest entries from major labs with duplicates hidden.
