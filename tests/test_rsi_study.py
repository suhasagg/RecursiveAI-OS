import copy
import json
import unittest
from recursiveai.rsi_study import analyze, envelope, verify, SCENARIOS
from recursiveai.catalog import digest

class ReplayTests(unittest.TestCase):
    def test_flat_task_gains_not_recursive_evidence(self):
        r = analyze("flat")
        self.assertEqual(r["mean_first_gain"], 10)
        self.assertEqual(r["mean_second_gain"], 10)
        self.assertEqual(r["mean_gain_difference"], 0)
        self.assertFalse(r["is_real_ai_evidence"])

    def test_rising_and_falling(self):
        self.assertGreater(analyze("rising")["mean_gain_difference"], 0)
        self.assertLess(analyze("falling")["mean_gain_difference"], 0)

    def test_unequal_budget_is_incomparable(self):
        r = analyze("unequal-budget")
        self.assertFalse(r["matched_budget"])
        self.assertIsNone(r["mean_gain_difference"])
        self.assertIsNone(r["illustrative_ci95"])

    def test_reproducible_and_verifiable(self):
        for name in SCENARIOS:
            value = envelope(name)
            self.assertEqual(value, envelope(name))
            self.assertTrue(verify(json.loads(json.dumps(value))))
            self.assertFalse(value["report"]["automatic_promotion"])

    def test_reject_tamper_even_if_hash_recomputed(self):
        value = copy.deepcopy(envelope("rising"))
        value["report"]["mean_gain_difference"] = 900
        value["sha256"] = digest(value["report"])
        self.assertFalse(verify(value))

    def test_invalid_scenario_and_report(self):
        with self.assertRaises(ValueError):
            analyze("unknown")
        self.assertFalse(verify(None))
        self.assertFalse(verify({"report": {}, "sha256": ""}))

if __name__ == "__main__":
    unittest.main()
