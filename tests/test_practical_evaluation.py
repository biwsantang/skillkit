"""Practical runs report artifacts, selection, and execution limits separately."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skillkit.evaluation import runner


class PracticalEvaluationTests(unittest.TestCase):
    def test_fixture_outcome_and_unobserved_selection_are_both_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill = root / "sample"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: sample\ndescription: Use for a test.\n---\nDo work.\n"
            )
            suite = root / "suite"
            suite.mkdir()
            case = {
                "id": "one",
                "prompt": "Do work",
                "checks": [{"type": "file_contains", "path": "result.txt", "text": "done"}],
            }

            def fake(*args, check=True, cwd=None):
                if "--version" in args:
                    return subprocess.CompletedProcess(args, 0, "codex 1\n", "")
                self.assertEqual(args[0], "codex")
                self.assertTrue((cwd / ".agents/skills/sample/SKILL.md").exists())
                (cwd / "result.txt").write_text("done\n")
                trace = "\n".join(
                    json.dumps(x)
                    for x in (
                        {"type": "thread.started", "thread_id": "t"},
                        {"type": "turn.completed"},
                    )
                )
                return subprocess.CompletedProcess(args, 0, trace, "")

            with patch.object(runner, "command", side_effect=fake):
                result = runner.run_case(
                    case, suite, skill, "candidate", "codex", "model", root / "report"
                )
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["outcome"]["status"], "PASS")
            self.assertEqual(result["selection"]["status"], "UNKNOWN")
            self.assertEqual(result["environment"]["isolation"], "NOT_VERIFIED")
            self.assertEqual((root / "report/artifacts/result.txt").read_text(), "done\n")
            self.assertTrue((skill / "SKILL.md").exists())

    def test_unverified_or_contaminated_traces_are_not_causal_comparisons(self):
        trace = {
            "activation_observation": {"state": "UNOBSERVED", "absence_proven": False},
            "contamination": [],
        }
        candidate = {"status": "PASS", "trace": trace}
        baseline = {"status": "FAIL", "trace": trace}
        comparison = runner.compare_conditions(candidate, baseline)
        self.assertEqual(comparison["status"], "INCONCLUSIVE")
        self.assertEqual(comparison["observed_outcomes"], {"candidate": "PASS", "baseline": "FAIL"})
        self.assertIn("candidate skill selection is not established", comparison["reasons"])


if __name__ == "__main__":
    unittest.main()
