"""Retired skill ids and routes still referenced in scanned source files."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path

from . import ids
from .context import Context, read_text

EXCLUDED_DIRECTORIES = {"node_modules", ".next", "out", "maintainer"}
SKIPPED_FILES = {"validate-skills.sh"}


def _inside_root(ctx: Context, path: Path) -> bool:
    """True if `path` resolves inside the repository; report a boundary finding otherwise."""
    try:
        if path.resolve().is_relative_to(ctx.root):
            return True
        ctx.findings.fail(
            ids.REFERENCE_SCAN_BOUNDARY, path, "Reference scan path escapes repository"
        )
    except (OSError, RuntimeError):
        ctx.findings.fail(ids.REFERENCE_SCAN_BOUNDARY, path, "Cannot resolve reference scan path")
    return False


def iter_sources(ctx: Context) -> Iterator[Path]:
    """Files under the policy's `reference-scan-paths`, never leaving the repository."""
    for relative in ctx.cfg.get("reference-scan-paths", []):
        base = ctx.root / relative
        if not _inside_root(ctx, base):
            continue
        if base.is_file():
            yield base
        elif base.is_dir():
            yield from _walk(ctx, base)


def _walk(ctx: Context, base: Path) -> Iterator[Path]:
    seen: set[Path] = set()
    for folder, directories, files in os.walk(base, followlinks=True):
        current = Path(folder)
        if not _inside_root(ctx, current) or current.resolve() in seen:
            directories[:] = []
            continue
        seen.add(current.resolve())
        directories[:] = [d for d in directories if d not in EXCLUDED_DIRECTORIES]
        for name in files:
            source = current / name
            if name not in SKIPPED_FILES and _inside_root(ctx, source):
                yield source


def check_retired_references(ctx: Context) -> None:
    """Flag scanned files that mention a retired skill id or route."""
    retired_ids = ctx.cfg.get("retired-skill-ids", [])
    retired_routes = ctx.cfg.get("retired-skill-routes", [])
    if not (retired_ids or retired_routes):
        return
    sources = [(source, read_text(source)) for source in iter_sources(ctx)]
    for retired in retired_ids:
        token = re.escape(retired)
        pattern = re.compile(
            r"(skill:[^]| ]*/"
            + token
            + r"\b|plugin:[^]| ]*@"
            + token
            + r"\b|/skills/"
            + token
            + r"\b|name:\s*"
            + token
            + r"\s*$)",
            re.M,
        )
        for path, contents in sources:
            if pattern.search(contents):
                ctx.findings.fail(ids.RETIRED_ID, ctx.relative(path), f"Retired skill id {retired}")
    for route in retired_routes:
        parts = route.split(":", 1)
        pattern = re.compile(re.escape(parts[0]) + r"(:|/)" + re.escape(parts[-1]) + r"\b")
        for path, contents in sources:
            if pattern.search(contents):
                ctx.findings.fail(ids.RETIRED_ROUTE, ctx.relative(path), f"Retired route {route}")
