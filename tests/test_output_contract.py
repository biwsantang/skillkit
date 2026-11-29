"""Output declarations are optional, bounded and never execute scripts."""

import json
import tempfile
import unittest
from pathlib import Path

from skillkit.rules import build_resolver, output_contract
from skillkit.rules.context import Context


class OutputContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.skill = self.root / "plugins/kit/skills/demo"
        (self.skill / "maintainer").mkdir(parents=True)
        (self.skill / "scripts").mkdir()
        (self.skill / "SKILL.md").write_text("---\nname: demo\ndescription: demo\n---\n")
        (self.skill / "scripts/render.py").write_text('raise Exception("must not execute")\n')
        self.path = self.skill / output_contract.FILE
        self.contract = {
            "version": 1,
            "default": "report",
            "targets": {
                "report": {
                    "destination": "file",
                    "format": "markdown",
                    "renderer": "scripts/render.py",
                }
            },
        }

    def run_check(self, target=None, enabled=True):
        ctx = Context(self.root, {}, "plugins", target)
        ctx.findings.resolver = build_resolver({}, {"output-contract": "error"} if enabled else {})
        output_contract.check(ctx, [self.skill / "SKILL.md"])
        return ctx.findings.errors

    def test_optional_valid_disabled_and_target_scope(self):
        self.assertEqual(self.run_check(), [])
        self.path.write_text(json.dumps(self.contract))
        self.assertEqual(self.run_check(), [])
        self.path.write_text("{invalid")
        self.assertEqual(self.run_check(enabled=False), [])
        self.assertEqual(self.run_check("plugins/other"), [])
        self.assertEqual(len(self.run_check()), 1)

    def test_bad_resource_unknown_parent_and_cycle(self):
        self.contract["targets"]["report"]["renderer"] = "../outside"
        self.contract["targets"]["report"]["derived_from"] = "absent"
        self.path.write_text(json.dumps(self.contract))
        errors = self.run_check()
        self.assertTrue(any("unsafe renderer" in e.message for e in errors))
        self.assertTrue(any("unknown derived_from" in e.message for e in errors))
        self.contract["targets"]["report"]["renderer"] = "scripts/render.py"
        self.contract["targets"]["report"]["derived_from"] = "report"
        self.path.write_text(json.dumps(self.contract))
        self.assertTrue(any("cycle" in e.message for e in self.run_check()))

    def test_rejects_duplicate_keys_and_outside_symlink(self):
        self.path.write_text('{"version":1,"version":1,"default":"x","targets":{}}')
        self.assertIn("duplicate key", self.run_check()[0].message)
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "render.py"
            external.write_text("pass")
            (self.skill / "scripts/link.py").symlink_to(external)
            self.contract["targets"]["report"]["renderer"] = "scripts/link.py"
            self.path.write_text(json.dumps(self.contract))
            self.assertIn("outside runtime", self.run_check()[0].message)

    def test_separate_contract_is_checked_against_runtime_resources(self):
        path = self.root / "authoring/specs/kit/demo.output.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(self.contract))
        ctx = Context(
            self.root,
            {},
            "plugins",
            None,
            layout="separate",
            folders={
                "docs": "authoring/docs",
                "specs": "authoring/specs",
                "evals": "authoring/evals",
                "results": "authoring/results",
                "tests": "authoring/tests",
            },
        )
        ctx.findings.resolver = build_resolver({}, {"output-contract": "error"})
        output_contract.check(ctx, [self.skill / "SKILL.md"])
        self.assertEqual(ctx.findings.errors, [])
        path.write_text("{invalid")
        output_contract.check(ctx, [self.skill / "SKILL.md"])
        self.assertTrue(
            any("Cannot read output contract" in e.message for e in ctx.findings.errors)
        )

    def test_null_parent_is_not_a_declared_target(self):
        self.contract["targets"]["report"]["derived_from"] = None
        self.path.write_text(json.dumps(self.contract))
        self.assertIn("unknown derived_from", self.run_check()[0].message)
