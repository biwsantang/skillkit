"""Instruction-size and invisible-control diagnostics."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from skillkit import policy, prose
from skillkit.rules import build_resolver, source_quality
from skillkit.rules.context import Context
from skillkit.suppress import Suppressor


class SourceQualityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.skill = self.root / "plugins/kit/skills/demo/SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.front = "---\nname: demo\ndescription: Use when testing.\n---\n"

    def ctx(self, cfg=None, overrides=None, target=None):
        context = Context(self.root, cfg or {}, "plugins", target)
        context.findings.resolver = build_resolver(cfg or {}, overrides)
        return context

    def test_body_budget_boundary_and_position(self):
        self.skill.write_text(self.front + "one\ntwo\nthree\n")
        ctx = self.ctx({"max-body-lines": 3})
        source_quality.check_instruction_budgets(ctx, [self.skill])
        self.assertEqual(ctx.findings.warnings, [])
        self.skill.write_text(self.front + "one\ntwo\nthree\nfour\n")
        source_quality.check_instruction_budgets(ctx, [self.skill])
        finding = ctx.findings.warnings[0]
        self.assertEqual((finding.rule, finding.line, finding.column), ("body-lines", 5, 1))
        self.assertIn("4 lines", finding.message)

    def test_inline_suppression_applies_to_new_rule(self):
        self.skill.write_text(
            self.front + "<!-- skill-quality-disable body-lines -- justified -->\none\ntwo\n"
        )
        ctx = self.ctx({"max-body-lines": 1})
        ctx.findings.suppressor = Suppressor(self.root)
        source_quality.check_instruction_budgets(ctx, [self.skill])
        self.assertEqual(ctx.findings.warnings, [])
        self.assertEqual(ctx.findings.suppressed, 1)

    def test_fenced_block_budget_uses_markdown_tokens_and_honors_override(self):
        self.skill.write_text(
            self.front
            + "```python\na\nb\n```\n\n- example\n\n  ~~~text\n  one\n  two\n  three\n  ~~~\n"
        )
        ctx = self.ctx({"max-code-block-lines": 2})
        source_quality.check_instruction_budgets(ctx, [self.skill])
        self.assertEqual(
            [(x.rule, x.line) for x in ctx.findings.warnings], [("code-block-lines", 12)]
        )
        disabled = self.ctx({"max-code-block-lines": 2}, {"code-block-lines": "off"})
        source_quality.check_instruction_budgets(disabled, [self.skill])
        self.assertEqual(disabled.findings.warnings, [])

    def test_directional_controls_have_precise_locations_without_flagging_joiners(self):
        self.skill.write_text(self.front + "normal ภาษาไทย\u200d\ntext \u202eabc\n")
        ref = self.skill.parent / "references/guide.md"
        ref.parent.mkdir()
        ref.write_text("safe\nsecond \u2066text\n")
        ctx = self.ctx()
        source_quality.check_bidi_controls(ctx)
        got = [(x.path, x.line, x.column, x.message) for x in ctx.findings.warnings]
        self.assertEqual(
            [(p.split("/")[-1], line, col) for p, line, col, _ in got],
            [("SKILL.md", 6, 6), ("guide.md", 2, 8)],
        )
        self.assertIn("U+202E", got[0][3])
        self.assertIn("U+2066", got[1][3])
        error = self.ctx(overrides={"bidi-control": "error"})
        source_quality.check_bidi_controls(error)
        self.assertEqual(len(error.findings.errors), 2)

    def test_source_integrity_reads_raw_bytes_and_respects_severity(self):
        self.skill.write_bytes(b"\xef\xbb\xbf---\r\nname: demo\ntext: \x00\n")
        off = self.ctx()
        source_quality.check_source_integrity(off)
        self.assertEqual(off.findings.warnings, [])
        ctx = self.ctx(
            overrides={
                "source-bom": "warn",
                "source-null-byte": "error",
                "mixed-line-endings": "warn",
            }
        )
        source_quality.check_source_integrity(ctx)
        self.assertEqual(
            [x.rule for x in ctx.findings.warnings], ["source-bom", "mixed-line-endings"]
        )
        self.assertEqual(
            [(x.rule, x.line, x.column) for x in ctx.findings.errors], [("source-null-byte", 3, 7)]
        )
        self.skill.write_bytes(b"one\r\ntwo\r\n")
        consistent = self.ctx(overrides={"mixed-line-endings": "warn"})
        source_quality.check_source_integrity(consistent)
        self.assertEqual(consistent.findings.warnings, [])

    def test_invalid_peer_metadata_is_reported_once_for_both_comparisons(self):
        self.skill.write_text(self.front + "Valid.\n")
        peer = self.root / "plugins/kit/skills/peer/SKILL.md"
        peer.parent.mkdir(parents=True)
        peer.write_text("---\nname: peer\ndescription: [broken\n---\nText.\n")
        ctx = self.ctx(
            overrides={"cross-skill-duplicate-block": "warn", "duplicate-description": "warn"}
        )
        source_quality.check_cross_skill_duplicates(ctx, [self.skill, peer])
        source_quality.check_duplicate_descriptions(ctx, [self.skill, peer])
        self.assertEqual([x.rule for x in ctx.findings.errors], ["dependency"])

    def test_invalid_limits_fail_policy_validation(self):
        path = self.root / "policy.json"
        for setting in (
            "max-body-lines",
            "max-code-block-lines",
            "max-list-depth",
            "max-reference-depth",
            "max-paragraph-words",
            "duplicate-block-min-words",
        ):
            for value in (0, -1, True, "50"):
                path.write_text(json.dumps({setting: value}))
                with (
                    self.subTest(setting=setting, value=value),
                    self.assertRaises(policy.PolicyError),
                ):
                    policy.load(path)
        path.write_text(json.dumps({"duplicate-scope": "other"}))
        with self.assertRaises(policy.PolicyError):
            policy.load(path)

    def test_syntax_checks_are_opt_in_and_only_for_explicit_valid_examples(self):
        self.skill.write_text(
            self.front
            + '```python example=valid\ndef broken(:\n```\n\n```json example=valid\n{"x":}\n```\n\n```python example=invalid\ndef broken(:\n```\n\n```json\n{bad}\n```\n'
        )
        off = self.ctx()
        source_quality.check_instruction_budgets(off, [self.skill])
        self.assertEqual(off.findings.errors, [])
        self.assertEqual(off.findings.warnings, [])
        enabled = self.ctx(overrides={"example-*-syntax": "warn"})
        source_quality.check_instruction_budgets(enabled, [self.skill])
        self.assertEqual(
            [(x.rule, x.line) for x in enabled.findings.warnings],
            [("example-python-syntax", 6), ("example-json-syntax", 10)],
        )
        self.skill.write_text(
            self.front
            + '```python example=valid\nx = 1\n```\n\n```json example=valid\n{"x":1}\n```\n'
        )
        clean = self.ctx(overrides={"example-*-syntax": "error"})
        source_quality.check_instruction_budgets(clean, [self.skill])
        self.assertEqual(clean.findings.errors, [])
        self.skill.write_text(self.front + '```json example=valid\n{"x": NaN}\n```\n')
        invalid_constant = self.ctx(overrides={"example-json-syntax": "error"})
        source_quality.check_instruction_budgets(invalid_constant, [self.skill])
        self.assertIn("non-standard JSON constant", invalid_constant.findings.errors[0].message)

    def test_optional_list_depth_and_exact_paragraph_checks(self):
        self.skill.write_text(
            self.front
            + "Repeated paragraph.\n\nRepeated   paragraph.\n\n- one\n  - two\n    - three\n\n```text\nRepeated paragraph.\n```\n"
        )
        ctx = self.ctx({"max-list-depth": 2}, {"list-depth": "warn", "duplicate-paragraph": "warn"})
        source_quality.check_instruction_budgets(ctx, [self.skill])
        self.assertEqual(
            [(x.rule, x.line) for x in ctx.findings.warnings],
            [("duplicate-paragraph", 7), ("list-depth", 11)],
        )

    def test_optional_prose_budget_excludes_code_and_reports_duplicate_fences(self):
        self.skill.write_text(
            self.front
            + "This paragraph has four `many ignored inline words`.\n\n```python\na = 1\nb = 2\nc = 3\n```\n\n```python\na = 1\nb = 2\nc = 3\n```\n"
        )
        ctx = self.ctx(
            {"max-paragraph-words": 3}, {"paragraph-words": "warn", "duplicate-code-block": "warn"}
        )
        source_quality.check_instruction_budgets(ctx, [self.skill])
        self.assertEqual(
            [(x.rule, x.line) for x in ctx.findings.warnings],
            [("duplicate-code-block", 13), ("paragraph-words", 5)],
        )
        disabled = self.ctx({"max-paragraph-words": 3})
        source_quality.check_instruction_budgets(disabled, [self.skill])
        self.assertEqual(disabled.findings.warnings, [])

    def test_duplicate_descriptions_respect_comparison_scope(self):
        self.skill.write_text(self.front + "First skill.\n")
        sibling = self.root / "plugins/kit/skills/sibling/SKILL.md"
        sibling.parent.mkdir(parents=True)
        sibling.write_text(
            "---\nname: sibling\ndescription: Use when testing.\n---\nSecond skill.\n"
        )
        other = self.root / "plugins/other/skills/third/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("---\nname: third\ndescription: Use when testing.\n---\nThird skill.\n")
        local = self.ctx(overrides={"duplicate-description": "warn"})
        source_quality.check_duplicate_descriptions(local, [self.skill, sibling, other])
        self.assertEqual(len(local.findings.advisories), 1)
        self.assertIn("plugins/kit/skills/", local.findings.advisories[0].message)
        across = self.ctx({"duplicate-scope": "marketplace"}, {"duplicate-description": "warn"})
        source_quality.check_duplicate_descriptions(across, [self.skill, sibling, other])
        self.assertEqual(len(across.findings.advisories), 2)

    def test_reference_depth_is_bounded_and_uses_shortest_path(self):
        self.skill.write_text(
            self.front + "[first](references/one.md)\n[ignored](https://example.com/a.md)\n"
        )
        ref = self.skill.parent / "references"
        ref.mkdir()
        (ref / "one.md").write_text("[next](two.md)\n")
        (ref / "two.md").write_text("[back](one.md)\n")
        off = self.ctx()
        source_quality.check_reference_depth(off, [self.skill])
        self.assertEqual(off.findings.warnings, [])
        ctx = self.ctx({"max-reference-depth": 1}, {"reference-depth": "warn"})
        source_quality.check_reference_depth(ctx, [self.skill])
        self.assertEqual(len(ctx.findings.warnings), 1)
        self.assertIn("two.md is 2 reference hops", ctx.findings.warnings[0].message)
        self.skill.write_text(self.skill.read_text() + "[direct](references/two.md)\n")
        direct = self.ctx({"max-reference-depth": 1}, {"reference-depth": "warn"})
        source_quality.check_reference_depth(direct, [self.skill])
        self.assertEqual(direct.findings.warnings, [])

    def test_reference_depth_respects_plugin_boundary_and_symlink_escape(self):
        self.skill.write_text(self.front + "[shared](../../references/shared.md)\n")
        refs = self.root / "plugins/kit/references"
        refs.mkdir(parents=True)
        (refs / "shared.md").write_text("[next](next.md)\n")
        (refs / "next.md").write_text("# Next\n")
        denied = self.ctx({"max-reference-depth": 1}, {"reference-depth": "warn"})
        source_quality.check_reference_depth(denied, [self.skill])
        self.assertEqual(denied.findings.warnings, [])
        allowed = self.ctx(
            {"max-reference-depth": 1, "allow-plugin-references": True}, {"reference-depth": "warn"}
        )
        source_quality.check_reference_depth(allowed, [self.skill])
        self.assertEqual(len(allowed.findings.warnings), 1)
        (refs / "next.md").unlink()
        outside = self.root / "outside.md"
        outside.write_text("# Outside\n")
        (refs / "next.md").symlink_to(outside)
        escaped = self.ctx(
            {"max-reference-depth": 1, "allow-plugin-references": True}, {"reference-depth": "warn"}
        )
        source_quality.check_reference_depth(escaped, [self.skill])
        self.assertEqual(escaped.findings.warnings, [])

    def test_unreadable_reference_makes_enabled_analysis_incomplete(self):
        self.skill.write_text(self.front + "[guide](references/guide.md)\n")
        guide = self.skill.parent / "references/guide.md"
        guide.parent.mkdir()
        guide.write_bytes(b"\xff")
        ctx = self.ctx(overrides={"reference-depth": "warn"})
        source_quality.check_reference_depth(ctx, [self.skill])
        self.assertEqual([finding.rule for finding in ctx.findings.errors], ["dependency"])
        self.assertIn("Cannot inspect source", ctx.findings.errors[0].message)

    def test_cross_skill_duplicate_is_exact_bounded_and_target_aware(self):
        other = self.root / "plugins/other/skills/two/SKILL.md"
        other.parent.mkdir(parents=True)
        block = "One useful instruction should have enough words to demonstrate an exact shared block for review."
        self.skill.write_text(self.front + block + "\n\n```text\n" + block + "\n```\n")
        other.write_text("---\nname: two\ndescription: Use when testing.\n---\n" + block + "\n")
        cfg = {"duplicate-block-min-words": 10, "duplicate-scope": "marketplace"}
        off = self.ctx(cfg)
        source_quality.check_cross_skill_duplicates(off, [self.skill, other])
        self.assertEqual(off.findings.advisories, [])
        target = self.ctx(
            cfg, {"cross-skill-duplicate-block": "warn"}, target="plugins/kit/skills/demo"
        )
        source_quality.check_cross_skill_duplicates(target, [self.skill, other])
        self.assertEqual(len(target.findings.advisories), 1)
        self.assertEqual(target.findings.advisories[0].path, "plugins/kit/skills/demo/SKILL.md")
        self.assertIn("plugins/other/skills/two/SKILL.md:5", target.findings.advisories[0].message)
        plugin_only = self.ctx(
            {"duplicate-block-min-words": 10}, {"cross-skill-duplicate-block": "warn"}
        )
        source_quality.check_cross_skill_duplicates(plugin_only, [self.skill, other])
        self.assertEqual(plugin_only.findings.advisories, [])
        sibling = self.root / "plugins/kit/skills/sibling/SKILL.md"
        sibling.parent.mkdir(parents=True)
        sibling.write_text(
            "---\nname: sibling\ndescription: Use when testing.\n---\n" + block + "\n"
        )
        source_quality.check_cross_skill_duplicates(plugin_only, [self.skill, sibling])
        self.assertEqual(len(plugin_only.findings.advisories), 1)
        other.write_text(other.read_text().replace("exact shared block", "different block"))
        clean = self.ctx(cfg, {"cross-skill-duplicate-block": "warn"})
        source_quality.check_cross_skill_duplicates(clean, [self.skill, other])
        self.assertEqual(clean.findings.advisories, [])

    def test_duplicate_locations_preserve_blank_lines_and_bom(self):
        sibling = self.root / "plugins/kit/skills/sibling/SKILL.md"
        sibling.parent.mkdir(parents=True)
        block = "One useful instruction should have enough words to demonstrate an exact shared block for review."
        self.skill.write_text("\ufeff" + self.front + "\n\n" + block + "\n")
        sibling.write_text(self.front + "\n" + block + "\n")
        ctx = self.ctx(
            {"duplicate-block-min-words": 10},
            {"cross-skill-duplicate-block": "warn"},
            target="plugins/kit/skills/demo",
        )
        source_quality.check_cross_skill_duplicates(ctx, [self.skill, sibling])
        self.assertEqual(ctx.findings.advisories[0].line, 7)
        self.assertIn("sibling/SKILL.md:6", ctx.findings.advisories[0].message)

    def test_cross_skill_check_does_not_read_external_skill_symlink(self):
        block = "One useful instruction should have enough words to demonstrate an exact shared block for review."
        self.skill.write_text(self.front + block + "\n")
        other = self.root / "plugins/other/skills/two/SKILL.md"
        other.parent.mkdir(parents=True)
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "external.md"
            external.write_text(self.front + block + "\n")
            other.symlink_to(external)
            ctx = self.ctx(
                {"duplicate-block-min-words": 10}, {"cross-skill-duplicate-block": "warn"}
            )
            source_quality.check_cross_skill_duplicates(ctx, [self.skill, other])
            self.assertEqual(ctx.findings.advisories, [])

    def test_duplicate_comparison_reports_invalid_peer_metadata(self):
        self.skill.write_text(self.front + "Valid instruction.\n")
        sibling = self.root / "plugins/kit/skills/sibling/SKILL.md"
        sibling.parent.mkdir(parents=True)
        sibling.write_text("---\nname: sibling\ndescription: [broken\n---\nText.\n")
        for rule, check in (
            ("cross-skill-duplicate-block", source_quality.check_cross_skill_duplicates),
            ("duplicate-description", source_quality.check_duplicate_descriptions),
        ):
            ctx = self.ctx(overrides={rule: "warn"}, target="plugins/kit/skills/demo")
            check(ctx, [self.skill, sibling])
            self.assertEqual([x.rule for x in ctx.findings.errors], ["dependency"])
            self.assertIn("Cannot inspect metadata", ctx.findings.errors[0].message)

    def test_cli_enforces_opted_in_syntax_rule_with_a_source_location(self):
        plugin = self.root / "plugins/kit"
        for host in (".codex-plugin", ".claude-plugin"):
            manifest = plugin / host / "plugin.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                json.dumps({"name": "kit", "version": "1.0.0", "skills": "./skills/"})
            )
        for file, source in (
            (".agents/plugins/marketplace.json", {"path": "./plugins/kit"}),
            (".claude-plugin/marketplace.json", "./plugins/kit"),
        ):
            catalog = self.root / file
            catalog.parent.mkdir(parents=True)
            catalog.write_text(json.dumps({"plugins": [{"name": "kit", "source": source}]}))
        self.skill.write_text(self.front + "```python example=valid\ndef broken(:\n```\n")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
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
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                str(self.root),
                "check",
                "--target",
                "plugins/kit",
                "--scope",
                "target",
                "--skip-prose",
                "--rule",
                "example-python-syntax=error",
                "--rule",
                "agnix=off",
                "--rule",
                "markdownlint=off",
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        spec = next(item for item in report["checks"] if item["name"] == "specification")
        self.assertTrue(
            any(
                "example-python-syntax" in finding and "SKILL.md:6" in finding
                for finding in spec["findings"]
            )
        )

    def test_new_wording_rules_exclude_code_and_avoid_rewriting_obligations(self):
        rules = prose.build_rules(self.root, {})
        text = (
            self.front
            + "MUST ALWAYS review it. Work until perfect. Please kindly check.\n`MUST ALWAYS`\n```text\nas much as possible\n```\n"
        )
        found = prose.lint_text(text, rules)
        names = [f["rule"] for f in found]
        self.assertEqual(names.count("Skill.ModalStacking"), 1)
        self.assertEqual(names.count("Skill.UnboundedQuality"), 1)
        self.assertEqual(names.count("Skill.Pleasantry"), 1)
        self.assertTrue(
            all(
                "replace" not in f["message"].lower()
                for f in found
                if f["rule"] == "Skill.ModalStacking"
            )
        )


if __name__ == "__main__":
    unittest.main()
