"""Pilot: validate optional per-skill output declarations without executing them."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .. import layout
from . import ids
from .context import Context
from .skills import in_scope

FILE = "maintainer/output-contract.json"
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
FIELDS = {"destination", "format", "derived_from", "template", "schema", "renderer", "validator"}
RESOURCES = ("template", "schema", "renderer", "validator")


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def check(ctx: Context, skills: list[Path]) -> None:
    for entry in skills:
        if not in_scope(ctx, entry.parent):
            continue
        location = layout.locate(ctx.relative(entry.parent), ctx.folders, ctx.directory)
        if location is None:
            continue
        path = (
            (ctx.root / ctx.folders["specs"] / location.plugin / f"{location.skill}.output.json")
            if ctx.layout == "separate"
            else entry.parent / FILE
        )
        relative = ctx.relative(path)
        if ctx.findings.severity(ids.OUTPUT_CONTRACT, relative, "off") == "off":
            continue
        if not path.exists() and not path.is_symlink():
            continue

        def report(message: str, location: str = relative) -> None:
            ctx.findings.report(ids.OUTPUT_CONTRACT, location, message, "off", 1, 1)

        try:
            base = entry.parent.resolve(strict=True)
            if (
                not base.is_relative_to(ctx.root)
                or path.is_symlink()
                or not path.resolve(strict=True).is_relative_to(
                    ctx.root if ctx.layout == "separate" else base
                )
            ):
                raise ValueError("contract must be a local non-symlink file")
            data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs)
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            report(f"Cannot read output contract: {exc}")
            continue
        _validate(data, base, report)


def _validate(data: Any, base: Path, report: Any) -> None:
    if (
        not isinstance(data, dict)
        or set(data) != {"version", "default", "targets"}
        or type(data.get("version")) is not int
        or data["version"] != 1
    ):
        report("Contract must contain only version 1, default, and targets.")
        return
    targets = data["targets"]
    if not isinstance(targets, dict) or not targets:
        report("targets must be a nonempty object.")
        return
    if not isinstance(data["default"], str) or data["default"] not in targets:
        report("default must name a declared target.")
    graph: dict[str, str] = {}
    for name, target in sorted(targets.items()):
        if not NAME.fullmatch(name) or not isinstance(target, dict) or set(target) - FIELDS:
            report(f"Target {name!r} must have a hyphenated id and only supported fields.")
            continue
        if target.get("destination") not in ("conversation", "file", "external"):
            report(f"Target {name!r} needs destination conversation, file, or external.")
        if not isinstance(target.get("format"), str) or not NAME.fullmatch(target["format"]):
            report(f"Target {name!r} needs a lowercase format identifier.")
        parent = target.get("derived_from")
        if "derived_from" in target:
            if not isinstance(parent, str) or parent not in targets:
                report(f"Target {name!r} has an unknown derived_from target.")
            else:
                graph[name] = parent
        for field in RESOURCES:
            if field in target:
                _validate_resource(name, field, target[field], base, report)
    for start in graph:
        seen: set[str] = set()
        node = start
        while node in graph:
            if node in seen:
                report("Output derivation graph has a cycle.")
                return
            seen.add(node)
            node = graph[node]


def _validate_resource(name: str, field: str, value: Any, base: Path, report: Any) -> None:
    """Keep declared output resources inside the installed runtime skill."""
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or Path(value).is_absolute()
        or ".." in Path(value).parts
    ):
        report(f"Target {name!r} has an unsafe {field} path.")
        return
    try:
        resource = (base / value).resolve(strict=True)
        if (
            not resource.is_relative_to(base)
            or not resource.is_file()
            or "maintainer" in resource.relative_to(base).parts
        ):
            raise ValueError("resource is outside runtime skill files")
    except (OSError, ValueError, RuntimeError):
        report(f"Target {name!r} {field} is missing or outside runtime skill files: {value}")
