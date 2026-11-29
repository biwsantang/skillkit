#!/usr/bin/env python3
"""Tests for the rule-driven prose linter."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import prose


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")
    return path


def rule(**data):
    data.setdefault("message", "found %s")
    data.setdefault("level", "warning")
    return prose.Rule("T.Rule", data)


def lint(body, *rules, front="name: demo\ndescription: Use when testing.\n"):
    doc = f"---\n{front}---\n{body}"
    for index, item in enumerate(rules):
        item.name = f"T.Rule{index}"
    return prose.lint_text(doc, {r.name: r for r in rules})


class EngineTest(unittest.TestCase):
    def test_existence_matches_whole_words_with_position(self):
        found = lint(
            "# Title\n\nWe just do it. Adjust later.\n", rule(extends="existence", tokens=["just"])
        )
        self.assertEqual([(f["line"], f["column"], f["match"]) for f in found], [(7, 4, "just")])

    def test_code_links_urls_comments_and_fences_are_ignored(self):
        body = "Use `just` and [text](https://x.y/just) and https://z.y/just <!-- just -->.\n```\njust\n```\n~~~\njust\n~~~\n<!--\njust\n-->\n"
        self.assertEqual(lint(body, rule(extends="existence", tokens=["just"])), [])

    def test_code_span_may_continue_across_a_line_break(self):
        body = "Run `tool --suite SUITE --skill SKILL\n--model MODEL --suite SUITE` now.\n"
        self.assertEqual(lint(body, rule(extends="repetition")), [])
        self.assertEqual(
            len(lint("Run tool --suite SUITE SUITE now.\n", rule(extends="repetition"))), 1
        )

    def test_link_text_headings_lists_quotes_and_table_cells_are_linted(self):
        body = "# Just here\n- just item\n> just quote\n| a | just cell |\n|---|---|\n[just text](x.md)\n"
        found = lint(body, rule(extends="existence", tokens=["just"], scope="text"))
        self.assertEqual([f["line"] for f in found], [6, 7, 8, 10])
        heading = lint(body, rule(extends="existence", tokens=["just"], scope="heading"))
        self.assertEqual([f["line"] for f in heading], [5])

    def test_substitution_message_order(self):
        found = lint(
            "Please utilize it.\n",
            rule(
                extends="substitution", swap={"utilize": "use"}, message="Use '%s' instead of '%s'."
            ),
        )
        self.assertEqual(found[0]["message"], "Use 'use' instead of 'utilize'.")

    def test_occurrence_per_sentence_and_abbreviations(self):
        long = " ".join(["word"] * 6)
        body = f"Short one. e.g. {long}. Another short.\n"
        found = lint(
            body,
            rule(
                extends="occurrence", token=r"\w+", max=5, unit="sentence", message="%d words > %d"
            ),
        )
        self.assertEqual(len(found), 1)
        self.assertIn("words >", found[0]["message"])
        self.assertEqual(
            lint("a b c.\n", rule(extends="occurrence", token=r"\w+", max=5, message="%d %d")), []
        )

    def test_repetition_ignores_table_cell_boundaries(self):
        self.assertEqual(
            len(lint("The the end.\n", rule(extends="repetition", message="'%s' repeated"))), 1
        )
        self.assertEqual(
            lint("| Validation prompts | Prompts that pass |\n", rule(extends="repetition")), []
        )

    def test_required_description_and_scope_filtering(self):
        trigger = rule(extends="required", tokens=[r"\bwhen\b"], scope="description")
        self.assertEqual(lint("x\n", trigger), [])
        self.assertEqual(len(lint("x\n", trigger, front="name: d\ndescription: Does things.\n")), 1)
        self.assertEqual(
            lint("Maybe.\n", rule(extends="existence", tokens=["maybe"], scope="description")), []
        )

    def test_directives_switch_off_all_or_one_rule(self):
        filler = rule(extends="existence", tokens=["just"])
        hedge = rule(extends="existence", tokens=["maybe"])
        body = (
            "<!-- prose-lint off -->\njust maybe\n<!-- prose-lint on -->\njust\n"
            "<!-- prose-lint off T.Rule0 -->\njust maybe\n<!-- prose-lint on T.Rule0 -->\n"
        )
        found = lint(body, filler, hedge)
        self.assertEqual([(f["line"], f["match"]) for f in found], [(8, "just"), (10, "maybe")])

    def test_description_line_number_points_at_the_frontmatter(self):
        found = lint(
            "x\n",
            rule(extends="existence", tokens=["maybe"], scope="description"),
            front="name: d\ndescription: maybe later\n",
        )
        self.assertEqual((found[0]["line"], found[0]["column"]), (3, 1))

    def test_invalid_rules_are_rejected(self):
        for data in (
            {"extends": "nope", "message": "m"},
            {"extends": "existence", "message": "m"},
            {"extends": "existence", "message": "m", "tokens": ["a"], "level": "fatal"},
            {"extends": "existence", "message": "m", "tokens": ["a"], "surprise": 1},
            {"extends": "existence", "message": "m", "tokens": ["("], "raw": True},
            {"extends": "occurrence", "message": "m", "token": r"\w", "max": "x"},
        ):
            with self.subTest(data), self.assertRaises(prose.ConfigError):
                prose.Rule("T.Bad", data)


class StyleAndConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_default_style_flags_the_expected_things(self):
        rules = prose.build_rules(self.root, {})
        doc = (
            "---\nname: demo\ndescription: I can help.\n---\nSimply utilize it, maybe. TODO fix.\n"
        )
        names = {f["rule"] for f in prose.lint_text(doc, rules)}
        self.assertTrue(
            {
                "Skill.Filler",
                "Skill.Wordy",
                "Skill.Hedging",
                "Skill.Placeholder",
                "Skill.DescriptionTrigger",
                "Skill.DescriptionPerson",
            }
            <= names,
            names,
        )

    def test_clean_document_has_no_findings(self):
        rules = prose.build_rules(self.root, {})
        doc = "---\nname: demo\ndescription: Review pull requests. Use when a pull request needs review.\n---\n# Review\n\nRead the diff. Report findings by severity.\n"
        self.assertEqual(prose.lint_text(doc, rules), [])

    def test_config_disable_levels_vocabulary_and_custom_style(self):
        write(
            self.root / "styles/Team/Terms.json",
            {
                "extends": "substitution",
                "message": "Use '%s' instead of '%s'.",
                "level": "error",
                "swap": {"skill pack": "plugin"},
            },
        )
        write(
            self.root / ".skillkit.json",
            {
                "prose": {
                    "styles": ["Skill", "Team"],
                    "styles-path": ["styles"],
                    "disable": ["Skill.Filler"],
                    "levels": {"Skill.Hedging": "error"},
                    "vocabulary": {"accept": ["maybe"], "reject": ["synergy"]},
                }
            },
        )
        config = prose.load_config(self.root)
        rules = prose.build_rules(self.root, config)
        self.assertNotIn("Skill.Filler", rules)
        doc = "---\nname: d\ndescription: Use when x.\n---\nPerhaps a skill pack, maybe, with synergy.\n"
        found = {
            (f["rule"], f["level"])
            for f in prose.lint_text(doc, rules, config["vocabulary"]["accept"])
        }
        self.assertEqual(
            found,
            {("Skill.Hedging", "error"), ("Team.Terms", "error"), ("Vocabulary.Reject", "error")},
        )

    def test_bad_config_fails_closed(self):
        for data in (
            {"surprise": 1},
            {"styles": "Skill"},
            {"levels": {"Skill.Hedging": "loud"}},
            {"vocabulary": {"bad": []}},
            {"styles": ["Missing"]},
            {"levels": {"No.Such": "error"}},
        ):
            with self.subTest(data):
                write(self.root / ".skillkit.json", {"prose": data})
                with self.assertRaises(prose.ConfigError):
                    prose.build_rules(self.root, prose.load_config(self.root))


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "plugins/kit/skills/one/SKILL.md"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "skillkit", "--root", str(self.root), *args],
            cwd=ACTION,
            env={"PYTHONPATH": str(ACTION), "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
        )

    def test_exit_codes_and_json(self):
        write(self.skill, "---\nname: one\ndescription: Use when testing.\n---\nSimply read it.\n")
        clean = self.run_cli("lint", "--min-level", "warning")
        self.assertEqual(clean.returncode, 0, clean.stderr)
        full = json.loads(self.run_cli("lint", "--format", "json").stdout)
        self.assertEqual(full["counts"]["suggestion"], 1)
        write(self.skill, "---\nname: one\ndescription: Use when testing.\n---\nTODO write.\n")
        self.assertEqual(self.run_cli("lint").returncode, 1)
        write(self.root / ".skillkit.json", {"prose": {"surprise": 1}})
        self.assertEqual(self.run_cli("lint").returncode, 2)

    def test_check_reports_a_prose_level(self):
        write(self.skill, "---\nname: one\ndescription: Does things.\n---\nBody.\n")
        report = json.loads(self.run_cli("check", "--skip-spec", "--format", "json").stdout)
        entry = next(c for c in report["checks"] if c["name"] == "prose")
        self.assertEqual(entry["status"], "WARNING")
        self.assertEqual(entry["counts"]["warning"], 1)
        skipped = json.loads(
            self.run_cli("check", "--skip-spec", "--skip-prose", "--format", "json").stdout
        )
        self.assertEqual(
            next(c for c in skipped["checks"] if c["name"] == "prose")["status"], "NOT_RUN"
        )


if __name__ == "__main__":
    unittest.main()
