import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import output
from skillkit.rules import registry

SARIF_LEVELS = {"error", "warning", "note", "none"}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))


def check_sarif(case, log):
    """Hand-written checks for the properties SARIF 2.1.0 and code scanning require."""
    case.assertEqual(log["version"], "2.1.0")
    case.assertTrue(log["$schema"].endswith("sarif-2.1.0.json"))
    case.assertIsInstance(log["runs"], list)
    case.assertEqual(len(log["runs"]), 1)
    run = log["runs"][0]
    driver = run["tool"]["driver"]
    case.assertEqual(driver["name"], "skill-quality")
    rules = driver["rules"]
    ids = [rule["id"] for rule in rules]
    case.assertEqual(len(ids), len(set(ids)), "rule ids are unique")
    for rule in rules:
        case.assertTrue(rule["shortDescription"]["text"].strip(), rule["id"])
        case.assertIn(rule["defaultConfiguration"]["level"], SARIF_LEVELS)
    for result in run["results"]:
        case.assertIsInstance(result["message"]["text"], str)
        case.assertTrue(result["message"]["text"])
        case.assertIn(result["level"], SARIF_LEVELS)
        case.assertIn(result["ruleId"], ids)
        case.assertEqual(rules[result["ruleIndex"]]["id"], result["ruleId"])
        case.assertTrue(result["locations"], "every result has a location")
        for loc in result["locations"]:
            case.assertTrue("physicalLocation" in loc or "logicalLocations" in loc)
            if "physicalLocation" in loc:
                physical = loc["physicalLocation"]
                uri = physical["artifactLocation"]["uri"]
                case.assertFalse(uri.startswith("/") or "\\" in uri or ".." in uri.split("/"), uri)
                if "region" in physical:
                    case.assertGreaterEqual(physical["region"]["startLine"], 1)
                    case.assertGreaterEqual(physical["region"].get("startColumn", 1), 1)
        case.assertRegex(result["partialFingerprints"]["skillQualityFinding/v1"], r"^[0-9a-f]{64}$")


