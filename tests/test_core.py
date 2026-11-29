import argparse
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import core as quality
from skillkit import reports


class UnifiedReportTests(unittest.TestCase):
    def setUp(self):
        # Hermetic: never read the repository these tests live in.
        self.market = tempfile.TemporaryDirectory()
        self.addCleanup(self.market.cleanup)
        skill = Path(self.market.name) / "plugins/kit/skills/one"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: one\ndescription: Use when testing.\n---\nRead the file.\n"
        )
        evaluator = (
            Path(self.market.name) / "plugins/kit/skills/evaluate-awesome-skill/scripts/evaluate.py"
        )
        evaluator.parent.mkdir(parents=True)
        evaluator.write_text("")  # discovery stub; the runner itself is patched out
        patcher = patch.object(quality, "ROOT", Path(self.market.name).resolve())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_merge_requires_matching_scope_and_preserves_unknowns(self):
        def report(checks, scope="marketplace", targets=None):
            return {
                "version": 1,
                "command": "check",
                "scope": scope,
                "targets": targets,
                "checks": checks,
            }

        spec = {"name": "specification", "status": "PASS"}
        links = {"name": "links", "status": "WARNING", "errors": 1}
        merged = reports.merge([report([spec]), report([links])])
        results = {x["name"]: x for x in merged["checks"]}
        self.assertEqual(results["specification"]["status"], "PASS")
        self.assertEqual(results["links"]["status"], "WARNING")
        self.assertEqual(results["behavior"]["status"], "NOT_RUN")
        with self.assertRaises(ValueError):
            reports.merge([report([spec]), report([links], "targeted", ["plugins/x"])])
        with self.assertRaises(ValueError):
            reports.merge([report([spec]), report([spec])])
        with self.assertRaises(ValueError):
            reports.merge([report([{"name": "links", "status": "UNKNOWN"}])])

    def test_missing_rule_backend_cannot_claim_coverage(self):
        result = {
            "status": "ERROR",
            "failed": None,
            "findings": [],
            "detail": "missing validator",
            "warnings": None,
            "size_findings": [],
        }
        checks = quality.marketplace.checks([result])
        self.assertEqual(checks["specification"]["status"], "ERROR")
        self.assertEqual(checks["specification"]["coverage"]["spec"], "UNKNOWN")
        self.assertEqual(checks["writing"]["status"], "NOT_RUN")

    def test_skipped_checks_are_not_passes(self):
        args = argparse.Namespace(skip_spec=True, lychee=None)
        result = quality.check(args)
        statuses = {key: value["status"] for key, value in result.items()}
        self.assertIn(statuses.pop("links"), ("PASS", "WARNING"))
        self.assertIn(statuses.pop("prose"), ("PASS", "WARNING", "FAIL"))
        self.assertEqual(
            statuses, {name: "NOT_RUN" for name in quality.LEVELS if name not in ("links", "prose")}
        )

    def test_marketplace_report_preserves_size_findings(self):
        args = argparse.Namespace(skip_spec=False, lychee=None)
        output = (
            "📦 Validating: example/one\n  ⚠️  Metadata ~ 120 tokens\n⚠️ Warnings: 1 (token limits)\n"
        )
        with (
            patch.object(
                quality.marketplace,
                "run",
                return_value={
                    "status": "PASS",
                    "failed": 0,
                    "findings": [],
                    "detail": "",
                    "warnings": 1,
                    "size_findings": [{"skill": "example/one", "message": "Metadata ~ 120 tokens"}],
                },
            ),
            patch.object(
                quality, "invoke", return_value=subprocess.CompletedProcess([], 0, output, "")
            ),
        ):
            result = quality.check(args)
        self.assertEqual(result["specification"]["status"], "PASS")
        self.assertEqual(result["writing"]["status"], "WARNING")
        self.assertEqual(result["writing"]["findings"][0]["skill"], "example/one")
        self.assertEqual(result["security"]["status"], "NOT_RUN")

    def test_offline_link_findings_are_advisory_and_retained(self):
        skill = Path(self.market.name) / "plugins/kit/skills/one/SKILL.md"
        skill.write_text(skill.read_text() + "[missing](not-found.md)\n")
        args = argparse.Namespace(skip_spec=True)
        result = quality.check(args)
        self.assertEqual(result["links"]["status"], "WARNING")
        self.assertEqual(result["specification"]["status"], "NOT_RUN")

    def test_link_scanner_failure_is_not_a_clean_report(self):
        args = argparse.Namespace(skip_spec=True)
        with patch.object(quality.links, "check_files", side_effect=ValueError("bad input")):
            self.assertEqual(quality.check(args)["links"]["status"], "ERROR")

    def test_cli_emits_json_warning_without_claiming_other_checks_passed(self):
        skill = Path(self.market.name) / "plugins/kit/skills/one/SKILL.md"
        skill.write_text(skill.read_text() + "[missing](not-found.md)\n")
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                self.market.name,
                "check",
                "--skip-spec",
                "--format",
                "json",
            ],
            cwd=ACTION,
            env={"PYTHONPATH": str(ACTION), "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        statuses = {entry["name"]: entry["status"] for entry in json.loads(run.stdout)["checks"]}
        self.assertEqual(statuses["links"], "WARNING")
        self.assertEqual(statuses["specification"], "NOT_RUN")
        self.assertEqual(statuses["security"], "NOT_RUN")

    def test_targeted_standard_validation_reports_partial_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            skill = root / "plugins/demo/skills/one"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("synthetic")
            args = argparse.Namespace(
                skip_spec=False, lychee=None, targets=["plugins/demo/skills/one"]
            )

            def run(command, cwd):
                output = "skills-ref v1" if command[-1] == "list" else "valid"
                return subprocess.CompletedProcess(command, 0, output, "")

            with (
                patch.object(quality, "ROOT", root),
                patch.object(quality, "invoke", side_effect=run),
                patch.object(
                    quality.marketplace,
                    "run",
                    return_value={
                        "status": "PASS",
                        "failed": 0,
                        "findings": [],
                        "detail": "",
                        "warnings": 0,
                        "size_findings": [],
                    },
                ),
            ):
                result = quality.check(args)
            self.assertEqual(result["specification"]["status"], "PASS")
            self.assertEqual(result["specification"]["coverage"]["marketplace_policy"], "PARTIAL")
            self.assertEqual(
                result["specification"]["coverage"]["plugin_manifest"], "TARGET_PLUGIN"
            )
            self.assertEqual(result["writing"]["status"], "NOT_RUN")

    def test_staged_selection_falls_back_for_shared_or_deleted_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "plugins/demo/skills/one"
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text("example")
            args = argparse.Namespace(staged=True)
            selected = b"plugins/demo/skills/one/SKILL.md\0"
            with (
                patch.object(quality, "ROOT", root),
                patch.object(quality, "git_command", side_effect=[selected, b"", b"", b""]),
            ):
                self.assertEqual(quality.changed_targets(args)[0], ["plugins/demo/skills/one"])
            with (
                patch.object(quality, "ROOT", root),
                patch.object(
                    quality,
                    "git_command",
                    side_effect=[selected + b".marketplace-validation.json\0", b"", b""],
                ),
            ):
                self.assertIsNone(quality.changed_targets(args)[0])
            with (
                patch.object(quality, "ROOT", root),
                patch.object(
                    quality,
                    "git_command",
                    side_effect=[
                        b"plugins/demo/skills/one/removed.md\0",
                        b"plugins/demo/skills/one/removed.md\0",
                        b"",
                    ],
                ),
            ):
                self.assertIsNone(quality.changed_targets(args)[0])
            with (
                patch.object(quality, "ROOT", root),
                patch.object(quality, "git_command", side_effect=[selected, b"", selected]),
                self.assertRaisesRegex(ValueError, "unstaged"),
            ):
                quality.changed_targets(args)
            with (
                patch.object(quality, "ROOT", root),
                patch.object(
                    quality,
                    "git_command",
                    side_effect=[selected, b"", b"plugins/demo/skills/one/references/other.md\0"],
                ),
                self.assertRaisesRegex(ValueError, "unstaged"),
            ):
                quality.changed_targets(args)
            with (
                patch.object(quality, "ROOT", root),
                patch.object(
                    quality,
                    "git_command",
                    side_effect=[
                        selected,
                        b"",
                        b"",
                        b"plugins/demo/skills/one/references/untracked.md\0",
                    ],
                ),
                self.assertRaisesRegex(ValueError, "untracked"),
            ):
                quality.changed_targets(args)

    def test_changed_selection_against_real_git_index_and_base(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            skill = root / "plugins/demo/skills/one"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("initial")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    "initial",
                ],
                cwd=root,
                check=True,
            )
            base = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip()
            (skill / "SKILL.md").write_text("changed")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            with patch.object(quality, "ROOT", root):
                self.assertEqual(
                    quality.changed_targets(argparse.Namespace(staged=True))[0],
                    ["plugins/demo/skills/one"],
                )
                (skill / "untracked.md").write_text("not staged")
                with self.assertRaisesRegex(ValueError, "untracked"):
                    quality.changed_targets(argparse.Namespace(staged=True))
                (skill / "untracked.md").unlink()
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "commit",
                    "-qm",
                    "update",
                ],
                cwd=root,
                check=True,
            )
            with patch.object(quality, "ROOT", root):
                self.assertEqual(
                    quality.changed_targets(argparse.Namespace(staged=False, changed_from=base))[0],
                    ["plugins/demo/skills/one"],
                )
            subprocess.run(["git", "rm", "-q", str(skill / "SKILL.md")], cwd=root, check=True)
            with patch.object(quality, "ROOT", root):
                self.assertIsNone(quality.changed_targets(argparse.Namespace(staged=True))[0])

    def test_independent_reviews_require_matching_revision_and_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "plugins/demo/skills/one"
            target.mkdir(parents=True)
            (target / "SKILL.md").write_text("example")
            review_path = root / "review.json"
            data = {
                "version": 1,
                "target": "plugins/demo/skills/one",
                "target_sha256": quality.target_digest(target),
                "revision": "abc",
                "reviews": [
                    {
                        "level": "security",
                        "status": "PASS",
                        "reviewer": "reviewer",
                        "evidence": "Reviewed fixture",
                    }
                ],
            }
            review_path.write_text(json.dumps(data))
            checks = {name: quality.item(name) for name in quality.LEVELS}
            with (
                patch.object(quality, "ROOT", root),
                patch.object(quality, "git_command", return_value=b"abc\n"),
            ):
                quality.attach_reviews(checks, review_path, target)
                self.assertEqual(checks["security"]["status"], "PASS")
                self.assertEqual(checks["security"]["independent_review"]["reviewer"], "reviewer")
                data["revision"] = "different"
                review_path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "do not match"):
                    quality.attach_reviews(checks, review_path, target)
                data["revision"] = "abc"
                data["reviews"][0]["reviewer"] = ""
                review_path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "invalid"):
                    quality.attach_reviews(checks, review_path, target)
                data["reviews"][0]["reviewer"] = "reviewer"
                review_path.write_text(json.dumps(data))
                (target / "SKILL.md").write_text("changed")
                with self.assertRaisesRegex(ValueError, "do not match"):
                    quality.attach_reviews(checks, review_path, target)


