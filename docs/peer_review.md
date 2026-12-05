# Milestone 4 peer review

**Outgoing:** [Jonathan Garcia Vega’s PR #11](https://github.com/Jongar03/bsad6153-garciavega/pull/11) at `2d1bbe460be9219be3c965e9bd51333795d8265d`. The public Render site was an older build, so observations of that site and of the PR revision are separate.

| Posted evidence | Origin and scope |
|---|---|
| [Public Assistant setup message](https://github.com/Jongar03/bsad6153-garciavega/pull/11#issuecomment-7262500559) | David noticed that the public Assistant tells visitors to add `APP_PASSWORD`. This is confusing setup copy, not a leaked password. It was not in the AI first pass. |
| [Unknown paths show the dashboard](https://github.com/Jongar03/bsad6153-garciavega/pull/11#issuecomment-7262501099) | David noticed that arbitrary paths still open the dashboard. The assistant verified an ordinary nonexistent path returned 200. This is a routing observation, not evidence of an access-control bypass. |
| [AI-assisted review: missing-score notice](https://github.com/Jongar03/bsad6153-garciavega/pull/11#pullrequestreview-6104883396) | The assistant reproduced the all-league warning on PR code with a synthetic fixture: La Liga showed the warning when the only missing score was in the Premier League. The review also records limits on comparing the older live build to its saved SQL evidence. |

**DJ's judgment** on [`app/streamlit_app.py:100–101`](https://github.com/Jongar03/bsad6153-garciavega/blob/2d1bbe460be9219be3c965e9bd51333795d8265d/app/streamlit_app.py#L100-L101): While it's not code or app breaking pulling the false alarm on correct data could give the user a rough experience because then they don't know if that data is true or not so it would be much easier if it only warned if there was truly no data. The posted review attributes the reproduction to the assistant, not to David.

**Incoming:** [PR #6](https://github.com/dmich-dev/bsad6153-michaud/pull/6). Jonathan posted four review comments on November 30, 2026 (01:33–01:39 UTC). Each one is answered below with a fix or a reason.

| Jonathan's comment | Response | Evidence |
|---|---|---|
| [Missing vs zero prices](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7266245092): his assistant's offline tests confirmed “Not listed” and a genuine “0” are distinct. | Kept the distinction. After the sorting fix below, a missing route price is a blank cell and a listed zero is `0`; the caption and glossary say blank means unknown, not zero. | `qa/m4_offline.py`: `test_prices_and_tokens_sort_as_numbers_in_source_order`, `test_selected_model_and_unknown_zero_and_absent_are_distinct` |
| [Route prices sort as text](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7266245092): “10” sorts before “2”; he asked for the same clarification beside the route table. | **Fixed the cause instead of adding a note.** Prices and token limits in both tables are now numbers, so clicking a header sorts numerically. Every one of the 1,690 live price values (catalogue and routes, checked November 30) converts to a number and back without changing. | `app/streamlit_app.py` `price()` and `columns()`; regression test above (RED before the fix, GREEN after) |
| [Freshness banner](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7266255325) (AI-assisted): no-sync, future and over-24-hour warnings and the cached-timestamp boundary behave correctly on synthetic data. | No change needed. His note that this used synthetic data, not our live database, is correct; the live banner check is in `docs/app_verification.md`. | `Freshness` tests in `qa/m4_offline.py` |
| [Column meanings](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7266335627): “Context (tokens)”, “Max output” and “Tier” were unclear when comparing `tencent/hy4-flash` routes. | **Added.** Every column header now has a hover tooltip, and a “What do the columns mean?” section explains context, prices per 1M tokens, example cost, max output, tier and blanks. | `test_every_column_explains_itself` |

**Reply posted:** [DJ's reply on PR #6](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7333752742), December 2, 2026, answering all four comments. **Still DJ's to do:** check the fixes on the live site.
