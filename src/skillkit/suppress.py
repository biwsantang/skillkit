"""Suppressing findings: file-level inline disables and a baseline file.

Both apply after a finding's severity is known and neither can touch a setup rule.

An inline disable is an HTML comment in Markdown that names the rules it silences for the
whole file:

    <!-- skill-quality-disable size, composition-* -- reason for the exception -->

The spelling `skill-quality disable` is also accepted.

It is read from the file a finding is reported against when that is a Markdown file, and from
the `SKILL.md` of the skill that contains the finding's path. A comment with no rule names
disables nothing, and text inside a fenced code block is ignored so documentation can show the
syntax. The prose engine's own line-level `prose-lint off` comments are separate and unchanged.

A baseline is a JSON file that records the findings a repository has agreed to live with, so a
stricter rule can be adopted without fixing everything first:

    {"version": 1, "entries": [{"rule": "size", "path": "plugins/a/skills/b"}]}

An entry matches every finding of its rule at its path. An optional `subject` narrows it to one
finding, which prose rules use for the matched text. Only errors and warnings are recorded.
"""

from __future__ import annotations

import json
import re
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

DEFAULT_BASELINE = ".skillkit-baseline.json"
DIRECTIVE = re.compile(r"<!--\s*skill-quality(?:-|\s+)disable\b(.*?)-->", re.S)
FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.S | re.M)


class BaselineError(ValueError):
    """The baseline file cannot be used."""


def directive_rules(text: str) -> list[str]:
    """The rule names and patterns that inline comments in `text` disable."""
    found: list[str] = []
    for match in DIRECTIVE.finditer(FENCE.sub("", text)):
        names = match.group(1).partition(" -- ")[0]
        found += [name for name in re.split(r"[\s,]+", names) if name]
    return found


class Suppressor:
    """Answers whether an inline comment disables a rule for a finding's path."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self._cache: dict[Path, list[str]] = {}

    def _rules_in(self, path: Path) -> list[str]:
        if path not in self._cache:
            try:
                self._cache[path] = directive_rules(
                    path.read_text(encoding="utf-8", errors="replace")
                )
            except OSError:
                self._cache[path] = []
        return self._cache[path]

    def _files_for(self, path: str) -> list[Path]:
        try:
            target = (self.root / path).resolve()
            target.relative_to(self.root)
        except (OSError, ValueError):
            return []
        files = [target] if target.is_file() and target.suffix == ".md" else []
        for parent in [target, *target.parents]:
            if parent == self.root or self.root not in parent.parents:
                break
            skill = parent / "SKILL.md"
            if skill.is_file():
                if skill not in files:
                    files.append(skill)
                break
        return files

    def source(self, rule: str, path: str) -> Path | None:
        """The Markdown file whose inline comment disables `rule` for `path`, if any."""
        for file in self._files_for(path):
            if any(rule == name or fnmatchcase(rule, name) for name in self._rules_in(file)):
                return file
        return None

    def suppresses(self, rule: str, path: str) -> bool:
        return self.source(rule, path) is not None


class Baseline:
    """Known findings to ignore, or, when `recording`, a collector of the current ones."""

    def __init__(
        self, entries: list[dict[str, str]] | None = None, *, recording: bool = False
    ) -> None:
        self.entries = list(entries or [])
        self.recording = recording
        self.recorded: list[dict[str, str]] = []
        self._used: set[int] = set()

    @classmethod
    def load(cls, path: str | Path) -> Baseline:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BaselineError(f"Cannot read the baseline {path}: {exc}") from exc
        entries = (
            data.get("entries") if isinstance(data, dict) and data.get("version") == 1 else None
        )
        if not isinstance(entries, list):
            raise BaselineError(f"{path} is not a version 1 baseline with an entries list")
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or set(entry) - {"rule", "path", "subject"}
                or not all(
                    isinstance(entry.get(key), str) and entry[key] for key in ("rule", "path")
                )
            ):
                raise BaselineError(
                    f"{path}: each entry needs a rule and a path, and may add a subject"
                )
            if "subject" in entry and not isinstance(entry["subject"], str):
                raise BaselineError(f"{path}: a subject must be a string")
        return cls(entries)

    def covers(self, rule: str, path: str, subject: str | None = None) -> bool:
        """True when an entry matches. Marks the entry as used."""
        for index, entry in enumerate(self.entries):
            if (
                entry["rule"] == rule
                and entry["path"] == path
                and entry.get("subject", subject) == subject
            ):
                self._used.add(index)
                return True
        return False

    def record(self, rule: str, path: str, subject: str | None = None) -> None:
        entry = {"rule": rule, "path": path, **({"subject": subject} if subject else {})}
        if entry not in self.recorded:
            self.recorded.append(entry)

    def unused(self) -> list[dict[str, str]]:
        """Entries that matched nothing in this run."""
        return [entry for index, entry in enumerate(self.entries) if index not in self._used]

    def dump(self) -> dict[str, Any]:
        ordered = sorted(self.recorded, key=lambda e: (e["path"], e["rule"], e.get("subject", "")))
        return {"version": 1, "entries": ordered}
