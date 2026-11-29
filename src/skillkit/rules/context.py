"""Shared state and small helpers for marketplace rules."""

from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .. import layout as layout_paths
from ..findings import Findings


class Abort(Exception):
    """Stop checking: the remaining rules cannot run meaningfully."""


@dataclass
class Context:
    """What every rule needs: the repository, the policy and a place to report."""

    root: Path
    cfg: dict[str, Any]
    directory: str
    target: str | None
    findings: Findings = field(default_factory=Findings)
    layout: str = "inline"  # `inline` or `separate`, resolved from the policy's `layout` setting
    folders: dict[str, str] = field(default_factory=lambda: dict(layout_paths.DEFAULT_FOLDERS))
    runtime: str = "portable"

    def places(self, path: Path) -> layout_paths.Places:
        """Return maintainer paths for a plugin or skill in the selected layout."""
        location = layout_paths.locate(self.relative(path), self.folders, self.directory)
        if location is None:
            raise ValueError(f"Not a plugin or skill path: {path}")
        return location.places(self.layout)

    def read_json(self, path: str, rule: str) -> Any | None:
        """Parse a JSON file relative to the root, reporting `rule` if it cannot be read."""
        try:
            return json.loads((self.root / path).read_text())
        except (OSError, ValueError) as exc:
            self.findings.fail(rule, path, str(exc))
            return None

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "MARKETPLACE_ROOT": str(self.root)}
        return subprocess.run(
            args, cwd=self.root, env=env, capture_output=True, text=True, check=False
        )

    def relative(self, path: Path) -> str:
        return str(path.relative_to(self.root))


def read_text(path: Path) -> str:
    """Return a file's text, or an empty string if it is missing or unreadable."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeError):
        return ""


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (frontmatter, body) of a Markdown document; both empty without frontmatter."""
    match = re.match(r"\A---\n(.*?)^---(?:\n|$)", text, re.M | re.S)
    if not match:
        return "", ""
    return match.group(1), text[match.end() :]


def frontmatter_field(front: str, name: str) -> str:
    """Return a top-level scalar from frontmatter text with quotes removed."""
    match = re.search(r"^" + re.escape(name) + r":[ \t]*(.*)$", front, re.M)
    return match.group(1).replace('"', "").replace("'", "") if match else ""
