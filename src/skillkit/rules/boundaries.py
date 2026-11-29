"""Runtime boundary and hook rules."""

from __future__ import annotations

from pathlib import Path

from .. import links
from . import ids
from .context import Context, read_text

SKILL_QUALITY = Path(__file__).resolve().parents[1]
ACTION_DIRECTORY = Path(__file__).resolve().parents[2]


def check_runtime_boundaries(ctx: Context, skills: list[Path]) -> None:
    """Runtime Markdown must not link outside its skill, except listed legacy exceptions."""
    legacy = ctx.cfg.get("legacy-external-reference-skills", [])
    for skill_file in skills:
        relative = ctx.relative(skill_file)
        destinations = [
            destination
            for destination in links.links(read_text(skill_file))
            if destination.startswith("../")
        ]
        plugin = (
            ctx.root / ctx.directory / skill_file.relative_to(ctx.root / ctx.directory).parts[0]
        )
        if ctx.cfg.get("allow-plugin-references"):
            destinations = [
                destination
                for destination in destinations
                if not (skill_file.parent / destination.split("#", 1)[0])
                .resolve()
                .is_relative_to(plugin.resolve())
            ]
        if not destinations:
            continue
        if relative in legacy:
            ctx.findings.warn(
                ids.RUNTIME_BOUNDARY_LEGACY, relative, "Legacy external runtime reference"
            )
        else:
            ctx.findings.fail(ids.RUNTIME_BOUNDARY, relative, "External runtime reference")


def check_hooks(ctx: Context) -> None:
    """Run the Python hook validator when the policy enables it."""
    if not ctx.cfg.get("validate-python-hooks"):
        return
    script = ACTION_DIRECTORY / "validate-hooks.sh"
    result = ctx.run(
        "bash", str(script if script.is_file() else SKILL_QUALITY / "validate-hooks.sh")
    )
    if result.returncode:
        ctx.findings.fail(ids.HOOKS, ctx.directory, result.stdout + result.stderr)