class ValidatorSelfTests(unittest.TestCase):
    """The hand-written SARIF checks must reject what they claim to check."""

    def sample(self):
        return output.sarif(
            [output.Record("spec", "error", "plugins/a/SKILL.md", "bad", 1, 1)],
            Path("/nonexistent"),
        )

    def test_the_structural_checks_reject_broken_logs(self):
        def broken(change):
            log = self.sample()
            change(log)
            with self.assertRaises((AssertionError, KeyError, IndexError)):
                check_sarif(self, log)

        broken(lambda log: log.update(version="2.0.0"))
        broken(lambda log: log["runs"][0]["results"][0].update(level="fatal"))
        broken(lambda log: log["runs"][0]["results"][0].update(ruleId="nope"))
        broken(lambda log: log["runs"][0]["results"][0].update(ruleIndex=0))
        broken(lambda log: log["runs"][0]["results"][0].update(locations=[]))
        broken(
            lambda log: log["runs"][0]["tool"]["driver"]["rules"].append(
                dict(log["runs"][0]["tool"]["driver"]["rules"][0])
            )
        )
        broken(lambda log: log["runs"][0]["results"][0]["message"].update(text=""))


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        write(self.root / "plugins/kit/skills/one/SKILL.md", "---\nname: one\n---\nBody.\n")
        write(self.root / "plugins/kit/skills/one/notes.txt", "x")

    def test_special_characters_are_escaped_in_properties_and_messages(self):
        record = output.Record(
            "a,b", "error", "plugins/kit/skills/one/SKILL.md", "100% bad\nsecond line: here"
        )
        [line] = output.github([record], self.root)
        self.assertEqual(
            line,
            "::error file=plugins/kit/skills/one/SKILL.md,title=a%2Cb::100%25 bad%0Asecond line: here",
        )

    def test_each_severity_maps_to_a_workflow_command_and_prose_keeps_its_position(self):
        records = [
            output.Record("spec", "error", "plugins/kit/skills/one", "bad"),
            output.Record("size", "warn", "plugins/kit/skills/one/SKILL.md", "big"),
            output.Record(
                "Skill.Filler", "info", "plugins/kit/skills/one/SKILL.md", "filler", 3, 7
            ),
        ]
        self.assertEqual(
            output.github(records, self.root),
            [
                "::error file=plugins/kit/skills/one/SKILL.md,title=spec::bad",
                "::warning file=plugins/kit/skills/one/SKILL.md,title=size::big",
                "::notice file=plugins/kit/skills/one/SKILL.md,line=3,col=7,title=Skill.Filler::filler",
            ],
        )

    def test_a_path_with_no_file_is_annotated_without_one_and_keeps_its_name_in_the_message(self):
        [line] = output.github(
            [output.Record("catalog-inventory", "error", "Codex", "mismatch")], self.root
        )
        self.assertEqual(line, "::error title=catalog-inventory::Codex: mismatch")
        [line] = output.github([output.Record("x", "error", "../outside", "m")], self.root)
        self.assertNotIn("file=", line)

    def test_paths_are_relative_to_the_base_when_the_root_is_inside_it(self):
        record = output.Record("size", "warn", "plugins/kit/skills/one/SKILL.md", "big")
        [line] = output.github([record], self.root, self.root.parent)
        self.assertIn(f"file={self.root.name}/plugins/kit/skills/one/SKILL.md", line)
        [elsewhere] = output.github([record], self.root, Path("/nonexistent-base"))
        self.assertIn("file=plugins/kit/skills/one/SKILL.md,", elsewhere)

    def test_sarif_passes_the_structural_checks_with_every_kind_of_result(self):
        records = [
            output.Record("spec", "error", "plugins/kit/skills/one", "bad"),
            output.Record("size", "warn", "plugins/kit/skills/one/SKILL.md", "big"),
            output.Record(
                "Skill.Filler", "info", "plugins/kit/skills/one/SKILL.md", "filler", 3, 7
            ),
            output.Record("catalog-inventory", "error", "Codex", "mismatch"),
            output.Record(
                output.LINKS_RULE,
                "warn",
                "plugins/kit/skills/one/SKILL.md",
                "./x.md: Cannot find file",
            ),
        ]
        log = output.sarif(records, self.root)
        check_sarif(self, log)
        levels = [r["level"] for r in log["runs"][0]["results"]]
        self.assertEqual(levels, ["error", "warning", "note", "error", "warning"])
        first = log["runs"][0]["results"][0]
        self.assertEqual(
            first["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
            "plugins/kit/skills/one/SKILL.md",
        )
        self.assertEqual(
            log["runs"][0]["results"][2]["locations"][0]["physicalLocation"]["region"],
            {"startLine": 3, "startColumn": 7},
        )
        self.assertEqual(
            log["runs"][0]["results"][3]["locations"][0]["logicalLocations"][0]["name"], "Codex"
        )
        json.dumps(log)

    def test_sarif_carries_the_registry_metadata_for_every_rule(self):
        log = output.sarif([], self.root)
        by_id = {rule["id"]: rule for rule in log["runs"][0]["tool"]["driver"]["rules"]}
        for rule in registry.all_rules():
            descriptor = by_id[rule.id]
            self.assertEqual(descriptor["shortDescription"]["text"], rule.summary)
            self.assertEqual(descriptor["properties"]["scope"], rule.scope)
            self.assertEqual(descriptor["properties"]["check"], rule.check)
            self.assertEqual(
                descriptor["defaultConfiguration"]["level"], output.SARIF_LEVELS[rule.severity]
            )
        self.assertEqual(by_id["skill-action-name"]["properties"]["policy"], "enforce-action-names")
        self.assertIs(by_id["policy"]["properties"]["setup"], True)
        self.assertEqual(log["runs"][0]["results"], [])

    def test_fingerprints_are_stable_and_differ_by_finding(self):
        a = output.Record("size", "warn", "p", "m")
        first, again, other = (
            output.sarif([r], self.root)["runs"][0]["results"][0]["partialFingerprints"]
            for r in (a, a, output.Record("size", "warn", "q", "m"))
        )
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)

    def test_prose_and_link_records(self):
        prose = {
            "findings": {
                "a.md": [
                    {
                        "rule": "Skill.Filler",
                        "level": "suggestion",
                        "message": "m",
                        "line": 2,
                        "column": 4,
                    }
                ]
            }
        }
        self.assertEqual(
            output.from_prose(prose), [output.Record("Skill.Filler", "info", "a.md", "m", 2, 4)]
        )
        links = {
            "a.md": [{"url": "./gone.md", "status": {"text": "Cannot find file"}}, {"url": "b"}]
        }
        self.assertEqual(
            [r.message for r in output.from_links(links)],
            ["./gone.md: Cannot find file", "b: broken"],
        )


class CliTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        manifest = {"name": "demo", "version": "1.0.0", "skills": "./skills/"}
        write(self.root / "plugins/demo/.codex-plugin/plugin.json", manifest)
        write(self.root / "plugins/demo/.claude-plugin/plugin.json", manifest)
        write(
            self.root / "plugins/demo/skills/one/SKILL.md",
            "---\nname: wrong\ndescription: Use when testing.\n---\nThis is basically just a note.\n[gone](./gone.md)\n",
        )
        write(
            self.root / ".agents/plugins/marketplace.json",
            {"plugins": [{"name": "demo", "source": {"path": "./plugins/demo"}}]},
        )
        write(
            self.root / ".claude-plugin/marketplace.json",
            {"plugins": [{"name": "demo", "source": "./plugins/demo"}]},
        )
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)

    def run_cli(self, *args, command="check"):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MARKETPLACE_ROOT", "MARKETPLACE_VALIDATION_POLICY")
        }
        return subprocess.run(
            [sys.executable, "-m", "skillkit", "--root", str(self.root), command, *args],
            cwd=self.root,
            env={**env, "PYTHONPATH": str(ACTION)},
            capture_output=True,
            text=True,
        )

    def test_github_format_prints_annotations_then_the_text_report(self):
        run = self.run_cli("--format", "github", "--rule", "Skill.Filler=warn")
        self.assertEqual(run.returncode, 1, run.stderr)
        lines = run.stdout.splitlines()
        annotations = [line for line in lines if line.startswith("::")]
        self.assertTrue(
            any(
                re.match(r"::error file=plugins/demo/skills/one/SKILL.md,title=spec::", a)
                for a in annotations
            ),
            annotations,
        )
        self.assertTrue(
            any(
                re.match(
                    r"::warning file=plugins/demo/skills/one/SKILL.md,line=\d+,col=\d+,title=Skill\.",
                    a,
                )
                for a in annotations
            ),
            annotations,
        )
        self.assertTrue(any("title=links::" in a for a in annotations), annotations)
        self.assertTrue(any(line.startswith("specification") for line in lines))
        self.assertTrue(
            all(
                lines.index(a)
                < lines.index(next(line for line in lines if line.startswith("scope")))
                for a in annotations
            )
        )

    def test_sarif_format_is_valid_json_with_results_for_each_check(self):
        run = self.run_cli("--format", "sarif", "--rule", "Skill.Filler=warn")
        self.assertEqual(run.returncode, 1, run.stderr)
        log = json.loads(run.stdout)
        check_sarif(self, log)
        found = {r["ruleId"] for r in log["runs"][0]["results"]}
        self.assertTrue({"spec", "links"} <= found, found)
        self.assertTrue(any(rule.startswith("Skill.") for rule in found), found)

    def test_output_writes_the_file_and_prints_the_text_report_for_other_formats(self):
        target = self.root / "out" / "report.sarif"
        run = self.run_cli("--format", "sarif", "--output", str(target))
        self.assertEqual(
            run.returncode, 2, "the directory does not exist, which is a setup problem"
        )
        target.parent.mkdir()
        run = self.run_cli("--format", "sarif", "--output", str(target))
        self.assertEqual(run.returncode, 1, run.stderr)
        check_sarif(self, json.loads(target.read_text()))
        self.assertTrue(run.stdout.startswith("scope"), run.stdout)
        text = self.run_cli("--output", str(self.root / "text.txt"))
        self.assertEqual(text.stdout, "")
        self.assertIn("specification", (self.root / "text.txt").read_text())

    def test_text_and_json_reports_are_unchanged_by_the_new_formats(self):
        report = json.loads(self.run_cli("--format", "json").stdout)
        self.assertLessEqual(
            {"checks", "command", "scope", "scope_reason", "targets", "version"}, set(report)
        )
        self.assertLessEqual(
            set(report),
            {
                "checks",
                "command",
                "scope",
                "scope_reason",
                "targets",
                "version",
                "revision",
                "target_sha256",
            },
        )
        self.assertNotIn("records", json.dumps(report))
        self.assertTrue(self.run_cli().stdout.startswith("scope           marketplace"))

    def test_lint_supports_github_and_sarif(self):
        github = self.run_cli(
            "--files", "plugins/demo/skills/one/SKILL.md", "--format", "github", command="lint"
        )
        self.assertTrue(
            any(line.startswith("::") and ",line=" in line for line in github.stdout.splitlines()),
            github.stdout,
        )
        log = json.loads(
            self.run_cli(
                "--files", "plugins/demo/skills/one/SKILL.md", "--format", "sarif", command="lint"
            ).stdout
        )
        check_sarif(self, log)
        self.assertTrue(log["runs"][0]["results"])

    def test_the_action_entry_point_prints_annotations_and_writes_sarif_only_when_asked(self):
        env = {k: v for k, v in os.environ.items() if k != "MARKETPLACE_ROOT"}
        base = {**env, "PYTHONPATH": str(ACTION), "MARKETPLACE_ROOT": str(self.root)}
        plain = subprocess.run(
            [sys.executable, "-m", "skillkit", "marketplace"],
            cwd=self.root,
            env=base,
            capture_output=True,
            text=True,
        )
        self.assertNotIn("::error", plain.stdout)
        self.assertFalse((self.root / "quality.sarif").exists())
        asked = subprocess.run(
            [sys.executable, "-m", "skillkit", "marketplace"],
            cwd=self.root,
            env={**base, "MARKETPLACE_ANNOTATIONS": "true", "MARKETPLACE_SARIF": "quality.sarif"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(asked.returncode, plain.returncode)
        self.assertIn("::error file=plugins/demo/skills/one/SKILL.md,title=spec::", asked.stdout)
        check_sarif(self, json.loads((self.root / "quality.sarif").read_text()))


if __name__ == "__main__":
    unittest.main()
