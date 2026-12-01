"""Behavior coverage and comparison distinguish evidence from missing runs."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/skillkit/skills/evaluate-skill/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CoverageTest(unittest.TestCase):
    def test_coverage_reports_missing_and_unrun(self):
        coverage = load("coverage_report")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "SKILL.md").write_text("example")
            mapping = {
                "contract": "contract.md",
                "behaviors": [
                    {
                        "id": "align",
                        "runtime": ["SKILL.md", "missing.md"],
                        "cases": ["alignment", "missing"],
                    }
                ],
            }
            report = {
                "results": [{"case": "alignment", "condition": "candidate", "status": "PASS"}]
            }
            suite = {"cases": [{"id": "alignment"}]}
            result = coverage.build(mapping, root, report, suite)
            self.assertEqual(result["contract"], {"path": "contract.md", "exists": False})
            row = result["behaviors"][0]
            self.assertEqual([f["exists"] for f in row["runtime"]], [True, False])
            self.assertEqual(row["cases"][0]["candidate"], "PASS")
            self.assertEqual(row["cases"][0]["baseline"], "NOT_RUN")
            self.assertEqual(row["cases"][0]["comparison"]["status"], "NOT_ASSESSED")
            self.assertFalse(row["cases"][1]["declared"])
            with self.assertRaisesRegex(ValueError, "escapes"):
                coverage.build({"behaviors": [{"id": "x", "runtime": ["../private"]}]}, root)

    def test_review_links_only_available_local_evidence_and_preserves_unknown(self):
        review = load("render_review")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "layout" / "candidate"
            (out / "artifacts").mkdir(parents=True)
            (out / "trace.jsonl").write_text("{}")
            report = {
                "version": 2,
                "results": [
                    {
                        "case": "layout",
                        "condition": "candidate",
                        "status": "PASS",
                        "selection": {"status": "UNKNOWN"},
                    }
                ],
                "comparisons": [
                    {"case": "layout", "status": "INCONCLUSIVE", "reasons": ["<bad> | unknown"]}
                ],
            }
            (root / "report.json").write_text(json.dumps(report))
            rendered = review.render(root)
            self.assertIn("[outputs](layout/candidate/artifacts)", rendered)
            self.assertIn("[trace](layout/candidate/trace.jsonl)", rendered)
            self.assertIn("Visual inspection: NOT ESTABLISHED", rendered)
            self.assertIn("&lt;bad&gt;", rendered)
            self.assertNotIn("<bad>", rendered)
            report["results"][0]["case"] = "Case_1"
            (root / "report.json").write_text(json.dumps(report))
            self.assertIn("Case_1", review.render(root))
            report["results"][0]["case"] = "../escape"
            (root / "report.json").write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError, "case id"):
                review.render(root)

    def test_unknown_is_not_regression_or_improvement(self):
        compare = load("compare_reports")
        result = compare.compare({("a", "baseline"): "PASS", ("a", "candidate"): "INVALID"})
        self.assertFalse(result["regressions"])
        self.assertTrue(result["inconclusive"])
        result = compare.compare({("a", "candidate"): "PASS"}, {("a", "candidate"): "INVALID"})
        self.assertFalse(result["improvements"])
        self.assertTrue(compare.compare({("a", "candidate"): "INVALID"})["inconclusive"])
        self.assertTrue(
            compare.compare({("a", "candidate"): "PASS", ("a", "baseline"): "ERROR"})[
                "inconclusive"
            ]
        )


if __name__ == "__main__":
    unittest.main()
