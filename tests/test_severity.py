import argparse
import itertools
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import core as quality
from skillkit import policy, severity
from skillkit import rules as rule_runner
from skillkit.rules import build_resolver, ids, registry, run_rules

KNOWN = [
    "size",
    "runtime-boundary",
    "composition-overlap",
    "composition-drift",
    "policy",
    "Skill.Filler",
    "Skill.Hedging",
]
CHECKS = {"composition-overlap": "cross_skill", "composition-drift": "cross_skill"}


def resolver(rules=None, overrides=None, cli=None):
    return severity.Resolver(rules, overrides, cli, known=KNOWN, checks=CHECKS, locked=["policy"])


class ResolverTests(unittest.TestCase):
    def test_the_default_stands_when_nothing_matches(self):
        self.assertEqual(resolver().resolve("size", "plugins/a", "warn"), ("warn", False))

    def test_an_exact_id_sets_the_severity_and_marks_it_explicit(self):
        self.assertEqual(
            resolver({"size": "error"}).resolve("size", "plugins/a", "warn"), ("error", True)
        )

    def test_a_pattern_selects_a_family_and_a_later_entry_wins(self):
        r = resolver({"composition-*": "off", "composition-drift": "error"})
        self.assertEqual(r.resolve("composition-overlap", "x", "warn")[0], "off")
        self.assertEqual(r.resolve("composition-drift", "x", "warn")[0], "error")
        reversed_order = resolver({"composition-drift": "error", "composition-*": "off"})
        self.assertEqual(reversed_order.resolve("composition-drift", "x", "warn")[0], "off")

    def test_overrides_apply_only_to_matching_paths_and_beat_rules(self):
        r = resolver({"size": "error"}, [{"files": ["plugins/legacy/*"], "rules": {"size": "off"}}])
        self.assertEqual(r.resolve("size", "plugins/legacy/skills/a", "warn")[0], "off")
        self.assertEqual(r.resolve("size", "plugins/new/skills/a", "warn")[0], "error")

    def test_the_command_line_beats_everything(self):
        r = resolver(
            {"size": "off"}, [{"files": ["*"], "rules": {"size": "off"}}], {"size": "error"}
        )
        self.assertEqual(r.resolve("size", "plugins/a", "warn")[0], "error")

    def test_a_setup_rule_cannot_be_changed_by_any_layer(self):
        r = resolver({"*": "off"})
        self.assertEqual(r.resolve("policy", "x", "error"), ("error", False))

    def test_check_of_reports_the_rules_check(self):
        self.assertEqual(resolver().check_of("composition-overlap"), "cross_skill")
        self.assertIsNone(resolver().check_of("size"))


SCOPES = {
    "catalog-inventory": "repo",
    "manifest-name": "plugin",
    "composition-drift": "plugin",
    "size": "skill",
    "Skill.Filler": "skill",
}
SCOPED_KNOWN = [*SCOPES, "policy"]


def scoped(rules=None, overrides=None, cli=None):
    return severity.Resolver(
        rules, overrides, cli, known=SCOPED_KNOWN, locked=["policy"], scopes=SCOPES
    )


class GlobBreadthTests(unittest.TestCase):
    def test_globs_are_classified_by_how_much_they_cover(self):
        cases = {
            "*": 2,
            "**": 2,
            "plugins/**": 2,
            "plugins/*": 2,
            "plugins/legacy/**": 1,
            "plugins/legacy/*": 1,
            "plugins/leg*": 1,
            "plugins/legacy/skills/*": 0,
            "plugins/legacy/skills/s/**": 0,
            "plugins/*/skills/**": 0,
            "plugins/legacy": 0,
            "plugins/legacy/skills/s/SKILL.md": 0,
            "**/SKILL.md": 0,
        }
        for pattern, breadth in cases.items():
            self.assertEqual(severity.glob_breadth(pattern), breadth, pattern)


