import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import marketplace, policy
from skillkit import rules as rule_runner
from skillkit.findings import Findings
from skillkit.rules import composition, ids, run_rules
from skillkit.rules.context import Context


class Marketplace:
    """A throwaway marketplace on disk."""

    def __init__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def skill(self, plugin, name, description, body="Do the work.\n", references=None):
        folder = self.root / "plugins" / plugin / "skills" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n{body}"
        )
        for relative, text in (references or {}).items():
            path = folder / "references" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return folder / "SKILL.md"

    def run(self, check, *args):
        findings = Findings()
        ctx = Context(root=self.root, cfg={}, directory="plugins", target=None, findings=findings)
        skills = sorted((self.root / "plugins").glob("*/skills/*/SKILL.md"))
        check(ctx, skills, *args)
        return list(findings.advisories)


class OverlapTests(unittest.TestCase):
    def setUp(self):
        self.market = Marketplace()
        self.addCleanup(self.market.dir.cleanup)

    def test_near_identical_descriptions_are_flagged(self):
        text = "Investigate failed automation runs using traces and service logs then report the earliest cause"
        self.market.skill("qa", "investigate-run", text)
        self.market.skill("qa", "diagnose-run", text + " clearly")
        warnings = self.market.run(composition.check_overlap)
        self.assertEqual([w.rule for w in warnings], [ids.COMPOSITION_OVERLAP])
        self.assertIn("diagnose-run and investigate-run", warnings[0].message)

    def test_different_descriptions_and_short_ones_are_not(self):
        self.market.skill(
            "qa",
            "one",
            "Investigate failed automation runs using traces and service logs then report causes",
        )
        self.market.skill(
            "qa",
            "two",
            "Design regression coverage for new endpoints from requirements and acceptance criteria",
        )
        self.market.skill("qa", "three", "Verify fix")
        self.market.skill("qa", "four", "Verify fix")
        self.assertEqual(self.market.run(composition.check_overlap), [])

    def test_family_vocabulary_is_ignored_in_a_large_marketplace(self):
        template = "Request an office service by filling the approved form for the facilities team and submit it for approval"
        for index, topic in enumerate(
            ("parking", "rental", "catering", "repair", "visitor", "badge", "locker", "desk")
        ):
            self.market.skill(
                "office",
                f"request-{topic}",
                f"{template} {topic} {topic} unique{index}word extra{index}term",
            )
        self.assertEqual(self.market.run(composition.check_overlap), [])

    def test_a_real_duplicate_still_shows_in_a_large_marketplace(self):
        template = "Request an office service by filling the approved form for the facilities team and submit it for approval"
        for index in range(7):
            self.market.skill(
                "office",
                f"request-{index}",
                f"{template} topic{index} unique{index}word extra{index}term",
            )
        same = "Sync the deposit feature configuration between the staging and production analytics environments after review"
        self.market.skill("ml", "sync-a", same)
        self.market.skill("ml", "sync-b", same + " nightly")
        warnings = self.market.run(composition.check_overlap)
        self.assertEqual(len(warnings), 1)
        self.assertIn("sync-a and sync-b", warnings[0].message)


