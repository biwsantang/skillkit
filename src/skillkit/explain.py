"""`skill-quality explain <rule> <path>`: the severity a rule has at a path, and why.

The answer comes from the same resolver the checks use, so it cannot disagree with a run. It
lists every setting that applied, in order, and names the one that decided: the rule's default,
a preset, the `rules` map, an `overrides` entry, or `--rule`. An inline comment or a baseline
entry does not change the severity. It hides the finding afterwards, so they are reported
separately.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from . import policy, suppress
from .rules import build_resolver, registry

DEFAULT_LAYER = "default"


def _rules_label(origin: str) -> str:
    """A reader's name for a `rules` source: `rules`, `preset strict`, `rules (extends base.json)`."""
    if origin == "policy":
        return "rules"
    return origin if origin.startswith("preset") else f"rules ({origin})"


def _override_label(index: int | None, override_sources: list[str]) -> str:
    origin = (
        override_sources[index] if index is not None and index < len(override_sources) else "policy"
    )
    return f"overrides[{index}]" if origin == "policy" else f"overrides[{index}] ({origin})"


def relative(root: Path, value: str) -> str:
    """The repository-relative form of a path, so it matches the paths findings carry."""
    path = Path(value)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(root).as_posix()
        except ValueError:
            return path.as_posix()
    return Path(value).as_posix().removeprefix("./").rstrip("/") or "."


def explain(
    root: Path,
    rule_id: str,
    path: str,
    policy_path: Path | None = None,
    cli: dict[str, str] | None = None,
    baseline: suppress.Baseline | None = None,
) -> dict[str, Any]:
    """Return the severity of `rule_id` at `path` and the trail of settings behind it.

    Raises ValueError for an unknown rule or an unusable policy.
    """
    rules = registry.by_id()
    if rule_id not in rules:
        raise ValueError(f'unknown rule "{rule_id}"; see the rules table in the validator README')
    rule = rules[rule_id]
    path = relative(root, path)
    source = Path(policy_path) if policy_path else policy.preset_path("default")
    cfg = policy.load(source)
    resolver = build_resolver(cfg, cli)
    rule_sources, override_sources = policy.sources(source)
    steps = resolver.trace(rule_id, path)
    trail: list[dict[str, Any]] = [
        {"layer": DEFAULT_LAYER, "severity": rule.severity, "detail": "the rule default"}
    ]
    for step in steps:
        if step.layer == "rules":
            # The merged map keeps only the last value for a key; show each layer that named it.
            history = rule_sources.get(step.pattern) or [("policy", step.severity)]
            trail += [
                {
                    "layer": _rules_label(origin),
                    "severity": value,
                    "detail": f'"{step.pattern}": "{value}"',
                }
                for origin, value in history
            ]
            continue
        layer = (
            "--rule" if step.layer == "--rule" else _override_label(step.position, override_sources)
        )
        detail = f'"{step.pattern}": "{step.severity}"'
        if step.files:
            detail += f" for files {', '.join(step.files)}"
        trail.append({"layer": layer, "severity": step.severity, "detail": detail})
    deciding = trail[-1]
    notes: list[str] = []
    if rule.setup:
        notes.append("This is a setup rule: no setting can change its severity.")
    if rule.policy and not cfg.get(rule.policy):
        notes.append(
            f"The rule does not run: it needs the `{rule.policy}` policy setting, which is off."
        )
    if rule.requires and deciding["severity"] != "off":
        status = (
            "found on PATH"
            if shutil.which(rule.requires)
            else "not found on PATH, so a run would exit with code 2"
        )
        notes.append(f"The rule needs the program `{rule.requires}`, which is {status}.")
    elif rule.requires:
        notes.append(
            f"The rule is off until a setting turns it on. When on, it needs the program `{rule.requires}`."
        )
    if (
        deciding["severity"] == "info"
        and deciding["layer"] == DEFAULT_LAYER
        and rule.check == "prose"
    ):
        notes.append("A prose suggestion stays hidden until a setting names the rule.")
    inline = None
    if not rule.setup:
        found = suppress.Suppressor(root).source(rule_id, path)
        inline = found.relative_to(root).as_posix() if found else None
    covered = partly = 0
    if baseline is not None and not rule.setup:
        entries = [e for e in baseline.entries if e["rule"] == rule_id and e["path"] == path]
        covered = sum("subject" not in e for e in entries)
        partly = len(entries) - covered
    return {
        "rule": rule_id,
        "path": path,
        "scope": rule.scope,
        "severity": deciding["severity"],
        "set_by": deciding["layer"],
        "trail": trail,
        "inline": inline,
        "baseline": "covered" if covered else "partly" if partly else None,
        "notes": notes,
    }


def render(result: dict[str, Any]) -> str:
    """The human-readable answer."""
    lines = [
        f"{result['rule']} at {result['path']}",
        f"severity   {result['severity']}",
        f"set by     {result['set_by']}",
        "trail",
    ]
    lines += [
        f"  {step['layer']:<24} {step['severity']:<6} {step['detail']}" for step in result["trail"]
    ]
    if result["inline"]:
        lines.append(
            f"inline     disabled by a comment in {result['inline']}; the finding is hidden"
        )
    if result["baseline"] == "covered":
        lines.append("baseline   a baseline entry covers it; the finding is hidden")
    elif result["baseline"] == "partly":
        lines.append(
            "baseline   entries narrow to single findings (a subject); they hide those findings only"
        )
    lines += result["notes"]
    return "\n".join(lines)
