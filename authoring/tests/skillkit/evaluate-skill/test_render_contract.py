import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[4] / "plugins/skillkit/skills/evaluate-skill/scripts")
)
import render_contract

CONTRACT = """# Investigate Failures

## 1. Purpose

Find the cause of a failed run.

## Scope

Reads logs. Does not edit code.

## Expected result

Classification: infrastructure.
Likely cause: a downstream service was down.

## Acceptance scenarios

Scenario: Complete evidence [normal]
Given a failed run with a trace
When the user asks why it failed
Then the agent reports the cause

Scenario: Missing "trace" <input> [exception]
Given a failed run with no "trace" <input>
When the user asks why it failed
Then the agent reports an unresolved cause

Scenario: Unrelated [no-activation]
Given any repository
When the user asks for a new test
Then the skill does not activate
"""


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.page = render_contract.render(CONTRACT)

    def test_page_opens_with_the_proposed_notice_and_title(self):
        lines = self.page.splitlines()
        self.assertEqual(lines[0], "# Investigate Failures")
        self.assertIn("Nothing here is an existing capability", self.page)

    def test_numbered_headings_are_found_and_verbatim_sections_appear(self):
        self.assertIn("## Purpose\n\nFind the cause of a failed run.", self.page)
        self.assertIn("## Scope", self.page)

    def test_map_has_one_branch_per_scenario_with_stable_ids_and_kinds(self):
        self.assertIn('s_complete_evidence["Given a failed run with a trace"]', self.page)
        self.assertIn('request -->|"the user asks why it failed"| s_complete_evidence', self.page)
        self.assertIn(":::exception", self.page)
        self.assertIn(":::noact", self.page)
        self.assertEqual(self.page.count("request -->"), 3)

    def test_labels_and_cells_are_escaped(self):
        diagram, table = self.page.split("## Scenarios")
        self.assertNotIn("<input>", self.page)
        self.assertIn("#60;input#62;", diagram)
        self.assertNotIn('"trace"', diagram)
        self.assertIn("&lt;input&gt;", table)

    def test_table_has_a_row_per_scenario(self):
        table = self.page.split("## Scenarios")[1].split("##")[0]
        self.assertEqual(table.count("\n| "), 5)  # header, separator, three scenarios
        self.assertIn("| no-activation | Unrelated |", table)

    def test_result_is_quoted_and_labelled_as_an_example(self):
        self.assertIn("_An example of the expected output, not a real result._", self.page)
        self.assertIn("> Classification: infrastructure.", self.page)

    def test_missing_sections_are_listed_not_invented(self):
        gaps = self.page.split("## Gaps")[1]
        for name in ("Activation", "Expected behavior", "Exceptions", "Open decisions"):
            self.assertIn(name, gaps)
        self.assertNotIn("Purpose", gaps)

    def test_long_labels_are_shortened_in_the_map_but_not_in_the_table(self):
        long = "x" * 200
        text = f"## Acceptance scenarios\nScenario: Long [normal]\nGiven {long}\nWhen b\nThen c\n"
        page = render_contract.render(text)
        self.assertIn("…", page.split("## Scenarios")[0])
        self.assertIn(long, page.split("## Scenarios")[1])

    def test_a_contract_without_scenarios_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "Acceptance scenarios"):
            render_contract.render("# Title\n\n## Purpose\n\nText.\n")

    def test_cli_writes_stdout_or_a_new_file_and_reports_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = Path(tmp) / "contract.md"
            contract.write_text(CONTRACT, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(render_contract.main([str(contract)]), 0)
            self.assertEqual(out.getvalue(), self.page)
            destination = Path(tmp) / "page.md"
            self.assertEqual(render_contract.main([str(contract), str(destination)]), 0)
            self.assertEqual(destination.read_text(encoding="utf-8"), self.page)
            with self.assertRaises(FileExistsError):
                render_contract.main([str(contract), str(destination)])
            with redirect_stderr(io.StringIO()):
                self.assertEqual(render_contract.main([str(Path(tmp) / "missing.md")]), 2)


if __name__ == "__main__":
    unittest.main()