class DriftTests(unittest.TestCase):
    LINES = "".join(
        f"Rule number {n} says to check the evidence before naming a cause.\n" for n in range(12)
    )

    def setUp(self):
        self.market = Marketplace()
        self.addCleanup(self.market.dir.cleanup)

    def test_identical_copies_are_intentional_and_not_flagged(self):
        self.market.skill("qa", "a", "Skill a.", references={"taxonomy.md": self.LINES})
        self.market.skill("qa", "b", "Skill b.", references={"taxonomy.md": self.LINES})
        self.assertEqual(self.market.run(composition.check_drift), [])

    def test_diverged_copies_are_flagged(self):
        changed = self.LINES.replace("Rule number 3", "Changed rule").replace(
            "Rule number 7", "Another change"
        )
        self.market.skill("qa", "a", "Skill a.", references={"taxonomy.md": self.LINES})
        self.market.skill("qa", "b", "Skill b.", references={"taxonomy.md": changed})
        warnings = self.market.run(composition.check_drift)
        self.assertEqual([w.rule for w in warnings], [ids.COMPOSITION_DRIFT])
        self.assertIn("taxonomy.md", warnings[0].message)

    def test_unrelated_files_with_the_same_name_and_tiny_files_are_not_flagged(self):
        self.market.skill("qa", "a", "Skill a.", references={"notes.md": self.LINES})
        self.market.skill(
            "qa",
            "b",
            "Skill b.",
            references={
                "notes.md": "".join(
                    f"Totally different line {n} about something else.\n" for n in range(12)
                )
            },
        )
        self.market.skill("qa", "c", "Skill c.", references={"tiny.md": "one\ntwo\n"})
        self.market.skill("qa", "d", "Skill d.", references={"tiny.md": "one\nthree\n"})
        self.assertEqual(self.market.run(composition.check_drift), [])

    def test_copies_in_different_plugins_are_not_compared(self):
        changed = self.LINES.replace("Rule number 3", "Changed rule")
        self.market.skill("qa", "a", "Skill a.", references={"taxonomy.md": self.LINES})
        self.market.skill("dev", "b", "Skill b.", references={"taxonomy.md": changed})
        self.assertEqual(self.market.run(composition.check_drift), [])


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.market = Marketplace()
        self.addCleanup(self.market.dir.cleanup)

    def run_check(self):
        return self.market.run(composition.check_handoffs, {"qa"})

    def test_a_named_skill_that_does_not_exist_is_flagged(self):
        self.market.skill(
            "qa",
            "verify-fix",
            "Verify.",
            body="Then hand off to the `ghost-skill` skill when done.\n",
        )
        warnings = self.run_check()
        self.assertEqual([w.rule for w in warnings], [ids.COMPOSITION_HANDOFF])
        self.assertIn("ghost-skill", warnings[0].message)

    def test_existing_skills_and_qualified_names_resolve(self):
        self.market.skill(
            "qa",
            "verify-fix",
            "Verify.",
            body="Use the `investigate-failure` skill, or skill `qa/investigate-failure`.\n",
        )
        self.market.skill("qa", "investigate-failure", "Investigate.")
        self.assertEqual(self.run_check(), [])

    def test_a_bare_use_of_a_hyphenated_word_is_not_a_handoff(self):
        self.market.skill(
            "qa",
            "verify-fix",
            "Verify.",
            body="Use `read-only` sandbox mode. Upload with `lib-storage`.\n",
        )
        self.assertEqual(self.run_check(), [])

    def test_a_near_miss_of_a_real_skill_name_is_flagged_with_a_suggestion(self):
        self.market.skill("qa", "investigate-failure", "Investigate.")
        self.market.skill("qa", "verify-fix", "Verify.", body="Run `investigate-failures` first.\n")
        warnings = self.run_check()
        self.assertEqual(len(warnings), 1)
        self.assertIn("did you mean `investigate-failure`", warnings[0].message)

    def test_names_of_local_files_and_plugins_are_not_flagged(self):
        self.market.skill(
            "qa",
            "verify-fix",
            "Verify.",
            body="See `failure-taxonomy` and the `qa` skill.\n",
            references={"failure-taxonomy.md": "x\n"},
        )
        self.assertEqual(self.run_check(), [])

    def test_references_are_scanned_too(self):
        self.market.skill(
            "qa",
            "verify-fix",
            "Verify.",
            references={"next.md": "Pass the result to the `ghost-skill` skill.\n"},
        )
        warnings = self.run_check()
        self.assertEqual(len(warnings), 1)
        self.assertTrue(warnings[0].path.endswith("next.md"))


class ReportTests(unittest.TestCase):
    def result(self, advisories):
        return {
            "status": "PASS",
            "failed": 0,
            "warnings": 0,
            "findings": [],
            "detail": "",
            "size_findings": [],
            "advisories": len(advisories),
            "advisory_findings": advisories,
        }

    def test_advisories_become_a_cross_skill_warning_that_says_review_was_not_run(self):
        records = marketplace.checks([self.result(["composition-overlap plugins/a: overlaps"])])
        record = records["cross_skill"]
        self.assertEqual(record["status"], "WARNING")
        self.assertIn("semantic cross-skill review was not run", record["detail"])
        self.assertEqual(records["writing"]["status"], "NOT_RUN")
        self.assertEqual(records["writing"]["size_warnings"], 0)

    def test_a_clean_run_makes_no_cross_skill_record(self):
        self.assertNotIn("cross_skill", marketplace.checks([self.result([])]))

    def test_an_older_result_without_advisory_keys_still_works(self):
        older = {
            "status": "PASS",
            "failed": 0,
            "warnings": 0,
            "findings": [],
            "detail": "",
            "size_findings": [],
        }
        self.assertNotIn("cross_skill", marketplace.checks([older]))


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.market = Marketplace()
        self.addCleanup(self.market.dir.cleanup)
        self.market.skill(
            "qa", "verify-fix", "Verify.", body="Hand off to the `ghost-skill` skill.\n"
        )

    def write_policy(self, **settings):
        path = self.market.root / "policy.json"
        path.write_text(json.dumps({"extends": "default", **settings}))
        return path

    def run_rules(self, path):
        # Catalogue and manifest rules have their own tests; isolate the wiring of the new rules.
        catalog = rule_runner.catalog
        with (
            patch.object(catalog, "load_catalogs", return_value=[]),
            patch.object(catalog, "collect_plugin_names", return_value={"qa"}),
            patch.object(catalog, "check_plugin"),
            patch.object(catalog, "check_catalog_inventory"),
        ):
            return run_rules(self.market.root, None, path)

    def composition_warnings(self, path):
        return [
            w for w in self.run_rules(path).findings.advisories if w.rule.startswith("composition-")
        ]

    def test_the_checks_are_off_by_default(self):
        self.assertEqual(self.composition_warnings(self.write_policy()), [])

    def test_the_policy_flag_turns_them_on_and_they_only_advise(self):
        result = self.run_rules(self.write_policy(**{"composition-checks": True}))
        self.assertEqual([a.rule for a in result.findings.advisories], [ids.COMPOSITION_HANDOFF])
        # Never an error, and never counted as a size recommendation.
        self.assertFalse([e for e in result.findings.errors if e.rule.startswith("composition-")])
        self.assertFalse([w for w in result.findings.warnings if w.rule.startswith("composition-")])

    def test_the_flag_must_be_boolean(self):
        with self.assertRaises(policy.PolicyError):
            policy.load(self.write_policy(**{"composition-checks": "yes"}))


if __name__ == "__main__":
    unittest.main()
