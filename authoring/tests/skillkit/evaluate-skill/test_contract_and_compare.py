import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[4] / "plugins/skillkit/skills/evaluate-skill/scripts"
sys.path.insert(0, str(SCRIPTS))
import compare_reports
import contract_to_evals

from skillkit.evaluation import runner as evaluate

CONTRACT = """# Contract

## Purpose

Investigate failures.

## Acceptance scenarios

Some prose that is not a scenario.

```text
Scenario: Failed run with complete evidence [normal]
Given a failed CI run with a trace
  and service logs
When the user asks why it failed
Then the agent reports the cause with evidence
And it does not treat downstream errors as separate causes

Scenario: Evidence is missing [exception]
Given a failed run with no trace
When the user asks why it failed
Then the agent reports an unresolved cause
```

Scenario: Unrelated request [no-activation]
Given any repository
When the user asks for a new test case
Then the skill does not activate

## Open decisions

Scenario: Not part of the section [normal]
"""


class ContractParsingTests(unittest.TestCase):
    def test_parses_all_three_kinds_and_stops_at_the_next_heading(self):
        scenarios = contract_to_evals.parse_scenarios(CONTRACT)
        self.assertEqual([s["kind"] for s in scenarios], ["normal", "exception", "no-activation"])
        self.assertEqual(contract_to_evals.coverage_warnings(scenarios), [])

    def test_and_extends_the_previous_clause_and_indent_continues_it(self):
        first = contract_to_evals.parse_scenarios(CONTRACT)[0]
        self.assertEqual(first["given"], ["a failed CI run with a trace and service logs"])
        self.assertEqual(len(first["then"]), 2)

    def test_scenario_without_a_tag_is_an_error(self):
        text = "## Acceptance scenarios\nScenario: No tag\nGiven a\nWhen b\nThen c\n"
        with self.assertRaisesRegex(ValueError, "tag"):
            contract_to_evals.parse_scenarios(text)

    def test_scenario_missing_then_is_an_error(self):
        text = "## Acceptance scenarios\nScenario: Half [normal]\nGiven a\nWhen b\n"
        with self.assertRaisesRegex(ValueError, "missing: then"):
            contract_to_evals.parse_scenarios(text)

    def test_missing_section_or_empty_section_is_an_error(self):
        with self.assertRaisesRegex(ValueError, 'no "Acceptance scenarios"'):
            contract_to_evals.parse_scenarios("# Nothing here\n")
        with self.assertRaisesRegex(ValueError, "no scenarios"):
            contract_to_evals.parse_scenarios("## Acceptance scenarios\n\nOnly prose.\n")

    def test_and_before_any_clause_is_an_error(self):
        text = "## Acceptance scenarios\nScenario: Bad [normal]\nAnd orphan\n"
        with self.assertRaisesRegex(ValueError, "needs a Given"):
            contract_to_evals.parse_scenarios(text)

    def test_warns_when_a_kind_is_missing(self):
        text = "## Acceptance scenarios\nScenario: One [normal]\nGiven a\nWhen b\nThen c\n"
        warnings = contract_to_evals.coverage_warnings(contract_to_evals.parse_scenarios(text))
        self.assertEqual(warnings, ["no exception scenario", "no no-activation scenario"])


class ConversionTests(unittest.TestCase):
    def test_suite_draft_is_review_required_and_rejected_by_the_runner(self):
        data = contract_to_evals.convert(CONTRACT, "sample", "suite")
        self.assertTrue(data["review_required"])
        self.assertEqual(data["cases"][2]["activation"], "forbidden")
        self.assertEqual(data["cases"][0]["activation"], "required")
        with self.assertRaisesRegex(ValueError, "review"):
            evaluate.validate_suite(data)

    def test_case_ids_are_unique_safe_names(self):
        text = (
            "## Acceptance scenarios\n"
            "Scenario: Same name! [normal]\nGiven a\nWhen b\nThen c\n"
            "Scenario: Same name! [exception]\nGiven a\nWhen b\nThen c\n"
        )
        ids = [c["id"] for c in contract_to_evals.convert(text, "sample", "suite")["cases"]]
        self.assertEqual(ids, ["same-name", "same-name-2"])

    def test_evals_format_matches_the_human_graded_shape(self):
        data = contract_to_evals.convert(CONTRACT, "sample", "evals")
        self.assertEqual(data["skill_name"], "sample")
        self.assertEqual([e["id"] for e in data["evals"]], [1, 2, 3])
        self.assertTrue(all({"prompt", "expected_output"} <= set(e) for e in data["evals"]))

    def test_cli_refuses_to_overwrite_and_reports_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = Path(tmp) / "contract.md"
            contract.write_text(CONTRACT, encoding="utf-8")
            destination = Path(tmp) / "out.json"
            self.assertEqual(
                contract_to_evals.main([str(contract), str(destination), "--skill-name", "sample"]),
                0,
            )
            self.assertEqual(json.loads(destination.read_text())["skill_name"], "sample")
            with self.assertRaises(FileExistsError):
                contract_to_evals.main([str(contract), str(destination), "--skill-name", "sample"])
            contract.write_text("# empty\n", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    contract_to_evals.main(
                        [str(contract), str(Path(tmp) / "other.json"), "--skill-name", "s"]
                    ),
                    2,
                )


