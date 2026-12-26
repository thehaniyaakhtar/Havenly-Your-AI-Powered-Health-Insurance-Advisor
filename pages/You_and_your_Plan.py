import os

import streamlit as st

from havenly.assistant import reply
from havenly.plans import BENEFITS
from havenly.ui import comparison_table, footer, household_inputs, page

plans, info = page("Ask the assistant", "💬")
st.title("Ask about health plans")
st.write("Describe what you need, or ask what an insurance term means. Plans always come from the data in this app.")

with st.sidebar:
    st.header("Who needs cover")
    household = household_inputs("chat")
    if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
        st.caption("Gemini isn't set up, so answers are short and come straight from the plan data.")

state = st.session_state
state.setdefault("chat", [])
state.setdefault("filters", {})

EXAMPLES = ["A plan in Texas under $600 with dental", "What is a deductible?", "Low deductible plans in Ohio"]
prompt = st.chat_input("For example: a Gold plan in Florida under $700", max_chars=1000)
if not state.chat and not prompt:
    for column, example in zip(st.columns(3), EXAMPLES):
        if column.button(example, width="stretch"):
            prompt = example

for entry in state.chat:
    with st.chat_message(entry["role"]):
        st.markdown(entry["content"])
        if entry.get("plans") is not None and len(entry["plans"]):
            comparison_table(entry["plans"])

if prompt:
    with st.chat_message("user"):
        st.markdown(prompt.replace("$", "\\$"))
    history = [{"role": e["role"], "content": e["content"]} for e in state.chat]
    with st.chat_message("assistant"):
        with st.spinner("Looking through the plans…"):
            answer, found, state.filters = reply(prompt, history, state.filters, plans, info, household)
        st.markdown(answer)
        if len(found):
            comparison_table(found)
    state.chat += [
        {"role": "user", "content": prompt.replace("$", "\\$")},
        {"role": "assistant", "content": answer, "plans": found},
    ]

if state.filters:
    f = state.filters
    parts = [f.get("state"), *f.get("metals", []), *f.get("plan_types", []), *[BENEFITS[n] for n in f.get("needs", [])]]
    if "max_premium" in f:
        parts.append(f"under \\${f['max_premium']:,}")
    if f.get("hsa_only"):
        parts.append("HSA-eligible")
    with st.sidebar:
        st.header("Remembered from this chat")
        st.write(", ".join(p for p in parts if p))
        if st.button("Start over"):
            state.chat, state.filters = [], {}
            st.rerun()
footer()
