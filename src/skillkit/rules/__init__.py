"""Marketplace rules: manifests, catalogues, skills, provenance and runtime boundaries.

`check()` loads the policy, then runs the rule modules in a fixed order. Each rule is a
small function that takes a `Context` and reports through `ctx.findings`; add a new rule
by writing one and calling it from `run_rules`.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from .. import layout, policy, severity
from ..findings import Findings, Result
from ..suppress import Baseline, Suppressor
from . import (
    boundaries,
    catalog,
    composition,
    contracts,
    external,
    ids,
    maintainer,
    output_contract,
    prompt_coverage,
    references,
    registry,
    skills,
    source_quality,
)
from .context import Abort, Context

__all__ = ["build_resolver", "check", "ids", "run_rules"]


def build_resolver(cfg: dict[str, Any], cli: dict[str, str] | None = None) -> severity.Resolver:
    """The severity resolver for a resolved policy and the `--rule` overrides."""
    rules = registry.all_rules()
    return severity.Resolver(
        cfg.get("rules"),
        cfg.get("overrides"),
        cli,
        known=[rule.id for rule in rules],
        checks={rule.id: rule.check for rule in rules},
        locked=[rule.id for rule in rules if rule.setup],
        scopes={rule.id: rule.scope for rule in rules},
    )


def _load_context(
    root: Path,
    target: str | None,
    policy_path: str | Path | None,
    findings: Findings,
    cli: dict[str, str] | None = None,
    baseline: Baseline | None = None,
) -> Context:
    """Validate the inputs and policy; raise Abort (after reporting) if the check cannot start."""
    try:
        policy_path = Path(
            policy_path
            or os.environ.get("MARKETPLACE_VALIDATION_POLICY")
            or policy.preset_path("default")
        )
        cfg = policy.load(policy_path)
        findings.resolver = build_resolver(cfg, cli)
    except (policy.PolicyError, severity.SeverityError, OSError) as exc:
        findings.fail(ids.POLICY, policy_path, str(exc))
        raise Abort from None
    findings.suppressor = Suppressor(root)
    findings.baseline = baseline
    directory = os.environ.get("MARKETPLACE_PLUGIN_DIRECTORY", "plugins")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", directory):
        findings.fail(ids.PLUGIN_DIRECTORY, directory, "Invalid plugin directory")
        raise Abort
    for folder in layout.folders(cfg).values():
        try:
            resolved = _resolve_allow_missing(root / folder)
            plugin_root = _resolve_allow_missing(root / directory)
        except (OSError, RuntimeError) as exc:
            findings.fail(
                ids.POLICY, policy_path, f"Cannot resolve maintainer folder {folder}: {exc}"
            )
            raise Abort from None
        if (
            not resolved.is_relative_to(root)
            or resolved.is_relative_to(plugin_root)
            or plugin_root.is_relative_to(resolved)
        ):
            findings.fail(
                ids.POLICY, policy_path, "Maintainer folders must be outside the plugin directory"
            )
            raise Abort
    ctx = Context(
        root=root,
        cfg=cfg,
        directory=directory,
        target=target,
        findings=findings,
        layout=layout.detect(root, cfg, directory),
        folders=layout.folders(cfg),
    )
    if target and not _valid_target(ctx, target):
        findings.fail(ids.TARGET, target, "Invalid marketplace target")
        raise Abort
    return ctx


def _resolve_allow_missing(path: Path) -> Path:
    """Resolve existing paths strictly, while allowing folders that have not been created yet."""
    try:
        return path.resolve(strict=True)
    except FileNotFoundError:
        return path.resolve()


def _valid_target(ctx: Context, target: str) -> bool:
    shape = re.escape(ctx.directory) + r"/[a-zA-Z0-9_-]+(?:/skills/[a-zA-Z0-9_-]+)?"
    if not re.fullmatch(shape, target) or not (ctx.root / target).is_dir():
        return False
    return "/skills/" not in target or (ctx.root / target / "SKILL.md").is_file()


def run_rules(
    root: str | Path,
    target: str | None = None,
    policy_path: str | Path | None = None,
    rule_overrides: dict[str, str] | None = None,
    baseline: Baseline | None = None,
    runtime: str = "portable",
) -> Result:
    """Run every rule against `root`; `target` narrows per-plugin and per-skill checks."""
    root = Path(root).resolve()
    findings = Findings()
    try:
        ctx = _load_context(root, target, policy_path, findings, rule_overrides, baseline)
        ctx.runtime = runtime
        return Result(findings, _run(ctx))
    except Abort:
        return Result(findings, 0)


def _run(ctx: Context) -> int:
    """Run the rules in order; return how many skills passed. May raise Abort."""
    if (ctx.root / "skills").is_dir():
        ctx.findings.fail(ids.ROOT_SKILLS, "skills", "Root skills directory is not supported")
    entry_lists = catalog.load_catalogs(ctx)
    if not (ctx.root / ctx.directory).is_dir():
        ctx.findings.fail(ids.PLUGIN_DIRECTORY, ctx.directory, "Missing plugin directory")
        raise Abort
    names = catalog.collect_plugin_names(ctx, entry_lists)
    for name in sorted(names):
        if not ctx.target or ctx.target.split("/")[1] == name:
            catalog.check_plugin(ctx, name, entry_lists)
    skill_files = skills.find_skills(ctx)
    skills.check_duplicate_names(ctx, skill_files)
    passed = sum(
        skills.check_skill(ctx, path) for path in skill_files if skills.in_scope(ctx, path.parent)
    )
    if ctx.cfg.get("require-prompt-coverage"):
        prompt_coverage.check(ctx, skill_files)
    catalog.check_catalog_inventory(ctx, entry_lists, names)
    # Global checks run even for a targeted invocation, matching the gate.
    references.check_retired_references(ctx)
    if ctx.cfg.get("require-maintainer-guides"):
        maintainer.check_maintainer_artifacts(ctx, skill_files)
    source_quality.check_instruction_budgets(ctx, skill_files)
    source_quality.check_reference_depth(ctx, skill_files)
    source_quality.check_cross_skill_duplicates(ctx, skill_files)
    source_quality.check_duplicate_descriptions(ctx, skill_files)
    source_quality.check_source_integrity(ctx)
    output_contract.check(ctx, skill_files)
    source_quality.check_bidi_controls(ctx)
    boundaries.check_runtime_boundaries(ctx, skill_files)
    if ctx.cfg.get("composition-checks"):
        composition.check_composition(ctx, skill_files, set(names))
        contracts.check_contracts(ctx, skill_files)
    external.check_external(ctx)
    boundaries.check_hooks(ctx)
    return passed


def check(
    root: str | Path,
    target: str | None = None,
    policy_path: str | Path | None = None,
    rule_overrides: dict[str, str] | None = None,
    baseline: Baseline | None = None,
    runtime: str = "portable",
) -> dict[str, Any]:
    """Run the rules and return `{'errors': [...], 'warnings': [...], 'passed': n}`."""
    return run_rules(root, target, policy_path, rule_overrides, baseline, runtime).as_dict()
