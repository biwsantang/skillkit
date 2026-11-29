"""Shared marketplace rule interface and structured results."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import rules
from .rules import ids, registry
from .suppress import Baseline


def _where(found: dict[str, Any]) -> str:
    """The finding's path, with `:line` when the rule knew the line."""
    return f"{found['path']}:{found['line']}" if found.get("line") else str(found["path"])


def _target_results(result: dict[str, Any], target: str) -> list[dict[str, Any]]:
    """Move unrelated and repository-wide findings into visible non-blocking context."""
    rules = {rule.id: rule for rule in registry.all_rules()}
    plugin = "/".join(target.split("/")[:2])
    context: list[dict[str, Any]] = []
    for level in ("errors", "warnings", "advisories", "notes"):
        kept = []
        for finding in result.get(level, []):
            rule = rules.get(finding["rule"])
            path = str(finding["path"])
            in_target = path == target or path.startswith(target + "/")
            in_plugin = path == plugin or path.startswith(plugin + "/")
            relevant = (
                rule is None
                or rule.setup
                or (rule.scope != "repo" and (in_target or (rule.scope == "plugin" and in_plugin)))
            )
            if relevant:
                kept.append(finding)
            else:
                context.append({"severity": level, **finding})
        result[level] = kept
    return context


def run(
    root: str | Path,
    *,
    target: str | None = None,
    policy: str | Path | None = None,
    rule_overrides: dict[str, str] | None = None,
    baseline: Baseline | None = None,
    target_only: bool = False,
    runtime: str = "portable",
) -> dict[str, Any]:
    try:
        result = rules.check(
            root,
            target=target,
            policy_path=policy,
            rule_overrides=rule_overrides,
            baseline=baseline,
            runtime=runtime,
        )
    except (OSError, ValueError, TypeError) as exc:
        return {
            "status": "ERROR",
            "exit_code": 2,
            "detail": str(exc),
            "output": f"ERROR: {exc}\n",
            "passed": None,
            "failed": None,
            "warnings": None,
            "findings": [],
            "size_findings": [],
            "advisories": None,
            "advisory_findings": [],
        }
    context = _target_results(result, target) if target_only and target else []
    errors: list[dict[str, Any]] = result["errors"]
    warnings: list[dict[str, Any]] = result["warnings"]
    registry_by_id = registry.by_id()
    writing_warnings = [
        w
        for w in warnings
        if registry_by_id.get(w["rule"]) is None or registry_by_id[w["rule"]].check == "writing"
    ]
    specification_warnings = [
        w
        for w in warnings
        if registry_by_id.get(w["rule"]) is not None
        and registry_by_id[w["rule"]].check == "specification"
    ]
    advisories: list[dict[str, Any]] = result.get("advisories", [])
    notes: list[dict[str, Any]] = result.get("notes", [])
    passed: int = result["passed"]
    incomplete = any(e["rule"] in ids.INCOMPLETE for e in errors)
    # A setup problem (bad policy, unknown rule, missing program) is an ERROR, exit code 2. Findings are FAIL, exit code 1.
    status = "ERROR" if incomplete else "FAIL" if errors or not passed else "PASS"
    lines = [f"❌ {e['rule']} {_where(e)}: {e['message']}" for e in errors]
    lines += [f"⚠️ {w['rule']} {_where(w)}: {w['message']}" for w in warnings]
    lines += [f"💡 {a['rule']} {_where(a)}: {a['message']}" for a in advisories]
    lines += [f"📝 {n['rule']} {_where(n)}: {n['message']}" for n in notes]
    lines += [f"✅ Passed: {passed}", f"❌ Failed: {len(errors)}", f"⚠️ Warnings: {len(warnings)}"]
    if advisories:
        lines.append(f"💡 Composition notes: {len(advisories)}")
    suppressed, baselined = result.get("suppressed", 0), result.get("baselined", 0)
    if suppressed or baselined:
        lines.append(f"🙈 Suppressed inline: {suppressed}; baselined: {baselined}")
    if not passed:
        lines.append("⚠️ No skills found to validate")
    output = "\n".join(lines) + "\n"
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write(
                f"passed={passed}\nfailed={len(errors)}\nrecommendations={len(warnings)}\n"
            )
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            stream.write(
                f"## Marketplace Validator\n\n| Result | Count |\n| --- | ---: |\n| Passed skills | {passed} |\n| Failed checks | {len(errors)} |\n| Size recommendations | {len(warnings)} |\n"
            )
    return {
        "status": status,
        "exit_code": 2 if status == "ERROR" else 1 if status == "FAIL" else 0,
        "detail": "Marketplace rule validation.",
        "output": output,
        "passed": passed,
        "failed": None if incomplete else len(errors),
        "warnings": None if incomplete else len(writing_warnings),
        "findings": [f"{e['rule']} {_where(e)}: {e['message']}" for e in errors],
        "size_findings": [
            {"skill": _where(w), "message": w["message"], "rule": w["rule"]}
            for w in writing_warnings
        ],
        "specification_warnings": [
            f"{w['rule']} {_where(w)}: {w['message']}" for w in specification_warnings
        ],
        "suppressed": suppressed,
        "baselined": baselined,
        "records": [
            {"severity": severity, **f}
            for severity, group in (
                ("error", errors),
                ("warn", warnings),
                ("warn", advisories),
                ("info", notes),
            )
            for f in group
        ],
        "advisories": None if incomplete else len(advisories),
        "advisory_findings": [f"{a['rule']} {_where(a)}: {a['message']}" for a in advisories],
        "marketplace_context": context,
        "target_only": target_only,
    }


