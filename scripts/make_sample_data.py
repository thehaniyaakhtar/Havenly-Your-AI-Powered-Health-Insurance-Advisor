"""Creates the sample plans. Every insurer, plan and price here is invented."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from havenly.plans import BENEFITS, DATA_DIR

INSURERS = ["Alder Health", "Bluewren", "Cedarline", "Fernway Mutual", "Harborleaf", "Juniper Care", "Marlow Health", "Tidewell"]
STATES = {"CA": 1.12, "FL": 1.05, "GA": 1.0, "IL": 1.02, "MI": 0.9, "NC": 1.03, "NY": 1.35, "OH": 0.94, "PA": 1.0, "TX": 0.98}
# premium at 21, deductible range, out-of-pocket maximum range
METALS = {
    "Bronze": (255, (6500, 9200), (8500, 9900)),
    "Silver": (335, (3500, 6000), (7800, 9400)),
    "Gold": (405, (800, 2200), (6000, 8600)),
    "Platinum": (520, (0, 500), (2500, 4500)),
}
TYPE_COST = {"HMO": 0.94, "EPO": 1.0, "PPO": 1.13}


def main():
    rng = np.random.default_rng(42)
    rows = []
    for state, state_cost in STATES.items():
        for insurer in rng.choice(INSURERS, 5, replace=False):
            level = rng.normal(1, 0.06)
            for metal, (premium, deductible, maximum) in METALS.items():
                for kind in rng.choice(list(TYPE_COST), 2, replace=False):
                    dental, vision = rng.random() < 0.25, rng.random() < 0.35
                    price = premium * state_cost * level * TYPE_COST[kind] * rng.normal(1, 0.03)
                    row = {
                        "plan_id": f"SAMPLE-{len(rows) + 1:04d}",
                        "name": f"{insurer} {metal} {kind}",
                        "insurer": insurer, "state": state, "metal": metal, "plan_type": kind,
                        "premium_age_21": round(price + 14 * dental + 5 * vision, 2),
                        "tobacco_factor": round(float(rng.choice([1.0, 1.1, 1.2, 1.5])), 2),
                        "deductible": int(rng.integers(deductible[0], deductible[1] + 1) // 50 * 50),
                        "out_of_pocket_max": int(rng.integers(maximum[0], maximum[1] + 1) // 50 * 50),
                        "hsa_eligible": bool(metal == "Bronze" and rng.random() < 0.5),
                        "child_only": False,
                        "referral_required": bool(kind == "HMO" and rng.random() < 0.8),
                    }
                    # Marketplace plans must cover the essentials. Adult dental and vision are extras.
                    row |= {f"covers_{key}": True for key in BENEFITS}
                    row |= {"covers_adult_dental": bool(dental), "covers_adult_vision": bool(vision)}
                    rows.append(row)
    DATA_DIR.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(DATA_DIR / "plans.csv", index=False)
    (DATA_DIR / "source.json").write_text(json.dumps({
        "is_sample": True,
        "label": "Sample data",
        "description": "Sample data. The insurers, plans and prices are invented for this demo.",
    }, indent=2), encoding="utf-8")
    print(f"Wrote {len(rows)} sample plans")


if __name__ == "__main__":
    main()
