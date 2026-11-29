"""Read-only filesystem inventory of plugin skills; it does not imply installation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import spec


def collect(root: Path, directory: str = "plugins", target: Path | None = None) -> dict[str, Any]:
    """Discover skills and report invalid metadata without silently dropping them."""
    root = root.resolve()
    base = root / directory
    if not base.is_dir():
        raise ValueError(f"plugin directory not found: {directory}")
    selected = target.resolve() if target else base.resolve()
    if not selected.is_relative_to(base.resolve()):
        raise ValueError("inventory target must be inside the plugin directory")
    skills = (
        [selected / "SKILL.md"]
        if (selected / "SKILL.md").is_file()
        else sorted(selected.glob("*/skills/*/SKILL.md"))
    )
    if selected.parent == base:
        skills = sorted(selected.glob("skills/*/SKILL.md"))
    records = []
    for entry in skills:
        if entry.is_symlink() or not entry.resolve().is_relative_to(base.resolve()):
            raise ValueError(f"unsafe skill path: {entry}")
        relative = entry.relative_to(base)
        if len(relative.parts) != 4 or relative.parts[1] != "skills":
            raise ValueError(f"invalid skill path: {entry}")
        plugin, _, name, _ = relative.parts
        item: dict[str, Any] = {
            "plugin": plugin,
            "skill": name,
            "path": str(entry.relative_to(root)),
        }
        try:
            metadata, body = spec.parse_frontmatter(entry.read_text(encoding="utf-8"))
            item.update(
                {
                    "description": metadata.get("description"),
                    "body_bytes": len(body.encode("utf-8")),
                    "metadata_errors": spec.validate_metadata(metadata, entry.parent),
                }
            )
        except (OSError, UnicodeError, spec.SpecError) as exc:
            item.update({"description": None, "body_bytes": None, "metadata_errors": [str(exc)]})
        records.append(item)
    return {"version": 1, "source": "filesystem", "installed": "unknown", "skills": records}
