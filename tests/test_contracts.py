import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import rules as rule_runner
from skillkit.findings import Findings
from skillkit.rules import contracts, ids, run_rules
from skillkit.rules.context import Context

VALID = {
    "version": 1,
    "artifacts": {"request": {"external": True}, "change": {}, "report": {}},
    "skills": {
        "make": {"accepts": ["request"], "produces": ["change"], "effects": "writes"},
        "test": {"accepts": ["change"], "produces": ["report"]},
    },
    "workflows": {
        "build": {
            "owner": "make",
            "steps": [
                {"id": "make", "skill": "make"},
                {
                    "id": "test",
                    "skill": "test",
                    "after": ["make"],
                    "retry": {"to": "make", "limit": 2},
                },
            ],
        }
    },
}


class Plugin:
    def __init__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        for name in ("make", "test", "other"):
            skill = self.root / "plugins/kit/skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Skill {name}.\n---\nBody.\n"
            )

    def write(self, data):
        path = self.root / "plugins/kit/maintainer"
        path.mkdir(parents=True, exist_ok=True)
        (path / "composition.json").write_text(data if isinstance(data, str) else json.dumps(data))

    def errors(self):
        findings = Findings()
        ctx = Context(root=self.root, cfg={}, directory="plugins", target=None, findings=findings)
        contracts.check_contracts(ctx, sorted(self.root.glob("plugins/*/skills/*/SKILL.md")))
        return [e.message for e in findings.errors if e.rule == ids.COMPOSITION_CONTRACT]


