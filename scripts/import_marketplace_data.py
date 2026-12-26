"""Replaces the sample plans with real ones from the federal Marketplace.

Download these Public Use Files for one year from
https://www.cms.gov/marketplace/resources/data/public-use-files
and unzip them into a folder:

    Plan Attributes PUF, Rate PUF, Benefits and Cost Sharing PUF

    python scripts/import_marketplace_data.py path/to/folder --year 2026

Only states that use HealthCare.gov are in these files. States with their own
marketplace, such as California and New York, are not.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from havenly.plans import BENEFITS, DATA_DIR

BENEFIT_NAMES = {
    "primary_care": "Primary Care Visit to Treat an Injury or Illness",
    "specialist": "Specialist Visit",
    "emergency": "Emergency Room Services",
    "generic_drugs": "Generic Drugs",
    "mental_health": "Mental/Behavioral Health Outpatient Services",
    "maternity": "Delivery and All Inpatient Services for Maternity Care",
    "physical_therapy": "Rehabilitative Occupational and Rehabilitative Physical Therapy",
    "adult_dental": "Routine Dental Services (Adult)",
    "adult_vision": "Routine Eye Exam (Adult)",
}


def find_file(folder, pattern):
    matches = [p for p in folder.rglob("*.csv") if re.search(pattern, re.sub(r"[^a-z]", "", p.name.lower()))]
    if not matches:
        sys.exit(f"No CSV file matching '{pattern}' in {folder}")
    return matches[0]


def dollars(series):
    text = series.astype(str).str.replace(r"[$,]", "", regex=True).str.extract(r"(\d+\.?\d*)")[0]
    return pd.to_numeric(text)


def yes(series):
    return series.astype(str).str.strip().str.lower().isin(["yes", "true", "1"])


def build(folder):
    read = {"low_memory": False, "encoding": "latin-1", "dtype": str}
    plans = pd.read_csv(find_file(folder, "planattributes"), **read)
    rates = pd.read_csv(find_file(folder, "^rate(?!.*business)"), **read)
    benefits = pd.read_csv(find_file(folder, "benefits"), **read)

    plans = plans[
        (plans["MarketCoverage"] == "Individual")
        & ~yes(plans["DentalOnlyPlan"])
        # "-01" is the standard version sold on the Marketplace, without extra subsidies.
        & plans["PlanId"].str.endswith("-01")
    ].copy()

    # Medical and drug costs may be combined ("TEHB") or listed separately ("MEHB").
    def cost(combined, medical):
        return dollars(plans[combined]).fillna(dollars(plans[medical]))

    plans["metal"] = plans["MetalLevel"].str.replace("Expanded Bronze", "Bronze")
    out = pd.DataFrame({
        "plan_id": plans["StandardComponentId"],
        "name": plans["PlanMarketingName"].str.strip(),
        "insurer": plans.get("IssuerMarketPlaceMarketingName", plans["IssuerId"]).fillna(plans["IssuerId"]),
        "state": plans["StateCode"], "metal": plans["metal"], "plan_type": plans["PlanType"],
        "deductible": cost("TEHBDedInnTier1Individual", "MEHBDedInnTier1Individual"),
        "out_of_pocket_max": cost("TEHBInnTier1IndividualMOOP", "MEHBInnTier1IndividualMOOP"),
        "hsa_eligible": yes(plans["IsHSAEligible"]),
        "child_only": plans["ChildOnlyOffering"].eq("Allows Child-Only"),
        "referral_required": yes(plans["IsReferralRequiredForSpecialist"]),
    })

    # Prices vary by area within a state, so this is the average across areas.
    at_21 = rates[rates["Age"] == "21"].copy()
    at_21["rate"] = pd.to_numeric(at_21["IndividualRate"], errors="coerce")
    at_21["smoker"] = pd.to_numeric(at_21["IndividualTobaccoRate"], errors="coerce").fillna(at_21["rate"])
    price = at_21[at_21["rate"].between(1, 9000)].groupby("PlanId")[["rate", "smoker"]].mean()
    out["premium_age_21"] = out["plan_id"].map(price["rate"]).round(2)
    out["tobacco_factor"] = out["plan_id"].map(price["smoker"] / price["rate"]).round(3)

    covered = benefits[benefits["IsCovered"].astype(str).str.lower().eq("covered")]
    for key in BENEFITS:
        ids = set(covered.loc[covered["BenefitName"].str.strip() == BENEFIT_NAMES[key], "StandardComponentId"])
        out[f"covers_{key}"] = out["plan_id"].isin(ids)

    return out.dropna(subset=["premium_age_21", "deductible", "out_of_pocket_max"]).drop_duplicates("plan_id")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--year", required=True, type=int)
    args = parser.parse_args()
    result = build(args.folder)
    if result.empty:
        sys.exit("No plans were found. Check that the three files are from the same year.")
    result.to_csv(DATA_DIR / "plans.csv", index=False)
    (DATA_DIR / "source.json").write_text(json.dumps({
        "is_sample": False,
        "label": f"Health Insurance Marketplace data, {args.year}",
        "description": f"Plans from the CMS Health Insurance Marketplace Public Use Files, {args.year}. "
                       "Premiums are averages across each state's rating areas.",
    }, indent=2), encoding="utf-8")
    print(f"Imported {len(result):,} plans in {result['state'].nunique()} states")