def checks(
    results: list[dict[str, Any]], targets: list[str] | None = None
) -> dict[str, dict[str, Any]]:
    """Return the common specification and writing result records."""
    severity = {"PASS": 0, "FAIL": 1, "ERROR": 2}
    status = max((r["status"] for r in results), key=lambda s: severity[s])
    findings = [line for r in results for line in r["findings"]]
    if status != "PASS" and not findings:
        findings = [r["detail"] for r in results if r["status"] != "PASS"]
    coverage_known = all(r["failed"] is not None for r in results)
    specification = {
        "name": "specification",
        "status": status,
        "detail": "Targeted marketplace rules; unrelated skills and manifests are not individually validated."
        if targets is not None
        else "Marketplace-wide structural and policy validation.",
        "scope": targets if targets is not None else "marketplace",
        "coverage": {
            "spec": "RUN" if coverage_known else "UNKNOWN",
            "marketplace_policy": ("PARTIAL" if targets is not None else "RUN")
            if coverage_known
            else "UNKNOWN",
            "plugin_manifest": ("TARGET_PLUGIN" if targets is not None else "RUN")
            if coverage_known
            else "UNKNOWN",
            "marketplace_consistency": "RUN" if coverage_known else "UNKNOWN",
        },
        "findings": findings[:100],
        "findings_truncated": len(findings) > 100,
    }
    spec_warnings = [w for r in results for w in r.get("specification_warnings", [])]
    if spec_warnings:
        if specification["status"] == "PASS":
            specification["status"] = "WARNING"
        specification["findings"] = [*specification["findings"], *spec_warnings][:100]
    context = [f for r in results for f in r.get("marketplace_context", [])]
    if any(r.get("target_only") for r in results):
        specification["detail"] = (
            "Selected target findings gate this run; marketplace-wide findings are non-blocking context."
        )
        specification["coverage"]["marketplace_consistency"] = "CONTEXT_ONLY"
        specification["marketplace_context"] = context
        specification["marketplace_context_count"] = len(context)
    warning_values = [r["warnings"] for r in results]
    if all(v is not None for v in warning_values):
        count = sum(warning_values)
        writing = {
            "name": "writing",
            "status": "WARNING" if count else "NOT_RUN",
            "detail": "Configured deterministic source-size and Markdown checks; semantic writing review was not run.",
            "size_warnings": count,
            "findings": [f for r in results for f in r["size_findings"]],
        }
    else:
        writing = {
            "name": "writing",
            "status": "NOT_RUN",
            "detail": "Size warnings unavailable; semantic writing review was not run.",
        }
    found = [f for r in results for f in r.get("advisory_findings", [])]
    records = {"specification": specification, "writing": writing}
    inline, baselined = (
        sum(r.get("suppressed", 0) for r in results),
        sum(r.get("baselined", 0) for r in results),
    )
    if inline or baselined:
        specification["suppressed"] = {"inline": inline, "baseline": baselined}
    if found:
        # Heuristics only: a clean run proves nothing about overlap, so no record is made then.
        records["cross_skill"] = {
            "name": "cross_skill",
            "status": "WARNING",
            "detail": "Heuristic composition checks (overlap, drifted copies, dangling handoffs); semantic cross-skill review was not run.",
            "findings": found[:100],
            "findings_truncated": len(found) > 100,
        }
    return records
