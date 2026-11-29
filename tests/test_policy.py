"""Unit tests for policy composition and repository-agnostic CLI configuration."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import core, policy


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))
    return path


class PolicyLoadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", str(self.tmp)]))

    def test_default_preset_is_inherited_and_arrays_merge_in_order(self):
        child = write(
            self.tmp / "p.json",
            {
                "extends": "default",
                "enforce-action-names": True,
                "skill-action-prefixes": ["adapt", "apply"],
            },
        )
        resolved = policy.load(child)
        base = json.loads((ACTION / "src/skillkit/data/presets/default.json").read_text())
        self.assertIs(resolved["enforce-action-names"], True)
        self.assertEqual(
            resolved["skill-action-prefixes"][: len(base["skill-action-prefixes"])],
            base["skill-action-prefixes"],
        )
        self.assertEqual(resolved["skill-action-prefixes"].count("apply"), 1)
        self.assertIn("adapt", resolved["skill-action-prefixes"])
        self.assertNotIn("extends", resolved)

    def test_relative_parent_and_list_extends_apply_in_order(self):
        write(
            self.tmp / "a.json", {"plugin-namespace-prefix": "one-", "retired-skill-ids": ["old-a"]}
        )
        write(
            self.tmp / "b.json", {"plugin-namespace-prefix": "two-", "retired-skill-ids": ["old-b"]}
        )
        child = write(
            self.tmp / "c.json", {"extends": ["a.json", "b.json"], "retired-skill-ids": ["old-c"]}
        )
        resolved = policy.load(child)
        self.assertEqual(resolved["plugin-namespace-prefix"], "two-")
        self.assertEqual(resolved["retired-skill-ids"], ["old-a", "old-b", "old-c"])

    def test_cycle_escape_and_unknown_keys_fail_closed(self):
        write(self.tmp / "a.json", {"extends": "b.json"})
        write(self.tmp / "b.json", {"extends": "a.json"})
        with self.assertRaisesRegex(policy.PolicyError, "cycle"):
            policy.load(self.tmp / "a.json")
        for bad in (
            {"extends": "../outside.json"},
            {"extends": "/etc/passwd"},
            {"extra-validators": ["../x.sh"]},
            {"surprise": True},
        ):
            with self.subTest(bad=bad), self.assertRaises(policy.PolicyError):
                policy.load(write(self.tmp / "bad.json", bad))

    def test_schema_properties_match_loader_keys(self):
        schema = json.loads((ACTION / "src/skillkit/data/schemas/policy.schema.json").read_text())
        self.assertEqual(set(schema["properties"]), policy.KEYS | policy.META)
        self.assertFalse(schema["additionalProperties"])

    def test_load_resolves_extends_into_a_complete_policy(self):
        child = write(self.tmp / "p.json", {"extends": "default", "validate-python-hooks": True})
        resolved = policy.load(child)
        self.assertIs(resolved["validate-python-hooks"], True)
        self.assertIn("require-maintainer-guides", resolved)


class CoreConfigurationTests(unittest.TestCase):
    def test_skillkit_identity_and_nested_lint_coexist(self):
        config = write(
            self.tmp / ".skillkit.json",
            {"developer-name": "Example", "lint": {"rules": {"size": "off"}}},
        )
        self.assertEqual(policy.discover(self.tmp), config)
        self.assertEqual(policy.load(config)["rules"]["size"], "off")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", str(self.tmp)]))

    def test_only_project_config_is_discovered(self):
        write(self.tmp / ".marketplace-validation.json", {"rules": {"size": "off"}})
        self.assertIsNone(policy.discover(self.tmp))
        current = write(self.tmp / ".skillkit.json", {"lint": {}, "prose": {"styles": ["Skill"]}})
        self.assertEqual(policy.discover(self.tmp), current)
        self.assertEqual(policy.load(current), {})

    def test_prose_only_project_inherits_default_lint(self):
        current = write(self.tmp / ".skillkit.json", {"prose": {"styles": ["Skill"]}})
        self.assertEqual(policy.load(current), policy.load(policy.preset_path("default")))

    def test_policy_file_prefers_env_then_conventional_file_then_none(self):
        with patch.object(core, "ROOT", self.tmp), patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MARKETPLACE_VALIDATION_POLICY", None)
            self.assertIsNone(core.policy_file())
            conventional = write(self.tmp / ".skillkit.json", {})
            self.assertEqual(core.policy_file(), conventional)
            os.environ["MARKETPLACE_VALIDATION_POLICY"] = "/explicit.json"
            self.assertEqual(core.policy_file(), Path("/explicit.json"))

    def test_extra_validators_fail_specification_and_missing_ones_are_reported(self):
        write(self.tmp / "bundles/x/tools/ok.py", "raise SystemExit(0)\n")
        write(self.tmp / "bundles/x/tools/bad.py", "raise SystemExit(3)\n")
        write(
            self.tmp / ".skillkit.json",
            {
                "lint": {
                    "extends": "default",
                    "extra-validators": [
                        "bundles/x/tools/ok.py",
                        "bundles/x/tools/bad.py",
                        "bundles/x/tools/missing.py",
                        "bundles/x/tools/note.txt",
                    ],
                }
            },
        )
        write(self.tmp / "bundles/x/tools/note.txt", "x")
        spec = {"status": "PASS", "findings": []}
        with patch.object(core, "ROOT", self.tmp), patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MARKETPLACE_VALIDATION_POLICY", None)
            core.run_extra_validators(spec)
        self.assertEqual(spec["status"], "ERROR")
        self.assertEqual(len(spec["findings"]), 3)
        self.assertTrue(any("bad.py" in f and "failed" in f for f in spec["findings"]))
        self.assertTrue(any("missing.py" in f for f in spec["findings"]))

    def marketplace(self, name="market", files=None):
        """A tiny valid git-tracked marketplace; `files` adds or replaces files."""
        root = self.tmp / name
        manifest = {"name": "demo", "version": "1.0.0", "skills": "./skills/"}
        write(root / "plugins/demo/.codex-plugin/plugin.json", manifest)
        write(root / "plugins/demo/.claude-plugin/plugin.json", manifest)
        write(
            root / "plugins/demo/skills/one/SKILL.md",
            "---\nname: one\ndescription: Use when testing.\n---\nRead the file.\n",
        )
        write(
            root / ".agents/plugins/marketplace.json",
            {"plugins": [{"name": "demo", "source": {"path": "./plugins/demo"}}]},
        )
        write(
            root / ".claude-plugin/marketplace.json",
            {"plugins": [{"name": "demo", "source": "./plugins/demo"}]},
        )
        for path, data in (files or {}).items():
            write(root / path, data)
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        return root

    def run_cli(self, root, *args):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MARKETPLACE_ROOT", "MARKETPLACE_VALIDATION_POLICY")
        }
        return subprocess.run(
            [sys.executable, "-m", "skillkit", "--root", str(root), "check", "--skip-prose", *args],
            cwd=ACTION,
            env={**env, "PYTHONPATH": str(ACTION)},
            capture_output=True,
            text=True,
        )

    def test_exit_code_0_clean_1_findings_2_setup_and_configuration_problems(self):
        clean = self.run_cli(self.marketplace("clean"))
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        finding = self.run_cli(
            self.marketplace(
                "finding",
                {"plugins/demo/skills/two/SKILL.md": "---\nname: wrong\ndescription: d\n---\n"},
            )
        )
        self.assertEqual(finding.returncode, 1, finding.stdout)
        bad_policy = self.run_cli(self.marketplace("badpolicy", {".skillkit.json": "{not json"}))
        self.assertEqual(bad_policy.returncode, 2, bad_policy.stdout)
        self.assertIn("policy", bad_policy.stdout)
        unknown_in_policy = self.run_cli(
            self.marketplace("unknown", {".skillkit.json": {"lint": {"rules": {"nope": "off"}}}})
        )
        self.assertEqual(unknown_in_policy.returncode, 2, unknown_in_policy.stdout)
        unknown_rule = self.run_cli(self.marketplace("flag"), "--rule", "no-such-rule=off")
        self.assertEqual(unknown_rule.returncode, 2, unknown_rule.stdout)

    def test_a_scope_violation_in_the_policy_is_a_configuration_error(self):
        data = {
            "overrides": [
                {"files": ["plugins/demo/skills/one/**"], "rules": {"manifest-name": "warn"}}
            ]
        }
        run = self.run_cli(self.marketplace("scope", {".skillkit.json": {"lint": data}}))
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("plugin-scope rule", run.stdout)

    def test_cli_runs_against_an_arbitrary_root_without_this_repository_layout(self):
        env = {k: v for k, v in os.environ.items() if k != "MARKETPLACE_ROOT"}
        write(
            self.tmp / "plugins/demo/skills/one/SKILL.md", "---\nname: one\ndescription: d\n---\n"
        )
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                str(self.tmp),
                "check",
                "--skip-spec",
                "--format",
                "json",
            ],
            cwd=ACTION,
            env={**env, "PYTHONPATH": str(ACTION)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["scope"], "marketplace")


if __name__ == "__main__":
    unittest.main()
