import re
import sys
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import policy
from skillkit.rules import ids, registry

RULES_DIR = ACTION / "src" / "skillkit" / "rules"
CHANNELS = {"fail": "error", "warn": "warn", "advise": "warn"}


def id_constants():
    """The rule ids defined in ids.py: its upper-case string constants."""
    return {value for name, value in vars(ids).items() if name.isupper() and isinstance(value, str)}


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.rules = registry.by_id()

    def test_every_id_in_ids_py_is_registered_and_nothing_else_is_invented(self):
        built_in = {rule.id for rule in registry.all_rules() if rule.check != "prose"}
        self.assertEqual(
            sorted(id_constants() - built_in), [], "add the missing rules to the registry"
        )
        self.assertEqual(
            sorted(built_in - id_constants()), [], "a registry rule has no id in ids.py"
        )

    def test_every_built_in_prose_rule_is_registered_with_its_level(self):
        files = sorted((ACTION / "src" / "skillkit" / "data" / "styles").glob("*/*.json"))
        self.assertGreater(len(files), 10)
        for path in files:
            rule = self.rules[f"{path.parent.name}.{path.stem}"]
            self.assertEqual(rule.check, "prose")
            self.assertIn(rule.severity, registry.SEVERITIES)

    def test_rule_ids_are_unique(self):
        listed = [rule.id for rule in registry.all_rules()]
        self.assertEqual(len(listed), len(set(listed)))

    def test_metadata_is_well_formed(self):
        for rule in registry.all_rules():
            self.assertIn(rule.severity, registry.SEVERITIES, rule.id)
            self.assertIn(rule.check, registry.CHECKS, rule.id)
            self.assertTrue(rule.summary.strip(), rule.id)
            if rule.policy:
                self.assertIn(
                    rule.policy, policy.FLAGS, f"{rule.id} names an unknown policy setting"
                )

    def test_setup_rules_are_exactly_the_ones_that_mean_the_check_could_not_run(self):
        flagged = {rule.id for rule in registry.all_rules() if rule.setup}
        self.assertEqual(flagged, set(ids.INCOMPLETE))

    def test_default_severity_matches_how_the_rule_actually_reports(self):
        """Compare each rule's default with the call that raises it: fail is an error, warn and advise are warnings."""
        raised: dict[str, set[str]] = {}
        for path in sorted(RULES_DIR.glob("*.py")):
            for kind, name in re.findall(
                r"\b(fail|warn|advise)\(\s*ids\.([A-Z_]+)", path.read_text(encoding="utf-8")
            ):
                raised.setdefault(getattr(ids, name), set()).add(CHANNELS[kind])
        self.assertGreater(len(raised), 30)
        for rule_id, severities in raised.items():
            self.assertEqual(len(severities), 1, f"{rule_id} is raised at more than one severity")
            self.assertEqual(self.rules[rule_id].severity, next(iter(severities)), rule_id)

    def test_every_rule_has_a_scope_and_the_documented_examples_hold(self):
        for rule in registry.all_rules():
            self.assertIn(rule.scope, registry.SCOPES, rule.id)
        expected = {
            "repo": [
                "catalog-inventory",
                "catalog-entry",
                "duplicate-skill",
                "retired-id",
                "retired-route",
                "root-skills",
            ],
            "plugin": [
                "manifest-name",
                "manifest-version-parity",
                "plugin-skills",
                "composition-drift",
                "composition-overlap",
            ],
            "skill": [
                "spec",
                "size",
                "runtime-boundary",
                "skill-name",
                "provenance-guide",
                "Skill.Filler",
            ],
        }
        for scope, rule_ids in expected.items():
            for rule_id in rule_ids:
                self.assertEqual(self.rules[rule_id].scope, scope, rule_id)
        self.assertTrue(all(r.scope == "skill" for r in registry.all_rules() if r.check == "prose"))

    def test_composition_rules_are_gated_by_the_composition_setting(self):
        for rule in registry.all_rules():
            if rule.id.startswith("composition-"):
                self.assertEqual(rule.policy, "composition-checks", rule.id)
                self.assertEqual(rule.check, "cross_skill")


if __name__ == "__main__":
    unittest.main()
