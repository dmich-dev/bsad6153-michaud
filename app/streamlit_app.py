"""Public, read-only model comparison for the BSAD 6153 student project."""
from datetime import datetime, timedelta, timezone

import streamlit as st

import agent_ui
import assistant_ui
import catalogue

CACHE_SECONDS = 300


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def last_check():
    return catalogue.latest_sync()


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def ranked_entries(minimum, sampled, order="cheapest", hide_variants=True, major_labs=False):
    return catalogue.shortlist(minimum, sampled, order, hide_variants, major_labs)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def sampled_routes(model):
    return catalogue.routes(model)


def price(value):
    """USD per 1M tokens as a number so column sorting is numeric; None stays missing (not zero)."""
    return None if value is None else float(value)


TOKENS = "localized"
USD = "plain"
HELP = {
    "Catalogue ID": "OpenRouter's ID for the model listing: the maker, a slash, then the model name.",
    "Context (tokens)": "How many tokens (roughly ¾ of a word each) the model can read in one request, "
                        "counting your prompt, files and the reply. Bigger fits more code at once.",
    "Input / 1M": "Listed base price in US dollars for 1 million tokens you send to the model.",
    "Output / 1M": "Listed base price in US dollars for 1 million tokens the model writes back.",
    "Example cost": "US dollars for an example workload: 1 million input tokens plus 250,000 output "
                    "tokens, spread across many requests. Used to rank the list.",
    "Provider": "The company that runs this copy of the model and bills for it.",
    "Tag": "OpenRouter's short label for this provider route, often a hardware or precision variant.",
    "Route name": "The provider's own name for this offering of the model.",
    "Tier": "The provider's service level for this route (for example standard or priority), when listed.",
    "Max output (tokens)": "The most tokens this route will write in a single reply.",
}
GLOSSARY = """
- **Context (tokens):** how much text the model can read in one request, counting your prompt, files and its reply. A token is roughly ¾ of a word.
- **Input / 1M and Output / 1M:** listed base prices in US dollars per 1M tokens sent to the model and written by it.
- **Example cost:** the price of 1M input tokens plus 250,000 output tokens, used to rank the shortlist.
- **Max output (tokens):** the longest single reply a route allows.
- **Tier:** the provider's service level for the route, when it lists one.
- A blank price or limit means the source did not list it. It is not zero.
"""


def columns(names, numeric):
    config = {}
    for name in names:
        if name in numeric:
            config[name] = st.column_config.NumberColumn(name, help=HELP[name], format=numeric[name])
        else:
            config[name] = st.column_config.TextColumn(name, help=HELP[name])
    return config


RANKS = {   # label -> (catalogue.SHORTLIST_ORDER key, major labs only)
    "Lowest example cost": ("cheapest", False),
    "Newest from major labs": ("newest", True),
    "Highest example cost": ("highest_price", False),
    "Newest in the catalogue": ("newest", False),
    "Largest context": ("largest_context", False),
}


def show_shortlist():
    st.header("Which tool models fit the task?")
    st.write("Ranked by default by the listed base cost for 1 million input tokens plus 250,000 output "
             "tokens across requests, not a single prompt. Change the ranking to see the newest models from "
             "major labs (" + ", ".join(catalogue.MAJOR_LABS) + "), the newest overall, the largest context "
             "or the highest prices. Price and recency are not quality scores. "
             "Entries with unknown rates are excluded.")
    minimum = st.selectbox("Minimum advertised context (tokens)", (128000, 256000, 1000000),
                           format_func=lambda n: f"{n:,}", key="minimum")
    rank = st.selectbox("Rank by", tuple(RANKS), key="rank")
    sampled = st.checkbox("Only entries with a sampled route that advertises tools", key="sampled")
    hide = st.checkbox("Hide batch-only copies and '~latest' aliases (they duplicate other entries)",
                       value=True, key="variants")
    order, labs = RANKS[rank]
    rows = ranked_entries(minimum, sampled, order, hide, labs)
    if not rows:
        st.info("No entries match these filters. Try a lower context minimum or uncheck the route filter.")
        return []
    st.caption("Shows up to 20 entries in the chosen order; ties use catalogue ID. "
               "Click a column header to sort; prices and token limits sort as numbers. "
               "Hover over a header for its meaning.")
    names = ("Catalogue ID", "Context (tokens)", "Input / 1M", "Output / 1M", "Example cost")
    st.dataframe([dict(zip(names, (model, context, price(prompt), price(completion), price(cost))))
                  for model, context, prompt, completion, cost in rows], hide_index=True,
                 column_config=columns(names, {"Context (tokens)": TOKENS, "Input / 1M": USD,
                                               "Output / 1M": USD, "Example cost": USD}))
    return [row[0] for row in rows]


