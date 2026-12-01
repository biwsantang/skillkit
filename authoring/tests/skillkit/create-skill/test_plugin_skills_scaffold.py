#!/usr/bin/env python3
"""Focused regression tests for Skillkit's repository scaffold."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCAFFOLD = (
    Path(__file__).resolve().parents[4]
    / "plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py"
)


class ScaffoldTest(unittest.TestCase):
    def test_identity_and_lint_configuration_can_share_one_file(self) -> None:
        import importlib.util

        self.write_config(
            {
                "developer-name": "Acme Corp",
                "lint": {"rules": {"size": "off"}},
                "prose": {"styles": ["Skill"]},
            }
        )
        spec = importlib.util.spec_from_file_location("scaffold_config_test", SCAFFOLD)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.load_config(self.root)["developer-name"], "Acme Corp")

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "acme-marketplace"
        (self.root / "plugins" / "acme-agents" / "assets").mkdir(parents=True)
        (self.root / "README.md").write_text("test fixture\n", encoding="utf-8")
        (self.root / "plugins" / "acme-agents" / "assets" / "acme-plugin-logo.svg").write_text(
            "<svg/>\n", encoding="utf-8"
        )
        self.write_config(
            {
                "repository-name": "acme-marketplace",
                "developer-name": "Acme Corp",
                "repository-url": "https://github.com/acme/marketplace",
                "license": "MIT",
                "keywords": ["acme"],
                "brand-color": "#EC1E35",
                "logo": "plugins/acme-agents/assets/acme-plugin-logo.svg",
            }
        )

    def write_config(self, config: dict | None) -> None:
        path = self.root / ".skillkit.json"
        if config is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps(config), encoding="utf-8")

    def run_scaffold(self, *args: str, succeeds: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(SCAFFOLD), *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def create_plugin_and_skill(self) -> Path:
        self.run_scaffold(
            "plugin",
            "sample-kit",
            "--description",
            "Review sample workflows.",
            "--default-prompt",
            "Review this sample workflow and report findings.",
            "--capability",
            "Read",
        )
        self.run_scaffold(
            "skill",
            "sample-kit",
            "review-sample",
            "--description",
            "Review a sample: report findings.",
        )
        return self.root / "plugins" / "sample-kit"

    def test_typed_skill_preview_and_existing_skill_are_safe(self) -> None:
        plugin = self.create_plugin_and_skill()
        dry = self.run_scaffold(
            "skill",
            "sample-kit",
            "spacing",
            "--description",
            "Review spacing.",
            "--type",
            "workflow",
            "--knowledge",
            "--dry-run",
        )
        self.assertIn("domain-guide.md", dry.stdout)
        target = plugin / "skills" / "spacing"
        self.assertFalse(target.exists())
        self.run_scaffold(
            "skill",
            "sample-kit",
            "spacing",
            "--description",
            "Review spacing.",
            "--type",
            "workflow",
            "--knowledge",
        )
        body = (target / "SKILL.md").read_text()
        self.assertIn("references/domain-guide.md", body)
        self.assertIn("decisions", body)
        self.assertIn("TODO(skillkit)", (target / "references/domain-guide.md").read_text())
        self.run_scaffold("check-skill", "sample-kit/spacing", "--ready", succeeds=False)
        for path in [target / "SKILL.md", target / "references/domain-guide.md"]:
            path.write_text(path.read_text().replace("TODO(skillkit)", "Draft:"))
        self.run_scaffold("check-skill", "sample-kit/spacing", "--ready")
        body = (target / "SKILL.md").read_text()
        self.run_scaffold(
            "skill", "sample-kit", "spacing", "--description", "Overwrite.", succeeds=False
        )
        self.assertEqual((target / "SKILL.md").read_text(), body)

    def test_other_skill_types_and_support_prompts(self) -> None:
        plugin = self.create_plugin_and_skill()
        for kind, expected in (("tool", "authorized action"), ("knowledge", "source boundary")):
            self.run_scaffold(
                "skill",
                "sample-kit",
                f"example-{kind}",
                "--description",
                "Example.",
                "--type",
                kind,
                "--support",
                "tool",
                "--support",
                "verification",
            )
            body = (plugin / "skills" / f"example-{kind}" / "SKILL.md").read_text()
            self.assertIn(expected, body)
            self.assertIn("actual tool inputs", body)
            self.assertIn("observable verification", body)

    def test_generated_contract_and_checks(self) -> None:
        plugin = self.create_plugin_and_skill()
        codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
        self.assertEqual(codex["interface"]["capabilities"], ["Read"])
        self.assertEqual(
            codex["interface"]["defaultPrompt"],
            ["Review this sample workflow and report findings."],
        )
        self.assertTrue((plugin / "maintainer" / "MAINTAINER.md").is_file())
        skill = (plugin / "skills" / "review-sample" / "SKILL.md").read_text()
        self.assertIn('description: "Review a sample: report findings."', skill)
        maintainer = (
            plugin / "skills" / "review-sample" / "maintainer" / "MAINTAINER.md"
        ).read_text()
        self.assertIn("configured skill evaluation directory", maintainer)
        self.assertIn("clean context", maintainer)
        self.assertIn("appropriate baseline", maintainer)
        self.run_scaffold("check-plugin", "sample-kit")
        self.run_scaffold("check-skill", "sample-kit/review-sample")

    def test_separate_authoring_layout(self) -> None:
        config = json.loads((self.root / ".skillkit.json").read_text())
        config["lint"] = {
            "layout": "separate",
            "docs-folder": "authoring/docs",
            "specs-folder": "authoring/specs",
        }
        self.write_config(config)
        plugin = self.create_plugin_and_skill()
        self.run_scaffold("contract", "sample-kit/review-sample")
        self.assertTrue((self.root / "authoring/docs/sample-kit/index.md").is_file())
        self.assertTrue((self.root / "authoring/docs/sample-kit/review-sample.md").is_file())
        self.assertTrue((self.root / "authoring/specs/sample-kit/review-sample.md").is_file())
        self.assertFalse((plugin / "maintainer").exists())
        self.assertFalse((plugin / "skills/review-sample/maintainer").exists())
        self.run_scaffold("check-plugin", "sample-kit")
        self.run_scaffold("check-skill", "sample-kit/review-sample")

    def test_configured_identity_is_written_to_manifests(self) -> None:
        plugin = self.create_plugin_and_skill()
        codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
        claude = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(claude["author"], {"name": "Acme Corp"})
        self.assertEqual(claude["license"], "MIT")
        self.assertEqual(claude["keywords"], ["acme", "sample-kit"])
        self.assertEqual(claude["repository"], "https://github.com/acme/marketplace")
        self.assertEqual(codex["interface"]["brandColor"], "#EC1E35")
        self.assertEqual(codex["interface"]["logo"], "./assets/acme-plugin-logo.svg")
        self.assertTrue((plugin / "assets" / "acme-plugin-logo.svg").is_file())

    def test_skill_inherits_the_repository_license(self) -> None:
        license_value = "MIT OR Apache-2.0"
        self.write_config({"license": license_value})
        plugin = self.create_plugin_and_skill()
        manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_text())
        skill = (plugin / "skills/review-sample/SKILL.md").read_text()
        self.assertEqual(manifest["license"], license_value)
        self.assertIn(f"license: {json.dumps(license_value)}\n", skill)

    def test_contract_skeleton_has_every_heading_and_never_overwrites(self) -> None:
        plugin = self.create_plugin_and_skill()
        skill_id = f"{plugin.name}/{next((plugin / 'skills').iterdir()).name}"
        dry = self.run_scaffold("contract", skill_id, "--dry-run")
        self.assertIn("would create", dry.stdout)
        contract = next((plugin / "skills").iterdir()) / "maintainer" / "contract.md"
        self.assertFalse(contract.exists())
        self.run_scaffold("contract", skill_id)
        text = contract.read_text(encoding="utf-8")
        for heading in (
            "Purpose",
            "Scope",
            "Activation",
            "Expected behavior",
            "Expected result",
            "Exceptions",
            "Acceptance scenarios",
            "Open decisions",
        ):
            self.assertIn(f"## {heading}\n", text)
        for tag in ("[normal]", "[exception]", "[no-activation]"):
            self.assertIn(tag, text)
        again = self.run_scaffold("contract", skill_id, succeeds=False)
        self.assertIn("already exists", again.stderr)

    def test_contract_for_a_missing_skill_fails(self) -> None:
        self.create_plugin_and_skill()
        result = self.run_scaffold("contract", "sample-kit/no-such-skill", succeeds=False)
        self.assertIn("does not exist", result.stderr)

    def test_without_config_output_is_organisation_neutral(self) -> None:
        self.write_config(None)
        plugin = self.create_plugin_and_skill()
        codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
        claude = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(claude["author"], {"name": "acme-marketplace"})
        self.assertEqual(claude["license"], "Apache-2.0")
        skill = (plugin / "skills/review-sample/SKILL.md").read_text()
        self.assertIn('license: "Apache-2.0"\n', skill)
        self.assertEqual(claude["keywords"], ["sample-kit"])
        self.assertNotIn("repository", claude)
        for key in ("brandColor", "logo", "composerIcon"):
            self.assertNotIn(key, codex["interface"])
        self.assertFalse((plugin / "assets").exists())
        self.assertNotIn("acme", json.dumps([codex, claude]).replace("acme-marketplace", ""))

    def test_repository_name_guard_and_invalid_config_fail_closed(self) -> None:
        self.write_config({"repository-name": "some-other-repo"})
        self.run_scaffold("check-repo", succeeds=False)
        for bad in (
            {"surprise": 1},
            {"logo": "../outside.svg"},
            {"logo": "/abs.svg"},
            {"license": 3},
            {"keywords": "x"},
        ):
            with self.subTest(bad=bad):
                self.write_config(bad)
                self.run_scaffold("check-repo", succeeds=False)
        (self.root / ".skillkit.json").write_text("{bad", encoding="utf-8")
        self.run_scaffold("check-repo", succeeds=False)

    def test_extraction_evidence_is_sandboxed(self) -> None:
        plugin = self.create_plugin_and_skill()
        skill = plugin / "skills" / "review-sample"
        self.run_scaffold("extraction-matrix", "sample-kit/review-sample", "--dry-run")
        self.assertFalse((skill / "maintainer" / "evidence").exists())
        self.run_scaffold("extraction-matrix", "sample-kit/review-sample")
        self.assertTrue((skill / "maintainer" / "evidence" / "source-extraction.md").is_file())
        for filename in ("../SKILL.md", "/tmp/out.md", "references/other.md"):
            self.run_scaffold(
                "extraction-matrix",
                "sample-kit/review-sample",
                "--filename",
                filename,
                "--force",
                succeeds=False,
            )
        self.assertIn("Review a sample", (skill / "SKILL.md").read_text())

    def test_invalid_artifacts_fail_checks(self) -> None:
        plugin = self.create_plugin_and_skill()
        codex = plugin / ".codex-plugin" / "plugin.json"
        codex.write_text("{bad json}", encoding="utf-8")
        self.run_scaffold("check-plugin", "sample-kit", succeeds=False)
        skill = plugin / "skills" / "review-sample" / "SKILL.md"
        skill.write_text(
            skill.read_text() + "\n[escape](references/../../SKILL.md)\n", encoding="utf-8"
        )
        self.run_scaffold("check-skill", "sample-kit/review-sample", succeeds=False)


if __name__ == "__main__":
    unittest.main()
