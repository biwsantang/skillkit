import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import explain, policy, severity, suppress
from skillkit.rules import build_resolver, registry


class ExplainTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        skill = self.root / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: one\ndescription: Use when testing.\n---\nBody.\n"
        )

    def policy(self, data, name="policy.json"):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def explain(
        self, rule="size", path="plugins/kit/skills/one", data=None, cli=None, baseline=None
    ):
        source = self.policy(data) if data is not None else None
        return explain.explain(self.root, rule, path, source, cli, baseline)

    def layers(self, result):
        return [step["layer"] for step in result["trail"]]

    def test_the_default_is_the_deciding_layer_when_nothing_is_set(self):
        result = self.explain()
        self.assertEqual(
            (result["severity"], result["set_by"], result["scope"]), ("warn", "default", "skill")
        )
        self.assertEqual(self.layers(result), ["default"])

    def test_a_preset_a_rules_entry_and_an_override_stack_in_order(self):
        data = {
            "extends": "strict",
            "rules": {"size": "warn"},
            "overrides": [
                {"files": ["plugins/other/**"], "rules": {"size": "info"}},
                {"files": ["plugins/kit/**"], "rules": {"size": "off"}},
            ],
        }
        result = self.explain(data=data)
        self.assertEqual(self.layers(result), ["default", "preset strict", "rules", "overrides[1]"])
        self.assertEqual([s["severity"] for s in result["trail"]], ["warn", "error", "warn", "off"])
        self.assertEqual((result["severity"], result["set_by"]), ("off", "overrides[1]"))
        elsewhere = self.explain(path="plugins/zzz/skills/one", data=data)
        self.assertEqual((elsewhere["severity"], elsewhere["set_by"]), ("warn", "rules"))

    def test_an_inherited_policy_file_is_named(self):
        self.policy(
            {
                "rules": {"size": "error"},
                "overrides": [{"files": ["plugins/kit/**"], "rules": {"size": "info"}}],
            },
            "base.json",
        )
        result = self.explain(data={"extends": "base.json"})
        self.assertEqual(
            self.layers(result),
            ["default", "rules (extends base.json)", "overrides[0] (extends base.json)"],
        )

    def test_the_command_line_wins_and_is_named(self):
        result = self.explain(data={"rules": {"size": "off"}}, cli={"size": "error"})
        self.assertEqual((result["severity"], result["set_by"]), ("error", "--rule"))

    def test_the_answer_matches_what_a_check_resolves(self):
        data = {
            "extends": "minimal",
            "rules": {"size*": "error"},
            "overrides": [{"files": ["plugins/kit/*"], "rules": {"size": "warn"}}],
        }
        cfg = policy.load(self.policy(data))
        resolver = build_resolver(cfg, {"size-read": "info"})
        for rule in ("size", "size-read", "runtime-boundary"):
            for path in ("plugins/kit/skills/one", "plugins/other/skills/x"):
                default = registry.by_id()[rule].severity
                expected = resolver.resolve(rule, path, default)[0]
                got = explain.explain(
                    self.root, rule, path, self.root / "policy.json", {"size-read": "info"}
                )["severity"]
                self.assertEqual(got, expected, (rule, path))

    def test_a_setup_rule_cannot_be_changed_and_says_so(self):
        result = self.explain(rule="policy", path=".", data={"rules": {"*": "off"}})
        self.assertEqual((result["severity"], result["set_by"]), ("error", "default"))
        self.assertTrue(any("setup rule" in note for note in result["notes"]))

    def test_a_rule_behind_a_policy_setting_says_it_does_not_run(self):
        result = self.explain(rule="composition-overlap", path="plugins/kit")
        self.assertTrue(any("composition-checks" in note for note in result["notes"]))
        on = self.explain(
            rule="composition-overlap", path="plugins/kit", data={"composition-checks": True}
        )
        self.assertEqual(on["notes"], [])

    def test_a_hidden_prose_suggestion_is_noted_until_a_setting_names_it(self):
        result = self.explain(rule="Skill.Filler", path="plugins/kit/skills/one/SKILL.md")
        self.assertEqual(result["severity"], "info")
        self.assertTrue(any("stays hidden" in note for note in result["notes"]))
        named = self.explain(
            rule="Skill.Filler",
            path="plugins/kit/skills/one/SKILL.md",
            data={"rules": {"Skill.Filler": "info"}},
        )
        self.assertEqual(named["notes"], [])

    def test_an_inline_comment_is_reported_with_its_file_and_does_not_change_the_severity(self):
        skill = self.root / "plugins/kit/skills/one/SKILL.md"
        skill.write_text(skill.read_text() + "<!-- skill-quality-disable size -- legacy -->\n")
        result = self.explain(path="plugins/kit/skills/one/references/a.md")
        self.assertEqual(result["inline"], "plugins/kit/skills/one/SKILL.md")
        self.assertEqual(result["severity"], "warn")
        self.assertIn(
            "disabled by a comment in plugins/kit/skills/one/SKILL.md", explain.render(result)
        )
        self.assertIsNone(self.explain(rule="spec")["inline"])

    def test_a_baseline_entry_is_reported(self):
        base = suppress.Baseline(
            [
                {"rule": "size", "path": "plugins/kit/skills/one"},
                {"rule": "Skill.Filler", "path": "a.md", "subject": "just"},
            ]
        )
        self.assertEqual(self.explain(baseline=base)["baseline"], "covered")
        self.assertEqual(
            self.explain(rule="Skill.Filler", path="a.md", baseline=base)["baseline"], "partly"
        )
        self.assertIsNone(self.explain(rule="spec", baseline=base)["baseline"])

    def test_paths_are_normalised_to_the_repository_relative_form(self):
        data = {"overrides": [{"files": ["plugins/kit/*"], "rules": {"size": "off"}}]}
        for path in ("./plugins/kit/skills/one/", str(self.root / "plugins/kit/skills/one")):
            result = self.explain(path=path, data=data)
            self.assertEqual(
                (result["path"], result["severity"]), ("plugins/kit/skills/one", "off")
            )

    def test_an_unknown_rule_or_a_bad_policy_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, 'unknown rule "nope"'):
            self.explain(rule="nope")
        with self.assertRaises(ValueError):
            self.explain(data={"rules": {"nope": "off"}})
        with self.assertRaises(ValueError):
            self.explain(cli={"size": "fatal"})

    def test_resolver_trace_lists_settings_in_the_order_they_apply(self):
        r = severity.Resolver(
            {"size": "error"},
            [{"files": ["a/*"], "rules": {"size": "off"}}],
            {"size": "warn"},
            known=["size"],
        )
        self.assertEqual(
            [(s.layer, s.severity) for s in r.trace("size", "a/b")],
            [("rules", "error"), ("overrides", "off"), ("--rule", "warn")],
        )
        self.assertEqual(r.resolve("size", "a/b", "info"), ("warn", True))
        self.assertEqual([s.layer for s in r.trace("size", "z/b")], ["rules", "--rule"])


class ExplainCliTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()

    def run_cli(self, *args):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MARKETPLACE_ROOT", "MARKETPLACE_VALIDATION_POLICY")
        }
        return subprocess.run(
            [sys.executable, "-m", "skillkit", "--root", str(self.root), "explain", *args],
            cwd=ACTION,
            env={**env, "PYTHONPATH": str(ACTION)},
            capture_output=True,
            text=True,
        )

    def test_text_json_and_exit_codes(self):
        (self.root / ".skillkit.json").write_text(
            json.dumps({"lint": {"rules": {"size": "error"}}})
        )
        text = self.run_cli("size", "plugins/a/skills/b")
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("severity   error", text.stdout)
        self.assertIn("set by     rules", text.stdout)
        data = json.loads(self.run_cli("size", "plugins/a/skills/b", "--format", "json").stdout)
        self.assertEqual((data["severity"], data["set_by"]), ("error", "rules"))
        overridden = self.run_cli("size", "plugins/a/skills/b", "--rule", "size=off")
        self.assertIn("set by     --rule", overridden.stdout)
        unknown = self.run_cli("nope", "x")
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("unknown rule", unknown.stderr)

    def test_a_baseline_file_is_consulted_automatically(self):
        (self.root / suppress.DEFAULT_BASELINE).write_text(
            json.dumps({"version": 1, "entries": [{"rule": "size", "path": "plugins/a/skills/b"}]})
        )
        self.assertIn(
            "baseline   a baseline entry covers it",
            self.run_cli("size", "plugins/a/skills/b").stdout,
        )
        self.assertNotIn(
            "baseline   a baseline",
            self.run_cli("size", "plugins/a/skills/b", "--no-baseline").stdout,
        )


if __name__ == "__main__":
    unittest.main()
