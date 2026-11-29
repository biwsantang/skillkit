import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import core as quality
from skillkit import rules as rule_runner
from skillkit import suppress
from skillkit.findings import Findings
from skillkit.rules import build_resolver, ids, run_rules
from skillkit.suppress import Baseline, BaselineError, Suppressor, directive_rules


class DirectiveTests(unittest.TestCase):
    def test_names_patterns_and_a_reason_are_read(self):
        text = "x\n<!-- skill-quality disable size, composition-* -- legacy skill, rewrite planned -->\n"
        self.assertEqual(directive_rules(text), ["size", "composition-*"])

    def test_the_hyphenated_spelling_is_accepted_alongside_the_spaced_one(self):
        text = "<!-- skill-quality-disable size, Skill.Filler -- reason -->\n<!--skill-quality-disable  composition-* -->\n<!-- skill-quality disable spec -->"
        self.assertEqual(directive_rules(text), ["size", "Skill.Filler", "composition-*", "spec"])
        self.assertEqual(directive_rules("<!-- skill-quality-disable -->"), [])
        self.assertEqual(directive_rules("```\n<!-- skill-quality-disable size -->\n```"), [])

    def test_several_comments_add_up(self):
        text = "<!-- skill-quality disable size -->\n<!-- skill-quality disable Skill.Filler Skill.Vague -->"
        self.assertEqual(directive_rules(text), ["size", "Skill.Filler", "Skill.Vague"])

    def test_a_comment_with_no_rule_names_disables_nothing(self):
        self.assertEqual(directive_rules("<!-- skill-quality disable -->"), [])
        self.assertEqual(directive_rules("<!-- skill-quality disable -- just because -->"), [])

    def test_a_fenced_example_is_ignored(self):
        text = "Use it like this:\n\n```html\n<!-- skill-quality disable size -->\n```\n"
        self.assertEqual(directive_rules(text), [])

    def test_other_comments_and_the_prose_directive_are_not_this_directive(self):
        self.assertEqual(
            directive_rules("<!-- prose-lint off Skill.Filler -->\n<!-- note: skill-quality -->"),
            [],
        )


class SuppressorTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        one = self.root / "plugins/kit/skills/one"
        (one / "references").mkdir(parents=True)
        (one / "SKILL.md").write_text(
            "---\nname: one\ndescription: d\n---\n<!-- skill-quality disable size -->\n"
        )
        (one / "references/notes.md").write_text(
            "<!-- skill-quality disable composition-drift -->\n"
        )
        two = self.root / "plugins/kit/skills/two"
        two.mkdir(parents=True)
        (two / "SKILL.md").write_text("---\nname: two\ndescription: d\n---\nBody.\n")
        self.suppressor = Suppressor(self.root)

    def test_a_skill_comment_covers_findings_at_the_skill_and_inside_it(self):
        self.assertTrue(self.suppressor.suppresses("size", "plugins/kit/skills/one"))
        self.assertTrue(self.suppressor.suppresses("size", "plugins/kit/skills/one/SKILL.md"))
        self.assertTrue(
            self.suppressor.suppresses("size", "plugins/kit/skills/one/references/notes.md")
        )

    def test_only_the_named_rule_and_only_that_skill(self):
        self.assertFalse(self.suppressor.suppresses("runtime-boundary", "plugins/kit/skills/one"))
        self.assertFalse(self.suppressor.suppresses("size", "plugins/kit/skills/two"))

    def test_a_reference_file_can_carry_its_own_comment(self):
        self.assertTrue(
            self.suppressor.suppresses(
                "composition-drift", "plugins/kit/skills/one/references/notes.md"
            )
        )
        self.assertFalse(self.suppressor.suppresses("composition-drift", "plugins/kit/skills/one"))

    def test_paths_outside_the_root_and_missing_paths_are_not_suppressed(self):
        self.assertFalse(self.suppressor.suppresses("size", "/etc/passwd"))
        self.assertFalse(self.suppressor.suppresses("size", "plugins/kit/skills/missing"))
        self.assertFalse(self.suppressor.suppresses("size", "plugins/kit"))


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "baseline.json"

    def write(self, data):
        self.path.write_text(data if isinstance(data, str) else json.dumps(data))
        return self.path

    def test_an_entry_without_a_subject_matches_every_finding_of_its_rule_at_the_path(self):
        baseline = Baseline([{"rule": "size", "path": "a"}])
        self.assertTrue(baseline.covers("size", "a"))
        self.assertTrue(baseline.covers("size", "a", "anything"))
        self.assertFalse(baseline.covers("size", "b"))
        self.assertFalse(baseline.covers("other", "a"))

    def test_an_entry_with_a_subject_matches_only_that_finding(self):
        baseline = Baseline([{"rule": "Skill.Hedging", "path": "a", "subject": "perhaps"}])
        self.assertFalse(baseline.covers("Skill.Hedging", "a", "maybe"))
        self.assertFalse(baseline.covers("Skill.Hedging", "a"))
        self.assertTrue(baseline.covers("Skill.Hedging", "a", "perhaps"))

    def test_unused_entries_are_the_ones_nothing_matched(self):
        baseline = Baseline([{"rule": "size", "path": "a"}, {"rule": "size", "path": "gone"}])
        baseline.covers("size", "a")
        self.assertEqual(baseline.unused(), [{"rule": "size", "path": "gone"}])

    def test_recording_collects_without_duplicates_and_dumps_sorted(self):
        baseline = Baseline(recording=True)
        baseline.record("size", "b")
        baseline.record("size", "a")
        baseline.record("size", "a")
        baseline.record("Skill.Hedging", "a", "perhaps")
        entries = baseline.dump()["entries"]
        self.assertEqual(
            [(e["path"], e["rule"]) for e in entries],
            [("a", "Skill.Hedging"), ("a", "size"), ("b", "size")],
        )
        self.assertEqual(baseline.dump()["version"], 1)

    def test_load_round_trips_a_dump(self):
        recorder = Baseline(recording=True)
        recorder.record("size", "a")
        recorder.record("Skill.Filler", "b", "just")
        loaded = Baseline.load(self.write(recorder.dump()))
        self.assertTrue(loaded.covers("Skill.Filler", "b", "just"))
        self.assertTrue(loaded.covers("size", "a"))

    def test_a_bad_file_is_an_error_with_a_reason(self):
        for bad, text in (
            ("{not json", "Cannot read"),
            ({"version": 2, "entries": []}, "version 1"),
            ({"version": 1}, "entries list"),
            ({"version": 1, "entries": ["x"]}, "each entry needs"),
            ({"version": 1, "entries": [{"rule": "size"}]}, "each entry needs"),
            (
                {"version": 1, "entries": [{"rule": "size", "path": "a", "extra": 1}]},
                "each entry needs",
            ),
        ):
            with self.assertRaisesRegex(BaselineError, text):
                Baseline.load(self.write(bad))
        with self.assertRaisesRegex(BaselineError, "Cannot read"):
            Baseline.load(Path(self.dir.name) / "missing.json")


