"""Plan data, prices and matching. No Streamlit here, so it is easy to test."""
import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

METALS = ["Catastrophic", "Bronze", "Silver", "Gold", "Platinum"]
BENEFITS = {
    "primary_care": "Primary care",
    "specialist": "Specialist visits",
    "emergency": "Emergency room",
    "generic_drugs": "Generic drugs",
    "mental_health": "Mental health",
    "maternity": "Maternity",
    "physical_therapy": "Physical therapy",
    "adult_dental": "Adult dental",
    "adult_vision": "Adult vision",
}

# Federal default age curve: the price at each age relative to age 21.
AGE_CURVE = [0.765] * 15 + [0.833, 0.859, 0.885, 0.913, 0.941, 0.970] + [1.0] * 4 + [
    1.004, 1.024, 1.048, 1.087, 1.119, 1.135, 1.159, 1.183, 1.198, 1.214,
    1.222, 1.230, 1.238, 1.246, 1.262, 1.278, 1.302, 1.325, 1.357, 1.397,
    1.444, 1.500, 1.563, 1.635, 1.706, 1.786, 1.865, 1.952, 2.040, 2.135,
    2.230, 2.333, 2.437, 2.548, 2.603, 2.714, 2.810, 2.873, 2.952, 3.000,
]

# Rough yearly medical bills before insurance, used only to compare plans.
USAGE = {
    "Rarely, mostly check-ups": 1_000,
    "A few visits and prescriptions": 6_000,
    "Often, or a planned procedure": 30_000,
}
COINSURANCE = {"Catastrophic": 0.40, "Bronze": 0.40, "Silver": 0.30, "Gold": 0.20, "Platinum": 0.10}


@dataclass
class Household:
    ages: list[int] = field(default_factory=lambda: [30])
    tobacco: bool = False
    usage: str = "A few visits and prescriptions"


def load_plans(data_dir=DATA_DIR):
    """Returns (plans, info). info["is_sample"] says whether the data is made up."""
    plans = pd.read_csv(data_dir / "plans.csv", dtype={"plan_id": str})
    info = json.loads((data_dir / "source.json").read_text(encoding="utf-8"))
    return plans, info


def age_factor(age):
    return AGE_CURVE[min(max(int(age), 0), 64)]


def price_factor(ages):
    """Everyone aged 21 and over is charged, but only the three oldest under 21."""
    adults = [age for age in ages if age >= 21]
    children = sorted((age for age in ages if age < 21), reverse=True)[:3]
    return sum(age_factor(age) for age in adults + children)


def add_costs(plans, household):
    """Adds the monthly premium and an estimated total cost for a year."""
    df = plans.copy()
    df["monthly_premium"] = df["premium_age_21"] * price_factor(household.ages)
    if household.tobacco:
        # Assumes one adult uses tobacco.
        oldest = age_factor(max(household.ages))
        df["monthly_premium"] += df["premium_age_21"] * oldest * (df["tobacco_factor"] - 1)

    bills = USAGE[household.usage]
    before = df["deductible"].clip(upper=bills)
    share = df["metal"].map(COINSURANCE).fillna(0.3)
    df["estimated_care_cost"] = (before + (bills - before) * share).clip(upper=df["out_of_pocket_max"])
    df["estimated_yearly_cost"] = df["monthly_premium"] * 12 + df["estimated_care_cost"]
    return df


def find_plans(plans, household, state=None, metals=(), plan_types=(), needs=(),
               max_premium=None, hsa_only=False, child_only=False):
    """Filter first, then rank by needs covered and by estimated yearly cost."""
    df = add_costs(plans, household)
    df = df[df["child_only"] == child_only]
    if state:
        df = df[df["state"] == state]
    if metals:
        df = df[df["metal"].isin(metals)]
    if plan_types:
        df = df[df["plan_type"].isin(plan_types)]
    if max_premium is not None:
        df = df[df["monthly_premium"] <= max_premium]
    if hsa_only:
        df = df[df["hsa_eligible"]]
    df["needs_covered"] = sum((df[f"covers_{need}"].astype(int) for need in needs), start=0)
    return df.sort_values(
        ["needs_covered", "estimated_yearly_cost"], ascending=[False, True]
    ).reset_index(drop=True)


def reasons(plan, needs, results):
    """Why this plan is where it is in the list, using only its own data."""
    lines = []
    covered = [BENEFITS[need] for need in needs if plan[f"covers_{need}"]]
    missing = [BENEFITS[need] for need in needs if not plan[f"covers_{need}"]]
    if covered:
        lines.append(f"Covers {', '.join(covered).lower()}")
    if missing:
        lines.append(f"Does not cover {', '.join(missing).lower()}")
    if plan["estimated_yearly_cost"] == results["estimated_yearly_cost"].min():
        lines.append("Lowest estimated yearly cost of the plans that match")
    if plan["monthly_premium"] == results["monthly_premium"].min():
        lines.append("Lowest monthly premium of the plans that match")
    if plan["deductible"] <= results["deductible"].quantile(0.1):
        lines.append("One of the lowest deductibles")
    if plan["referral_required"]:
        lines.append("You need a referral to see a specialist")
    return lines
