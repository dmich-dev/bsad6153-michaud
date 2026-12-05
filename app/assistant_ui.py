"""Signed-in assistant: password gate, per-session limits and a trace under every answer."""
import collections
import hmac
import json
import os
import threading
import time

import streamlit as st

import chatbot

MAX_SIGN_IN_ATTEMPTS = 5             # per browser session
SIGN_IN_FAILURES_PER_WINDOW = 10     # across every session in this server process (red team R14)
SIGN_IN_WINDOW_SECONDS = 15 * 60
MIN_PASSWORD_LENGTH = 12


class _FailureWindow:
    """Failed sign-ins from every browser session in this process. Reloading the page no longer resets the
    count. The limit is global, so repeated guessing can pause the owner's sign-in for up to 15 minutes; the
    public tables are unaffected. A restart or a second replica starts its own count."""

    def __init__(self):
        self._lock = threading.Lock()
        self._times = collections.deque()

    def _trim(self, now):
        while self._times and now - self._times[0] > SIGN_IN_WINDOW_SECONDS:
            self._times.popleft()

    def paused(self, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            self._trim(now)
            return len(self._times) >= SIGN_IN_FAILURES_PER_WINDOW

    def record(self, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            self._trim(now)
            self._times.append(now)


@st.cache_resource
def _failures():
    return _FailureWindow()


def _configured_password():
    password = os.environ.get("APP_PASSWORD", "")
    return password if len(password) >= MIN_PASSWORD_LENGTH else None


def is_signed_in():
    return st.session_state.get("signed_in") is True and _configured_password() is not None


def sign_in_form():
    """Return True when the visitor is signed in. Signed-out visitors never see a chat box."""
    password = _configured_password()
    if password is None:
        st.info("Owner sign-in is not set up on this deployment, so the assistant is off.")
        return False
    if is_signed_in():
        return True
    if _failures().paused():
        st.error("Sign-in is paused for a few minutes after repeated wrong passwords. "
                 "The catalogue tables still work.")
        return False
    attempts = st.session_state.get("sign_in_attempts", 0)
    if attempts >= MAX_SIGN_IN_ATTEMPTS:
        st.error("Too many sign-in attempts in this session. Close the tab and try again later.")
        return False
    st.write("The assistant and agent are for the site owner and instructors, because each question "
             "uses AI credit. Everyone can use the catalogue tables without signing in.")
    with st.form("sign_in", clear_on_submit=True):
        entered = st.text_input("Password", type="password", key="sign_in_password")
        submitted = st.form_submit_button("Sign in")
    if submitted:
        if hmac.compare_digest(entered.encode(), password.encode()):
            st.session_state["signed_in"] = True
            st.session_state["sign_in_attempts"] = 0
            st.rerun()
        st.session_state["sign_in_attempts"] = attempts + 1
        _failures().record()
        time.sleep(1)  # slows guessing; the per-session cap and the cross-session window both count this
        st.error("That password isn't right.")
    return False


def sign_out_button(key="sign_out"):
    if st.button("Sign out", key=key):
        for name in ("signed_in", "chat", "agent_progress"):
            st.session_state.pop(name, None)
        st.rerun()


def _flat(row):
    """One tool row as a flat table row: lists and dicts become JSON text so every cell displays."""
    if not isinstance(row, dict):
        row = {f"col {i + 1}": value for i, value in enumerate(row if isinstance(row, (list, tuple)) else [row])}
    return {key: json.dumps(value, default=str) if isinstance(value, (list, dict)) else value
            for key, value in row.items()}


def show_trace(trace):
    with st.expander("How this answer was made (trace)"):
        fresh = trace.get("freshness") or {}
        st.markdown(
            f"**Model:** `{trace.get('model') or 'not set'}` · **Time:** {trace.get('seconds', 0)} s · "
            f"**Tokens:** {trace.get('tokens_in', 0):,} in / {trace.get('tokens_out', 0):,} out · "
            f"**Cost:** ${trace.get('cost_usd', 0):.6f} · **Tool rounds:** {trace.get('tool_rounds', 0)}"
            + (f" · **Stopped:** {trace['stopped']}" if trace.get("stopped") else ""))
        if fresh:
            st.caption(f"Freshness checked by code: last success {fresh.get('last_success_at')}, "
                       f"{fresh.get('age_hours')} h ago, stale = {fresh.get('stale')}.")
        rows = []
        for step in trace.get("steps", []):
            if step["type"] == "llm":
                detail = f"finish: {step['finish_reason']}, tool calls: {step['tool_calls']}"
                if step.get("reasoning_tokens") is not None:
                    detail += f", reasoning tokens: {step['reasoning_tokens']}"
                if step.get("retry"):
                    detail += f", retry: {step['retry']}"
                if step.get("error"):
                    detail += f" ERROR: {step['error']}"
                rows.append({"Step": f"Model turn {step['round']}", "Detail": detail, "Rows": "",
                             "Record IDs": "", "Tokens in/out": f"{step['tokens_in']}/{step['tokens_out']}",
                             "Seconds": step["seconds"]})
            else:
                ids = step.get("record_ids") or []
                detail = json.dumps(step.get("arguments", {}))
                if step.get("rows_shown") is not None:
                    detail += f" (model saw the first {step['rows_shown']} of {step.get('row_count')} rows)"
                if step.get("error"):
                    detail += f" ERROR: {step['error']}"
                rows.append({"Step": f"Tool: {step['name']}", "Detail": detail,
                             "Rows": "" if step.get("row_count") is None else str(step["row_count"]),
                             "Record IDs": ", ".join(ids[:8]) + (f" +{len(ids) - 8}" if len(ids) > 8 else ""),
                             "Tokens in/out": "", "Seconds": step.get("seconds")})
        if rows:
            st.dataframe(rows, hide_index=True)
        for step in trace.get("steps", []):
            data = step.get("data")
            if step["type"] == "tool" and data:
                st.markdown(f"**What `{step['name']}` returned to the model** "
                            f"({len(data)} row{'' if len(data) == 1 else 's'}; the answer must come from these)")
                st.dataframe([_flat(row) for row in data[:50]], hide_index=True)
        missing = trace.get("ungrounded_numbers")
        if missing:
            st.warning("Grounding check: these numbers in the answer were not found in any tool result: "
                       + ", ".join(missing) + ". Treat them with caution.")
        elif missing is not None:
            st.caption("Grounding check: every number in the answer appears in a tool result.")


def render_chat(limits=chatbot.LIMITS):
    provider = chatbot.Provider.from_env()
    if not provider.configured:
        st.info("The assistant isn't configured on this deployment.")
        return
    history = st.session_state.setdefault("chat", [])
    asked = sum(1 for message in history if message["role"] == "user")
    st.caption(f"{asked} of {limits.max_messages_per_session} questions used in this session · questions up to "
               f"{limits.max_question_chars:,} characters · answers come only from the catalogue tools, with "
               "sources and a trace.")
    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("trace"):
                show_trace(message["trace"])
    if asked >= limits.max_messages_per_session:
        st.warning(f"You've used all {limits.max_messages_per_session} questions for this session. "
                   "Sign out and back in to start a new one.")
        return
    question = st.chat_input("Ask about models, prices, context limits or providers",
                             max_chars=limits.max_question_chars, key="chat_question")
    if not question:
        return
    context = [{"role": m["role"], "content": m.get("model_text", m["content"])}
               for m in history if not m.get("refused")]
    history.append({"role": "user", "content": question})
    try:
        with st.spinner("Checking the catalogue..."):
            result = chatbot.answer(question, history=context, provider=provider, limits=limits)
    except chatbot.ChatRefused as refusal:
        history[-1]["refused"] = refusal.kind
        history.append({"role": "assistant", "content": refusal.message, "refused": refusal.kind})
    else:
        history.append({"role": "assistant", "content": result["answer"], "model_text": result["model_text"],
                        "trace": result["trace"]})
    st.rerun()