class FindingsTests(unittest.TestCase):
    def findings(self, **kwargs):
        found = Findings()
        found.resolver = build_resolver({})
        for key, value in kwargs.items():
            setattr(found, key, value)
        return found

    def test_a_baselined_finding_is_dropped_and_counted(self):
        found = self.findings(baseline=Baseline([{"rule": ids.SIZE, "path": "p"}]))
        found.warn(ids.SIZE, "p", "big")
        found.warn(ids.SIZE, "q", "big")
        self.assertEqual([f.path for f in found.warnings], ["q"])
        self.assertEqual(found.baselined, 1)

    def test_only_errors_and_warnings_are_baselined_not_info(self):
        found = self.findings(baseline=Baseline([{"rule": ids.SIZE, "path": "p"}]))
        found.resolver = build_resolver({"rules": {ids.SIZE: "info"}})
        found.warn(ids.SIZE, "p", "big")
        self.assertEqual(len(found.notes), 1)
        self.assertEqual(found.baselined, 0)

    def test_recording_collects_errors_and_warnings_and_drops_nothing(self):
        found = self.findings(baseline=Baseline(recording=True))
        found.fail(ids.SPEC, "p", "bad")
        found.warn(ids.SIZE, "q", "big")
        self.assertEqual(
            [f.rule for f in found.errors] + [f.rule for f in found.warnings], [ids.SPEC, ids.SIZE]
        )
        self.assertEqual(
            [(e["rule"], e["path"]) for e in found.baseline.recorded],
            [(ids.SPEC, "p"), (ids.SIZE, "q")],
        )

    def test_a_setup_rule_is_never_suppressed_or_baselined_or_recorded(self):
        baseline = Baseline([{"rule": ids.POLICY, "path": "p"}])
        found = self.findings(
            baseline=baseline, suppressor=type("S", (), {"suppresses": lambda *_: True})()
        )
        found.fail(ids.POLICY, "p", "broken")
        self.assertEqual(len(found.errors), 1)
        self.assertEqual((found.suppressed, found.baselined), (0, 0))
        recording = self.findings(baseline=Baseline(recording=True))
        recording.fail(ids.POLICY, "p", "broken")
        self.assertEqual(recording.baseline.recorded, [])

    def test_a_severity_of_off_wins_before_any_suppression_is_counted(self):
        found = self.findings(baseline=Baseline([{"rule": ids.SIZE, "path": "p"}]))
        found.resolver = build_resolver({"rules": {ids.SIZE: "off"}})
        found.warn(ids.SIZE, "p", "big")
        self.assertEqual((found.baselined, found.suppressed), (0, 0))

    def test_without_filters_behavior_is_unchanged(self):
        found = Findings()
        found.warn(ids.SIZE, "p", "big")
        found.advise(ids.COMPOSITION_OVERLAP, "p", "x")
        found.fail(ids.SPEC, "p", "bad")
        self.assertEqual((len(found.warnings), len(found.advisories), len(found.errors)), (1, 1, 1))


class RunRulesTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        skill = self.root / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        self.skill_md = skill / "SKILL.md"
        self.skill_md.write_text(
            "---\nname: one\ndescription: Use when testing.\n---\nSee [outside](../elsewhere/file.md).\n"
        )

    def run_rules(self, baseline=None):
        policy_path = self.root / "policy.json"
        policy_path.write_text('{"extends": "default"}')
        catalog = rule_runner.catalog
        with (
            patch.object(catalog, "load_catalogs", return_value=[]),
            patch.object(catalog, "collect_plugin_names", return_value={"kit"}),
            patch.object(catalog, "check_plugin"),
            patch.object(catalog, "check_catalog_inventory"),
        ):
            return run_rules(self.root, None, policy_path, None, baseline)

    def test_an_inline_comment_silences_the_rule_for_that_skill(self):
        self.assertEqual([f.rule for f in self.run_rules().findings.errors], [ids.RUNTIME_BOUNDARY])
        self.skill_md.write_text(
            self.skill_md.read_text()
            + "<!-- skill-quality disable runtime-boundary -- legacy -->\n"
        )
        result = self.run_rules().findings
        self.assertEqual(result.errors, [])
        self.assertEqual(result.suppressed, 1)

    def test_the_baseline_silences_it_and_the_result_reports_the_count(self):
        baseline = Baseline(
            [{"rule": ids.RUNTIME_BOUNDARY, "path": "plugins/kit/skills/one/SKILL.md"}]
        )
        result = self.run_rules(baseline)
        self.assertEqual(result.findings.errors, [])
        self.assertEqual(result.as_dict()["baselined"], 1)
        self.assertEqual(baseline.unused(), [])


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        patcher = patch.object(quality, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def args(self, **kwargs):
        return argparse.Namespace(
            **{"baseline": None, "no_baseline": False, "generate_baseline": None, **kwargs}
        )

    def test_no_baseline_file_means_no_baseline(self):
        self.assertIsNone(quality.load_baseline(self.args()))

    def test_the_default_file_is_used_when_present_and_no_baseline_turns_it_off(self):
        (self.root / suppress.DEFAULT_BASELINE).write_text('{"version": 1, "entries": []}')
        self.assertIsInstance(quality.load_baseline(self.args()), Baseline)
        self.assertIsNone(quality.load_baseline(self.args(no_baseline=True)))

    def test_an_explicit_baseline_must_exist_and_a_bad_one_is_an_error(self):
        with self.assertRaises(BaselineError):
            quality.load_baseline(self.args(baseline="nope.json"))
        (self.root / "bad.json").write_text("{")
        with self.assertRaises(ValueError):
            quality.load_baseline(self.args(baseline="bad.json"))

    def test_generating_returns_a_recorder_and_writes_a_sorted_file(self):
        args = self.args(generate_baseline="-")
        args.baseline_object = quality.load_baseline(args)
        self.assertTrue(args.baseline_object.recording)
        args.baseline_object.record("size", "plugins/b")
        args.baseline_object.record("size", "plugins/a")
        message = quality.write_baseline(args)
        written = json.loads((self.root / suppress.DEFAULT_BASELINE).read_text())
        self.assertEqual([e["path"] for e in written["entries"]], ["plugins/a", "plugins/b"])
        self.assertIn("Wrote 2 baseline entries", message)

    def test_stale_entries_are_listed_only_on_a_full_run(self):
        baseline = Baseline([{"rule": "size", "path": "plugins/gone"}])
        checks = {"specification": {"status": "PASS", "findings": []}}
        args = self.args()
        args.baseline_object = baseline
        quality.note_stale_baseline(args, checks, ["plugins/kit"])
        self.assertEqual(checks["specification"]["findings"], [])
        quality.note_stale_baseline(args, checks, None)
        self.assertIn("baseline-stale plugins/gone", checks["specification"]["findings"][0])
        self.assertEqual(checks["specification"]["baseline_stale"], 1)

    def test_prose_findings_honor_inline_comments_and_the_baseline_by_matched_text(self):
        skill = self.root / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: one\ndescription: d\n---\n<!-- skill-quality disable Skill.Hedging -->\n"
        )
        report = {
            "files": 1,
            "counts": {"error": 0, "warning": 2, "suggestion": 0},
            "findings": {
                "plugins/kit/skills/one/SKILL.md": [
                    {
                        "line": 1,
                        "column": 1,
                        "rule": "Skill.Hedging",
                        "level": "warning",
                        "message": "m",
                        "match": "perhaps",
                    },
                    {
                        "line": 2,
                        "column": 1,
                        "rule": "Skill.TimeSensitive",
                        "level": "warning",
                        "message": "m",
                        "match": "currently",
                    },
                ]
            },
        }
        resolver = build_resolver({})
        out = quality.apply_prose_severity(report, resolver, Suppressor(self.root))
        self.assertEqual((out["counts"]["warning"], out["suppressed"]), (1, 1))
        baseline = Baseline(
            [
                {
                    "rule": "Skill.TimeSensitive",
                    "path": "plugins/kit/skills/one/SKILL.md",
                    "subject": "currently",
                }
            ]
        )
        out = quality.apply_prose_severity(report, resolver, Suppressor(self.root), baseline)
        self.assertEqual((out["counts"]["warning"], out["baselined"]), (0, 1))

    def test_prose_recording_stores_the_matched_text_as_the_subject(self):
        report = {
            "files": 1,
            "counts": {"error": 0, "warning": 1, "suggestion": 0},
            "findings": {
                "a.md": [
                    {
                        "line": 1,
                        "column": 1,
                        "rule": "Skill.Hedging",
                        "level": "warning",
                        "message": "m",
                        "match": "perhaps",
                    }
                ]
            },
        }
        recorder = Baseline(recording=True)
        quality.apply_prose_severity(report, build_resolver({}), None, recorder)
        self.assertEqual(
            recorder.recorded, [{"rule": "Skill.Hedging", "path": "a.md", "subject": "perhaps"}]
        )


if __name__ == "__main__":
    unittest.main()
