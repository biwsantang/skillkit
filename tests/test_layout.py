"""Compatibility checks for separate and inline maintainer paths."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skillkit import layout, policy
from skillkit.findings import Findings
from skillkit.rules import build_resolver, contracts, maintainer, provenance, run_rules
from skillkit.rules.context import Context


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "plugins/kit/skills/make"
        self.skill.mkdir(parents=True)
        self.skill_file = self.skill / "SKILL.md"
        self.skill_file.write_text("---\nname: make\ndescription: Make things.\n---\nBody\n")

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return target

    def context(self, selected="separate", folders=None):
        return Context(
            self.root,
            {},
            "plugins",
            None,
            Findings(),
            selected,
            folders or dict(layout.DEFAULT_FOLDERS),
        )

    def test_detection_and_custom_paths(self):
        self.assertEqual(layout.detect(self.root), "inline")
        self.write("docs/kit/unrelated.md", "ordinary project documentation")
        self.assertEqual(layout.detect(self.root), "inline")
        self.write("documentation/skills/kit/make.md", "doc")
        cfg = {"docs-folder": "documentation/skills"}
        self.assertEqual(layout.detect(self.root, cfg), "separate")
        place = layout.locate("plugins/kit/skills/make/SKILL.md", layout.folders(cfg))
        self.assertEqual(place.separate.doc, "documentation/skills/kit/make.md")
        self.assertEqual(place.inline.doc, "plugins/kit/skills/make/maintainer/MAINTAINER.md")

    def test_guide_and_provenance_use_separate_path_and_report_skill(self):
        headings = "\n".join(
            f"## {h}\n" + ("No material external source.\n" if h == "Provenance" else "")
            for h in maintainer.REQUIRED_HEADINGS
        )
        guide = f"---\nprovenance: original\nreviewed: 2026-01-01\n---\n{headings}\nNo material external source.\n"
        self.write("docs/kit/make.md", guide)
        ctx = self.context()
        maintainer.check_maintainer_artifacts(ctx, [self.skill_file])
        provenance.check_provenance(ctx, self.skill, "plugins/kit/skills/make")
        self.assertEqual(ctx.findings.errors, [])
        self.write("docs/kit/make.md", "")
        provenance.check_provenance(ctx, self.skill, "plugins/kit/skills/make")
        self.assertEqual(ctx.findings.errors[-1].path, "plugins/kit/skills/make")

    def test_separate_composition_and_inline_maintainer_detection(self):
        self.write("specs/kit/composition.json", json.dumps({"version": 2}))
        (self.skill / "maintainer").mkdir()
        ctx = self.context()
        contracts.check_contracts(ctx, [self.skill_file])
        maintainer.check_maintainer_artifacts(ctx, [self.skill_file])
        self.assertTrue(
            any(
                x.rule == "composition-contract" and x.path == "plugins/kit"
                for x in ctx.findings.errors
            )
        )
        self.assertTrue(
            any(
                x.rule == "maintainer-hidden" and x.path == "plugins/kit/skills/make"
                for x in ctx.findings.errors
            )
        )

    def test_separate_composition_cases_count_towards_coverage(self):
        data = {
            "version": 1,
            "skills": {"make": {}},
            "workflows": {"build": {"owner": "make", "steps": [{"id": "make", "skill": "make"}]}},
        }
        self.write("specs/kit/composition.json", json.dumps(data))
        self.write(
            "evals/kit/composition.json", json.dumps({"cases": [{"id": "build-end-to-end"}]})
        )
        ctx = self.context()
        contracts.check_contracts(ctx, [self.skill_file])
        self.assertFalse(ctx.findings.errors)
        self.assertFalse([f for f in ctx.findings.advisories if f.rule == "composition-coverage"])

    def test_invalid_composition_does_not_crash_when_finding_is_not_an_error(self):
        for severity in ("warn", "off"):
            with self.subTest(severity=severity):
                self.write("specs/kit/composition.json", "{invalid json")
                ctx = self.context()
                ctx.findings.resolver = build_resolver(
                    {"rules": {"composition-contract": severity}}
                )
                contracts.check_contracts(ctx, [self.skill_file])
                self.assertEqual(
                    len(ctx.findings.warnings) + len(ctx.findings.advisories),
                    int(severity == "warn"),
                )

    def test_orphan_entries_are_detected_without_flagging_unrelated_docs(self):
        self.write("docs/adr/decision.md", "unrelated")
        self.write("docs/kit/missing.md", "orphan")
        self.write("evals/missing-plugin/case/suite.json", "{}")
        ctx = self.context()
        maintainer.check_maintainer_artifacts(ctx, [self.skill_file])
        paths = {item.path for item in ctx.findings.errors if item.rule == "maintainer-orphan"}
        self.assertEqual(paths, {"docs/kit/missing.md", "evals/missing-plugin"})

    def test_policy_rejects_paths_inside_plugins_or_escaping_via_symlinks(self):
        for destination in (self.root / "plugins", self.root.parent):
            link = self.root / "linked"
            if link.exists() or link.is_symlink():
                link.unlink()
            link.symlink_to(destination, target_is_directory=True)
            config = self.write("policy.json", json.dumps({"docs-folder": "linked"}))
            result = run_rules(self.root, policy_path=config)
            self.assertTrue(any(finding.rule == "policy" for finding in result.findings.errors))

    def test_policy_reports_symlink_loop_as_configuration_error(self):
        (self.root / "loop").symlink_to("loop")
        config = self.write("policy.json", json.dumps({"docs-folder": "loop"}))
        result = run_rules(self.root, policy_path=config)
        self.assertTrue(any(finding.rule == "policy" for finding in result.findings.errors))

    def test_policy_rejects_invalid_folders_and_layout(self):
        for data in (
            {"layout": "other"},
            {"docs-folder": "../outside"},
            {"docs-folder": "."},
            {"docs-folder": "docs//skills"},
            {"docs-folder": "evals/child"},
        ):
            with self.subTest(data=data), self.assertRaises(policy.PolicyError):
                policy.load(self.write("policy.json", json.dumps(data)))


if __name__ == "__main__":
    unittest.main()
