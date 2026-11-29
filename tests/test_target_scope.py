"""Target scope reports global context without hiding target or setup failures."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skillkit import marketplace
from skillkit.rules import boundaries
from skillkit.rules.context import Context


class TargetScopeTests(unittest.TestCase):
    def test_target_separates_context_and_keeps_target_and_setup(self):
        result = {
            "errors": [
                {"rule": "duplicate-skill", "path": "shared-name", "message": "duplicate"},
                {
                    "rule": "runtime-boundary",
                    "path": "plugins/other/skills/x/SKILL.md",
                    "message": "external",
                },
                {
                    "rule": "runtime-boundary",
                    "path": "plugins/kit/skills/x/SKILL.md",
                    "message": "external",
                },
                {"rule": "policy", "path": "policy.json", "message": "bad policy"},
            ],
            "warnings": [],
            "advisories": [],
            "notes": [],
        }
        context = marketplace._target_results(result, "plugins/kit")
        self.assertEqual({f["rule"] for f in result["errors"]}, {"runtime-boundary", "policy"})
        self.assertEqual(
            {f["path"] for f in context}, {"shared-name", "plugins/other/skills/x/SKILL.md"}
        )

    def test_cli_keeps_marketplace_failures_as_visible_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for plugin in ("one", "two"):
                base = root / "plugins" / plugin
                (base / "skills/shared").mkdir(parents=True)
                (base / "skills/shared/SKILL.md").write_text(
                    "---\nname: shared\ndescription: Use when testing.\n---\nTest.\n"
                )
                for client in (".agents", ".claude-plugin"):
                    directory = base / (
                        ".codex-plugin" if client == ".agents" else ".claude-plugin"
                    )
                    directory.mkdir()
                    (directory / "plugin.json").write_text(
                        json.dumps({"name": plugin, "version": "1.0.0", "skills": "./skills/"})
                    )
            for file, entries in [
                (
                    ".agents/plugins/marketplace.json",
                    [{"name": n, "source": {"path": "./plugins/" + n}} for n in ("one", "two")],
                ),
                (
                    ".claude-plugin/marketplace.json",
                    [{"name": n, "source": "./plugins/" + n} for n in ("one", "two")],
                ),
            ]:
                path = root / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"plugins": entries}))
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    "fixture",
                ],
                check=True,
            )
            cmd = [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                str(root),
                "check",
                "--target",
                "plugins/one",
                "--format",
                "json",
            ]
            env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
            full = subprocess.run(cmd, capture_output=True, text=True, env=env)
            self.assertEqual(full.returncode, 1, full.stderr)
            focused = subprocess.run(
                [*cmd, "--scope", "target"], capture_output=True, text=True, env=env
            )
            self.assertEqual(focused.returncode, 0, focused.stderr)
            report = json.loads(focused.stdout)
            spec = next(x for x in report["checks"] if x["name"] == "specification")
            self.assertEqual(spec["status"], "PASS")
            self.assertEqual(spec["coverage"]["marketplace_consistency"], "CONTEXT_ONLY")
            self.assertTrue(
                any(x["rule"] == "duplicate-skill" for x in spec["marketplace_context"])
            )

    def test_boundary_ignores_code_examples_but_reports_real_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "plugins/kit/skills/x/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                "Example `[[x]] ([x](../example.md))`\n```md\n[x](../example.md)\n```\n"
            )
            ctx = Context(root, {}, "plugins", None)
            boundaries.check_runtime_boundaries(ctx, [skill])
            self.assertEqual(ctx.findings.errors, [])
            skill.write_text(skill.read_text() + "[guide](../guide.md)\n")
            boundaries.check_runtime_boundaries(ctx, [skill])
            self.assertEqual([f.rule for f in ctx.findings.errors], ["runtime-boundary"])

    def test_opt_in_plugin_references_cannot_escape_plugin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "plugins/kit/skills/x/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("[shared](../../references/guide.md)\n")
            ctx = Context(root, {"allow-plugin-references": True}, "plugins", None)
            boundaries.check_runtime_boundaries(ctx, [skill])
            self.assertEqual(ctx.findings.errors, [])
            skill.write_text("[outside](../../../../private.md)\n")
            boundaries.check_runtime_boundaries(ctx, [skill])
            self.assertEqual([f.rule for f in ctx.findings.errors], ["runtime-boundary"])


if __name__ == "__main__":
    unittest.main()