class ScopeTests(unittest.TestCase):
    def assert_invalid(self, text, **kwargs):
        with self.assertRaisesRegex(severity.SeverityError, re.escape(text)):
            scoped(**kwargs)

    def test_top_level_rules_and_the_command_line_reach_every_scope(self):
        r = scoped(
            {"catalog-inventory": "warn", "manifest-name": "warn", "size": "off"},
            cli={"catalog-inventory": "off"},
        )
        self.assertEqual(r.resolve("catalog-inventory", "x", "error")[0], "off")
        self.assertEqual(r.resolve("manifest-name", "x", "error")[0], "warn")

    def test_a_repo_rule_cannot_be_set_from_any_override(self):
        self.assert_invalid(
            "repo-scope rule", overrides=[{"files": ["*"], "rules": {"catalog-inventory": "off"}}]
        )
        self.assert_invalid(
            "repo-scope rule",
            overrides=[{"files": ["plugins/p/**"], "rules": {"catalog-inventory": "off"}}],
        )

    def test_a_plugin_rule_needs_a_glob_that_covers_a_whole_plugin(self):
        scoped(overrides=[{"files": ["plugins/p/**"], "rules": {"manifest-name": "warn"}}])
        scoped(overrides=[{"files": ["plugins/**"], "rules": {"composition-drift": "off"}}])
        self.assert_invalid(
            "plugin-scope rule",
            overrides=[{"files": ["plugins/p/skills/s/**"], "rules": {"manifest-name": "warn"}}],
        )
        self.assert_invalid(
            "plugin-scope rule",
            overrides=[{"files": ["plugins/p"], "rules": {"manifest-name": "warn"}}],
        )

    def test_every_glob_in_the_entry_must_reach_the_rules_scope(self):
        self.assert_invalid(
            "plugin-scope rule",
            overrides=[
                {
                    "files": ["plugins/p/**", "plugins/q/skills/s/**"],
                    "rules": {"manifest-name": "warn"},
                }
            ],
        )

    def test_a_skill_rule_can_be_set_from_any_override(self):
        scoped(
            overrides=[
                {
                    "files": ["plugins/p/skills/s/**"],
                    "rules": {"size": "off", "Skill.Filler": "error"},
                }
            ]
        )

    def test_a_pattern_that_also_matches_wider_rules_skips_them(self):
        r = scoped(overrides=[{"files": ["plugins/p/skills/s/**"], "rules": {"*": "off"}}])
        self.assertEqual(r.resolve("size", "plugins/p/skills/s/x.md", "warn")[0], "off")
        self.assertEqual(r.resolve("manifest-name", "plugins/p/skills/s/x.md", "error")[0], "error")
        self.assertEqual(
            r.resolve("catalog-inventory", "plugins/p/skills/s/x.md", "error")[0], "error"
        )

    def test_the_error_names_the_way_out(self):
        with self.assertRaisesRegex(
            severity.SeverityError,
            r'overrides\[0\]\.rules: "manifest-name" is a plugin-scope rule.*covers a whole plugin',
        ):
            scoped(
                overrides=[{"files": ["plugins/p/skills/s/**"], "rules": {"manifest-name": "warn"}}]
            )

    def test_without_scopes_nothing_is_restricted(self):
        r = severity.Resolver(None, [{"files": ["a"], "rules": {"size": "off"}}], known=["size"])
        self.assertEqual(r.resolve("size", "a", "warn")[0], "off")


