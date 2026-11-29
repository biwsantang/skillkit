"""Per-skill rules: spec, naming policy and size estimates."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from .. import spec
from . import ids
from .context import Context, frontmatter_field, read_text, split_frontmatter
from .provenance import check_provenance

MAX_NAME_LENGTH = 64
MAX_METADATA_TOKENS = 100
MAX_BODY_TOKENS = 5000
NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def find_skills(ctx: Context) -> list[Path]:
    """Every `<plugins>/*/skills/*/SKILL.md` file, sorted."""
    pattern = re.compile(re.escape(ctx.directory) + r"/.*/skills/.*/SKILL\.md")
    return sorted(
        path
        for path in (ctx.root / ctx.directory).rglob("*")
        if path.name == "SKILL.md" and path.is_file() and pattern.fullmatch(ctx.relative(path))
    )


def check_duplicate_names(ctx: Context, skills: list[Path]) -> None:
    for name, count in Counter(path.parent.name for path in skills).items():
        if count > 1:
            ctx.findings.fail(ids.DUPLICATE_SKILL, name, "Duplicate skill name")


def in_scope(ctx: Context, skill: Path) -> bool:
    """A targeted run checks only the target skill or the target plugin's skills."""
    if not ctx.target:
        return True
    relative = ctx.relative(skill)
    return relative == ctx.target or relative.split("/skills/", 1)[0] == ctx.target


def check_skill(ctx: Context, skill_file: Path) -> bool:
    """Run every per-skill rule; return True if the skill produced no errors."""
    skill = skill_file.parent
    relative = ctx.relative(skill)
    before = len(ctx.findings.errors)
    problems = spec.validate(skill, claude_hooks=ctx.runtime == "claude")
    if problems:
        ctx.findings.fail(ids.SPEC, relative, "; ".join(problems))
        return False
    front, body = split_frontmatter(read_text(skill_file))
    _check_name(ctx, skill, relative, front)
    _check_naming_policy(ctx, skill_file, relative)
    _check_size(ctx, skill, relative, body)
    if ctx.cfg.get("require-maintainer-guides"):
        check_provenance(ctx, skill, relative)
    return len(ctx.findings.errors) == before


def _check_name(ctx: Context, skill: Path, relative: str, front: str) -> None:
    name = skill.name
    if frontmatter_field(front, "name") != name:
        ctx.findings.fail(ids.SKILL_NAME, relative, "SKILL.md name must match folder")
    if re.search(r"^allowed-tools:", front, re.M):
        ctx.findings.warn(
            ids.ALLOWED_TOOLS,
            relative,
            "Review allowed-tools grants; use only when necessary and scope them narrowly",
        )
    if not NAME_PATTERN.fullmatch(name) or len(name) > MAX_NAME_LENGTH:
        ctx.findings.fail(ids.SKILL_TAXONOMY, relative, "Invalid skill name")


def _check_naming_policy(ctx: Context, skill_file: Path, relative: str) -> None:
    cfg, name = ctx.cfg, skill_file.parent.name
    plugin = skill_file.relative_to(ctx.root).parts[1]
    exceptions = cfg.get("skill-name-exceptions", [])
    follows_actions = name.split("-")[0] in cfg.get("skill-action-prefixes", []) or name.split("-")[
        -1
    ] in cfg.get("skill-action-suffixes", [])
    if cfg.get("enforce-action-names") and name not in exceptions and not follows_actions:
        ctx.findings.fail(
            ids.SKILL_ACTION_NAME, relative, "Skill does not follow action naming policy"
        )
    tail = plugin.removeprefix(cfg.get("plugin-namespace-prefix", ""))
    if name not in exceptions and name in (plugin, tail):
        ctx.findings.fail(ids.SKILL_NAMESPACE, relative, "Skill repeats its plugin namespace")


def _check_size(ctx: Context, skill: Path, relative: str, body: str) -> None:
    """Advisory size estimate: UTF-8 bytes / 4, not a tokenizer."""
    try:
        if ctx.runtime == "claude":
            from ..hooks import _skill_frontmatter

            _, source = _skill_frontmatter(read_text(skill / "SKILL.md").lstrip("\ufeff"))
            props, _ = spec.parse_frontmatter(source)
        else:
            props = spec.read_properties(skill)
    except (spec.SpecError, ValueError):
        ctx.findings.warn(ids.SIZE_READ, relative, "Cannot read skill metadata for size estimate")
        return
    metadata_tokens = (
        len((str(props.get("name") or "") + str(props.get("description") or "")).encode()) // 4
    )
    body_tokens = len(body.encode()) // 4
    if metadata_tokens > MAX_METADATA_TOKENS or body_tokens > MAX_BODY_TOKENS:
        ctx.findings.warn(
            ids.SIZE, relative, f"Metadata {metadata_tokens}, body {body_tokens}; UTF-8 bytes / 4"
        )
