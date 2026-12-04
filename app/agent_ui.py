"""Signed-in agent page: run the agent, watch its progress, then accept or reject its proposals."""
import json

import streamlit as st

import shortlist_agent as agent
import agent_db
import catalogue
import chatbot

CONTEXT_LABELS = {n: f"{n:,} tokens" for n in agent.CONTEXT_CHOICES}


def _step_line(step):
    kind = step["type"]
    if kind == "start":
        return "Started: " + step["goal"]
    if kind == "model":
        calls = ", ".join(step["tool_calls"]) or "no tool (final reply)"
        return f"Model step {step['step']}: {calls} ({step['tokens_in']}/{step['tokens_out']} tokens, {step['seconds']} s)"
    if kind == "tool":
        detail = f"ERROR: {step['error']}" if step.get("error") else f"{step.get('row_count')} rows"
        return f"Tool {step['name']}({json.dumps(step.get('arguments', {}))}) -> {detail}"
    if kind == "evidence_check":
        return "Evidence check " + step["result"] + (": " + "; ".join(step["reasons"]) if step.get("reasons") else "")
    if kind == "save_proposal":
        return f"Saved proposal #{step['proposal_id']} as pending"
    if kind == "provider_error":
        return f"Provider error: {step['kind']}"
    if kind == "finish":
        return f"Finished: {step['status']}" + (f" ({step['stopped']})" if step.get("stopped") else "")
    return kind


def show_steps(steps):
    with st.expander("Run trace"):
        st.dataframe([{"#": i, "At (s)": s.get("at_seconds"), "Step": _step_line(s)} for i, s in enumerate(steps, 1)],
                     hide_index=True)
        st.json(steps, expanded=False)


def run_form():
    st.subheader("Run the agent")
    st.write("The agent proposes up to three models for your constraints, citing catalogue records. "
             "It saves a **pending** proposal; nothing takes effect until you accept it below. "
             f"Limits: {agent.LIMITS.max_steps} steps, {agent.LIMITS.max_total_tokens:,} tokens, "
             f"${agent.LIMITS.max_cost_usd:.2f} and {agent.LIMITS.max_seconds:.0f} seconds per run.")
    with st.form("agent_run"):
        min_context = st.selectbox("Minimum context window", agent.CONTEXT_CHOICES, index=1,
                                   format_func=CONTEXT_LABELS.get, key="agent_min_context")
        use_budget = st.checkbox("Set a budget for the example workload (1M input + 250k output tokens)",
                                 value=True, key="agent_use_budget")
        budget = st.number_input("Budget (USD)", min_value=0.0, max_value=1000.0, value=1.0, step=0.25,
                                 key="agent_budget")
        sampled = st.checkbox("Only models with a sampled provider route that advertises tools", key="agent_sampled")
        note = st.text_input("Task note (optional, up to 300 characters)", max_chars=300, key="agent_note")
        submitted = st.form_submit_button("Run agent")
    if not submitted:
        return
    progress = st.status("Agent running...", expanded=True)
    def on_step(step):
        progress.write(_step_line(step))
    try:
        result = agent.run(int(min_context), float(budget) if use_budget else None, bool(sampled), note,
                           on_step=on_step)
    except agent.GoalRejected as problem:
        progress.update(label="Not started", state="error")
        st.error(str(problem))
        return
    except chatbot.ChatRefused as refusal:
        progress.update(label="Not started", state="error")
        st.error(refusal.message)
        return
    label = {"proposed": f"Proposal #{result['proposal_id']} saved for review",
             "declined": "The agent found nothing that meets the constraints",
             "stopped": f"Stopped by a limit: {result['stopped']}",
             "failed": "The run failed"}[result["status"]]
    progress.update(label=f"Run #{result['run_id']}: {label}", state="error" if result["status"] == "failed" else "complete")
    if result["final_text"]:
        st.info(result["final_text"])
    st.caption(f"{result['model_steps']} model steps · {result['tokens_in']:,}/{result['tokens_out']:,} tokens · "
               f"${result['cost_usd']:.6f} · {result['seconds']} s")


def review_list():
    st.subheader("Proposals")
    try:
        rows = catalogue.proposals(10)
    except catalogue.CatalogueUnavailable:
        st.warning("Proposals can't be loaded right now.")
        return
    if not rows:
        st.info("No proposals yet. Run the agent above.")
        return
    for (pid, run_id, created, status, content, evidence, reviewed, note, goal, run_status, steps,
         tokens_in, tokens_out, cost) in rows:
        with st.container(border=True):
            st.markdown(f"**Proposal #{pid}** · run #{run_id} · {created:%Y-%m-%d %H:%M} UTC · **{status.upper()}**")
            st.caption(goal)
            st.markdown(content)
            ids = (evidence or {}).get("record_ids", [])
            st.caption("Evidence (checked in code to exist and to come from this run's tools): " + ", ".join(ids))
            flagged = (evidence or {}).get("ungrounded_numbers")
            if flagged:
                st.warning("Numbers not found in any tool result: " + ", ".join(flagged))
            show_steps(steps or [])
            if status == "pending":
                reviewer_note = st.text_input("Review note", key=f"note_{pid}", max_chars=1000)
                left, right = st.columns(2)
                decision = None
                if left.button("Accept", key=f"accept_{pid}"):
                    decision = "accepted"
                if right.button("Reject", key=f"reject_{pid}"):
                    decision = "rejected"
                if decision:
                    try:
                        changed = catalogue.review_proposal(pid, decision, reviewer_note)
                    except catalogue.CatalogueUnavailable:
                        st.error("The review couldn't be saved. Please try again.")
                    else:
                        if changed is None:
                            st.warning("This proposal was already reviewed.")
                        st.rerun()
            else:
                st.caption(f"Reviewed {reviewed:%Y-%m-%d %H:%M} UTC" + (f": {note}" if note else ""))


def render():
    if chatbot.Provider.from_env().configured and agent_db.configured():
        run_form()
    else:
        st.info("Running the agent isn't configured on this deployment; existing proposals can still be reviewed.")
    review_list()