def table(**rows):
    """Build a result table; keys look like case_candidate."""
    return {(key.rsplit("_", 1)[0], key.rsplit("_", 1)[1]): status for key, status in rows.items()}


class RegressionTests(unittest.TestCase):
    def test_pass_to_fail_is_regression_and_invalid_is_inconclusive(self):
        previous = table(a_candidate="PASS", b_candidate="PASS")
        new = table(a_candidate="FAIL", b_candidate="INVALID")
        result = compare_reports.compare(new, previous)
        self.assertEqual(len(result["regressions"]), 1)
        self.assertEqual(len(result["inconclusive"]), 1)

    def test_improvement_and_new_case_do_not_fail(self):
        previous = table(a_candidate="FAIL")
        new = table(a_candidate="PASS", b_candidate="PASS")
        result = compare_reports.compare(new, previous)
        self.assertEqual(result["regressions"], [])
        self.assertEqual(len(result["improvements"]), 1)
        self.assertEqual(result["added"], ["b"])

    def test_a_removed_case_counts_unless_allowed(self):
        previous = table(a_candidate="PASS", b_candidate="PASS")
        new = table(a_candidate="PASS")
        self.assertEqual(len(compare_reports.compare(new, previous)["regressions"]), 1)
        self.assertEqual(
            compare_reports.compare(new, previous, allow_removed=True)["regressions"], []
        )

    def test_candidate_worse_than_its_baseline_is_a_regression_without_a_previous_report(self):
        new = table(a_candidate="FAIL", a_baseline="PASS", b_candidate="FAIL", b_baseline="FAIL")
        result = compare_reports.compare(new)
        self.assertEqual(len(result["regressions"]), 1)
        self.assertIn("a:", result["regressions"][0])

    def test_load_rejects_wrong_version_and_bad_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"version": 3, "results": []}))
            with self.assertRaisesRegex(ValueError, "supported evaluation report"):
                compare_reports.load(bad)
            bad.write_text(
                json.dumps({"version": 1, "results": [{"case": "a", "condition": "other"}]})
            )
            with self.assertRaisesRegex(ValueError, "condition"):
                compare_reports.load(bad)
            result = {"case": "a", "condition": "candidate", "status": "PASS"}
            bad.write_text(json.dumps({"version": 2, "results": [result, result]}))
            with self.assertRaisesRegex(ValueError, "duplicate result"):
                compare_reports.load(bad)

    def test_cli_exit_codes(self):
        def report(rows):
            return {
                "version": 1,
                "results": [{"case": c, "condition": k, "status": s} for (c, k), s in rows.items()],
            }

        with tempfile.TemporaryDirectory() as tmp:
            old, good, bad = (Path(tmp) / name for name in ("old.json", "good.json", "bad.json"))
            old.write_text(json.dumps(report(table(a_candidate="PASS"))))
            good.write_text(json.dumps(report(table(a_candidate="PASS"))))
            bad.write_text(json.dumps(report(table(a_candidate="FAIL"))))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(compare_reports.main([str(good), "--previous", str(old)]), 0)
                self.assertEqual(compare_reports.main([str(bad), "--previous", str(old)]), 1)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(compare_reports.main([str(Path(tmp) / "missing.json")]), 2)
                good.write_text(json.dumps({"version": 2, "results": []}))
                self.assertEqual(compare_reports.main([str(good), "--previous", str(old)]), 2)


if __name__ == "__main__":
    unittest.main()