def show_routes(models):
    st.header("Which provider routes advertise tools?")
    st.caption("These limits and base prices describe sampled routes, not the model's catalogue listing. "
               "A blank price or limit means unknown, not zero. Prices are USD per million tokens.")
    if not models:
        st.info("A matching shortlist entry is needed before comparing routes.")
        return
    model = st.selectbox("Model from the shortlist", models, key="model")
    rows = sampled_routes(model)
    if not rows:
        st.info("No matching route in our sample. This does not mean the model has no providers. "
                "Try the sampled-route filter above.")
        return
    names = ("Provider", "Tag", "Route name", "Tier", "Context (tokens)", "Max output (tokens)",
             "Input / 1M", "Output / 1M")
    st.dataframe([dict(zip(names, (provider, tag or "Not listed", name or "Not listed", tier or "Not listed",
                                   ctx, cap, price(prompt), price(completion))))
                  for provider, tag, name, tier, ctx, cap, prompt, completion in rows], hide_index=True,
                 column_config=columns(names, {"Context (tokens)": TOKENS, "Max output (tokens)": TOKENS,
                                               "Input / 1M": USD, "Output / 1M": USD}))


def freshness_banner(checked):
    if checked is None:
        st.warning("No successful sync has been recorded. Catalogue freshness is unknown.")
        return
    checked = checked.astimezone(timezone.utc)
    age = datetime.now(timezone.utc) - checked
    stamp = checked.strftime("%Y-%m-%d %H:%M:%S UTC")
    if age < timedelta(0):
        st.warning(f"Last successful check: {stamp}. That time is in the future; freshness is uncertain.")
        return
    hours, minutes = divmod(int(age.total_seconds() // 60), 60)
    message = f"Last successful check: {stamp} ({hours}h {minutes}m ago)."
    if age > timedelta(hours=24):
        st.warning(message + " Over 24 hours old: listings may be out of date.")
    else:
        st.success(message)


st.set_page_config(page_title="Model catalogue", layout="wide")
st.title("Model catalogue")
st.caption("Compare advertised costs and limits for text models that support tools.")
catalogue_tab, assistant_tab, agent_tab = st.tabs(["Catalogue", "Ask the catalogue (sign-in)", "Agent (sign-in)"])

with catalogue_tab:
    try:
        freshness_banner(last_check())
        show_routes(show_shortlist())
    except catalogue.CatalogueUnavailable:
        st.warning("The catalogue is unavailable right now. Please try again in a few minutes.")

    with st.expander("What do the columns mean?"):
        st.markdown(GLOSSARY)

    with st.expander("About this catalogue"):
        st.markdown(
            "This student project uses public [OpenRouter model and provider metadata](https://openrouter.ai/models). "
            "The catalogue is checked daily; a new check does not mean every model changed. "
            "Provider coverage is a selected, recent sample. Listings are not coding benchmarks, "
            "final bills or guarantees of availability. Browsing the tables sends nothing to an AI "
            "provider; only the owner's signed-in assistant does. The first visit after an "
            "idle period may take longer while the site starts."
        )

with assistant_tab:
    if assistant_ui.sign_in_form():
        assistant_ui.sign_out_button()
        assistant_ui.render_chat()

with agent_tab:
    if assistant_ui.is_signed_in():
        agent_ui.render()
    else:
        st.info("Sign in on the “Ask the catalogue” tab to run the agent and review its proposals.")
