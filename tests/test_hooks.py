import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from skillkit import hooks, spec


class HookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.plugin = self.root / "plugins/demo"
        (self.plugin / "hooks").mkdir(parents=True)
        (self.plugin / ".codex-plugin").mkdir()
        (self.plugin / ".claude-plugin").mkdir()
        self.default = self.plugin / "hooks/hooks.json"
        self.default.write_text(
            json.dumps(
                {
                    "hooks": {
                        "SessionStart": [{"hooks": [{"type": "command", "command": "echo hi"}]}]
                    }
                }
            )
        )

    def test_default_and_explicit_codex_replaces_default(self):
        self.assertEqual(hooks.lint(self.root, "codex")["checked"], 1)
        (self.plugin / ".codex-plugin/plugin.json").write_text(
            json.dumps({"hooks": "./hooks/alternate.json"})
        )
        (self.plugin / "hooks/alternate.json").write_text(
            json.dumps(
                {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo ok"}]}]}}
            )
        )
        report = hooks.lint(self.root, "codex")
        self.assertEqual(report["checked"], 1)
        self.assertTrue(report["inventory"][0]["sources"][0].endswith("alternate.json"))
        self.assertEqual(report["registration"], "NOT_VERIFIED")

    def test_claude_additional_config_and_invalid_manifest(self):
        (self.plugin / ".claude-plugin/plugin.json").write_text(
            json.dumps({"hooks": "./hooks/extra.json"})
        )
        (self.plugin / "hooks/extra.json").write_text(self.default.read_text())
        self.assertEqual(hooks.lint(self.root, "claude")["checked"], 2)
        (self.plugin / ".claude-plugin/plugin.json").write_text("[]")
        self.assertEqual(hooks.lint(self.root, "claude")["findings"][0]["severity"], "error")

    def test_codex_skipped_handler_is_unverified(self):
        self.default.write_text(
            json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "prompt", "prompt": "check"}]}]}})
        )
        self.assertIn("skipped", hooks.lint(self.root, "codex")["findings"][0]["message"])

    def test_claude_inline_event_map_is_supported(self):
        config = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo ok"}]}]}}
        (self.plugin / ".claude-plugin/plugin.json").write_text(
            json.dumps({"hooks": config["hooks"]})
        )
        result = hooks.lint(self.root, "claude")
        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["findings"], [])

    def test_trusted_fixture_success_failure_timeout(self):
        command = [
            sys.executable,
            "-c",
            'import json,sys; d=json.load(sys.stdin); print(d["event"])',
        ]
        fixture = {
            "input": {"event": "SessionStart"},
            "expect": {"exit_code": 0, "stdout_contains": "SessionStart"},
        }
        self.assertTrue(hooks.evaluate_fixture(command, fixture)["passed"])
        fixture["expect"]["stdout_contains"] = "Stop"
        self.assertFalse(hooks.evaluate_fixture(command, fixture)["passed"])
        result = hooks.evaluate_fixture(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            {"input": {}, "expect": {"timeout": True}},
            0.1,
        )
        self.assertTrue(result["passed"])
        self.assertEqual(result["registration"], "NOT_VERIFIED")

    def test_bad_assertions_and_escaping_source(self):
        with self.assertRaises(ValueError):
            hooks.evaluate_fixture([sys.executable], {"input": {}, "expect": {"unknown": True}})
        (self.plugin / ".codex-plugin/plugin.json").write_text(
            json.dumps({"hooks": "./../outside.json"})
        )
        self.assertEqual(hooks.lint(self.root, "codex")["findings"][0]["severity"], "error")

    def test_skill_hooks_are_parsed_and_codex_scope_is_unverified(self):
        skill = self.plugin / "skills/demo/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            "---\nname: demo\ndescription: Demo\nhooks:\n  PreToolUse:\n    - matcher: Bash\n      hooks:\n        - type: command\n          command: echo ok\n---\nText.\n"
        )
        claude = hooks.lint(self.root, "claude")
        self.assertEqual(claude["checked"], 2)
        self.assertEqual(claude["findings"], [])
        codex = hooks.lint(self.root, "codex")
        self.assertTrue(any("skill-frontmatter" in x["message"] for x in codex["findings"]))
        skill.write_text(skill.read_text().replace("matcher: Bash", "matcher: [invalid"))
        self.assertTrue(
            any(x["severity"] == "error" for x in hooks.lint(self.root, "claude")["findings"])
        )

    def test_unknown_event_is_unverified(self):
        self.default.write_text(
            json.dumps(
                {"hooks": {"FutureEvent": [{"hooks": [{"type": "command", "command": "true"}]}]}}
            )
        )
        self.assertTrue(
            any(
                "documentation snapshot" in x["message"]
                for x in hooks.lint(self.root, "codex")["findings"]
            )
        )

    def test_project_skill_frontmatter_is_inspected_and_duplicates_rejected(self):
        skill = self.root / ".claude/skills/guard/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            "---\nname: guard\ndescription: Test\nhooks:\n  Stop:\n    - hooks:\n        - type: command\n          command: echo ok\n---\n"
        )
        self.assertTrue(
            any(
                i["plugin"] == ".claude/skills"
                for i in hooks.lint(self.root, "claude")["inventory"]
            )
        )
        skill.write_text(skill.read_text().replace("name: guard", "name: guard\nname: again"))
        self.assertTrue(
            any("duplicate" in f["message"] for f in hooks.lint(self.root, "claude")["findings"])
        )

    def test_skill_hook_frontmatter_rejects_python_object_tags(self):
        marker = self.root / "executed"
        skill = self.root / ".claude/skills/guard/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            f'---\nname: guard\ndescription: Test\nhooks: !!python/object/apply:os.system ["touch {marker}"]\n---\n'
        )
        findings = hooks.lint(self.root, "claude")["findings"]
        self.assertTrue(any(item["severity"] == "error" for item in findings))
        self.assertFalse(marker.exists())

    def test_runtime_specific_skipped_and_incomplete_handlers(self):
        self.default.write_text(
            json.dumps(
                {"hooks": {"SessionStart": [{"hooks": [{"type": "prompt", "prompt": "check"}]}]}}
            )
        )
        self.assertTrue(
            any("unsupported" in x["message"] for x in hooks.lint(self.root, "claude")["findings"])
        )
        self.default.write_text(
            json.dumps({"hooks": {"Stop": [{"matcher": "Bash", "hooks": [{"type": "http"}]}]}})
        )
        self.assertTrue(
            any("ignored" in x["message"] for x in hooks.lint(self.root, "codex")["findings"])
        )
        self.assertTrue(
            any("nonempty url" in x["message"] for x in hooks.lint(self.root, "claude")["findings"])
        )

    def test_version_specific_event_and_failure_policy(self):
        self.default.write_text(
            json.dumps(
                {
                    "hooks": {
                        "PreSkillShellCommand": [
                            {
                                "hooks": [
                                    {"type": "command", "command": "true", "onFailure": "block"}
                                ]
                            }
                        ]
                    }
                }
            )
        )
        old = hooks.lint(self.root, "claude", "2.1.197")["findings"]
        self.assertTrue(any("2.1.332" in f["message"] and f["severity"] == "error" for f in old))
        self.assertTrue(any("2.1.295" in f["message"] and f["severity"] == "error" for f in old))
        self.assertEqual(hooks.lint(self.root, "claude", "2.1.332")["findings"], [])
        self.assertTrue(
            any(f["severity"] == "unverified" for f in hooks.lint(self.root, "claude")["findings"])
        )
        with self.assertRaises(ValueError):
            hooks.lint(self.root, "claude", "latest")

    def test_portable_and_claude_skill_validation(self):
        skill = self.plugin / "skills/demo"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: demo\ndescription: Use when testing.\nhooks:\n  PreToolUse:\n    - matcher: Bash\n      hooks:\n        - type: command\n          command: echo ok\nlicense: MIT\n---\nBody.\n"
        )
        self.assertTrue(spec.validate(skill))
        self.assertEqual(spec.validate(skill, claude_hooks=True), [])
        (skill / "SKILL.md").write_text(
            (skill / "SKILL.md").read_text().replace("matcher: Bash", "matcher: [bad")
        )
        self.assertTrue(spec.validate(skill, claude_hooks=True))

    def test_check_cli_runtime_profile_and_version_gates(self):
        skill = self.plugin / "skills/demo"
        skill.mkdir(parents=True)
        entry = skill / "SKILL.md"
        entry.write_text(
            "---\nname: demo\ndescription: Use when testing.\nhooks:\n  PreToolUse:\n    - matcher: Bash\n      hooks:\n        - type: command\n          command: echo ok\n---\nBody.\n"
        )
        manifest = {"name": "demo", "version": "1.0.0", "skills": "./skills/"}
        for runtime in ("codex", "claude"):
            (self.plugin / f".{runtime}-plugin/plugin.json").write_text(json.dumps(manifest))
        for catalog, source in [
            (".agents/plugins/marketplace.json", {"path": "./plugins/demo"}),
            (".claude-plugin/marketplace.json", "./plugins/demo"),
        ]:
            path = self.root / catalog
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"plugins": [{"name": "demo", "source": source}]}))
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "."], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.test",
                "commit",
                "-qm",
                "fixture",
            ],
            check=True,
        )
        command = [
            sys.executable,
            "-m",
            "skillkit",
            "--root",
            str(self.root),
            "check",
            "--target",
            "plugins/demo/skills/demo",
            "--scope",
            "target",
            "--rule",
            "agnix=off",
            "--rule",
            "markdownlint=off",
            "--rule",
            "skill-namespace=off",
            "--format",
            "json",
        ]
        portable = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(portable.returncode, 1, portable.stderr)
        claude = subprocess.run(
            [*command, "--runtime", "claude", "--runtime-version", "2.1.197"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(claude.returncode, 0, claude.stdout + claude.stderr)
        entry.write_text(entry.read_text().replace("PreToolUse", "PreSkillShellCommand"))
        unsupported = subprocess.run(
            [*command, "--runtime", "claude", "--runtime-version", "2.1.197"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(unsupported.returncode, 1, unsupported.stdout + unsupported.stderr)
        self.assertIn("2.1.332", unsupported.stdout)

    def test_target_scope_ignores_invalid_other_skill(self):
        skills = self.plugin / "skills"
        for name in ("selected", "other"):
            (skills / name).mkdir(parents=True)
        (skills / "selected/SKILL.md").write_text("---\nname: selected\ndescription: Test\n---\n")
        (skills / "other/SKILL.md").write_text("---\nname: other\nhooks: [broken\n---\n")
        self.assertTrue(
            any(f["severity"] == "error" for f in hooks.lint(self.root, "claude")["findings"])
        )
        self.assertEqual(
            hooks.lint(self.root, "claude", target="plugins/demo/skills/selected")["findings"], []
        )
