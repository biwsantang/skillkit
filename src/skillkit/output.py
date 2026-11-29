"""Machine-readable reports: GitHub workflow-command annotations and SARIF 2.1.0.

Both are built from `Record`s, the findings a run produced with their final severity. The
text and JSON reports are unchanged and do not use this module.

A record carries the path a rule reported. Where that path is a file, the annotation or SARIF
location points at it, with a line and column when the rule gave them (prose rules do). A path
that is a skill directory points at its `SKILL.md`. Anything else, such as a catalogue label or a
plugin name, has no file: the annotation is shown without one and the SARIF result carries the
path as a logical location. Findings that carry no rule id (output of `extra-validators`, stale
baseline notes) and findings hidden by an inline comment or the baseline are not recorded.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .rules import registry

SARIF_VERSION = "2.1.0"
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
GITHUB_COMMANDS = {"error": "error", "warn": "warning", "info": "notice"}
SARIF_LEVELS = {
    "error": "error",
    "warn": "warning",
    "info": "note",
    "off": "warning",
}  # `off` rules are listed disabled
PROSE_SEVERITY = {"error": "error", "warning": "warn", "suggestion": "info"}
# Findings of the link scan carry no registry rule, so they get this stand-in descriptor.
LINKS_RULE = "links"
LINKS_SUMMARY = "A runtime Markdown link does not resolve, or its fragment names no heading."


@dataclass(frozen=True)
class Record:
    """One finding with the severity the run settled on (`error`, `warn` or `info`)."""

    rule: str
    severity: str
    path: str
    message: str
    line: int | None = None
    column: int | None = None


def from_marketplace(found: Iterable[dict[str, Any]]) -> list[Record]:
    """Records from the dicts `marketplace.run` reports under `records`."""
    return [
        Record(f["rule"], f["severity"], f["path"], f["message"], f.get("line"), f.get("column"))
        for f in found
    ]


def from_prose(report: dict[str, Any]) -> list[Record]:
    """Records from a prose lint report (`findings` maps a file to its findings)."""
    return [
        Record(
            f["rule"],
            PROSE_SEVERITY[f["level"]],
            file,
            f["message"],
            f.get("line"),
            f.get("column"),
        )
        for file, found in report["findings"].items()
        for f in found
    ]


def from_links(error_map: dict[str, list[dict[str, Any]]]) -> list[Record]:
    """Records from the link check's `error_map` (file to broken links)."""
    records = []
    for file, found in error_map.items():
        for link in found:
            status = (
                link.get("status", {}).get("text", "broken")
                if isinstance(link.get("status"), dict)
                else "broken"
            )
            records.append(Record(LINKS_RULE, "warn", file, f"{link.get('url', '')}: {status}"))
    return records


def location(root: Path, path: str, base: Path | None = None) -> str | None:
    """The file a finding's path points at, or None when there is none.

    The result is relative to `base` (the workspace GitHub resolves annotations against, normally
    the working directory) when the checked root lies inside it, and to `root` otherwise.
    """
    try:
        resolved_root = root.resolve()
        target = (root / path).resolve()
        relative = target.relative_to(resolved_root)
    except (OSError, ValueError):
        return None
    if target.is_dir() and (target / "SKILL.md").is_file():
        target, relative = target / "SKILL.md", relative / "SKILL.md"
    if not target.is_file():
        return None
    if base is not None:
        try:
            return target.relative_to(base.resolve()).as_posix()
        except ValueError:
            pass
    return relative.as_posix()


def _escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(value: str) -> str:
    return _escape_data(value).replace(":", "%3A").replace(",", "%2C")


def github(records: Iterable[Record], root: Path, base: Path | None = None) -> list[str]:
    """GitHub workflow commands (`::error file=...::message`), one per record."""
    lines = []
    for record in records:
        properties = []
        file = location(root, record.path, base)
        if file:
            properties.append(f"file={_escape_property(file)}")
            if record.line:
                properties.append(f"line={record.line}")
                if record.column:
                    properties.append(f"col={record.column}")
        properties.append(f"title={_escape_property(record.rule)}")
        message = record.message if file else f"{record.path}: {record.message}"
        lines.append(
            f"::{GITHUB_COMMANDS[record.severity]} {','.join(properties)}::{_escape_data(message)}"
        )
    return lines


def _descriptors() -> Iterator[dict[str, Any]]:
    for rule in registry.all_rules():
        properties: dict[str, Any] = {
            "check": rule.check,
            "scope": rule.scope,
            "tags": [rule.check, rule.scope],
        }
        if rule.policy:
            properties["policy"] = rule.policy
        if rule.requires:
            properties["requires"] = rule.requires
        if rule.setup:
            properties["setup"] = True
        configuration: dict[str, Any] = {"level": SARIF_LEVELS[rule.severity]}
        if rule.severity == "off":
            configuration["enabled"] = False
        yield {
            "id": rule.id,
            "name": rule.id,
            "shortDescription": {"text": rule.summary},
            "defaultConfiguration": configuration,
            "properties": properties,
        }
    yield {
        "id": LINKS_RULE,
        "name": LINKS_RULE,
        "shortDescription": {"text": LINKS_SUMMARY},
        "defaultConfiguration": {"level": "warning"},
        "properties": {"check": "links", "scope": "skill", "tags": ["links", "skill"]},
    }


def sarif(records: Iterable[Record], root: Path, base: Path | None = None) -> dict[str, Any]:
    """A SARIF 2.1.0 log with the registry's rules as the tool's rule metadata."""
    descriptors = list(_descriptors())
    index = {descriptor["id"]: position for position, descriptor in enumerate(descriptors)}
    results = []
    for record in records:
        result: dict[str, Any] = {
            "ruleId": record.rule,
            "level": SARIF_LEVELS[record.severity],
            "message": {"text": record.message},
        }
        if record.rule in index:
            result["ruleIndex"] = index[record.rule]
        file = location(root, record.path, base)
        if file:
            physical: dict[str, Any] = {"artifactLocation": {"uri": file}}
            if record.line:
                physical["region"] = {
                    "startLine": record.line,
                    **({"startColumn": record.column} if record.column else {}),
                }
            result["locations"] = [{"physicalLocation": physical}]
        else:
            result["locations"] = [{"logicalLocations": [{"name": record.path, "kind": "module"}]}]
        key = f"{record.rule}\0{record.path}\0{record.line}\0{record.message}"
        result["partialFingerprints"] = {
            "skillQualityFinding/v1": hashlib.sha256(key.encode()).hexdigest()
        }
        results.append(result)
    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {"driver": {"name": "skill-quality", "rules": descriptors}},
                "columnKind": "unicodeCodePoints",
                "results": results,
            }
        ],
    }
