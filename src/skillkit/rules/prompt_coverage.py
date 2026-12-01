"""Check repository Agent Prompt declarations against the marketplace skills."""

from collections import Counter
from pathlib import Path

import yaml  # type: ignore[import-untyped]

from ..yaml_frontmatter import UniqueKeyLoader
from . import ids, skills
from .context import Context, split_frontmatter

MINIMUM_PROMPTS = 2


def _references(path: Path, root: Path) -> set[str]:
    if (
        path.is_symlink()
        or path.parent.is_symlink()
        or not path.resolve().is_relative_to(root)
        or not path.is_file()
    ):
        raise ValueError("Prompt entry must be a regular file inside the repository catalog")
    front, body = split_frontmatter(path.read_text(encoding="utf-8"))
    if not front or not body.strip():
        raise ValueError("PROMPT.md needs YAML frontmatter and a prompt body")
    if len(front) > 1024 * 1024:
        raise ValueError("Prompt frontmatter exceeds 1 MiB")
    metadata = yaml.load(front, Loader=UniqueKeyLoader)  # noqa: S506 — SafeLoader subclass.
    if not isinstance(metadata, dict) or metadata.get("name") != path.parent.name:
        raise ValueError("Prompt name must match its package directory")
    refs = metadata.get("skills", [])
    if not isinstance(refs, list) or any(
        not isinstance(ref, str) or not ref.strip() for ref in refs
    ):
        raise ValueError("Prompt skills must be a list of nonempty references")
    return set(refs)


def check(ctx: Context, skill_files: list[Path]) -> None:
    catalog = ctx.root / "prompts"
    if catalog.is_symlink():
        ctx.findings.fail(ids.PROMPT_CATALOG, "prompts", "Prompt catalog must be a local directory")
        return
    counts: Counter[str] = Counter()
    for entry in sorted(catalog.glob("*/PROMPT.md")):
        try:
            counts.update(_references(entry, ctx.root))
        except (OSError, RuntimeError, ValueError, yaml.YAMLError) as exc:
            ctx.findings.fail(ids.PROMPT_CATALOG, ctx.relative(entry), str(exc))
    for file in skill_files:
        skill = file.parent
        if skills.in_scope(ctx, skill):
            plugin = skill.relative_to(ctx.root).parts[1]
            ref = f"{plugin}:{skill.name}"
            if counts[ref] < MINIMUM_PROMPTS:
                ctx.findings.fail(
                    ids.PROMPT_COVERAGE,
                    ctx.relative(file),
                    f"{ref} is referenced by {counts[ref]} Agent Prompt packages; "
                    f"add at least {MINIMUM_PROMPTS - counts[ref]} distinct packages under prompts/",
                )
