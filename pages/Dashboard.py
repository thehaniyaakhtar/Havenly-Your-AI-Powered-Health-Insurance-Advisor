import plotly.graph_objects as go
import streamlit as st

from havenly.plans import METALS
from havenly.ui import METAL_COLORS, footer, page

plans, info = page("Market overview", "📊")
st.title("Market overview")

states = st.multiselect("States", sorted(plans["state"].unique()), placeholder="All states")
shown = plans[plans["state"].isin(states)] if states else plans
metals = [m for m in METALS if m in set(shown["metal"])]

columns = st.columns(4)
columns[0].metric("Plans", f"{len(shown):,}")
columns[1].metric("Insurers", shown["insurer"].nunique())
columns[2].metric("Typical premium at 21", f"${shown['premium_age_21'].median():,.0f}")
columns[3].metric("Typical deductible", f"${shown['deductible'].median():,.0f}")


def bars(x, y, colors, hover):
    figure = go.Figure(go.Bar(x=x, y=y, marker=dict(color=colors, cornerradius=4), text=[f"${v:,.0f}" for v in y],
                              textposition="outside", cliponaxis=False, hovertemplate=hover))
    figure.update_layout(height=330, margin=dict(l=0, r=0, t=24, b=0), bargap=0.45,
                         paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    figure.update_yaxes(visible=False)
    st.plotly_chart(figure, config={"displayModeBar": False})


left, right = st.columns(2, gap="large")
colors = [METAL_COLORS[m] for m in metals]
with left:
    st.subheader("Median premium at 21")
    medians = shown.groupby("metal")["premium_age_21"].median().reindex(metals)
    bars(medians.index, medians, colors, "%{x}: $%{y:,.0f}<extra></extra>")
with right:
    st.subheader("Median deductible")
    medians = shown.groupby("metal")["deductible"].median().reindex(metals)
    bars(medians.index, medians, colors, "%{x}: $%{y:,.0f}<extra></extra>")

st.subheader("Median Silver premium by state")
silver = plans[plans["metal"] == "Silver"].groupby("state")["premium_age_21"].median().sort_values(ascending=False)
bars(silver.index, silver, ["#2f6b3a" if not states or s in states else "#cfcabb" for s in silver.index],
     "%{x}: $%{y:,.0f}<extra></extra>")

with st.expander("See every plan"):
    st.dataframe(shown, hide_index=True)
footer()
