import streamlit as st

from havenly.ui import footer, page

plans, info = page("About", "ℹ️")
st.title("About Havenly")
st.markdown(f"""
Choosing a health plan is hard because the cheapest plan each month is often not the
cheapest plan over a year. Havenly puts both on the same scale.

**The data.** {info['description']}

**The ranking** is arithmetic, not AI. It covers what you asked for first, then sorts by
estimated yearly cost. Every number is explained on the Find a plan page.

**The assistant** looks up matching plans first. Gemini then explains those plans and is
told not to mention any others. The table beside each answer comes from the data, so you can check it.

Built by [Haniya Akhtar](https://github.com/thehaniyaakhtar) with Python, Streamlit, pandas and Gemini.
""")
footer()
