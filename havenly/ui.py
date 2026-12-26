import pandas as pd
import streamlit as st

from havenly.plans import BENEFITS, USAGE, Household, load_plans

METAL_COLORS = {"Catastrophic": "#8a8578", "Bronze": "#9a5b2c", "Silver": "#7b8790", "Gold": "#c79a1e", "Platinum": "#2f6b3a"}


@st.cache_data
def get_plans():
    return load_plans()


def page(title, icon="🌿"):
    st.set_page_config(page_title=f"{title} | Havenly", page_icon=icon, layout="wide")
    plans, info = get_plans()
    if info["is_sample"]:
        st.info(f"**{info['label']}.** {info['description'].removeprefix('Sample data. ')}", icon="ℹ️")
    return plans, info


def household_inputs(key):
    """Shared between pages, so people only enter their details once."""
    saved = st.session_state.setdefault("household", {"age": 30, "partner": 0, "children": 0, "tobacco": False, "usage": list(USAGE)[1]})
    saved["age"] = st.number_input("Your age", 0, 100, saved["age"], key=f"{key}_age")
    saved["partner"] = st.number_input("Partner's age (0 if not included)", 0, 100, saved["partner"], key=f"{key}_partner")
    saved["children"] = st.number_input("Children under 15", 0, 10, saved["children"], key=f"{key}_children")
    saved["tobacco"] = st.checkbox("Someone uses tobacco", saved["tobacco"], key=f"{key}_tobacco")
    saved["usage"] = st.selectbox("How often do you expect to need care?", list(USAGE), list(USAGE).index(saved["usage"]), key=f"{key}_usage")
    ages = [saved["age"], *([saved["partner"]] if saved["partner"] else []), *[10] * saved["children"]]
    return Household(ages, saved["tobacco"], saved["usage"])


def comparison_table(plans):
    """One column per plan, one row per fact."""
    def money(value):
        return f"${value:,.0f}"

    columns = {}
    for _, plan in plans.iterrows():
        name = plan["name"]
        while name in columns:  # two plans can share a marketing name
            name += " "
        columns[name] = {
            "Monthly premium": money(plan["monthly_premium"]),
            "Deductible": money(plan["deductible"]),
            "Out-of-pocket maximum": money(plan["out_of_pocket_max"]),
            "Estimated cost for a year": money(plan["estimated_yearly_cost"]),
            "State": plan["state"], "Metal level": plan["metal"], "Plan type": plan["plan_type"],
            "Specialist referral": "Needed" if plan["referral_required"] else "Not needed",
            "HSA eligible": "Yes" if plan["hsa_eligible"] else "No",
            **{label: "Covered" if plan[f"covers_{key}"] else "Not covered" for key, label in BENEFITS.items()},
        }
    st.table(pd.DataFrame(columns))


def footer():
    st.divider()
    st.caption(
        "Havenly is a demo project, not an insurer or broker. Estimates are for comparing plans, "
        "not quotes. To see real prices and enrol, use [HealthCare.gov](https://www.healthcare.gov)."
    )