def variant(**changes):
    data = copy.deepcopy(VALID)
    for dotted, value in changes.items():
        target = data
        *path, last = dotted.split("__")
        for key in path:
            target = target[int(key)] if isinstance(target, list) else target[key]
        if isinstance(target, list):
            target[int(last)] = value
        elif value is None:
            del target[last]
        else:
            target[last] = value
    return data


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.plugin = Plugin()
        self.addCleanup(self.plugin.dir.cleanup)

    def assert_error(self, data, text):
        self.plugin.write(data)
        errors = self.plugin.errors()
        self.assertTrue(any(text in e for e in errors), f"{text!r} not in {errors}")

    def test_a_valid_file_and_a_plugin_without_one_pass(self):
        self.assertEqual(self.plugin.errors(), [])
        self.plugin.write(VALID)
        self.assertEqual(self.plugin.errors(), [])

    def test_unreadable_or_wrong_version_files_are_errors(self):
        self.assert_error("{not json", "Cannot read")
        self.assert_error({"version": 2}, '"version": 1')
        self.assert_error(variant(extra=1), 'Unknown key "extra"')

    def test_skills_must_exist_and_artifacts_must_be_declared(self):
        self.assert_error(
            variant(skills__ghost={"accepts": []}), '"ghost" is not a skill in this plugin'
        )
        data = variant()
        data["skills"]["make"]["produces"] = ["undeclared"]
        self.assert_error(data, "not declared under artifacts")
        self.assert_error(
            variant(skills__make={"accepts": ["request"], "effects": "deletes"}),
            "effects must be one of",
        )

    def test_an_artifact_nobody_produces_must_be_marked_external(self):
        data = variant()
        data["artifacts"]["request"] = {}
        self.assert_error(data, "no skill produces it and it is not marked external")

    def test_a_skill_cannot_accept_and_produce_the_same_artifact(self):
        self.assert_error(
            variant(skills__test={"accepts": ["change"], "produces": ["change"]}),
            "both accepts and produces",
        )

    def test_workflow_steps_must_reference_real_skills_and_steps(self):
        self.assert_error(
            variant(
                workflows__build__steps__1={"id": "test", "skill": "other-skill", "after": ["make"]}
            ),
            "is not in this plugin",
        )
        self.assert_error(
            variant(
                workflows__build__steps__1={"id": "test", "skill": "test", "after": ["nowhere"]}
            ),
            "after must list ids",
        )
        self.assert_error(
            variant(workflows__build__steps__1={"id": "make", "skill": "test", "after": ["make"]}),
            "duplicate step id",
        )
        self.assert_error(variant(workflows__build__owner="ghost"), "owner must be")

    def test_a_cycle_must_be_a_retry_with_a_limit(self):
        data = variant()
        data["workflows"]["build"]["steps"][0]["after"] = ["test"]
        self.assert_error(data, "has a cycle")

    def test_retry_needs_a_bounded_limit_and_must_go_backwards(self):
        data = variant()
        data["workflows"]["build"]["steps"][1]["retry"] = {"to": "make", "limit": 50}
        self.assert_error(data, "limit must be a whole number from 1 to 10")
        data["workflows"]["build"]["steps"][1]["retry"] = {"to": "make"}
        self.assert_error(data, "limit must be a whole number")
        data["workflows"]["build"]["steps"][1]["retry"] = {"to": "nowhere", "limit": 1}
        self.assert_error(data, 'retry needs "to"')
        data = variant()
        data["workflows"]["build"]["steps"][0]["retry"] = {"to": "test", "limit": 1}
        self.assert_error(data, "go back to this step or one before it")

    def test_a_step_must_accept_something_its_predecessors_produce(self):
        data = variant()
        data["workflows"]["build"]["steps"].append(
            {"id": "again", "skill": "test", "after": ["test"]}
        )
        self.assert_error(data, "accepts ['change'], but its earlier steps produce ['report']")

    def test_a_step_that_accepts_an_external_artifact_is_satisfied_by_it(self):
        data = variant()
        data["workflows"]["build"]["steps"].append(
            {"id": "again", "skill": "make", "after": ["test"]}
        )
        self.plugin.write(data)
        self.assertEqual(self.plugin.errors(), [])

    def test_a_first_step_may_only_accept_external_artifacts(self):
        data = variant()
        data["workflows"]["build"]["steps"] = [{"id": "test", "skill": "test"}]
        self.assert_error(data, "which nothing earlier produces and is not external")

    def test_a_step_that_accepts_nothing_is_not_blocked(self):
        data = variant()
        data["skills"]["other"] = {}
        data["workflows"]["build"]["steps"].append(
            {"id": "note", "skill": "other", "after": ["test"]}
        )
        self.plugin.write(data)
        self.assertEqual(self.plugin.errors(), [])


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.plugin = Plugin()
        self.addCleanup(self.plugin.dir.cleanup)
        self.plugin.write(VALID)

    def advisories(self):
        findings = Findings()
        ctx = Context(
            root=self.plugin.root, cfg={}, directory="plugins", target=None, findings=findings
        )
        contracts.check_contracts(ctx, sorted(self.plugin.root.glob("plugins/*/skills/*/SKILL.md")))
        return [a.message for a in findings.advisories if a.rule == ids.COMPOSITION_COVERAGE]

    def write_cases(self, name, key, case_ids):
        folder = self.plugin.root / "plugins/kit/maintainer/evals"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(
            json.dumps({key: [{"id": i, "prompt": "p", "expected_output": "e"} for i in case_ids]})
        )

    def test_a_workflow_without_cases_lists_the_kinds_it_needs(self):
        (message,) = self.advisories()
        self.assertIn('Workflow "build"', message)
        for kind in ("end-to-end", "order", "handoff", "peer-missing", "retry-limit"):
            self.assertIn(kind, message)
        self.assertNotIn("runs", message.split("for: ")[1])

    def test_matching_ids_in_either_eval_file_cover_the_workflow(self):
        self.write_cases(
            "composition.json", "evals", ["build-end-to-end", "build-order", "build-handoff-test"]
        )
        self.write_cases(
            "suite.json", "cases", ["build-peer-missing-test", "build-retry-limit-test"]
        )
        self.assertEqual(self.advisories(), [])

    def test_only_the_missing_kinds_are_listed_and_other_workflows_do_not_count(self):
        self.write_cases(
            "composition.json", "evals", ["build-end-to-end", "other-order", "builds-order"]
        )
        (message,) = self.advisories()
        self.assertNotIn("end-to-end", message)
        self.assertIn("order", message)

    def test_numeric_ids_cannot_cover_a_workflow(self):
        self.write_cases("evals.json", "evals", [1, 2, 3])
        self.assertEqual(len(self.advisories()), 1)

    def test_coverage_is_not_reported_for_a_file_with_errors(self):
        self.plugin.write(variant(workflows__build__owner="ghost"))
        self.assertEqual(self.advisories(), [])

    def test_unreadable_eval_files_are_ignored(self):
        folder = self.plugin.root / "plugins/kit/maintainer/evals"
        folder.mkdir(parents=True)
        (folder / "broken.json").write_text("{nope")
        self.assertEqual(len(self.advisories()), 1)


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.plugin = Plugin()
        self.addCleanup(self.plugin.dir.cleanup)
        self.plugin.write(variant(workflows__build__owner="ghost"))

    def run_with(self, **settings):
        policy = self.plugin.root / "policy.json"
        policy.write_text(json.dumps({"extends": "default", **settings}))
        catalog = rule_runner.catalog
        with (
            patch.object(catalog, "load_catalogs", return_value=[]),
            patch.object(catalog, "collect_plugin_names", return_value={"kit"}),
            patch.object(catalog, "check_plugin"),
            patch.object(catalog, "check_catalog_inventory"),
        ):
            return run_rules(self.plugin.root, None, policy)

    def test_the_file_is_read_only_when_composition_checks_are_on(self):
        self.assertFalse(
            [e for e in self.run_with().findings.errors if e.rule == ids.COMPOSITION_CONTRACT]
        )
        result = self.run_with(**{"composition-checks": True})
        self.assertTrue([e for e in result.findings.errors if e.rule == ids.COMPOSITION_CONTRACT])


if __name__ == "__main__":
    unittest.main()
