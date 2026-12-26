import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.update(GOOGLE_API_KEY="", GEMINI_API_KEY="")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd
from streamlit.testing.v1 import AppTest

from havenly.assistant import read_filters, reply
from havenly.plans import Household, find_plans, load_plans, price_factor
from tests.fake_gemini import fake_gemini
from import_marketplace_data import BENEFIT_NAMES, build

PLANS, INFO = load_plans()


class PlanTests(unittest.TestCase):
    def test_household_pricing(self):
        self.assertAlmostEqual(price_factor([21]), 1)
        self.assertAlmostEqual(price_factor([64]), 3)
        self.assertAlmostEqual(price_factor([40, 10, 10, 10, 10]), 1.278 + 3 * 0.765)

    def test_costs_never_exceed_the_out_of_pocket_maximum(self):
        found = find_plans(PLANS, Household([40], usage="Often, or a planned procedure"))
        self.assertTrue((found["estimated_care_cost"] <= found["out_of_pocket_max"]).all())

    def test_filters_and_ranking(self):
        found = find_plans(PLANS, Household(), state="TX", needs=["adult_dental"], max_premium=500)
        self.assertEqual(set(found["state"]), {"TX"})
        self.assertLessEqual(found["monthly_premium"].max(), 500)
        self.assertTrue(found["needs_covered"].is_monotonic_decreasing)


class AssistantTests(unittest.TestCase):
    def ask(self, message, filters=None):
        return reply(message, [], filters or {}, PLANS, INFO, Household())

    def test_reads_requests_and_remembers_them(self):
        _, found, filters = self.ask("Find a plan in Texas under $600 with dental")
        self.assertEqual(filters, {"state": "TX", "max_premium": 600, "needs": ["adult_dental"]})
        self.assertTrue(set(found["plan_id"]) <= set(PLANS["plan_id"]))
        _, found, filters = self.ask("what about gold?", filters)
        self.assertEqual((filters["state"], filters["metals"]), ("TX", ["Gold"]))

    def test_words_are_not_mistaken_for_states(self):
        self.assertNotIn("state", read_filters("tell me or show me in detail", {"OR", "IN", "ME"}))
        self.assertEqual(read_filters("West Virginia", {"WV", "VA"})["state"], "WV")

    def test_definitions_do_not_trigger_a_search(self):
        answer, found, _ = self.ask("What is an HMO?")
        self.assertIn("network", answer)
        self.assertEqual(len(found), 0)

    def test_gemini_is_given_only_real_plans(self):
        with fake_gemini("It costs $400.", "GOOGLE_API_KEY") as prompts:
            answer, found, _ = self.ask("cheap plans in Ohio")
        self.assertEqual(answer, "It costs \\$400.")
        self.assertEqual(len(found), 4)
        for name in found["name"]:
            self.assertIn(name, prompts[0])

    def test_a_gemini_failure_still_gets_an_answer(self):
        with patch.dict(os.environ, GOOGLE_API_KEY="x"), \
                patch("google.genai.Client", side_effect=RuntimeError), self.assertLogs(level="ERROR"):
            answer, found, _ = self.ask("cheap plans in Ohio")
        self.assertIn(found.iloc[0]["name"], answer)


class ImportTests(unittest.TestCase):
    def test_marketplace_files_become_plans(self):
        folder = Path(tempfile.mkdtemp())
        plan = {
            "PlanId": "11111TX0010001-01", "StandardComponentId": "11111TX0010001", "IssuerId": "11111",
            "PlanMarketingName": "Real Bronze", "StateCode": "TX", "MetalLevel": "Expanded Bronze", "PlanType": "HMO",
            "MarketCoverage": "Individual", "DentalOnlyPlan": "No", "ChildOnlyOffering": "Allows Adult and Child-Only",
            "IsHSAEligible": "Yes", "IsReferralRequiredForSpecialist": "Yes",
            "TEHBDedInnTier1Individual": "$7,500 ", "MEHBDedInnTier1Individual": None,
            "TEHBInnTier1IndividualMOOP": None, "MEHBInnTier1IndividualMOOP": "$9,200 ",
        }
        pd.DataFrame([plan, {**plan, "PlanId": "11111TX0010001-04"}]).to_csv(folder / "plan-attributes-puf.csv", index=False)
        pd.DataFrame([
            {"PlanId": "11111TX0010001", "Age": "21", "IndividualRate": rate, "IndividualTobaccoRate": rate * 1.2}
            for rate in (300, 320)
        ]).to_csv(folder / "Rate_PUF.csv", index=False)
        pd.DataFrame([{"StandardComponentId": "11111TX0010001", "BenefitName": BENEFIT_NAMES["maternity"], "IsCovered": "Covered"}]
                     ).to_csv(folder / "benefits-and-cost-sharing-puf.csv", index=False)
        result = build(folder)
        self.assertEqual(len(result), 1)
        row = result.iloc[0]
        self.assertEqual((row["metal"], row["deductible"], row["out_of_pocket_max"]), ("Bronze", 7500, 9200))
        self.assertEqual((row["premium_age_21"], row["tobacco_factor"]), (310, 1.2))
        self.assertTrue(row["covers_maternity"] and not row["covers_adult_dental"])
        self.assertEqual(set(result.columns), set(PLANS.columns))


class PageTests(unittest.TestCase):
    def test_every_page_opens(self):
        for page in ["Home.py", *sorted(str(p.relative_to(ROOT)) for p in (ROOT / "pages").glob("*.py"))]:
            app = AppTest.from_file(str(ROOT / page), default_timeout=30).run()
            self.assertFalse(app.exception, page)

    def test_chat_shows_an_answer(self):
        app = AppTest.from_file(str(ROOT / "pages/You_and_your_Plan.py"), default_timeout=30).run()
        app.chat_input[0].set_value("a plan in Ohio under $500").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.table), 1)


if __name__ == "__main__":
    unittest.main()
