"""Externally backed rules, tested hermetically: the programs are stub scripts on PATH."""

import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from fnmatch import fnmatchcase
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import output, policy
from skillkit.rules import ids, registry, run_rules

MARKDOWNLINT_STUB = """#!{python}
import json, os, sys
args = sys.argv[1:]
config = json.load(open(args[args.index('--config') + 1]))
target = config['outputFormatters'][0][1]['name']
with open(os.environ['STUB_LOG'], 'a') as log:
    log.write(json.dumps(args) + '\\n')
if os.environ.get('STUB_WRITE', '1') == '1':
    with open(target, 'w') as out:
        out.write(os.environ.get('STUB_REPORT', '[]'))
sys.exit(int(os.environ.get('STUB_EXIT', '0')))
"""

LYCHEE_STUB = """#!{python}
import os, sys
with open(os.environ['STUB_LOG'], 'a') as log:
    log.write(' '.join(sys.argv[1:]) + '\\n')
print(os.environ.get('STUB_REPORT', '{{"errors": 0}}'))
sys.exit(int(os.environ.get('STUB_EXIT', '0')))
"""


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve() / "repo"
        self.bin = Path(self.dir.name).resolve() / "bin"
        self.bin.mkdir()
        self.log = Path(self.dir.name).resolve() / "calls.log"
        manifest = {"name": "demo", "version": "1.0.0", "skills": "./skills/"}
        write(self.root / "plugins/demo/.codex-plugin/plugin.json", manifest)
        write(self.root / "plugins/demo/.claude-plugin/plugin.json", manifest)
        write(
            self.root / "plugins/demo/skills/one/SKILL.md",
            "---\nname: one\ndescription: Use when testing.\n---\nRead the file.\n",
        )
        write(self.root / "plugins/demo/skills/one/references/a.md", "# A\n")
        write(
            self.root / ".agents/plugins/marketplace.json",
            {"plugins": [{"name": "demo", "source": {"path": "./plugins/demo"}}]},
        )
        write(
            self.root / ".claude-plugin/marketplace.json",
            {"plugins": [{"name": "demo", "source": "./plugins/demo"}]},
        )
        self.git()
        self.env = {
            "PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
            "STUB_LOG": str(self.log),
        }

    def git(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)

    def stub(self, name, template):
        path = self.bin / name
        path.write_text(template.format(python=sys.executable))
        path.chmod(0o755)

    def run_rules(self, cli=None, config=None, **env):
        if config is not None:
            write(self.root / "policy.json", config)
        policy_path = self.root / "policy.json"
        with patch.dict(os.environ, {**self.env, **env}):
            return run_rules(self.root, None, policy_path if policy_path.is_file() else None, cli)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.is_file() else []


class RegistryTests(unittest.TestCase):
    def test_every_rule_that_needs_a_program_is_off_by_default_and_named(self):
        external_rules = [r for r in registry.all_rules() if r.requires]
        self.assertEqual({r.id for r in external_rules}, set())
        self.assertEqual({r.requires for r in external_rules}, set())
        self.assertTrue(all(r.severity == "off" and not r.setup for r in external_rules))

    def test_the_presets_hold_only_built_in_rules(self):
        needing = {r.id for r in registry.all_rules() if r.requires}
        for name in policy.PRESETS:
            rules = policy.load(policy.preset_path(name)).get("rules", {})
            self.assertFalse(
                needing & set(rules), f"preset {name} turns on a rule that needs a program"
            )
            for key in rules:
                self.assertFalse(
                    any(fnmatchcase(rule, key) for rule in needing),
                    f"{name}: pattern {key} would enable one",
                )

    def test_the_docs_table_names_the_program(self):
        text = (ACTION / "docs/rules.md").read_text()
        self.assertIn("| `external-links` | skill | off | — |", text)
        self.assertIn("| `markdownlint` | skill | warn | — |", text)


class DefaultRunTests(Fixture):
    def test_a_default_run_needs_no_program_and_never_looks_for_one(self):
        result = self.run_rules()
        self.assertEqual(result.findings.errors, [])
        self.assertEqual(result.passed, 1)
        self.assertEqual(self.calls(), [])

    def test_minimal_and_strict_presets_do_not_enable_them_either(self):
        for preset in ("minimal", "strict"):
            result = self.run_rules(
                config={
                    "extends": preset,
                    "require-maintainer-guides": False,
                    "composition-checks": False,
                }
            )
            self.assertFalse(
                [f for f in result.findings.errors if f.rule == ids.DEPENDENCY], preset
            )