class ValidationTests(unittest.TestCase):
    def assert_invalid(self, text, **kwargs):
        with self.assertRaisesRegex(severity.SeverityError, re.escape(text)):
            resolver(**kwargs)

    def test_unknown_rules_and_patterns_are_errors(self):
        self.assert_invalid('"nope" matches no rule', rules={"nope": "off"})
        self.assert_invalid('"zzz-*" matches no rule', rules={"zzz-*": "off"})

    def test_a_severity_must_be_one_of_the_four(self):
        self.assert_invalid("must be one of", rules={"size": "fatal"})

    def test_setup_rules_cannot_be_named(self):
        self.assert_invalid("setup rule", rules={"policy": "off"})

    def test_a_pattern_that_also_covers_setup_rules_is_allowed(self):
        self.assertEqual(resolver({"*": "info"}).resolve("size", "x", "warn")[0], "info")

    def test_overrides_need_files_and_rules_and_nothing_else(self):
        self.assert_invalid("needs exactly", overrides=[{"files": ["a"]}])
        self.assert_invalid("needs exactly", overrides=[{"files": ["a"], "rules": {}, "extra": 1}])
        self.assert_invalid("nonempty list of patterns", overrides=[{"files": [], "rules": {}}])
        self.assert_invalid(
            "matches no rule", overrides=[{"files": ["a"], "rules": {"nope": "off"}}]
        )

    def test_the_cli_form_is_id_equals_severity(self):
        self.assertEqual(
            severity.parse_cli(["size=error", "Skill.*=off"]), {"size": "error", "Skill.*": "off"}
        )
        with self.assertRaisesRegex(severity.SeverityError, "id=severity"):
            severity.parse_cli(["size"])
        with self.assertRaisesRegex(severity.SeverityError, "matches no rule"):
            resolver(cli={"nope": "off"})


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def test_rules_merge_through_extends_and_overrides_accumulate(self):
        base = self.write(
            "base.json",
            {
                "extends": "default",
                "rules": {"size": "off", "size-read": "off"},
                "overrides": [{"files": ["a"], "rules": {}}],
            },
        )
        child = self.write(
            "child.json",
            {
                "extends": "base.json",
                "rules": {"size": "error"},
                "overrides": [{"files": ["b"], "rules": {}}],
            },
        )
        cfg = policy.load(child)
        self.assertEqual(cfg["rules"], {"size": "error", "size-read": "off"})
        self.assertEqual([entry["files"] for entry in cfg["overrides"]], [["a"], ["b"]])
        self.assertEqual(base.name, "base.json")

    def test_shapes_are_checked(self):
        for bad in (
            {"rules": ["size"]},
            {"rules": {"size": 1}},
            {"overrides": {}},
            {"overrides": ["x"]},
        ):
            with self.assertRaises(policy.PolicyError):
                policy.load(self.write("bad.json", bad))

    def test_the_named_presets_load_and_recommended_is_the_default(self):
        self.assertEqual(
            policy.load(policy.preset_path("recommended")),
            policy.load(policy.preset_path("default")),
        )
        minimal = policy.load(policy.preset_path("minimal"))
        self.assertEqual(minimal["rules"]["size"], "off")
        strict = policy.load(policy.preset_path("strict"))
        self.assertTrue(strict["require-maintainer-guides"] and strict["composition-checks"])
        self.assertEqual(strict["rules"]["size"], "error")

    def test_presets_can_be_extended_by_name(self):
        extending = self.write("own.json", {"extends": "strict", "rules": {"size": "warn"}})
        cfg = policy.load(extending)
        self.assertEqual(cfg["rules"]["size"], "warn")
        self.assertEqual(cfg["rules"]["size-read"], "error")

    def test_every_preset_rule_exists_in_the_registry(self):
        known = {rule.id for rule in registry.all_rules()}
        for name in ("minimal", "strict"):
            for rule in policy.load(policy.preset_path(name))["rules"]:
                self.assertIn(rule, known)