if __name__ == "__main__":
    unittest.main()


class MigrationTests(unittest.TestCase):
    def test_evaluation_command_exposes_runner_help(self):
        result = subprocess.run(
            [sys.executable, "-m", "skillkit", "eval", "--help"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--access", result.stdout)
        self.assertIn("--baseline", result.stdout)


class LintFilesTests(unittest.TestCase):
    """`lint --files` lints any Markdown file inside the repository, such as a README."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / "README.md").write_text("# Title\n\nThis is basically really simple.\n")
        (self.root / "notes.txt").write_text("plain")
        patcher = patch.object(quality, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_lint(self, *files):
        args = quality.build_parser().parse_args(["lint", "--files", *files])
        out = io.StringIO()
        err = io.StringIO()
        with patch("sys.stdout", out), patch("sys.stderr", err):
            code = quality.lint(args)
        return code, out.getvalue(), err.getvalue()

    def test_lints_a_readme(self):
        code, out, _ = self.run_lint("README.md")
        self.assertEqual(code, 0)
        self.assertIn("README.md", out)

    def test_rejects_non_markdown_and_outside_paths(self):
        self.assertEqual(self.run_lint("notes.txt")[0], 2)
        code, _, err = self.run_lint("../outside.md")
        self.assertEqual(code, 2)
        self.assertIn("outside the repository", err)
