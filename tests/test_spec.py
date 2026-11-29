#!/usr/bin/env python3
"""Specification tests for the built-in Agent Skills validator.

These cases encode the expected behaviour directly, so no external reference
validator is needed to run them.
"""

import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import spec


def fm(*lines):
    return "---\n" + "\n".join(lines) + "\n---\nBody\n"


class FrontmatterParserTest(unittest.TestCase):
    def parse(self, *lines):
        return spec.parse_frontmatter(fm(*lines))[0]

    def test_plain_and_quoted_scalars(self):
        meta = self.parse(
            "name: demo",
            'description: "Say \\"hi\\" and \\u00e9"',
            "license: 'it''s MIT'",
            "compatibility: plain text  # note",
        )
        self.assertEqual(
            meta,
            {
                "name": "demo",
                "description": 'Say "hi" and é',
                "license": "it's MIT",
                "compatibility": "plain text",
            },
        )

    def test_folded_literal_and_chomping(self):
        meta = self.parse(
            "name: demo",
            "description: >",
            "  one",
            "  two",
            "",
            "  three",
            "license: |-",
            "  a",
            "  b",
        )
        self.assertEqual(meta["description"], "one two\nthree\n")
        self.assertEqual(meta["license"], "a\nb")
        self.assertEqual(
            self.parse("description: >-", "  folded", "  text")["description"], "folded text"
        )

    def test_multiline_plain_and_quoted_values_fold_to_spaces(self):
        meta = self.parse("description: first", "  second", 'name: "ab', '  cd"')
        self.assertEqual(meta, {"description": "first second", "name": "ab cd"})

    def test_nested_mapping_and_list(self):
        meta = self.parse(
            "name: demo",
            "metadata:",
            "  owner: team",
            '  tier: "2"',
            "allowed-tools:",
            "  - Read",
            "  - Bash",
        )
        self.assertEqual(meta["metadata"], {"owner": "team", "tier": "2"})
        self.assertEqual(meta["allowed-tools"], ["Read", "Bash"])

    def test_comments_blank_lines_and_empty_values(self):
        meta = self.parse("# top", "name: demo", "", "license:", "# tail")
        self.assertEqual(meta, {"name": "demo", "license": ""})

    def test_body_and_line_endings(self):
        meta, body = spec.parse_frontmatter("---\r\nname: demo\r\n---\r\n\r\nHello\r\n")
        self.assertEqual((meta, body), ({"name": "demo"}, "Hello"))

    def test_dashes_inside_a_value_do_not_close_frontmatter(self):
        self.assertEqual(self.parse("name: a---b")["name"], "a---b")

    def test_rejected_syntax(self):
        cases = {
            "no frontmatter": "name: x\n",
            "unclosed": "---\nname: x\n",
            "empty": "---\n---\n",
            "flow map": fm("name: {a: b}"),
            "flow list": fm("name: [a, b]"),
            "anchor": fm("name: &a x"),
            "tag": fm("name: !!str x"),
            "duplicate": fm("name: a", "name: b"),
            "colon in plain": fm("description: Use when: it fails"),
            "tab indent": fm("metadata:", "\towner: x"),
            "bad indent": fm("name: a", "  stray: b"),
            "not a mapping": fm("- a", "- b"),
            "unterminated quote": fm('name: "abc'),
            "mapping in list": fm("allowed-tools:", "  - a: b"),
            "garbage after quote": fm('name: "a" b'),
        }
        for label, content in cases.items():
            with self.subTest(label), self.assertRaises(spec.SpecError):
                spec.parse_frontmatter(content)