class Marketplace:
    """A throwaway marketplace with one skill, and the catalogue rules switched off."""

    def __init__(self, body="Do the work.\n"):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        skill = self.root / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            f"---\nname: one\ndescription: Use when testing.\n---\n{body}"
        )

    def run(self, policy_data=None, cli=None):
        path = self.root / "policy.json"
        path.write_text(json.dumps({"extends": "default", **(policy_data or {})}))
        catalog = rule_runner.catalog
        with (
            patch.object(catalog, "load_catalogs", return_value=[]),
            patch.object(catalog, "collect_plugin_names", return_value={"kit"}),
            patch.object(catalog, "check_plugin"),
            patch.object(catalog, "check_catalog_inventory"),
        ):
            return run_rules(self.root, None, path, cli).findings


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.m = Marketplace("See [outside](../elsewhere/file.md).\n")
        self.addCleanup(self.m.dir.cleanup)

    def rules_found(self, findings):
        return {
            name: [f.rule for f in getattr(findings, name)]
            for name in ("errors", "warnings", "advisories", "notes")
        }

    def test_defaults_are_unchanged(self):
        found = self.rules_found(self.m.run())
        self.assertEqual(found["errors"], [ids.RUNTIME_BOUNDARY])
        self.assertEqual(found["notes"], [])

    def test_an_error_can_become_a_warning_and_stop_failing(self):
        found = self.rules_found(self.m.run({"rules": {"runtime-boundary": "warn"}}))
        self.assertEqual(found["errors"], [])
        self.assertIn(ids.RUNTIME_BOUNDARY, found["warnings"])

    def test_a_rule_can_be_turned_off(self):
        found = self.rules_found(self.m.run({"rules": {"runtime-boundary": "off"}}))
        self.assertNotIn(ids.RUNTIME_BOUNDARY, list(itertools.chain.from_iterable(found.values())))

    def test_info_goes_to_notes_and_counts_as_neither_error_nor_warning(self):
        found = self.rules_found(self.m.run({"rules": {"runtime-boundary": "info"}}))
        self.assertEqual(found["notes"], [ids.RUNTIME_BOUNDARY])
        self.assertEqual(found["errors"], [])

    def test_overrides_apply_by_path(self):
        data = {"overrides": [{"files": ["plugins/other/*"], "rules": {"runtime-boundary": "off"}}]}
        self.assertEqual(self.rules_found(self.m.run(data))["errors"], [ids.RUNTIME_BOUNDARY])
        data = {"overrides": [{"files": ["plugins/kit/*"], "rules": {"runtime-boundary": "off"}}]}
        self.assertEqual(self.rules_found(self.m.run(data))["errors"], [])

    def test_the_command_line_wins_over_the_policy(self):
        found = self.rules_found(
            self.m.run({"rules": {"runtime-boundary": "off"}}, {"runtime-boundary": "error"})
        )
        self.assertEqual(found["errors"], [ids.RUNTIME_BOUNDARY])

    def test_a_bad_rule_name_is_a_policy_error_and_stops_the_run(self):
        found = self.rules_found(self.m.run({"rules": {"no-such-rule": "off"}}))
        self.assertEqual(found["errors"], [ids.POLICY])

    def test_a_cross_skill_warning_lands_in_advisories_and_an_error_in_errors(self):
        text = "Investigate failed automation runs using traces and service logs then report the earliest cause"
        market = Marketplace()
        self.addCleanup(market.dir.cleanup)
        for name in ("first", "second"):
            skill = market.root / "plugins/kit/skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {text}\n---\nBody.\n")
        data = {"composition-checks": True}
        self.assertEqual(
            self.rules_found(market.run(data))["advisories"], [ids.COMPOSITION_OVERLAP]
        )
        promoted = self.rules_found(market.run({**data, "rules": {"composition-overlap": "error"}}))
        self.assertIn(ids.COMPOSITION_OVERLAP, promoted["errors"])
        self.assertEqual(promoted["advisories"], [])

    def test_a_rule_that_needs_a_policy_setting_still_waits_for_it(self):
        text = "Investigate failed automation runs using traces and service logs then report the earliest cause"
        market = Marketplace()
        self.addCleanup(market.dir.cleanup)
        for name in ("first", "second"):
            skill = market.root / "plugins/kit/skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {text}\n---\nBody.\n")
        found = self.rules_found(market.run({"rules": {"composition-overlap": "error"}}))
        self.assertEqual(found["errors"] + found["advisories"], [])

    def test_build_resolver_knows_every_registry_rule_and_locks_setup_rules(self):
        resolved = build_resolver({"rules": {"Skill.*": "off"}})
        self.assertEqual(resolved.resolve("Skill.Filler", "x", "info")[0], "off")
        self.assertEqual(resolved.resolve(ids.POLICY, "x", "error")[0], "error")


