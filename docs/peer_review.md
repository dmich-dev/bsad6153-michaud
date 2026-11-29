# Milestone 4 peer review

**Outgoing:** [Jonathan Garcia Vega’s PR #11](https://github.com/Jongar03/bsad6153-garciavega/pull/11) at `2d1bbe460be9219be3c965e9bd51333795d8265d`. The public Render site was an older build, so observations of that site and of the PR revision are separate.

| Posted evidence | Origin and scope |
|---|---|
| [Public Assistant setup message](https://github.com/Jongar03/bsad6153-garciavega/pull/11#issuecomment-7262500559) | David noticed that the public Assistant tells visitors to add `APP_PASSWORD`. This is confusing setup copy, not a leaked password. It was not in the AI first pass. |
| [Unknown paths show the dashboard](https://github.com/Jongar03/bsad6153-garciavega/pull/11#issuecomment-7262501099) | David noticed that arbitrary paths still open the dashboard. The assistant verified an ordinary nonexistent path returned 200. This is a routing observation, not evidence of an access-control bypass. |
| [AI-assisted review: missing-score notice](https://github.com/Jongar03/bsad6153-garciavega/pull/11#pullrequestreview-6104883396) | The assistant reproduced the all-league warning on PR code with a synthetic fixture: La Liga showed the warning when the only missing score was in the Premier League. The review also records limits on comparing the older live build to its saved SQL evidence. |

**Student confirmation still needed:** Check [`app/streamlit_app.py:100–101`](https://github.com/Jongar03/bsad6153-garciavega/blob/2d1bbe460be9219be3c965e9bd51333795d8265d/app/streamlit_app.py#L100-L101). Record your own judgment about the AI finding and why it matters or does not. The posted review attributes the reproduction to the assistant, not to David.

**Incoming:** [PR #6](https://github.com/dmich-dev/bsad6153-michaud/pull/6) is open for review. Jonathan shared his links; this was not a review of our app. [Our acknowledgement](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7262501545) shared the PR and site links. [Our follow-up](https://github.com/dmich-dev/bsad6153-michaud/pull/6#issuecomment-7262908533) told him both live views were ready after the reader was connected. No feedback on our code or website was present at the November 29 check. Record the response or fixing commit here after actual feedback arrives.