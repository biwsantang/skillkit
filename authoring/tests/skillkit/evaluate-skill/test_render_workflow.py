import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[4] / "plugins/skillkit/skills/evaluate-skill/scripts")
)
import render_workflow

COMPOSITION = {
    "version": 1,
    "artifacts": {"request": {"external": True}, "change": {}, "report": {}},
    "skills": {
        "make": {"accepts": ["request"], "produces": ["change"], "effects": "writes"},
        "test": {"accepts": ["change"], "produces": ["report"]},
    },
    "workflows": {
        "build": {
            "owner": "make",
            "description": "Make then test.",
            "steps": [
                {"id": "make-it", "skill": "make"},
                {
                    "id": "test-it",
                    "skill": "test",
                    "after": ["make-it"],
                    "when": "always <now>",
                    "retry": {"to": "make-it", "limit": 2, "when": "a case fails"},
                },
                {"id": "extra", "skill": "undeclared", "after": ["test-it"]},
            ],
        }
    },
}


class RenderWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.page = render_workflow.render(json.dumps(COMPOSITION))

    def test_opens_with_the_declared_notice_and_the_external_inputs(self):
        self.assertIn("No host runs this file", self.page)
        self.assertIn("Supplied from outside the plugin: request.", self.page)

    def test_edges_carry_the_artifacts_that_pass_between_steps(self):
        self.assertIn('make_it -->|"change"| test_it', self.page)
        self.assertIn("test_it --> extra", self.page)

    def test_a_retry_is_a_labelled_backward_edge_with_its_limit(self):
        self.assertIn('test_it -.->|"retry up to 2: a case fails"| make_it', self.page)

    def test_the_table_says_the_same_and_escapes_html(self):
        table = self.page.split("| Step |")[1]
        self.assertIn("| make-it | make | start | request | change | writes |", table)
        self.assertIn("always &lt;now&gt;", table)

    def test_gaps_name_an_undeclared_skill_and_a_missing_owner(self):
        self.assertIn("Skill undeclared (workflow build) has no declared contract.", self.page)
        data = json.loads(json.dumps(COMPOSITION))
        del data["workflows"]["build"]["owner"]
        self.assertIn("Workflow build names no owner.", render_workflow.render(json.dumps(data)))

    def test_rejects_a_file_without_workflows_or_the_wrong_version(self):
        with self.assertRaises(ValueError):
            render_workflow.render(json.dumps({"version": 1, "workflows": {}}))
        with self.assertRaises(ValueError):
            render_workflow.render(json.dumps({"version": 2, "workflows": {"a": {}}}))

    def test_cli_writes_stdout_or_a_new_file_and_reports_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "composition.json"
            source.write_text(json.dumps(COMPOSITION), encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(render_workflow.main([str(source)]), 0)
            self.assertEqual(out.getvalue(), self.page)
            destination = Path(tmp) / "page.md"
            self.assertEqual(render_workflow.main([str(source), str(destination)]), 0)
            with self.assertRaises(FileExistsError):
                render_workflow.main([str(source), str(destination)])
            source.write_text("{bad", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(render_workflow.main([str(source)]), 2)


if __name__ == "__main__":
    unittest.main()