PROSE_REPORT = {
    "files": 2,
    "counts": {"error": 0, "warning": 1, "suggestion": 1},
    "findings": {
        "plugins/a/skills/x/SKILL.md": [
            {
                "line": 1,
                "column": 1,
                "rule": "Skill.Hedging",
                "level": "warning",
                "message": "m",
                "match": "might",
            },
            {
                "line": 2,
                "column": 1,
                "rule": "Skill.Filler",
                "level": "suggestion",
                "message": "m",
                "match": "just",
            },
        ],
        "plugins/b/skills/y/SKILL.md": [
            {
                "line": 1,
                "column": 1,
                "rule": "Skill.Hedging",
                "level": "warning",
                "message": "m",
                "match": "might",
            },
        ],
    },
}


class ProseSeverityTests(unittest.TestCase):
    def apply(self, rules=None, overrides=None):
        return quality.apply_prose_severity(PROSE_REPORT, resolver(rules, overrides))

    def test_defaults_keep_warnings_and_hide_suggestions(self):
        report = self.apply()
        self.assertEqual(report["counts"], {"error": 0, "warning": 2, "suggestion": 0})

    def test_a_rule_can_be_turned_off_or_promoted_to_an_error(self):
        self.assertEqual(self.apply({"Skill.Hedging": "off"})["counts"]["warning"], 0)
        self.assertEqual(
            self.apply({"Skill.Hedging": "error"})["counts"],
            {"error": 2, "warning": 0, "suggestion": 0},
        )

    def test_a_suggestion_is_shown_once_a_layer_sets_it(self):
        counts = self.apply({"Skill.Filler": "info"})["counts"]
        self.assertEqual(counts["suggestion"], 1)
        self.assertEqual(self.apply({"Skill.Filler": "warn"})["counts"]["warning"], 3)

    def test_overrides_apply_by_file(self):
        report = self.apply(
            overrides=[{"files": ["plugins/b/*"], "rules": {"Skill.Hedging": "off"}}]
        )
        self.assertEqual(list(report["findings"]), ["plugins/a/skills/x/SKILL.md"])
        self.assertEqual(report["counts"]["warning"], 1)

    def test_the_input_report_is_not_changed(self):
        self.apply({"Skill.Hedging": "off"})
        self.assertEqual(PROSE_REPORT["counts"]["warning"], 1)


class ProseCheckTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        root = Path(self.dir.name).resolve()
        skill = root / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: one\ndescription: Use when testing.\n---\nPerhaps this works for the task.\n"
        )
        self.root = root
        patcher = patch.object(quality, "ROOT", root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, policy_data=None, rule=()):
        env = {}
        if policy_data is not None:
            path = self.root / "policy.json"
            path.write_text(json.dumps({"extends": "default", **policy_data}))
            env["MARKETPLACE_VALIDATION_POLICY"] = str(path)
        args = argparse.Namespace(skip_prose=False, rule=list(rule))
        with patch.dict(os.environ, env):
            return quality.prose_check(args, None)

    def test_a_policy_rule_changes_prose_severity(self):
        self.assertEqual(self.check()["status"], "WARNING")
        self.assertEqual(self.check({"rules": {"Skill.Hedging": "off"}})["status"], "PASS")
        self.assertEqual(self.check({"rules": {"Skill.Hedging": "error"}})["status"], "FAIL")

    def test_the_command_line_changes_prose_severity(self):
        self.assertEqual(self.check(rule=["Skill.Hedging=off"])["status"], "PASS")

    def test_a_bad_rule_in_the_policy_is_reported_as_an_error(self):
        result = self.check({"rules": {"no-such-rule": "off"}})
        self.assertEqual(result["status"], "ERROR")


if __name__ == "__main__":
    unittest.main()
