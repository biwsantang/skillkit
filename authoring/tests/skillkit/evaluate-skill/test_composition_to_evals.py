import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[4] / "plugins/skillkit/skills/evaluate-skill/scripts"
sys.path.insert(0, str(SCRIPTS))
import composition_to_evals

from skillkit.evaluation import runner as evaluate

COMPOSITION = {
    "version": 1,
    "artifacts": {"request": {"external": True}, "change": {}, "report": {}},
    "skills": {
        "make": {"accepts": ["request"], "produces": ["change"]},
        "test": {"accepts": ["change"], "produces": ["report"]},
        "scan": {"accepts": ["change"], "produces": ["report"]},
    },
    "workflows": {
        "build": {
            "owner": "make",
            "description": "Make, test and scan a change.",
            "steps": [
                {"id": "make", "skill": "make"},
                {
                    "id": "test",
                    "skill": "test",
                    "after": ["make"],
                    "retry": {"to": "make", "limit": 2, "when": "a case fails"},
                },
                {"id": "scan", "skill": "scan", "after": ["make"], "when": "a script changed"},
            ],
        },
        "solo": {"owner": "request", "steps": [{"id": "only", "skill": "make"}]},
    },
}
TEXT = json.dumps(COMPOSITION)


def ids(data):
    return [case["id"] for case in data["cases"]]


class DraftingTests(unittest.TestCase):
    def setUp(self):
        self.suite = composition_to_evals.convert(TEXT, "plugin", "suite")

    def test_a_multi_step_workflow_gets_every_kind_of_case(self):
        build = [c for c in ids(self.suite) if c.startswith("build-")]
        self.assertEqual(
            build,
            [
                "build-end-to-end",
                "build-order",
                "build-handoff-test",
                "build-peer-missing-test",
                "build-retry-limit-test",
                "build-handoff-scan",
                "build-peer-missing-scan",
                "build-runs-scan",
                "build-skipped-scan",
            ],
        )

    def test_a_single_step_workflow_gets_only_an_end_to_end_case(self):
        self.assertEqual([c for c in ids(self.suite) if c.startswith("solo-")], ["solo-end-to-end"])

    def test_ids_are_unique_safe_names_that_start_with_the_workflow(self):
        found = ids(self.suite)
        self.assertEqual(len(found), len(set(found)))
        self.assertTrue(all(c.startswith(("build-", "solo-")) for c in found))

    def test_expected_output_names_the_artifacts_the_limit_and_the_condition(self):
        cases = {c["id"]: c for c in self.suite["cases"]}
        self.assertIn("change", cases["build-handoff-test"]["expected_output"])
        self.assertIn("at most 2 times", cases["build-retry-limit-test"]["expected_output"])
        self.assertIn("a script changed", cases["build-runs-scan"]["expected_output"])
        self.assertIn("single agent", cases["build-end-to-end"]["expected_output"])

    def test_a_skipped_step_is_a_forbidden_activation_and_the_rest_are_required(self):
        cases = {c["id"]: c for c in self.suite["cases"]}
        self.assertEqual(cases["build-skipped-scan"]["activation"], "forbidden")
        self.assertEqual(cases["build-runs-scan"]["activation"], "required")
        self.assertEqual(cases["build-skipped-scan"]["legacy"]["skill"], "scan")

    def test_a_suite_draft_is_review_required_and_refused_by_the_runner(self):
        self.assertTrue(self.suite["review_required"])
        with self.assertRaisesRegex(ValueError, "review"):
            evaluate.validate_suite(self.suite)

    def test_evals_format_uses_string_ids_and_the_human_graded_shape(self):
        data = composition_to_evals.convert(TEXT, "plugin", "evals")
        self.assertEqual(data["skill_name"], "plugin")
        self.assertTrue(
            all(
                isinstance(e["id"], str) and {"prompt", "expected_output"} <= set(e)
                for e in data["evals"]
            )
        )

    def test_a_step_with_no_when_has_no_runs_case_and_an_entry_step_says_first(self):
        data = json.loads(TEXT)
        data["workflows"]["build"]["steps"][0]["when"] = "the user asks"
        cases = {
            c["id"]: c
            for c in composition_to_evals.convert(json.dumps(data), "plugin", "suite")["cases"]
        }
        self.assertTrue(cases["build-runs-make"]["expected_output"].endswith("make runs first."))

    def test_rejects_a_file_without_workflows(self):
        with self.assertRaises(ValueError):
            composition_to_evals.convert(json.dumps({"version": 1, "workflows": {}}), "p", "evals")

    def test_cli_refuses_to_overwrite_and_reports_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "composition.json"
            source.write_text(TEXT, encoding="utf-8")
            destination = Path(tmp) / "out.json"
            self.assertEqual(
                composition_to_evals.main(
                    [str(source), str(destination), "--skill-name", "plugin"]
                ),
                0,
            )
            with self.assertRaises(FileExistsError):
                composition_to_evals.main([str(source), str(destination), "--skill-name", "plugin"])
            source.write_text("{bad", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    composition_to_evals.main(
                        [str(source), str(Path(tmp) / "x.json"), "--skill-name", "p"]
                    ),
                    2,
                )


if __name__ == "__main__":
    unittest.main()