class MetadataValidationTest(unittest.TestCase):
    def errors(self, metadata, directory="demo"):
        return spec.validate_metadata(metadata, Path("/x") / directory)

    def test_valid_minimal_and_full(self):
        self.assertEqual(self.errors({"name": "demo", "description": "d"}), [])
        full = {
            "name": "demo",
            "description": "d",
            "license": "MIT",
            "allowed-tools": "Read",
            "compatibility": "any",
            "metadata": {"a": "b"},
        }
        self.assertEqual(self.errors(full), [])

    def test_name_rules(self):
        cases = {
            "Demo": "must be lowercase",
            "-demo": "cannot start or end with a hyphen",
            "demo-": "cannot start or end with a hyphen",
            "de--mo": "consecutive hyphens",
            "de_mo": "invalid characters",
            "a" * 65: "exceeds 64",
        }
        for name, expected in cases.items():
            with self.subTest(name[:10]):
                self.assertTrue(
                    any(
                        expected in e
                        for e in self.errors({"name": name, "description": "d"}, directory=name)
                    ),
                    name,
                )

    def test_directory_must_match_name_after_nfkc(self):
        self.assertTrue(
            any(
                "must match skill name" in e
                for e in self.errors({"name": "demo", "description": "d"}, "other")
            )
        )
        self.assertEqual(self.errors({"name": "ｄｅｍｏ", "description": "d"}, "demo"), [])  # noqa: RUF001 - fullwidth letters are the test input

    def test_unicode_letters_are_allowed(self):
        self.assertEqual(self.errors({"name": "café-2", "description": "d"}, "café-2"), [])

    def test_required_and_type_errors(self):
        self.assertIn(
            "Missing required field in frontmatter: name", self.errors({"description": "d"})
        )
        self.assertIn(
            "Missing required field in frontmatter: description", self.errors({"name": "demo"})
        )
        self.assertIn(
            "Field 'description' must be a non-empty string",
            self.errors({"name": "demo", "description": "  "}),
        )
        self.assertIn(
            "Field 'name' must be a non-empty string",
            self.errors({"name": ["a"], "description": "d"}),
        )
        self.assertIn(
            "Field 'license' must be a string",
            self.errors({"name": "demo", "description": "d", "license": ["MIT"]}),
        )
        self.assertIn(
            "Field 'metadata' must be a mapping of strings",
            self.errors({"name": "demo", "description": "d", "metadata": ["x"]}),
        )

    def test_length_limits(self):
        self.assertEqual(self.errors({"name": "demo", "description": "d" * 1024}), [])
        self.assertTrue(
            any(
                "exceeds 1024" in e
                for e in self.errors({"name": "demo", "description": "d" * 1025})
            )
        )
        self.assertEqual(
            self.errors({"name": "demo", "description": "d", "compatibility": "c" * 500}), []
        )
        self.assertTrue(
            any(
                "exceeds 500" in e
                for e in self.errors(
                    {"name": "demo", "description": "d", "compatibility": "c" * 501}
                )
            )
        )

    def test_unexpected_fields_are_listed_sorted(self):
        errors = self.errors({"name": "demo", "description": "d", "version": "1", "author": "x"})
        self.assertEqual(len(errors), 1)
        self.assertIn("Unexpected fields in frontmatter: author, version", errors[0])


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.skill = Path(self.tmp.name) / "demo"
        self.skill.mkdir()

    def test_valid_skill_and_properties(self):
        (self.skill / "SKILL.md").write_text(
            fm("name: demo", "description: >", "  Use when testing."), encoding="utf-8"
        )
        self.assertEqual(spec.validate(self.skill), [])
        self.assertEqual(spec.read_properties(self.skill)["description"], "Use when testing.\n")

    def test_missing_file_path_and_lowercase_filename(self):
        self.assertEqual(spec.validate(self.skill), ["Missing required file: SKILL.md"])
        self.assertTrue(spec.validate(self.skill / "none")[0].startswith("Path does not exist"))
        (self.skill / "skill.md").write_text(fm("name: demo", "description: d"), encoding="utf-8")
        self.assertEqual(spec.validate(self.skill), [])
        (self.skill / "skill.md").unlink()
        (self.skill / "file").write_text("x")
        self.assertTrue(spec.validate(self.skill / "file")[0].startswith("Not a directory"))

    def test_parse_errors_become_messages_and_read_properties_raises(self):
        (self.skill / "SKILL.md").write_text("no frontmatter", encoding="utf-8")
        self.assertIn("must start with YAML frontmatter", spec.validate(self.skill)[0])
        with self.assertRaises(spec.SpecError):
            spec.read_properties(self.skill)
        (self.skill / "SKILL.md").write_text(fm("name: demo"), encoding="utf-8")
        with self.assertRaisesRegex(spec.SpecError, "description"):
            spec.read_properties(self.skill)


if __name__ == "__main__":
    unittest.main()
