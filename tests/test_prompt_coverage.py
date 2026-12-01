import tempfile
import unittest
from pathlib import Path

from skillkit.rules import ids, prompt_coverage
from skillkit.rules.context import Context


class PromptCoverageTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.skills = [
            self.root / "plugins" / plugin / "skills/check-release/SKILL.md"
            for plugin in ("release", "other")
        ]

    def prompt(self, name, refs):
        entry = self.root / "prompts" / name / "PROMPT.md"
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_text(f"---\nname: {name}\nskills: {refs}\n---\nA real request.\n")
        return entry

    def findings(self, target=None):
        ctx = Context(self.root, {}, "plugins", target)
        prompt_coverage.check(ctx, self.skills)
        return [(f.rule, f.path, f.message) for f in ctx.findings.errors]

    def test_absent_catalog_fails_for_each_skill(self):
        self.assertEqual([row[0] for row in self.findings()], [ids.PROMPT_COVERAGE] * 2)
        self.assertTrue(all("referenced by 0" in row[2] for row in self.findings()))

    def test_distinct_packages_and_exact_namespaces(self):
        self.prompt("review", "[release:check-release, release:check-release, check-release]")
        self.prompt("verify", "[other:check-release, RELEASE:check-release]")
        self.assertTrue(all("referenced by 1" in row[2] for row in self.findings()))
        self.prompt("preflight", "[release:check-release, other:check-release]")
        self.assertEqual(self.findings(), [])

    def test_target_is_filtered_but_all_packages_are_counted(self):
        self.prompt("review", "[release:check-release]")
        self.prompt("preflight", "[release:check-release]")
        self.assertEqual(self.findings("plugins/release"), [])
        self.assertEqual(len(self.findings("plugins/other/skills/check-release")), 1)

    def test_malformed_and_symlinked_entries_do_not_count(self):
        entry = self.prompt("review", "[release:check-release]")
        self.prompt("preflight", "release:check-release")
        duplicate = self.prompt("duplicate-key", "[release:check-release]")
        duplicate.write_text(duplicate.read_text().replace("skills:", "skills: []\nskills:"))
        linked = self.root / "prompts/symlink"
        linked.mkdir()
        (linked / "PROMPT.md").symlink_to(entry)
        results = self.findings("plugins/release")
        self.assertEqual(
            [row[0] for row in results], [ids.PROMPT_CATALOG] * 3 + [ids.PROMPT_COVERAGE]
        )
        self.assertIn("referenced by 1", results[-1][2])
