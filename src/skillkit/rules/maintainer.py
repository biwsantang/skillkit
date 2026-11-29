"""Rules about maintainer material kept beside, but out of, the runtime skill."""

from __future__ import annotations

import re
from pathlib import Path

from . import ids
from .context import Context, read_text

REQUIRED_HEADINGS = (
    "Purpose and Boundaries",
    "Change Impact Map",
    "Discovery Contract",
    "Evaluation Plan",
    "Provenance",
    "Review Status",
)
LEGACY_ARTIFACTS = ("discovery-contract.md", "eval-plan.md", "maintainer-evals.md")
MAINTAINER_LINK = re.compile(
    r"\]\([^)]*(references/(?:discovery-contract|eval-plan|maintainer-evals)\.md|maintainer/)"
)


def check_maintainer_artifacts(ctx: Context, skills: list[Path]) -> None:
    """Maintainer guides must exist, be complete, and never leak into runtime files."""
    for hidden in (ctx.root / ctx.directory).rglob(".maintainer"):
        if hidden.is_dir():
            ctx.findings.fail(
                ids.MAINTAINER_HIDDEN, ctx.relative(hidden), "Move hidden maintainer directory"
            )
    if ctx.layout == "separate":
        _check_orphans(ctx)
        for plugin in (ctx.root / ctx.directory).iterdir():
            if plugin.is_dir() and (plugin / "maintainer").is_dir():
                ctx.findings.fail(
                    ids.MAINTAINER_HIDDEN,
                    ctx.relative(plugin),
                    "Move maintainer material outside the plugin",
                )
    for skill_file in skills:
        skill = skill_file.parent
        _check_legacy_artifacts(ctx, skill)
        if ctx.layout == "separate" and (skill / "maintainer").is_dir():
            ctx.findings.fail(
                ids.MAINTAINER_HIDDEN,
                ctx.relative(skill),
                "Move maintainer material outside the plugin",
            )
        if MAINTAINER_LINK.search(read_text(skill_file)):
            ctx.findings.fail(
                ids.MAINTAINER_RUNTIME_LINK,
                ctx.relative(skill_file),
                "Runtime link to maintainer artifact",
            )
        if (skill / "evals").is_dir():
            ctx.findings.fail(
                ids.MAINTAINER_EVALS, ctx.relative(skill), "Move evals under maintainer"
            )
        _check_guide(ctx, skill)


def _check_legacy_artifacts(ctx: Context, skill: Path) -> None:
    for subdirectory in ("references", "maintainer"):
        for name in LEGACY_ARTIFACTS:
            artifact = skill / subdirectory / name
            if artifact.is_file():
                ctx.findings.fail(
                    ids.MAINTAINER_LEGACY, ctx.relative(artifact), "Legacy maintainer artifact"
                )


def _check_guide(ctx: Context, skill: Path) -> None:
    guide = read_text(ctx.root / (ctx.places(skill).doc or ""))
    if not guide:
        ctx.findings.fail(
            ids.MAINTAINER_GUIDE, ctx.relative(skill), "Missing or empty maintainer guide"
        )
    elif any(
        not re.search(r"^## " + re.escape(heading) + r"$", guide, re.M)
        for heading in REQUIRED_HEADINGS
    ):
        ctx.findings.fail(
            ids.MAINTAINER_HEADINGS, ctx.relative(skill), "Maintainer guide is missing sections"
        )


def _check_orphans(ctx: Context) -> None:
    """Check mirrored entries under known plugins without claiming unrelated repository docs."""
    plugins = ctx.root / ctx.directory
    for kind, folder in ctx.folders.items():
        base = ctx.root / folder
        if not base.is_dir():
            continue
        for plugin in sorted(base.iterdir()):
            if not plugin.is_dir():
                continue
            runtime = plugins / plugin.name
            if not runtime.is_dir():
                # General-purpose docs and tests can contain unrelated folders.
                if kind not in ("docs", "tests"):
                    ctx.findings.fail(
                        ids.MAINTAINER_ORPHAN, ctx.relative(plugin), "No matching plugin"
                    )
                continue
            for entry in sorted(plugin.iterdir()):
                if kind == "docs" and entry.is_file() and entry.name == "index.md":
                    continue
                if (
                    kind in ("specs", "evals")
                    and entry.is_file()
                    and entry.name == "composition.json"
                ):
                    continue
                if kind in ("docs", "specs"):
                    if not entry.is_file() or entry.suffix != ".md":
                        continue
                    name = entry.stem
                else:
                    if not entry.is_dir():
                        continue
                    name = entry.name
                if not (runtime / "skills" / name / "SKILL.md").is_file():
                    ctx.findings.fail(
                        ids.MAINTAINER_ORPHAN, ctx.relative(entry), "No matching skill"
                    )
