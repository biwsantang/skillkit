"""Maintainer-guide provenance rules."""

from __future__ import annotations

import re
from pathlib import Path

from . import ids
from .context import Context, frontmatter_field, read_text, split_frontmatter

PROVENANCE_VALUES = ("original", "inspired", "derived", "adapted", "copied")
REUSES_SOURCES = ("inspired", "derived", "adapted", "copied")
ADAPTS = ("derived", "adapted")
PROVENANCE_HEADING = re.compile(r"^## Provenance\s*$", re.M)
ORIGINAL_STATEMENT = re.compile(
    r"no (material )?(external|prior).*(source|skill)|no.*(source|skill).*material", re.I
)
PINNED_SOURCE = re.compile(r"^\s*-\s+.*`(?:commit|tag|content-hash):\s*[^`]+`", re.M)


def check_provenance(ctx: Context, skill: Path, relative: str) -> None:
    """Validate `maintainer/MAINTAINER.md` frontmatter and its Provenance section."""
    contents = read_text(ctx.root / (ctx.places(skill).doc or ""))
    if not contents:
        ctx.findings.fail(ids.PROVENANCE_GUIDE, relative, "Missing maintainer guide")
        return
    front, _ = split_frontmatter(contents)
    provenance, reviewed = (
        frontmatter_field(front, "provenance"),
        frontmatter_field(front, "reviewed"),
    )
    if provenance not in PROVENANCE_VALUES:
        ctx.findings.fail(ids.PROVENANCE_VALUE, relative, "Invalid provenance")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", reviewed):
        ctx.findings.fail(ids.PROVENANCE_REVIEWED, relative, "Invalid review date")
    if len(PROVENANCE_HEADING.findall(contents)) != 1:
        ctx.findings.fail(ids.PROVENANCE_SECTION, relative, "Expected one provenance section")
        return
    section = re.split(r"^## ", PROVENANCE_HEADING.split(contents)[1], flags=re.M)[0]
    if provenance == "original" and not ORIGINAL_STATEMENT.search(section):
        ctx.findings.fail(ids.PROVENANCE_ORIGINAL, relative, "Original source statement missing")
    if provenance in REUSES_SOURCES and (
        not re.search(r"^### Sources\s*$", section, re.M) or not PINNED_SOURCE.search(section)
    ):
        ctx.findings.fail(ids.PROVENANCE_SOURCES, relative, "Pinned source required")
    if provenance in ADAPTS and not re.search(r"^### Adaptation\s*$", section, re.M):
        ctx.findings.fail(ids.PROVENANCE_ADAPTATION, relative, "Adaptation section required")
