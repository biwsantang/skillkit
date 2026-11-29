#!/usr/bin/env python3
"""Tests for the built-in offline Markdown link checker."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import links


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class SlugTest(unittest.TestCase):
    def test_github_style_anchors(self):
        doc = '# Title\n\n## Quick start\n## Quick start\n### `code` & *Stuff*!\nSetext\n======\n<a id="manual"></a>\n```\n# not a heading\n```\n'
        found = links.anchors(doc)
        self.assertTrue(
            {"title", "quick-start", "quick-start-1", "code--stuff", "setext", "manual"} <= found,
            found,
        )
        self.assertNotIn("not-a-heading", found)

    def test_unicode_letters_are_kept(self):
        self.assertEqual(links.slugify("Café — ภาษาไทย 2"), "café--ภาษาไทย-2")


class ExtractionTest(unittest.TestCase):
    def test_links_skip_code_and_cover_forms(self):
        doc = (
            '[a](one.md) ![img](pic.png "t") [ref]: x\n[b](<two words.md>)\n'
            "`[no](code.md)`\n```\n[no](fenced.md)\n```\n[def]: three.md\n[c](https://e.com/x(1))\n"
        )
        self.assertEqual(
            links.links(doc),
            ["one.md", "pic.png", "two words.md", "three.md", "https://e.com/x(1)"],
        )

    def test_reference_links_and_percent_encoded_fragments(self):
        doc = "[Guide][ref]\n\n[ref]: <dir/file%20name.md#part%23one>\n"
        self.assertEqual(links.links(doc), ["dir/file name.md#part%23one"])

    def test_tilde_fences_hide_examples(self):
        self.assertEqual(links.links("~~~md\n[x](no.md)\n~~~\n[x](yes.md)\n"), ["yes.md"])


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "plugins/kit/skills/one"

    def run_check(self, body, extra=None):
        write(self.skill / "SKILL.md", "---\nname: one\ndescription: d\n---\n" + body)
        for name, text in (extra or {}).items():
            write(self.skill / name, text)
        return links.check_files(self.root, links.select_files(self.root))

    def test_valid_links_and_fragments_pass(self):
        report = self.run_check(
            "[g](references/guide.md#setup) [self](#intro) [dir](references) [web](https://example.com/x#y)\n\n# Intro\n",
            {"references/guide.md": "# Setup\n"},
        )
        self.assertEqual((report["errors"], report["total"], report["excludes"]), (0, 4, 1), report)

    def test_missing_file_and_fragment_are_reported(self):
        report = self.run_check(
            "[a](references/nope.md) [b](references/guide.md#absent) [c](#nowhere)\n",
            {"references/guide.md": "# Setup\n"},
        )
        statuses = [
            f["status"]["text"] for f in report["error_map"]["plugins/kit/skills/one/SKILL.md"]
        ]
        self.assertEqual(
            statuses, ["Cannot find file", "Cannot find fragment", "Cannot find fragment"]
        )
        self.assertEqual(report["errors"], 3)

    def test_non_markdown_fragment_is_not_checked(self):
        report = self.run_check("[l](scripts/run.py#L10)\n", {"scripts/run.py": "x = 1\n"})
        self.assertEqual(report["errors"], 0)

    def test_rejects_outside_repository_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / "secret.md"
            target.write_text("# Secret\n")
            self.skill.mkdir(parents=True)
            (self.skill / "outside.md").symlink_to(target)
            report = self.run_check("[escape](outside.md)\n")
            findings = report["error_map"]["plugins/kit/skills/one/SKILL.md"]
            self.assertEqual(findings[0]["status"]["text"], "Link escapes repository")

    def test_cli_exit_status_and_json(self):
        write(self.skill / "SKILL.md", "---\nname: one\ndescription: d\n---\n[x](missing.md)\n")
        run = subprocess.run(
            [sys.executable, str(ACTION / "src/skillkit/links.py"), str(self.root)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["errors"], 1)

    def test_target_scope_and_bad_root(self):
        write(self.skill / "SKILL.md", "---\nname: one\ndescription: d\n---\n")
        write(
            self.root / "plugins/kit/skills/two/SKILL.md",
            "---\nname: two\ndescription: d\n---\n[x](gone.md)\n",
        )
        self.assertEqual(
            links.check_files(self.root, links.select_files(self.root, "plugins/kit/skills/one"))[
                "errors"
            ],
            0,
        )
        self.assertEqual(
            links.check_files(self.root, links.select_files(self.root, "plugins/kit"))["errors"], 1
        )
        with self.assertRaisesRegex(ValueError, "plugins directory"):
            links.select_files(self.root / "plugins/kit", None)


if __name__ == "__main__":
    unittest.main()
