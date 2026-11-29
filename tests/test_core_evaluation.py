"""Practical outcomes and limitations remain separate."""

import unittest

from skillkit.evaluation import runner


class CoreEvaluationTests(unittest.TestCase):
    def test_artifact_outcome_is_not_a_selection_or_isolation_claim(self):
        evidence = {"complete": True, "contamination": [], "target": "sample", "selected": None}
        checks = [{"result": "PASS"}]
        self.assertEqual(runner.determine_status(evidence, checks, 0, True, "required"), "PASS")
        self.assertEqual(runner.assess_selection(evidence, True, "required")["status"], "UNKNOWN")
        self.assertEqual(
            runner.determine_status(evidence, [{"result": "FAIL"}], 0, True, "required"), "FAIL"
        )
        self.assertEqual(runner.determine_status(evidence, checks, 1, True, "required"), "INVALID")

    def test_selection_failure_is_independent_of_artifact_outcome(self):
        evidence = {"complete": True, "contamination": [], "target": "sample", "selected": "sample"}
        self.assertEqual(runner.assess_selection(evidence, True, "required")["status"], "PASS")
        self.assertEqual(runner.assess_selection(evidence, True, "forbidden")["status"], "FAIL")
        self.assertEqual(runner.assess_selection(evidence, False, "required")["status"], "FAIL")

    def test_inconclusive_comparison_still_reports_observed_outcomes(self):
        result = runner.compare_conditions({"status": "FAIL"}, {"status": "PASS"})
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertEqual(result["observed_outcomes"], {"candidate": "FAIL", "baseline": "PASS"})
        self.assertTrue(result["reasons"])


if __name__ == "__main__":
    unittest.main()
