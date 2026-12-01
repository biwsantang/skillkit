#!/usr/bin/env python3
"""Run existing skill quality checks and report their evidence separately."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

from . import explain as explainer
from . import inventory, links, marketplace, output, policy, prose, severity, suppress
from .rules import build_resolver

# The checked repository: --root, then MARKETPLACE_ROOT, then the working directory.
ROOT = Path(os.environ.get("MARKETPLACE_ROOT") or os.getcwd()).resolve()
LEVELS = ("specification", "writing", "prose", "cross_skill", "links", "behavior", "security")
FORMATS = ("text", "json", "github", "sarif")
FORMAT_HELP = "text (default), json, github (workflow-command annotations, then the text report) or sarif (SARIF 2.1.0)"
RUNNERS = {
    ".mjs": ["node"],
    ".cjs": ["node"],
    ".js": ["node"],
    ".py": [sys.executable],
    ".sh": ["bash"],
}


def plugin_dir() -> str:
    return os.environ.get("MARKETPLACE_PLUGIN_DIRECTORY", "plugins")


def policy_file() -> Path | None:
    """Return the explicit or conventional policy file, or None for built-in defaults."""
    explicit = os.environ.get("MARKETPLACE_VALIDATION_POLICY")
    if explicit:
        return Path(explicit)
    return policy.discover(ROOT)


def run_extra_validators(spec: dict[str, Any]) -> None:
    """Run repository-specific validators listed in the policy; fold failures into specification."""
    try:
        configured = policy.load(policy_file() or policy.preset_path("default")).get(
            "extra-validators", []
        )
    except policy.PolicyError:
        return  # the marketplace run already reports an unreadable or invalid policy
    for relative in configured:
        script = ROOT / relative
        runner = RUNNERS.get(script.suffix)
        if (
            not script.is_file()
            or script.is_symlink()
            or not script.resolve().is_relative_to(ROOT)
            or runner is None
        ):
            spec["status"] = "ERROR"
            spec["findings"].append(
                f"Extra validator {relative} is missing, unsafe or has an unsupported type."
            )
            continue
        result = invoke([*runner, str(script)], ROOT)
        if isinstance(result, tuple) or result.returncode:
            spec["status"] = "ERROR" if isinstance(result, tuple) else "FAIL"
            spec["findings"].append(f"Extra validator {relative} failed or could not run.")


def item(
    name: str, status: str = "NOT_RUN", detail: str = "Not evaluated in this command.", **extra: Any
) -> dict[str, Any]:
    return {"name": name, "status": status, "detail": detail, **extra}


def invoke(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str] | tuple[None, str]:
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        return None, str(exc)


def target_path(value: str) -> Path:
    raw = ROOT / value
    resolved = raw.resolve()
    try:
        parts = resolved.relative_to(ROOT).parts
    except ValueError as exc:
        raise ValueError("target must be inside the repository") from exc
    base = plugin_dir()
    if (
        not resolved.is_dir()
        or os.path.abspath(raw) != str(resolved)
        or not (
            (len(parts) == 2 and parts[0] == base)
            or (len(parts) == 4 and parts[0] == base and parts[2] == "skills")
        )
    ):
        raise ValueError("target must be a plugin or skill directory")
    if len(parts) == 4 and not (resolved / "SKILL.md").is_file():
        raise ValueError("target skill must contain SKILL.md")
    return resolved


def git_command(*args: str) -> bytes:
    return subprocess.run(
        ["git", "-c", "core.bare=false", "--work-tree=" + str(ROOT), *args],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout


def changed_targets(args: argparse.Namespace) -> tuple[list[str] | None, str]:
    if getattr(args, "staged", False):
        diff = ("diff", "--cached", "--name-only", "--no-renames", "-z")
        names = git_command(*diff).split(b"\0")
        deleted = git_command(*diff, "--diff-filter=D").split(b"\0")
        unstaged = set(git_command("diff", "--name-only", "--no-renames", "-z").split(b"\0"))
        if any(name and name in unstaged for name in names):
            raise ValueError(
                "staged files also have unstaged changes; stage or separate them before checking"
            )
    else:
        diff = ("diff", "--name-only", "--no-renames", "-z", args.changed_from + "...HEAD")
        names = git_command(*diff).split(b"\0")
        deleted = git_command(*diff, "--diff-filter=D").split(b"\0")
        if git_command("status", "--porcelain", "-z"):
            raise ValueError("changed-from checks require a clean checkout")
        unstaged = set()
    if any(deleted):
        return None, "A deletion or rename requires the full marketplace."
    changed = [name.decode("utf-8", "surrogateescape") for name in names if name]
    targets = set()
    for name in changed:
        parts = Path(name).parts
        if len(parts) < 5 or parts[0] != plugin_dir() or parts[2] != "skills":
            return None, "A shared or plugin-level change requires the full marketplace."
        target = ROOT.joinpath(*parts[:4])
        if not target.is_dir() or not (target / "SKILL.md").is_file() or not (ROOT / name).exists():
            return None, "A missing skill or changed file requires the full marketplace."
        targets.add(str(target.relative_to(ROOT)))
    if any(
        any(name and name.startswith((target + "/").encode()) for name in unstaged)
        for target in targets
    ):
        raise ValueError(
            "a selected skill contains unstaged changes; stage or separate them before checking"
        )
    if args.staged and targets:
        untracked = git_command("ls-files", "--others", "-z", "--", *sorted(targets)).split(b"\0")
        if any(untracked):
            raise ValueError(
                "a selected skill contains untracked or ignored files; stage or remove them before checking"
            )
    return sorted(
        targets
    ), "Changed skill files only; shared marketplace checks still require the full gate."


def target_digest(target: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(target.rglob("*")):
        if path.is_symlink():
            raise ValueError("review target contains a symlink")
        if path.is_file():
            digest.update(str(path.relative_to(target)).encode() + b"\0")
            digest.update(str(path.stat().st_mode & 0o111).encode() + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def attach_reviews(checks: dict[str, dict[str, Any]], path: str, target: Path | None) -> None:
    if not target:
        raise ValueError("independent reviews require one explicit --target")
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("cannot read independent review JSON") from exc
    revision = git_command("rev-parse", "HEAD").decode().strip()
    if (
        not isinstance(data, dict)
        or set(data) != {"version", "target", "target_sha256", "revision", "reviews"}
        or type(data.get("version")) is not int
        or data.get("version") != 1
        or data.get("target") != str(target.relative_to(ROOT))
        or data.get("target_sha256") != target_digest(target)
        or data.get("revision") != revision
        or not isinstance(data.get("reviews"), list)
        or not data["reviews"]
    ):
        raise ValueError("review version, target, content hash, revision or reviews do not match")
    seen = set()
    for review in data["reviews"]:
        if not isinstance(review, dict) or set(review) != {
            "level",
            "status",
            "reviewer",
            "evidence",
        }:
            raise ValueError("review needs level, status, reviewer and evidence")
        level = review["level"]
        if (
            level not in ("writing", "cross_skill", "security")
            or level in seen
            or review["status"] not in ("PASS", "WARNING", "FAIL", "INCONCLUSIVE")
            or not all(
                isinstance(review[k], str) and review[k].strip() for k in ("reviewer", "evidence")
            )
        ):
            raise ValueError("invalid or duplicate independent review")
        if level == "cross_skill" and git_command("status", "--porcelain", "-z"):
            raise ValueError("cross-skill review requires a clean checkout")
        seen.add(level)
        prior = checks[level]
        status = review["status"]
        if prior["status"] == "WARNING" and status == "PASS":
            status = "WARNING"
        checks[level] = {
            **prior,
            "status": status,
            "detail": "Independent reviewer attestation; not automatically verified.",
            "independent_review": review,
        }


def prose_files(targets: list[str] | None) -> list[Path]:
    """Runtime Markdown files for the given scopes (None means the whole marketplace)."""
    files: list[Path] = []
    seen: set[Path] = set()
    scopes: list[str | None] = list(targets) if targets is not None else [None]
    for name in scopes:
        if name is not None and not (
            (target_path(name) / "SKILL.md").is_file()
            or any((target_path(name) / "skills").glob("*/SKILL.md"))
        ):
            continue
        for path in links.select_files(ROOT, name):
            if path not in seen:
                seen.add(path)
                files.append(path)
    return files


def prose_summary(
    report: dict[str, Any], limit: int = 100
) -> tuple[str, dict[str, int], list[dict[str, Any]], bool]:
    counts = report["counts"]
    status = "FAIL" if counts["error"] else "WARNING" if counts["warning"] else "PASS"
    flat = [
        {"file": file, **finding} for file, found in report["findings"].items() for finding in found
    ]
    return status, counts, flat[:limit], len(flat) > limit


LEVEL_TO_SEVERITY = {"error": "error", "warning": "warn", "suggestion": "info"}
SEVERITY_TO_LEVEL = {"error": "error", "warn": "warning", "info": "suggestion"}


def load_baseline(args: argparse.Namespace) -> suppress.Baseline | None:
    """The baseline for this run: a recorder when generating, none when disabled, else the file."""
    if getattr(args, "generate_baseline", None):
        return suppress.Baseline(recording=True)
    if getattr(args, "no_baseline", False):
        return None
    explicit = getattr(args, "baseline", None)
    path = Path(explicit) if explicit else ROOT / suppress.DEFAULT_BASELINE
    if explicit or path.is_file():
        return suppress.Baseline.load(path if path.is_absolute() else ROOT / path)
    return None


def write_baseline(args: argparse.Namespace) -> str:
    """Write the recorded findings to the file `--generate-baseline` named; return a summary line."""
    baseline: suppress.Baseline = args.baseline_object
    name = args.generate_baseline
    path = Path(name) if name != "-" else ROOT / suppress.DEFAULT_BASELINE
    path = path if path.is_absolute() else ROOT / path
    path.write_text(json.dumps(baseline.dump(), indent=2) + "\n", encoding="utf-8")
    return f"Wrote {len(baseline.recorded)} baseline entries to {path.relative_to(ROOT) if ROOT in path.parents else path}"


def rule_overrides(args: argparse.Namespace) -> dict[str, str]:
    """The `--rule id=severity` options as a rules map."""
    return severity.parse_cli(getattr(args, "rule", None) or [])


def apply_prose_severity(
    report: dict[str, Any],
    resolver: severity.Resolver,
    suppressor: suppress.Suppressor | None = None,
    baseline: suppress.Baseline | None = None,
) -> dict[str, Any]:
    """Apply severities, inline disables and the baseline to prose findings.

    The prose engine reports each finding at its rule's own level. Here a layer can turn a rule
    off or change its level, a file-level comment can disable it, and the baseline can list it. A
    suggestion stays hidden unless a layer set it explicitly. The baseline subject is the matched text.
    """
    findings: dict[str, list[dict[str, Any]]] = {}
    counts = {"error": 0, "warning": 0, "suggestion": 0}
    suppressed = baselined = 0
    for file, found in report["findings"].items():
        kept = []
        for finding in found:
            level, explicit = resolver.resolve(
                finding["rule"], file, LEVEL_TO_SEVERITY[finding["level"]]
            )
            if level == "off" or (level == "info" and not explicit):
                continue
            if suppressor is not None and suppressor.suppresses(finding["rule"], file):
                suppressed += 1
                continue
            if baseline is not None and level in ("error", "warn"):
                if baseline.recording:
                    baseline.record(finding["rule"], file, finding.get("match"))
                elif baseline.covers(finding["rule"], file, finding.get("match")):
                    baselined += 1
                    continue
            kept.append({**finding, "level": SEVERITY_TO_LEVEL[level]})
            counts[SEVERITY_TO_LEVEL[level]] += 1
        if kept:
            findings[file] = kept
    return {
        **report,
        "findings": findings,
        "counts": counts,
        "suppressed": suppressed,
        "baselined": baselined,
    }


def note_stale_baseline(
    args: argparse.Namespace, checks: dict[str, dict[str, Any]], targets: list[str] | None
) -> None:
    """On a full run, list baseline entries that no longer match anything."""
    baseline = getattr(args, "baseline_object", None)
    if (
        baseline is None
        or baseline.recording
        or targets is not None
        or checks["specification"]["status"] == "NOT_RUN"
    ):
        return
    stale = baseline.unused()
    if stale:
        lines = [
            f"baseline-stale {e['path']}: {e['rule']} no longer matches; regenerate the baseline"
            for e in stale
        ]
        record = checks["specification"]
        record["findings"] = [*record.get("findings", []), *lines][:100]
        record["baseline_stale"] = len(stale)


def prose_check(args: argparse.Namespace, targets: list[str] | None) -> dict[str, Any]:
    if getattr(args, "skip_prose", False):
        return item("prose", detail="Prose lint was explicitly skipped.")
    if targets == []:
        return item(
            "prose",
            detail="No targeted checks run; inspect scope_reason for any deferred full check.",
        )
    try:
        files = prose_files(targets)
        if not files:
            return item("prose", detail="No skills found to lint.")
        resolver = build_resolver(
            policy.load(policy_file() or policy.preset_path("default")), rule_overrides(args)
        )
        report = apply_prose_severity(
            prose.lint_files(ROOT, files, min_level="suggestion"),
            resolver,
            suppress.Suppressor(ROOT),
            getattr(args, "baseline_object", None),
        )
    except (ValueError, OSError, policy.PolicyError) as exc:
        return item("prose", "ERROR", str(exc))
    status, counts, findings, truncated = prose_summary(report)
    if hasattr(args, "records"):
        args.records += output.from_prose(report)
    return item(
        "prose",
        status,
        "Rule-based prose lint of runtime skill Markdown; style findings are advisory, errors fail.",
        counts=counts,
        findings=findings,
        findings_truncated=truncated,
        scope=targets if targets is not None else "marketplace",
        **(
            {"suppressed": {"inline": report["suppressed"], "baseline": report["baselined"]}}
            if report["suppressed"] or report["baselined"]
            else {}
        ),
    )


def explicit_files(names: list[str]) -> list[Path]:
    """Resolve `--files` to repository-relative Markdown paths; anything else is an error."""
    files = []
    for name in names:
        path = (ROOT / name).resolve() if not Path(name).is_absolute() else Path(name).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError(f"{name} is outside the repository")
        if not path.is_file() or path.suffix.lower() not in (".md", ".markdown"):
            raise ValueError(f"{name} is not a Markdown file")
        files.append(path.relative_to(ROOT))
    return files


def emit(
    args: argparse.Namespace, text: str, data: dict[str, Any], records: list[output.Record]
) -> None:
    """Print the report in `--format`, or write it to `--output` and still print the text report.

    `text` is the human-readable report, `data` the JSON report and `records` the findings for the
    annotation and SARIF formats.
    """
    fmt = args.format
    if fmt == "json":
        body = json.dumps(data, indent=2)
    elif fmt == "github":
        body = "\n".join([*output.github(records, ROOT, Path.cwd()), text])
    elif fmt == "sarif":
        body = json.dumps(output.sarif(records, ROOT, Path.cwd()), indent=2)
    else:
        body = text
    destination = getattr(args, "output", None)
    if destination:
        Path(destination).write_text(body + "\n", encoding="utf-8")
        if fmt != "text":
            print(text)
    else:
        print(body)


def lint(args: argparse.Namespace) -> int:
    """The `lint` command: report prose findings; errors fail the command."""
    try:
        config = prose.load_config(ROOT)
        if args.files:
            files = explicit_files(args.files)
        else:
            targets = [str(target_path(args.target).relative_to(ROOT))] if args.target else None
            files = prose_files(targets)
        if not files:
            raise ValueError("No skills found to lint.")
        report = prose.lint_files(ROOT, files, config=config, min_level=args.min_level)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    try:
        emit(args, prose.render(report), report, output.from_prose(report))
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 1 if report["counts"]["error"] else 0


def explain(args: argparse.Namespace) -> int:
    """The `explain` command: print the severity of a rule at a path and which setting set it."""
    try:
        result = explainer.explain(
            ROOT,
            args.rule,
            args.path,
            policy_file(),
            severity.parse_cli(args.rule_options),
            load_baseline(args),
        )
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.format == "json" else explainer.render(result))
    return 0


def check(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    checks = {name: item(name) for name in LEVELS}
    args.baseline_object = load_baseline(args)
    args.records = []
    targets = getattr(args, "targets", None)
    if targets == []:
        checks["specification"] = item(
            "specification",
            detail="No targeted checks run; inspect scope_reason for any deferred full check.",
        )
        checks["writing"] = item(
            "writing", detail="No targeted checks run; semantic writing review was not run."
        )
    elif args.skip_spec:
        checks["specification"] = item(
            "specification", detail="Marketplace validation was explicitly skipped."
        )
        checks["writing"] = item(
            "writing",
            detail="Size estimates were skipped with marketplace validation; semantic writing review was not run.",
        )
    else:
        scopes = targets if targets is not None else [None]
        results = []
        for name in scopes:
            if name:
                target_path(name)
            kwargs = {
                "target": name,
                "policy": policy_file(),
                "rule_overrides": rule_overrides(args),
                "baseline": args.baseline_object,
            }
            if getattr(args, "runtime", "portable") != "portable":
                kwargs["runtime"] = args.runtime
            if getattr(args, "scope", "marketplace") == "target":
                kwargs["target_only"] = True
            results.append(marketplace.run(ROOT, **kwargs))
        checks.update(marketplace.checks(results, targets))
        if getattr(args, "runtime", "portable") != "portable":
            from . import hooks

            inspected = [
                hooks.lint(ROOT, args.runtime, getattr(args, "runtime_version", None), name)
                for name in scopes
            ]
            found = []
            seen_hook_findings = set()
            for report in inspected:
                for finding in report["findings"]:
                    identity = (finding["plugin"], finding["severity"], finding["message"])
                    if identity not in seen_hook_findings:
                        found.append(finding)
                        seen_hook_findings.add(identity)
            checks["specification"]["hook_compatibility"] = {
                "runtime": args.runtime,
                "runtime_version": getattr(args, "runtime_version", None),
                "version_coverage": "PARTIAL",
                "registration": "NOT_VERIFIED",
                "findings": found,
            }
            if (
                any(f["severity"] == "error" for f in found)
                and checks["specification"]["status"] != "ERROR"
            ):
                checks["specification"]["status"] = "FAIL"
            elif found and checks["specification"]["status"] == "PASS":
                checks["specification"]["status"] = "WARNING"
            checks["specification"]["findings"].extend(
                f"hook {f['plugin']}: {f['message']}" for f in found
            )
            args.records.extend(
                output.Record(
                    "hooks",
                    "error" if f["severity"] == "error" else "warn",
                    f"plugins/{f['plugin']}",
                    f["message"],
                )
                for f in found
            )
        args.records += output.from_marketplace(
            found for r in results for found in r.get("records", [])
        )
        if getattr(args, "scope", "marketplace") == "target":
            checks["specification"]["coverage"]["extra_validators"] = "NOT_RUN"
        else:
            run_extra_validators(checks["specification"])
    checks["prose"] = prose_check(args, targets)
    note_stale_baseline(args, checks, targets)
    if targets == []:
        checks["links"] = item(
            "links",
            detail="No targeted checks run; inspect scope_reason for any deferred full check.",
        )
    else:
        scans: list[str | None] = list(targets) if targets is not None else [None]
        scans = [
            name
            for name in scans
            if name is None
            or (target_path(name) / "SKILL.md").is_file()
            or any((target_path(name) / "skills").glob("*/SKILL.md"))
        ]
        if not scans:
            checks["links"] = item("links", detail="No skills found in selected targets.")
            return checks
        engine = "managed CommonMark parser"
        errors, total, excluded, findings = 0, 0, 0, {}
        for target in scans:
            try:
                data = links.check_files(ROOT, links.select_files(ROOT, target))
                errors += data["errors"]
                total += data.get("total", 0)
                excluded += data.get("excludes", 0)
                findings.update(data.get("error_map", {}))
            except (OSError, ValueError, TypeError) as exc:
                checks["links"] = item(
                    "links", "ERROR", f"The {engine} could not produce a valid report: {exc}"
                )
                break
        else:
            args.records += output.from_links(findings)
            checks["links"] = item(
                "links",
                "WARNING" if errors else "PASS",
                "Offline runtime link scan; external URLs excluded and boundary policy checked separately.",
                errors=errors,
                total=total,
                excluded=excluded,
                findings=findings,
                scope=targets if targets is not None else "marketplace",
                engine=engine,
            )
    return checks


def build_parser() -> argparse.ArgumentParser:
    """Define static commands and the behavioral evaluation migration notice."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    try:
        version = metadata.version("biwsantang-skillkit")
    except metadata.PackageNotFoundError:
        version = "unknown"
    parser.add_argument("--version", action="version", version=f"skillkit {version}")
    parser.add_argument(
        "--root", help="Repository to check (default: MARKETPLACE_ROOT or the working directory)"
    )
    parser.add_argument(
        "--policy",
        help=f"Policy JSON file (default: {policy.POLICY_FILE}, else built-in defaults)",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    from . import prompt

    prompt_parser = commands.add_parser(
        "prompt", help="Use an explicit Agent Prompts reference CLI"
    )
    prompt.add_arguments(prompt_parser)
    check_parser = commands.add_parser("check", help="Run marketplace checks and advisory links")
    check_parser.add_argument("path", nargs="?", help="Marketplace root (alternative to --root)")
    scope = check_parser.add_mutually_exclusive_group()
    scope.add_argument("--target", help="One plugin or skill directory")
    scope.add_argument(
        "--staged",
        action="store_true",
        help="Select staged skills, with full fallback for shared changes",
    )
    scope.add_argument(
        "--changed-from", metavar="BASE_SHA", help="Select changed skills from a clean checkout"
    )
    check_parser.add_argument(
        "--scope",
        choices=("marketplace", "target"),
        default="marketplace",
        help="Use target to report repository-wide findings as non-blocking context; requires --target",
    )
    check_parser.add_argument(
        "--review", help="Versioned independent review JSON for one explicit target"
    )
    check_parser.add_argument(
        "--defer-global",
        action="store_true",
        help="Defer full fallback when selecting changes; intended for advisory hooks",
    )
    check_parser.add_argument(
        "--skip-spec",
        action="store_true",
        help="Skip specification validation (reported as NOT_RUN)",
    )
    check_parser.add_argument(
        "--rule",
        action="append",
        default=[],
        metavar="ID=SEVERITY",
        help="Set a rule or pattern to off, info, warn or error for this run; repeat for more rules",
    )
    check_parser.add_argument(
        "--baseline",
        metavar="FILE",
        help=f"Ignore the findings listed in this baseline (default: {suppress.DEFAULT_BASELINE} when present)",
    )
    check_parser.add_argument("--no-baseline", action="store_true", help="Ignore the baseline file")
    check_parser.add_argument(
        "--generate-baseline",
        nargs="?",
        const="-",
        metavar="FILE",
        help=f"Write the current errors and warnings to a baseline (default: {suppress.DEFAULT_BASELINE}) and exit 0",
    )
    check_parser.add_argument("--format", choices=FORMATS, default="text", help=FORMAT_HELP)
    check_parser.add_argument(
        "--output",
        metavar="FILE",
        help="Write the --format report to this file instead of standard output",
    )
    check_parser.add_argument(
        "--skip-prose", action="store_true", help="Skip the prose lint (reported as NOT_RUN)"
    )
    check_parser.add_argument(
        "--runtime",
        choices=("portable", "claude", "codex"),
        default="portable",
        help="Opt in to host-specific skill and hook inspection",
    )
    check_parser.add_argument(
        "--runtime-version",
        help="Target host version as major.minor.patch; known minimums are checked",
    )
    lint_parser = commands.add_parser("lint", help="Lint skill prose with the built-in rule engine")
    lint_parser.add_argument("--target", help="One plugin or skill directory")
    lint_parser.add_argument(
        "--files",
        nargs="+",
        metavar="FILE",
        help="Lint these Markdown files (for example READMEs) instead of skills",
    )
    lint_parser.add_argument(
        "--min-level", choices=("suggestion", "warning", "error"), default="suggestion"
    )
    lint_parser.add_argument("--format", choices=FORMATS, default="text", help=FORMAT_HELP)
    lint_parser.add_argument(
        "--output",
        metavar="FILE",
        help="Write the --format report to this file instead of standard output",
    )
    explain_parser = commands.add_parser(
        "explain", help="Show the severity a rule has at a path and which setting decided it"
    )
    explain_parser.add_argument("rule", help="A rule id from the rules table, for example size")
    explain_parser.add_argument("path", help="Repository-relative path of a skill, plugin or file")
    explain_parser.add_argument(
        "--rule",
        dest="rule_options",
        action="append",
        default=[],
        metavar="ID=SEVERITY",
        help="Include a --rule setting, as on check",
    )
    explain_parser.add_argument(
        "--baseline",
        metavar="FILE",
        help="Baseline to consult (default: the repository baseline when present)",
    )
    explain_parser.add_argument(
        "--no-baseline", action="store_true", help="Ignore the baseline file"
    )
    explain_parser.add_argument("--format", choices=("text", "json"), default="text")
    inventory_parser = commands.add_parser(
        "inventory", help="List filesystem skills and metadata; installation status is unknown"
    )
    inventory_parser.add_argument("--target", help="One plugin or skill directory")
    inventory_parser.add_argument("--format", choices=("text", "json"), default="text")
    hook_parser = commands.add_parser(
        "hook", help="Inspect hook declarations or run a trusted fixture"
    )
    hook_actions = hook_parser.add_subparsers(dest="hook_action", required=True)
    hook_lint = hook_actions.add_parser(
        "lint", help="Check common hook structure; registration remains unverified"
    )
    hook_lint.add_argument("--runtime", choices=("codex", "claude"), required=True)
    hook_lint.add_argument("--runtime-version", help="Target host version as major.minor.patch")
    hook_test = hook_actions.add_parser(
        "test", help="Run an explicitly trusted command with a JSON fixture; not a sandbox"
    )
    hook_test.add_argument("--fixture", required=True, help="JSON file sent to stdin")
    hook_test.add_argument("--timeout", type=float, default=5)
    hook_test.add_argument(
        "handler", nargs=argparse.REMAINDER, help="Command and arguments after --"
    )
    author_parser = commands.add_parser(
        "author",
        help="Run a bundled scaffold or evidence review utility",
        description="Use: skillkit author {scaffold,coverage,review,compare} [arguments]. "
        "For utility-specific help run, for example, skillkit author scaffold --help.",
    )
    author_parser.add_argument("author_arguments", nargs=argparse.REMAINDER)
    eval_parser = commands.add_parser(
        "eval", help="Run practical behavioral cases in disposable fixtures (requires an agent)"
    )
    eval_parser.add_argument("legacy_arguments", nargs=argparse.REMAINDER)
    return parser


def apply_global_options(args: argparse.Namespace) -> None:
    """Apply --root and --policy to this module's configuration."""
    global ROOT
    check_path = getattr(args, "path", None) if args.command == "check" else None
    if check_path and args.root:
        raise ValueError("use either --root or the check path, not both")
    if check_path:
        ROOT = Path(check_path).resolve()
    elif args.root:
        ROOT = Path(args.root).resolve()
    if args.policy:
        os.environ["MARKETPLACE_VALIDATION_POLICY"] = str(Path(args.policy).resolve())


def resolve_scope(args: argparse.Namespace) -> tuple[list[str] | None, str, Path | None]:
    """Return (targets, scope reason, explicit target) for `check`; raise ValueError on bad input."""
    if getattr(args, "scope", "marketplace") == "target" and not args.target:
        raise ValueError("--scope target requires --target")
    if args.defer_global and not (args.staged or args.changed_from):
        raise ValueError("--defer-global requires --staged or --changed-from")
    if args.target:
        target = target_path(args.target)
        return (
            [str(target.relative_to(ROOT))],
            "Explicit target; unrelated skills and plugin manifests are not individually validated.",
            target,
        )
    if not (args.staged or args.changed_from):
        return None, "Complete marketplace.", None
    if args.changed_from and not re.fullmatch(r"[0-9a-fA-F]{40,64}", args.changed_from):
        raise ValueError("changed-from requires a full commit SHA")
    targets, reason = changed_targets(args)
    if targets is None and args.defer_global:
        return [], reason + " Full check deferred; run the marketplace gate separately.", None
    return targets, reason, None


def build_report(
    args: argparse.Namespace,
    checks: dict[str, dict[str, Any]],
    targets: list[str] | None,
    scope_reason: str,
    target: Path | None,
) -> dict[str, Any]:
    """Assemble the versioned JSON report; bind it to the target's content and revision if explicit."""
    is_check = args.command == "check"
    report: dict[str, Any] = {
        "version": 1,
        "command": args.command,
        "scope": ("marketplace" if targets is None else "targeted")
        if is_check
        else "specified evaluation",
        "targets": targets,
        "scope_reason": scope_reason if is_check else "Specified Skillkit suite.",
        "checks": list(checks.values()),
    }
    if target:
        report["target_sha256"] = target_digest(target)
        report["revision"] = git_command("rev-parse", "HEAD").decode().strip()
    return report


def _suppressed_suffix(check_item: dict[str, Any]) -> str:
    counts = check_item.get("suppressed")
    return (
        f" [{counts['inline']} suppressed inline, {counts['baseline']} baselined]" if counts else ""
    )


def _check_suffix(check_item: dict[str, Any]) -> str:
    if "size_warnings" in check_item:
        return f" ({check_item['size_warnings']} size warnings)"
    if check_item["name"] == "prose" and "counts" in check_item:
        counts = check_item["counts"]
        return f" ({counts['error']} errors, {counts['warning']} warnings)"
    if "errors" in check_item:
        return f" ({check_item['errors']} link findings)"
    return ""


def _finding_line(finding: Any) -> str:
    if isinstance(finding, dict) and "rule" in finding and "file" in finding:
        return f"  {finding['file']}:{finding['line']}: {finding['message']} [{finding['rule']}]"
    if isinstance(finding, dict):
        return f"  {finding.get('skill')}: {finding.get('message')}"
    return f"  {finding}"


def render_text(report: dict[str, Any]) -> str:
    """Human-readable report: one line per check, then its findings."""
    lines = [f"scope           {report['scope']:12} {report['scope_reason']}"]
    for check_item in report["checks"]:
        lines.append(
            f"{check_item['name']:15} {check_item['status']:12} {check_item['detail']}{_check_suffix(check_item)}{_suppressed_suffix(check_item)}"
        )
        findings = check_item.get("findings", [])
        if isinstance(findings, list):
            lines.extend(_finding_line(finding) for finding in findings)
        for finding in check_item.get("marketplace_context", []):
            lines.append(f"  context {finding['rule']} {finding['path']}: {finding['message']}")
    return "\n".join(lines)


def exit_status(checks: dict[str, dict[str, Any]]) -> int:
    """2 if a check could not run (bad policy, missing tool), 1 if findings fail it or it is inconclusive, else 0."""
    statuses = {c["status"] for c in checks.values()}
    return 2 if "ERROR" in statuses else 1 if statuses & {"FAIL", "INCONCLUSIVE"} else 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "eval":
        from .evaluation.runner import main as run_evaluation

        return run_evaluation(arguments[1:])
    parser = build_parser()
    args, unknown = parser.parse_known_args(arguments)
    if unknown:
        parser.error("unrecognized arguments: " + " ".join(unknown))
    try:
        apply_global_options(args)
    except ValueError as exc:
        parser.error(str(exc))
    if args.command == "author":
        from . import authoring

        return authoring.main(args.author_arguments, ROOT)
    if args.command == "prompt":
        from . import prompt

        if args.root and not args.package.is_absolute():
            args.package = ROOT / args.package
        return prompt.run(args, parser)
    if args.command == "check" and args.runtime_version and args.runtime == "portable":
        parser.error("--runtime-version requires --runtime claude or codex")
    if (
        args.command == "check"
        and args.runtime_version
        and not re.fullmatch(r"\d+\.\d+\.\d+", args.runtime_version)
    ):
        parser.error("--runtime-version must be major.minor.patch")
    if args.command == "lint":
        return lint(args)
    if args.command == "hook":
        from . import hooks

        try:
            if args.hook_action == "lint":
                result = hooks.lint(ROOT, args.runtime, args.runtime_version)
                print(json.dumps(result, indent=2))
                return 1 if any(f["severity"] == "error" for f in result["findings"]) else 0
            command = args.handler[1:] if args.handler[:1] == ["--"] else args.handler
            result = hooks.evaluate_fixture(
                command, json.loads(Path(args.fixture).read_text(encoding="utf-8")), args.timeout
            )
            print(json.dumps(result, indent=2))
            return 0 if result["passed"] else 1
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    if args.command == "inventory":
        try:
            target = target_path(args.target) if args.target else None
            data = inventory.collect(ROOT, plugin_dir(), target)
        except (OSError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.format == "json":
            print(json.dumps(data, indent=2))
        else:
            print("Filesystem inventory (installation status unknown):")
            for skill in data["skills"]:
                print(f"{skill['plugin']}:{skill['skill']}  {skill['path']}")
                for error in skill["metadata_errors"]:
                    print(f"  metadata: {error}")
        return 0
    try:
        policy_file()
    except policy.PolicyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.command == "explain":
        return explain(args)
    try:
        if args.command == "check":
            targets, scope_reason, target = resolve_scope(args)
            args.targets = targets
            checks = check(args)
            if args.generate_baseline:
                print(write_baseline(args))
                return 0
            if args.review:
                attach_reviews(checks, args.review, target)
        report = build_report(args, checks, targets, scope_reason, target)
    except (ValueError, subprocess.CalledProcessError, OSError) as exc:
        parser.error(str(exc))
    try:
        emit(args, render_text(report), report, getattr(args, "records", []))
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return exit_status(checks)


if __name__ == "__main__":
    sys.exit(main())
