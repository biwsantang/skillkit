"""Materialize explicitly linked plugin resources for isolated skill evaluation."""

from __future__ import annotations

import hashlib
import shutil
import stat
from pathlib import Path

from ..links import SCHEME, links


def _safe_target(path: Path, boundary: Path) -> Path:
    """Reject symlinks, traversal and maintainer files before reading a path."""
    if not path.is_absolute() or not path.is_relative_to(boundary):
        raise ValueError(f"runtime reference escapes plugin: {path}")
    current = boundary
    for part in path.relative_to(boundary).parts:
        if part == "..":
            current = current.parent
            if not current.is_relative_to(boundary):
                raise ValueError(f"runtime reference escapes plugin: {path}")
            continue
        if part in (".git", "maintainer"):
            raise ValueError(f"runtime reference targets excluded material: {path}")
        current = current / part
        if current.is_symlink():
            raise ValueError(f"runtime reference uses symlink: {path}")
    if not current.resolve().is_relative_to(boundary):
        raise ValueError(f"runtime reference escapes plugin: {path}")
    return current


def materialize_shared(skill: Path, installed: Path) -> dict:
    """Copy transitive Markdown-linked plugin files without installing peer skills.

    Paths preserve plugin-relative layout. Only recognized Markdown links are
    materialized; other runtime dependencies must be explicitly represented.
    """
    skill = skill.resolve()
    plugin = skill.parent.parent
    is_plugin = skill.parent.name == "skills" and any(
        (plugin / host / "plugin.json").is_file() for host in (".codex-plugin", ".claude-plugin")
    )
    boundary = plugin if is_plugin else skill
    output_root = installed.parent.parent if is_plugin else installed
    queue = sorted(
        p
        for p in skill.rglob("*.md")
        if p.is_file()
        and not any(part in ("maintainer", ".git") for part in p.relative_to(skill).parts)
    )
    seen: set[Path] = set()
    shared: dict[str, dict[str, str]] = {}
    while queue:
        document = _safe_target(queue.pop(), boundary)
        if document in seen:
            continue
        seen.add(document)
        for destination in links(document.read_text(encoding="utf-8")):
            if SCHEME.match(destination) or destination.startswith("//"):
                continue
            relative = destination.split("#", 1)[0].split("?", 1)[0]
            if not relative:
                continue
            target = _safe_target(document.parent / relative, boundary)
            if target.is_relative_to(skill):
                continue
            if target.name == "SKILL.md" or target.is_dir():
                raise ValueError(
                    f"shared reference must name a file, not a peer skill or directory: {destination}"
                )
            if not target.is_file():
                raise ValueError(f"shared runtime reference missing: {destination}")
            rel = target.relative_to(boundary)
            dest = output_root / rel
            mode = stat.S_IMODE(target.stat().st_mode)
            if dest.exists() and (
                not dest.is_file()
                or dest.read_bytes() != target.read_bytes()
                or stat.S_IMODE(dest.stat().st_mode) != mode
            ):
                raise ValueError(f"conflicting shared runtime reference: {rel}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copy2(target, dest)
            shared[rel.as_posix()] = {
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "mode": oct(mode),
            }
            if target.suffix.lower() in (".md", ".markdown"):
                queue.append(target)
    return dict(sorted(shared.items()))


def verify_shared(installed: Path, shared: dict) -> bool:
    """Confirm recorded files remain unchanged after an agent run."""
    if any(path.is_symlink() for path in (installed, installed.parent, installed.parent.parent)):
        return False
    root = installed.parent.parent.resolve()
    try:
        for relative, recorded in shared.items():
            target = _safe_target(root / relative, root)
            if (
                not target.is_file()
                or hashlib.sha256(target.read_bytes()).hexdigest() != recorded["sha256"]
            ):
                return False
            if oct(stat.S_IMODE(target.stat().st_mode)) != recorded["mode"]:
                return False
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return True