class MissingProgramTests(Fixture):
    def test_an_enabled_managed_rule_with_missing_package_is_a_setup_problem(self):
        with patch("skillkit.rules.external.import_module", side_effect=ImportError("missing")):
            result = self.run_rules({"markdownlint": "warn", "agnix": "off"})
        [finding] = [f for f in result.findings.errors if f.rule == ids.DEPENDENCY]
        self.assertIn("pymarkdown package is unavailable", finding.message)
        self.assertEqual(result.as_dict()["passed"], 1)

    def test_a_setting_that_turns_it_off_for_every_file_does_not_need_the_program(self):
        config = {
            "rules": {"markdownlint": "warn", "agnix": "off"},
            "overrides": [{"files": ["plugins/**"], "rules": {"markdownlint": "off"}}],
        }
        self.assertEqual(
            [f for f in self.run_rules(config=config).findings.errors if f.rule == ids.DEPENDENCY],
            [],
        )

    def test_a_setting_for_part_of_the_files_needs_it(self):
        config = {
            "rules": {"agnix": "off"},
            "overrides": [
                {
                    "files": ["plugins/demo/skills/one/references/*"],
                    "rules": {"markdownlint": "warn"},
                }
            ],
        }
        with patch("skillkit.rules.external.import_module", side_effect=ImportError("missing")):
            self.assertEqual(
                len(
                    [
                        f
                        for f in self.run_rules(config=config).findings.errors
                        if f.rule == ids.DEPENDENCY
                    ]
                ),
                1,
            )


class MarkdownlintTests(Fixture):
    def test_managed_scan_reports_curated_rule_and_position_without_path_program(self):
        skill = self.root / "plugins/demo/skills/one/SKILL.md"
        skill.write_text("---\nname: one\ndescription: Use when testing.\n---\n# Heading\nText.\n")
        result = self.run_rules({"markdownlint": "warn"})
        found = [f for f in result.findings.warnings if f.rule == ids.MARKDOWNLINT]
        self.assertTrue(any(f.line == 5 and "MD022" in f.message for f in found), found)
        self.assertFalse(any(f.line < 5 for f in found), found)
        self.assertEqual(self.calls(), [])

    def test_path_override_limits_files_and_no_auto_fixes(self):
        skill = self.root / "plugins/demo/skills/one/SKILL.md"
        skill.write_text("---\nname: one\ndescription: Use when testing.\n---\n# Heading\nText.\n")
        before = skill.read_bytes()
        config = {
            "overrides": [
                {
                    "files": ["plugins/demo/skills/one/references/*"],
                    "rules": {"markdownlint": "warn"},
                }
            ]
        }
        result = self.run_rules(config=config)
        self.assertFalse(
            any(
                f.path.endswith("SKILL.md") and f.rule == ids.MARKDOWNLINT
                for f in result.findings.warnings
            )
        )
        self.assertEqual(skill.read_bytes(), before)

    def test_severity_suppression_and_sarif_position(self):
        skill = self.root / "plugins/demo/skills/one/SKILL.md"
        skill.write_text("---\nname: one\ndescription: Use when testing.\n---\n# Heading\nText.\n")
        failing = self.run_rules({"markdownlint": "error"})
        self.assertTrue(any(f.rule == ids.MARKDOWNLINT for f in failing.findings.errors))
        noted = self.run_rules({"markdownlint": "info"})
        self.assertTrue(any(f.rule == ids.MARKDOWNLINT for f in noted.findings.notes))
        warnings = self.run_rules({"markdownlint": "warn"}).as_dict()["warnings"]
        records = output.from_marketplace({"severity": "warn", **f} for f in warnings)
        sarif = output.sarif(records, self.root)
        self.assertEqual(
            sarif["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["region"][
                "startLine"
            ],
            5,
        )
        skill.write_text(
            skill.read_text() + "<!-- skill-quality-disable markdownlint -- generated -->\n"
        )
        self.assertFalse(
            [
                f
                for f in self.run_rules({"markdownlint": "warn"}).findings.warnings
                if f.rule == ids.MARKDOWNLINT
            ]
        )


