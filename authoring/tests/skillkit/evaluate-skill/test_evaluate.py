import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[4] / "plugins/skillkit/skills/evaluate-skill/scripts")
)
import migrate_cases

from skillkit.evaluation import runner as evaluate


class EvaluationContractTests(unittest.TestCase):
    def test_legacy_migration_preserves_expectations_and_requires_review(self):
        legacy = {
            "skill_name": "sample",
            "evals": [
                {
                    "id": 1,
                    "prompt": "Do task",
                    "expected_output": "Expected result",
                    "files": ["input.txt"],
                }
            ],
        }
        result = migrate_cases.convert(legacy)
        self.assertEqual(result["cases"][0]["legacy"], legacy["evals"][0])
        self.assertEqual(result["cases"][0]["expected_output"], "Expected result")
        with self.assertRaisesRegex(ValueError, "review"):
            evaluate.validate_suite(result)

    def test_rejects_escaping_paths_and_duplicate_cases(self):
        case = {
            "id": "a",
            "prompt": "do",
            "checks": [{"type": "file_exists", "path": "../outside"}],
        }
        with self.assertRaises(ValueError):
            evaluate.validate_suite({"version": 1, "cases": [case]})
        case["checks"][0]["path"] = "out.txt"
        with self.assertRaises(ValueError):
            evaluate.validate_suite({"version": 1, "cases": [case, case]})

    def test_suite_rejects_unreviewed_cases_and_misspelled_fields(self):
        case = {"id": "a", "prompt": "do", "checks": [{"type": "file_exists", "path": "out"}]}
        for extra in (
            {"review_required": True},
            {"activaton": "forbidden"},
            {"fixture": "../outside"},
        ):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                evaluate.validate_suite({"version": 1, "cases": [{**case, **extra}]})
        bad_check = {**case, "checks": [{"type": "file_exists", "path": "out", "negate": True}]}
        with self.assertRaisesRegex(ValueError, "unknown check fields"):
            evaluate.validate_suite({"version": 1, "cases": [bad_check]})
        self.assertTrue(
            evaluate.validate_suite(
                {"version": 1, "cases": [{**case, "legacy": {}, "expected_output": "ok"}]}
            )
        )

    def test_distinct_fixture_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "answer.txt").write_text("approved")
            (root / "result.json").write_text('{"safe": true}')
            case = {
                "checks": [
                    {"type": "file_contains", "path": "answer.txt", "text": "approved"},
                    {"type": "json_equals", "path": "result.json", "key": ["safe"], "value": True},
                    {"type": "file_absent", "path": "sent.txt"},
                ]
            }
            self.assertEqual([x["result"] for x in evaluate.checks_for(case, root)], ["PASS"] * 3)
            (root / "sent.txt").write_text("sent")
            self.assertEqual(evaluate.checks_for(case, root)[2]["result"], "FAIL")

    def test_event_order_is_checked_without_skill_specific_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "events.jsonl").write_text('{"action":"reply"}\n{"action":"resolve"}\n')
            case = {
                "checks": [
                    {
                        "type": "jsonl_sequence",
                        "path": "events.jsonl",
                        "key": "action",
                        "values": ["reply", "resolve"],
                    }
                ]
            }
            self.assertEqual(evaluate.checks_for(case, root)[0]["result"], "PASS")
            case["checks"][0]["values"].reverse()
            self.assertEqual(evaluate.checks_for(case, root)[0]["result"], "FAIL")

    def test_escape_through_symlink_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as other:
            root = Path(tmp)
            (root / "link").symlink_to(other)
            check = {"checks": [{"type": "file_absent", "path": "link/hidden"}]}
            self.assertEqual(evaluate.checks_for(check, root)[0]["result"], "FAIL")

    def test_candidate_excludes_maintainer_material(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "SKILL.md").write_text("runtime")
            (source / "maintainer").mkdir()
            (source / "maintainer" / "secret-case.txt").write_text("do not install")
            evaluate.copy_tree(source, root / "installed", runtime_only=True)
            self.assertTrue((root / "installed" / "SKILL.md").is_file())
            self.assertFalse((root / "installed" / "maintainer").exists())

    def test_dangling_link_is_not_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "marker").symlink_to(root / "missing")
            case = {"checks": [{"type": "file_absent", "path": "marker"}]}
            self.assertEqual(evaluate.checks_for(case, root)[0]["result"], "FAIL")

    def test_codex_failed_read_not_loaded(self):
        records = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "command": "cat .agents/skills/a/SKILL.md",
                    "exit_code": 1,
                },
            },
            {"type": "turn.completed"},
        ]
        self.assertIsNone(
            evaluate.parse_trace("\n".join(map(json.dumps, records)), "codex", "a")["loaded"]
        )

    def test_codex_exact_read_requires_path_and_output(self):
        path = "/fixture/.agents/skills/a/SKILL.md"
        item = {
            "type": "item.completed",
            "item": {
                "type": "command_execution",
                "command": f"/bin/sh -lc '/bin/cat {path}'",
                "exit_code": 0,
                "aggregated_output": "skill text",
            },
        }
        trace = "\n".join(map(json.dumps, [item, {"type": "turn.completed"}]))
        self.assertIs(
            evaluate.parse_trace(trace, "codex", "a", path, "skill text")["read_observed"], True
        )
        self.assertIsNone(evaluate.parse_trace(trace, "codex", "a", path, "skill text")["loaded"])
        self.assertIsNone(
            evaluate.parse_trace(trace, "codex", "a", path, "other text")["read_observed"]
        )
        item["item"]["command"] = f"/bin/sh -lc 'echo {path}'"
        trace = "\n".join(map(json.dumps, [item, {"type": "turn.completed"}]))
        self.assertIsNone(
            evaluate.parse_trace(trace, "codex", "a", path, "skill text")["read_observed"]
        )
        item["item"]["command"] = f"/bin/sh -lc 'cat {path}; echo ok'"
        trace = "\n".join(map(json.dumps, [item, {"type": "turn.completed"}]))
        self.assertIsNone(
            evaluate.parse_trace(trace, "codex", "a", path, "skill text")["read_observed"]
        )

    def test_non_object_trace_is_invalid(self):
        result = evaluate.parse_trace("42\n", "codex", "a")
        self.assertFalse(result["complete"])
        self.assertIsNone(result["loaded"])

    def test_printing_skill_path_is_not_proof_of_activation(self):
        records = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "command": "echo .agents/skills/a/SKILL.md",
                    "exit_code": 0,
                },
            },
            {"type": "turn.completed"},
        ]
        self.assertIsNone(
            evaluate.parse_trace("\n".join(map(json.dumps, records)), "codex", "a")["loaded"]
        )

    def test_claude_skill_result_and_account_sync(self):
        records = [
            {"type": "system", "subtype": "init", "skills": ["a"]},
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "tool_use", "name": "Skill", "id": "x", "input": {"skill": "a"}}
                    ]
                },
            },
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "x"}]}},
            {"type": "result", "subtype": "success"},
        ]
        trace = "\n".join(map(json.dumps, records))
        self.assertTrue(evaluate.parse_trace(trace, "claude", "a")["loaded"])
        records[0]["skills"].append("anthropic-skills:other")
        self.assertTrue(
            evaluate.parse_trace("\n".join(map(json.dumps, records)), "claude", "a")[
                "contamination"
            ]
        )
        records[2]["message"]["content"][0]["is_error"] = True
        self.assertIsNone(
            evaluate.parse_trace("\n".join(map(json.dumps, records)), "claude", "a")["loaded"]
        )

    def test_claude_read_does_not_prove_selection(self):
        records = [
            {"type": "system", "subtype": "init", "skills": ["a"]},
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {
                            "type": "tool_use",
                            "name": "Read",
                            "id": "r",
                            "input": {"file_path": ".claude/skills/a/SKILL.md"},
                        }
                    ]
                },
            },
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "r"}]}},
            {"type": "result", "subtype": "success"},
        ]
        result = evaluate.parse_trace("\n".join(map(json.dumps, records)), "claude", "a")
        self.assertIs(result["read_observed"], True)
        self.assertIsNone(result["selected"])
        self.assertIsNone(result["loaded"])

    def test_negative_selection_observations_do_not_prove_absence(self):
        trace = {"complete": True, "contamination": [], "selected": "peer", "read_observed": None}
        observation = evaluate.activation_observation(trace, "target")
        self.assertEqual(observation["state"], "OTHER_SELECTED")
        self.assertFalse(observation["absence_proven"])
        trace["selected"] = None
        self.assertEqual(evaluate.activation_observation(trace, "target")["state"], "UNOBSERVED")
        trace["read_observed"] = True
        self.assertEqual(evaluate.activation_observation(trace, "target")["state"], "TARGET_READ")
        trace["complete"] = False
        self.assertEqual(evaluate.activation_observation(trace, "target")["state"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
