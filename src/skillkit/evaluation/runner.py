#!/usr/bin/env python3
"""Run trusted skill cases in disposable fixtures; report outcomes and limits."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .runtime import materialize_shared, verify_shared
from .trace_adapters import activation_observation, parse_trace


def command(*args, check=True, cwd=None):
    env = os.environ.copy()
    return subprocess.run(
        args, capture_output=True, text=True, timeout=240, check=check, cwd=cwd, env=env
    )


def safe_path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError("paths must be nonempty and relative")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError("path escapes the fixture")
    return path


def validate_suite(data):
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("cases"), list)
        or not data["cases"]
    ):
        raise ValueError("suite needs version 1 and a nonempty cases list")
    if data.get("review_required"):
        raise ValueError("draft migrated suite requires maintainer review before execution")
    seen = set()
    for case in data["cases"]:
        if (
            not isinstance(case, dict)
            or not isinstance(case.get("id"), str)
            or not re.fullmatch(r"[a-zA-Z0-9_-]+", case["id"])
            or case["id"] in seen
        ):
            raise ValueError("case IDs must be unique safe names")
        seen.add(case["id"])
        allowed = {
            "id",
            "prompt",
            "activation",
            "fixture",
            "images",
            "checks",
            "expected_output",
            "legacy",
            "review_required",
        }
        unknown = set(case) - allowed
        if unknown:
            raise ValueError("unknown case fields: " + ", ".join(sorted(unknown)))
        if case.get("review_required", False) is not False:
            raise ValueError("draft case requires maintainer review before execution")
        if case.get("fixture") is not None:
            safe_path(Path("/fixture"), case["fixture"])
        images = case.get("images", [])
        if not isinstance(images, list) or len(images) > 5:
            raise ValueError("images must be a list of at most five fixture-relative paths")
        for image in images:
            safe_path(Path("/fixture"), image)
            if Path(image).suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                raise ValueError("unsupported image extension")
        if case.get("activation", "required") not in ("required", "forbidden"):
            raise ValueError("activation must be required or forbidden")
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            raise ValueError("case prompt required")
        if not isinstance(case.get("checks"), list) or not case["checks"]:
            raise ValueError("case checks required")
        for check in case["checks"]:
            _validate_check(check)
    return data


def _validate_check(check):
    """Validate one declarative artifact check before any agent runs."""
    if not isinstance(check, dict) or check.get("type") not in (
        "file_exists",
        "file_absent",
        "file_contains",
        "json_equals",
        "jsonl_sequence",
    ):
        raise ValueError("unknown check")
    allowed_check = {"type", "path"} | {
        "file_contains": {"text"},
        "json_equals": {"key", "value"},
        "jsonl_sequence": {"key", "values"},
    }.get(check["type"], set())
    unknown = set(check) - allowed_check
    if unknown:
        raise ValueError("unknown check fields: " + ", ".join(sorted(unknown)))
    safe_path(Path("/fixture"), check.get("path"))
    if check["type"] == "file_contains" and not isinstance(check.get("text"), str):
        raise ValueError("file_contains requires text")
    if check["type"] == "jsonl_sequence" and (
        not isinstance(check.get("key"), str) or not isinstance(check.get("values"), list)
    ):
        raise ValueError("jsonl_sequence requires a string key and values list")
    if check["type"] == "json_equals" and (
        "value" not in check
        or not isinstance(check.get("key"), list)
        or any(not isinstance(x, str) for x in check["key"])
    ):
        raise ValueError("json_equals requires a string key path and value")


def copy_tree(source, dest, runtime_only=False):
    source = source.resolve()
    if not source.is_dir() or any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("source must be a directory without symlinks")
    ignore = shutil.ignore_patterns("maintainer", ".git") if runtime_only else None
    shutil.copytree(source, dest, dirs_exist_ok=True, ignore=ignore)


def checks_for(case, root):
    outcomes = []
    for check in case["checks"]:
        try:
            path = safe_path(root, check["path"])
            kind = check["type"]
            if kind == "file_exists":
                ok = path.is_file()
            elif kind == "file_absent":
                raw_path = root / check["path"]
                ok = not raw_path.exists() and not raw_path.is_symlink()
            elif kind == "file_contains":
                ok = check["text"] in path.read_text(encoding="utf-8")
            elif kind == "jsonl_sequence":
                records = [
                    json.loads(line)
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
                ok = [record[check["key"]] for record in records] == check["values"]
            else:
                value = json.loads(path.read_text(encoding="utf-8"))
                for key in check["key"]:
                    value = value[key]
                ok = value == check["value"]
            outcomes.append({"check": check, "result": "PASS" if ok else "FAIL"})
        except (OSError, UnicodeError, ValueError, KeyError, TypeError, IndexError) as exc:
            outcomes.append({"check": check, "result": "FAIL", "detail": str(exc)})
    return outcomes


def skill_digest(path, runtime_only=True):
    digest = hashlib.sha256()
    for file in sorted(path.rglob("*")):
        if runtime_only and any(
            part in ("maintainer", ".git") for part in file.relative_to(path).parts
        ):
            continue
        if file.is_symlink():
            raise ValueError("skill cannot contain symlinks")
        if file.is_file():
            digest.update(str(file.relative_to(path)).encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def determine_status(evidence, checks, exit_code, has_skill, activation):
    """Separate task outcome from the evidence that a skill was selected."""
    if exit_code != 0 or not evidence.get("complete") or evidence.get("contamination"):
        return "INVALID"
    return "PASS" if all(check["result"] == "PASS" for check in checks) else "FAIL"


def assess_selection(evidence, has_skill, activation):
    """Report selection separately; missing evidence never proves absence."""
    observation = activation_observation(evidence, evidence.get("target", ""))
    state = observation["state"]
    if (not has_skill or activation == "forbidden") and state == "TARGET_SELECTED":
        status = "FAIL"
    elif has_skill and activation == "required" and state == "TARGET_SELECTED":
        status = "PASS"
    elif has_skill and activation == "required" and state == "OTHER_SELECTED":
        status = "FAIL"
    else:
        status = "UNKNOWN"
    return {"status": status, "observation": observation}


def run_case(
    case,
    suite_dir,
    skill_dir,
    baseline,
    agent,
    model,
    out,
    peers=(),
    access="workspace",
    allow_shell=False,
):
    """Run one trusted case in a disposable fixture and retain observable evidence."""
    skill = skill_dir.name
    root = Path(tempfile.mkdtemp(prefix="skillkit-eval-"))
    out.mkdir(parents=True)
    try:
        if case.get("fixture"):
            copy_tree(safe_path(suite_dir, case["fixture"]), root)
        fixture_hash = skill_digest(root, runtime_only=False)
        for path in (".agents", ".codex", ".claude", "AGENTS.md", "CLAUDE.md"):
            if (root / path).exists():
                raise ValueError("fixture cannot contain agent configuration or instructions")
        chosen = (
            skill_dir
            if baseline == "candidate"
            else (Path(baseline) if baseline != "none" else None)
        )
        shared = {}
        if chosen:
            installed = root / (".agents/skills" if agent == "codex" else ".claude/skills") / skill
            copy_tree(chosen, installed, runtime_only=True)
            shared = materialize_shared(chosen, installed)
        peer_resources = []
        for peer in peers:
            installed_peer = (
                root / (".agents/skills" if agent == "codex" else ".claude/skills") / peer.name
            )
            copy_tree(peer, installed_peer, runtime_only=True)
            peer_resources.append(
                (peer, installed_peer, skill_digest(peer), materialize_shared(peer, installed_peer))
            )
        peer_hash = hashlib.sha256(
            json.dumps(
                [(p.name, digest, resources) for p, _, digest, resources in peer_resources],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        skill_hash = skill_digest(chosen) if chosen else None
        images = case.get("images", [])
        if images and agent != "codex":
            raise ValueError("image attachments are currently supported only for Codex")
        image_paths = [safe_path(root, image) for image in images]
        if any(
            not image.is_file() or image.stat().st_size > 10 * 1024 * 1024 for image in image_paths
        ):
            raise ValueError("images must be existing fixture files no larger than 10 MiB")
        if agent == "codex":
            args = [
                "codex",
                "exec",
                "--ignore-user-config",
                "--skip-git-repo-check",
                "--json",
                "-s",
                "read-only" if access == "read-only" else "workspace-write",
                "-m",
                model,
            ]
            for image in image_paths:
                args.extend(["-i", str(image)])
            if image_paths:
                args.append("--")
            args.append(case["prompt"])
        else:
            tools = (
                "Read,Glob,Grep,Skill"
                + (",Write,Edit" if access == "workspace" else "")
                + (",Bash" if allow_shell else "")
            )
            args = [
                "claude",
                "-p",
                case["prompt"],
                "--verbose",
                "--output-format",
                "stream-json",
                "--setting-sources",
                "project",
                "--strict-mcp-config",
                "--tools",
                tools,
                "--allowedTools",
                tools,
                "--model",
                model,
            ]
        result = command(*args, check=False, cwd=root)
        (out / "trace.jsonl").write_text(result.stdout)
        (out / "stderr.log").write_text(result.stderr)
        expected_path = (
            root / (".agents/skills" if agent == "codex" else ".claude/skills") / skill / "SKILL.md"
        )
        expected_text = (chosen / "SKILL.md").read_text(encoding="utf-8") if chosen else None
        evidence = parse_trace(
            result.stdout, agent, skill, str(expected_path), expected_text, [p.name for p in peers]
        )
        if chosen and (
            not verify_shared(installed, shared) or skill_digest(installed) != skill_hash
        ):
            evidence["contamination"].append(
                "skill or shared runtime files changed during execution"
            )
        for peer, installed_peer, digest, resources in peer_resources:
            if (
                not verify_shared(installed_peer, resources)
                or skill_digest(installed_peer) != digest
            ):
                evidence["contamination"].append(
                    "peer skill or shared runtime files changed: " + peer.name
                )
        evidence["target"] = skill
        evidence["activation_observation"] = activation_observation(evidence, skill)
        checks = checks_for(case, root)
        shutil.copytree(
            root,
            out / "artifacts",
            symlinks=True,
            ignore=shutil.ignore_patterns(".agents", ".claude", ".codex", ".git"),
        )
        version = command(agent, "--version", check=False, cwd=root)
        return {
            "status": determine_status(
                evidence,
                checks,
                result.returncode,
                chosen is not None,
                case.get("activation", "required"),
            ),
            "outcome": {
                "status": "PASS" if all(c["result"] == "PASS" for c in checks) else "FAIL",
                "checks": checks,
            },
            "checks": checks,
            "selection": assess_selection(
                evidence, chosen is not None, case.get("activation", "required")
            ),
            "trace": evidence,
            "exit_code": result.returncode,
            "agent": agent,
            "agent_version": version.stdout.strip(),
            "model_requested": model,
            "input_images": list(images),
            "fixture_sha256": fixture_hash,
            "prompt_sha256": hashlib.sha256(case["prompt"].encode()).hexdigest(),
            "case_sha256": hashlib.sha256(
                json.dumps(case, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest(),
            "skill_sha256": skill_hash,
            "non_target_skills_sha256": peer_hash,
            "environment": {
                "backend": "local",
                "access": access,
                "shell": allow_shell if agent == "claude" else True,
                "isolation": "NOT_VERIFIED",
                "note": "Disposable fixture; not a security boundary. Use only trusted cases and skills.",
            },
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


def compare_conditions(candidate, baseline, baseline_type="none"):
    """Report observable outcomes even when a causal comparison is not established."""
    reasons = []
    for field in (
        "agent",
        "agent_version",
        "model_requested",
        "fixture_sha256",
        "prompt_sha256",
        "case_sha256",
        "non_target_skills_sha256",
        "environment",
    ):
        if not candidate.get(field) or candidate.get(field) != baseline.get(field):
            reasons.append(field + " differs or is unknown")
    ctrace, btrace = candidate.get("trace", {}), baseline.get("trace", {})
    if ctrace.get("activation_observation", {}).get("state") != "TARGET_SELECTED":
        reasons.append("candidate skill selection is not established")
    baseline_activation = btrace.get("activation_observation", {})
    if baseline_type == "previous":
        if baseline_activation.get("state") != "TARGET_SELECTED":
            reasons.append("previous baseline skill selection is not established")
        if not baseline.get("skill_sha256") or not candidate.get("skill_sha256"):
            reasons.append("candidate or previous skill identity is unknown")
        elif baseline["skill_sha256"] == candidate["skill_sha256"]:
            reasons.append("candidate and previous skill are identical")
    elif not baseline_activation.get("absence_proven", False):
        reasons.append("baseline skill absence is not established")
    candidate_models = ctrace.get("observed_models", [])
    baseline_models = btrace.get("observed_models", [])
    if not candidate_models or not baseline_models or candidate_models != baseline_models:
        reasons.append("observed models differ or are unknown")
    if ctrace.get("contamination") or btrace.get("contamination"):
        reasons.append("trace contamination requires review")
    if candidate.get("status") not in ("PASS", "FAIL") or baseline.get("status") not in (
        "PASS",
        "FAIL",
    ):
        reasons.append("one or more runs are invalid")
    return {
        "status": "INCONCLUSIVE" if reasons else "COMPARABLE",
        "reasons": reasons,
        "observed_outcomes": {
            "candidate": candidate.get("status", "UNKNOWN"),
            "baseline": baseline.get("status", "UNKNOWN"),
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--skill", type=Path, required=True)
    parser.add_argument("--agent", choices=("codex", "claude"), required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument(
        "--baseline", default="skip", help="skip (default), none, or a previous skill directory"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--peer-skill", type=Path, action="append", default=[])
    parser.add_argument("--access", choices=("read-only", "workspace"), default="workspace")
    parser.add_argument(
        "--allow-shell", action="store_true", help="Allow Claude shell commands for trusted cases"
    )
    args = parser.parse_args(argv)
    if args.baseline not in ("skip", "none"):
        args.baseline = str(Path(args.baseline).resolve())
        if not (Path(args.baseline) / "SKILL.md").is_file():
            parser.error("previous baseline must contain SKILL.md")
    suite, skill = args.suite.resolve(), args.skill.resolve()
    if (
        not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", skill.name)
        or not (skill / "SKILL.md").is_file()
    ):
        parser.error("skill must be a named directory containing SKILL.md")
    peers = sorted((peer.resolve() for peer in args.peer_skill), key=lambda peer: peer.name)
    names = [peer.name for peer in peers]
    if (
        len(names) != len(set(names))
        or skill.name in names
        or any(
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", peer.name)
            or not (peer / "SKILL.md").is_file()
            for peer in peers
        )
    ):
        parser.error("peer skills must be distinct named directories with SKILL.md")
    data = validate_suite(json.loads(suite.read_text()))
    out = args.output.resolve()
    if out.exists():
        parser.error("output path already exists")
    if out.is_relative_to(skill) or skill.is_relative_to(out) or out.is_relative_to(suite.parent):
        parser.error("output must be separate from source and suite")
    out.mkdir(parents=True, mode=0o700)
    (out / "suite.json").write_text(json.dumps(data, indent=2) + "\n")
    results = []
    for case in data["cases"]:
        conditions = ("candidate",) if args.baseline == "skip" else ("candidate", "baseline")
        for condition in conditions:
            dest = out / case["id"] / condition
            try:
                result = run_case(
                    case,
                    suite.parent,
                    skill,
                    "candidate" if condition == "candidate" else args.baseline,
                    args.agent,
                    args.model,
                    dest,
                    peers,
                    args.access,
                    args.allow_shell,
                )
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                result = {"status": "ERROR", "error": str(exc)}
            result.update({"case": case["id"], "condition": condition})
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "result.json").write_text(json.dumps(result, indent=2) + "\n")
            results.append(result)
            print(f"{case['id']} {condition}: {result['status']}", flush=True)
    (out / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    comparisons = []
    if args.baseline != "skip":
        for case in data["cases"]:
            pair = [r for r in results if r["case"] == case["id"]]
            baseline_type = "none" if args.baseline == "none" else "previous"
            comparisons.append(
                {"case": case["id"], **compare_conditions(pair[0], pair[1], baseline_type)}
            )
    report = {"version": 2, "results": results, "comparisons": comparisons}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return int(
        any(
            r["status"] in ("INVALID", "ERROR")
            or (r["condition"] == "candidate" and r["status"] == "FAIL")
            or (r["condition"] == "candidate" and r.get("selection", {}).get("status") == "FAIL")
            for r in results
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