class ExternalLinksTests(Fixture):
    def setUp(self):
        super().setUp()
        skill = self.root / "plugins/demo/skills/one/SKILL.md"
        skill.write_text(skill.read_text() + "[link](https://example.com/x)\n")

    def test_broken_and_unavailable_have_distinct_severity(self):
        with patch(
            "skillkit.online.check", return_value={"https://example.com/x": ("broken", "HTTP 404")}
        ):
            result = self.run_rules({"external-links": "error"})
        self.assertTrue(any(f.rule == ids.EXTERNAL_LINKS for f in result.findings.errors))
        with patch(
            "skillkit.online.check",
            return_value={"https://example.com/x": ("unavailable", "HTTP 429")},
        ):
            result = self.run_rules({"external-links": "error"})
        self.assertFalse(any(f.rule == ids.EXTERNAL_LINKS for f in result.findings.errors))
        self.assertTrue(
            any(f.rule == ids.EXTERNAL_LINKS_UNAVAILABLE for f in result.findings.warnings)
        )

    def test_incomplete_online_report_is_a_setup_error(self):
        with patch("skillkit.online.check", return_value={}):
            result = self.run_rules({"external-links": "warn"})
        self.assertTrue(any(f.rule == ids.DEPENDENCY for f in result.findings.errors))


class CliTests(Fixture):
    def run_cli(self, *args):
        env = {**os.environ, **self.env, "PYTHONPATH": str(ACTION)}
        env.pop("MARKETPLACE_ROOT", None)
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                str(self.root),
                "check",
                "--skip-prose",
                *args,
            ],
            cwd=ACTION,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_managed_markdown_rule_respects_warning_and_error_severity(self):
        skill = self.root / "plugins/demo/skills/one/SKILL.md"
        skill.write_text("---\nname: one\ndescription: Use when testing.\n---\n# Heading\nText.\n")
        warn = self.run_cli("--rule", "markdownlint=warn")
        error = self.run_cli("--rule", "markdownlint=error")
        self.assertEqual(warn.returncode, 0, warn.stdout + warn.stderr)
        self.assertIn("MD022", warn.stdout)
        self.assertEqual(error.returncode, 1, error.stdout + error.stderr)

    def test_removed_lychee_flag_is_rejected(self):
        run = self.run_cli("--lychee", "/fake/lychee")
        self.assertEqual(run.returncode, 2)


class AgnixTests(Fixture):
    def setUp(self):
        super().setUp()
        self.stub("agnix", LYCHEE_STUB)
        fake = types.SimpleNamespace(
            binary_path=lambda: self.bin / "agnix",
            run=lambda args, **kwargs: subprocess.CompletedProcess(
                args, int(os.environ.get("STUB_EXIT", "0")), os.environ.get("STUB_REPORT", "{}"), ""
            ),
        )
        patcher = patch.dict(sys.modules, {"agnix": fake})
        patcher.start()
        self.addCleanup(patcher.stop)
        distribution = types.SimpleNamespace(
            files=[Path("agnix")], locate_file=lambda entry: self.bin / entry
        )
        patcher = patch("skillkit.rules.external.metadata.distribution", return_value=distribution)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_adapts_diagnostics_and_keeps_upstream_identity(self):
        report = json.dumps(
            {
                "files_checked": 1,
                "diagnostics": [
                    {
                        "file": "plugins/demo/skills/one/SKILL.md",
                        "rule": "AS-004",
                        "message": "Invalid name",
                        "level": "error",
                        "line": 2,
                        "column": 3,
                    }
                ],
            }
        )
        result = self.run_rules({"agnix": "warn"}, STUB_REPORT=report, STUB_EXIT="1")
        self.assertTrue(any("--max-files 20000" in call for call in self.calls()))
        found = [f for f in result.findings.warnings if f.rule == ids.AGNIX]
        self.assertEqual(len(found), 1)
        self.assertIn("AS-004 (error)", found[0].message)
        self.assertEqual((found[0].line, found[0].column), (2, 3))

    def test_invalid_report_and_unchecked_files_are_not_passes(self):
        for report in (
            "{}",
            '{"files_checked": 0, "diagnostics": []}',
            '{"files_checked": 1, "diagnostics": [{"file": "/outside", "rule": "R", "message": "x", "level": "error"}]}',
        ):
            result = self.run_rules({"agnix": "warn"}, STUB_REPORT=report, STUB_EXIT="0")
            self.assertTrue(any(f.rule == ids.DEPENDENCY for f in result.findings.errors))

    def test_empty_report_is_a_setup_failure_with_diagnostic(self):
        result = self.run_rules({"agnix": "warn"}, STUB_REPORT="", STUB_EXIT="1")
        errors = [f for f in result.findings.errors if f.rule == ids.DEPENDENCY]
        self.assertTrue(any("empty report (exit 1)" in f.message for f in errors), errors)


if __name__ == "__main__":
    unittest.main()
