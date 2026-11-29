#!/usr/bin/env python3
"""Tests for the skill-local link checker."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[4]
    / "plugins/skillkit/skills/create-skill/scripts/check_skill_links.py"
)
sys.path.insert(0, str(SCRIPT.parent))
import check_skill_links as checker


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class CheckSkillLinksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.skill = Path(self.temp.name) / "plugin" / "skills" / "demo"
        write(self.skill / "SKILL.md", "---\nname: demo\ndescription: d\n---\n# Demo\n")

    def skill_md(self, body: str) -> None:
        write(self.skill / "SKILL.md", "---\nname: demo\ndescription: d\n---\n" + body)

    def problems(self, path: Path | None = None) -> list[str]:
        return [f["problem"] for f in checker.check(path or self.skill)["findings"]]

    def test_valid_links_pass_including_references_and_external(self) -> None:
        self.skill_md(
            "[g](references/guide.md#setup) [top](#demo) [web](https://example.com/a#b) [d](references)\n\n# Demo\n"
        )
        write(self.skill / "references" / "guide.md", "# Setup\n[back](../SKILL.md#demo)\n")
        report = checker.check(self.skill)
        self.assertEqual((report["errors"], report["excludes"]), (0, 1), report)

    def test_missing_target_fragment_and_escape_are_reported(self) -> None:
        self.skill_md(
            "[a](references/nope.md) [b](references/guide.md#absent) [c](../other/SKILL.md) [d](/etc/hosts)\n"
        )
        write(self.skill / "references" / "guide.md", "# Setup\n")
        self.assertEqual(
            self.problems(),
            [
                "target not found",
                "fragment not found",
                "escapes the skill directory",
                "escapes the skill directory",
            ],
        )

    def test_broken_link_in_a_reference_is_found(self) -> None:
        write(self.skill / "references" / "guide.md", "[gone](missing.md)\n")
        findings = checker.check(self.skill)["findings"]
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0]["file"].endswith("references/guide.md"))

    def test_code_is_ignored_and_plugin_directory_is_accepted(self) -> None:
        self.skill_md("`[x](nope.md)`\n```\n[y](nope.md)\n```\n")
        self.assertEqual(self.problems(self.skill.parent.parent), [])

    def test_cli_exit_codes_and_json(self) -> None:
        self.skill_md("[x](missing.md)\n")
        run = subprocess.run(
            [sys.executable, str(SCRIPT), "--json", str(self.skill)], capture_output=True, text=True
        )
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)["errors"], 1)
        bad = subprocess.run(
            [sys.executable, str(SCRIPT), self.temp.name], capture_output=True, text=True
        )
        self.assertEqual(bad.returncode, 2)

    def test_plugin_references_are_explicit_and_cannot_escape_plugin(self) -> None:
        plugin = self.skill.parent.parent
        write(plugin / ".codex-plugin/plugin.json", "{}")
        write(plugin / "references/shared.md", "# Shared\n")
        self.skill_md("[shared](../../references/shared.md) [escape](../../../outside.md)")
        self.assertEqual(checker.check(self.skill)["errors"], 2)
        findings = checker.check(self.skill, allow_plugin_references=True)["findings"]
        self.assertEqual([item["link"] for item in findings], ["../../../outside.md"])


if __name__ == "__main__":
    unittest.main()
