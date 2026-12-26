import streamlit as st

from havenly.plans import BENEFITS, METALS, find_plans, reasons
from havenly.ui import comparison_table, footer, household_inputs, page

plans, info = page("Find a plan", "🔍")
st.title("Find a plan")

with st.sidebar:
    st.header("Who needs cover")
    household = household_inputs("find")
    st.header("What matters to you")
    state = st.selectbox("State", sorted(plans["state"].unique()))
    needs = st.multiselect("Must be covered", list(BENEFITS), format_func=BENEFITS.get)
    metals = st.multiselect("Metal level", [m for m in METALS if m in set(plans["metal"])], placeholder="Any")
    types = st.multiselect("Plan type", sorted(plans["plan_type"].unique()), placeholder="Any")
    budget = st.number_input("Highest monthly premium (0 for no limit)", 0, 10_000, 0, step=50)
    hsa_only = st.checkbox("HSA-eligible plans only")

results = find_plans(
    plans, household, state=state, metals=metals, plan_types=types, needs=needs,
    max_premium=budget or None, hsa_only=hsa_only,
)
if results.empty:
    st.warning("No plans match. Try a higher budget or fewer filters.")
    footer()
    st.stop()

if needs and results.iloc[0]["needs_covered"] < len(needs):
    st.warning("No plan here covers everything you chose. The closest matches are first.")

st.write(
    f"**{len(results)} plans** in {state}, ordered by "
    + ("how much of your list they cover, then " if needs else "")
    + "the estimated cost of a whole year."
)
labels = {row.plan_id: f"{row.name_} · ${row.monthly_premium:,.0f} a month"
          for row in results.rename(columns={"name": "name_"}).head(20).itertuples()}
picked = st.multiselect("Compare up to three plans", list(labels), format_func=labels.get,
                        max_selections=3, placeholder="Choose plans to see them side by side")
if picked:
    comparison_table(results.set_index("plan_id").loc[picked])

for _, plan in results.head(5).iterrows():
    with st.container(border=True):
        name, premium, deductible, yearly = st.columns([2.2, 1, 1, 1.2])
        name.markdown(f"#### {plan['name']}\n{plan['insurer']} · {plan['metal']} · {plan['plan_type']}")
        premium.metric("Monthly premium", f"${plan['monthly_premium']:,.0f}")
        deductible.metric("Deductible", f"${plan['deductible']:,.0f}")
        yearly.metric("Estimated year", f"${plan['estimated_yearly_cost']:,.0f}",
                      help="Twelve premiums plus your likely share of medical bills.")
        if why := reasons(plan, needs, results):
            st.caption(". ".join(why) + ".")

with st.expander("How the estimate works"):
    st.markdown("""
- **Premium:** the plan's price at 21, adjusted for each person's age with the federal
  default age curve. Only the three oldest children under 21 are charged.
- **Care:** a rough yearly bill for how often you expect to need care ($1,000, $6,000 or
  $30,000). You pay it up to the deductible, then a share that depends on the metal level,
  and never more than the out-of-pocket maximum.
- **Left out:** tax credits, which can cut premiums a lot, plus family deductibles,
  networks and drug lists.
""")
footer()
