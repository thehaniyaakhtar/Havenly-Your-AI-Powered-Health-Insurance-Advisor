import plotly.graph_objects as go
import streamlit as st

from havenly.plans import METALS
from havenly.ui import METAL_COLORS, footer, page

plans, info = page("Home")

st.title("Find a health plan that fits")
st.write(
    "Tell Havenly who needs cover and how often you see a doctor. It ranks plans by what "
    "a whole year is likely to cost you, not just the monthly price."
)
left, right, _ = st.columns([1, 1, 2])
if left.button("Find a plan", type="primary", width="stretch"):
    st.switch_page("pages/Find_a_Plan.py")
if right.button("Ask the assistant", width="stretch"):
    st.switch_page("pages/You_and_your_Plan.py")

st.subheader("Low premium or low deductible?")
st.write(
    "Plans that cost less each month usually make you pay more when you need care. "
    "Each dot is a plan, priced for one person aged 21."
)
figure = go.Figure()
for metal in METALS:
    group = plans[plans["metal"] == metal]
    if len(group):
        figure.add_scatter(
            x=group["premium_age_21"], y=group["deductible"], mode="markers", name=metal,
            marker=dict(color=METAL_COLORS[metal], size=9, line=dict(color="#fdfcf9", width=1)),
            customdata=group[["name", "state"]],
            hovertemplate="%{customdata[0]}, %{customdata[1]}<br>$%{x:,.0f} a month<br>$%{y:,.0f} deductible<extra></extra>",
        )
figure.update_layout(
    height=420, margin=dict(l=0, r=0, t=8, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    legend=dict(orientation="h", y=1.1, x=0),
)
figure.update_xaxes(title="Monthly premium", tickprefix="$", gridcolor="#e8e4d8")
figure.update_yaxes(title="Yearly deductible", tickprefix="$", gridcolor="#e8e4d8", rangemode="tozero")
st.plotly_chart(figure, config={"displayModeBar": False})
footer()
