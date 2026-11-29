"""Managed Markdown, host configuration and online link checks.

Missing packages, invalid reports,
unscanned files and execution errors are setup failures, not clean results.
The online link rule makes network requests; local checks remain offline.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from importlib import import_module, metadata
from pathlib import Path
from typing import Any

from .. import links
from . import ids, registry
from .context import Context

TIMEOUT = 600
AGNIX_MAX_FILES = 20000  # bounded, while allowing a 10,000-skill repository plus host files


class ToolError(Exception):
    """The program could not do its job: a setup problem, never a clean result."""


def _json(text: str, program: str) -> Any:
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ToolError(f"{program} did not print a JSON report: {exc}") from exc


def markdownlint(ctx: Context, program: str, files: list[str]) -> None:
    """Run a narrow Markdown hygiene profile through the managed Python API."""
    del program
    try:
        module = import_module("pymarkdown.api")
    except ImportError as exc:
        raise ToolError(
            "pymarkdown package is unavailable; reinstall skill-quality with its dependencies"
        ) from exc
    try:
        api = module.PyMarkdownApi(inherit_logging=True)
        api.disable_rule_by_identifier("*")
        for rule in ("MD022", "MD031", "MD040"):
            api.enable_rule_by_identifier(rule)
        for path in files:
            text = (ctx.root / path).read_text(encoding="utf-8")
            lines = text.splitlines(keepends=True)
            if lines and lines[0].strip() == "---":
                end = next(
                    (index for index in range(1, len(lines)) if lines[index].strip() == "---"), None
                )
                if end is not None:
                    lines[: end + 1] = [
                        "\n" if line.endswith("\n") else "" for line in lines[: end + 1]
                    ]
            content = "".join(lines)
            if not content.strip():
                continue
            result = api.scan_string(content)
            if result.critical_errors or result.pragma_errors:
                raise ToolError(
                    f"pymarkdown could not scan {path}: {result.critical_errors or result.pragma_errors}"
                )
            for finding in result.scan_failures:
                message = f"{finding.rule_id}/{finding.rule_name}: {finding.rule_description}{finding.extra_error_information}"
                ctx.findings.report(
                    ids.MARKDOWNLINT,
                    path,
                    message,
                    "off",
                    finding.line_number,
                    finding.column_number,
                )
    except (module.PyMarkdownApiException, OSError, UnicodeError) as exc:
        raise ToolError(f"pymarkdown could not scan a file: {exc}") from exc


def _list(data: Any, program: str) -> list[dict[str, Any]]:
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ToolError(f"{program} printed a report in an unexpected shape")
    return data


def external_links(ctx: Context, program: str, files: list[str]) -> None:
    """Check public HTTP links through the managed client, without auto-fixes."""
    del program
    try:
        online = import_module("skillkit.online")
        occurrences: dict[str, list[str]] = {}
        for path in files:
            for destination in links.links((ctx.root / path).read_text(encoding="utf-8")):
                if destination.lower().startswith(("https://", "http://")):
                    occurrences.setdefault(destination, []).append(path)
        if not occurrences:
            return
        checked = online.check(list(occurrences))
        if set(checked) != set(occurrences):
            raise ToolError("online link checker returned an incomplete report")
        for url, (status, detail) in checked.items():
            if status not in ("ok", "broken", "unavailable"):
                raise ToolError("online link checker returned an unknown status")
            for path in occurrences[url]:
                if status == "broken":
                    ctx.findings.report(ids.EXTERNAL_LINKS, path, f"{url}: {detail}", "off")
                elif status == "unavailable":
                    ctx.findings.warn(
                        ids.EXTERNAL_LINKS_UNAVAILABLE, path, f"{url}: unavailable ({detail})"
                    )
    except (ImportError, OSError, UnicodeError) as exc:
        raise ToolError(f"online link check could not run: {exc}") from exc


def agnix(ctx: Context, program: str, files: list[str]) -> None:
    """Run the managed host configuration linter; preserve upstream rule and level."""
    del program, files
    try:
        import_module("agnix")
    except ImportError as exc:
        raise ToolError(
            "agnix package is unavailable; reinstall skill-quality with its dependencies"
        ) from exc
    target = ctx.root / ctx.target if ctx.target else ctx.root
    try:
        distribution = metadata.distribution("agnix")
        binaries = {
            Path(str(distribution.locate_file(entry))).resolve()
            for entry in distribution.files or ()
            if entry.name in ("agnix", "agnix.exe")
        }
        if len(binaries) != 1:
            raise ToolError("agnix managed distribution does not contain exactly one executable")
        done = subprocess.run(
            [
                str(next(iter(binaries))),
                "--format",
                "json",
                "--max-files",
                str(AGNIX_MAX_FILES),
                str(target),
            ],
            cwd=ctx.root,
            timeout=TIMEOUT,
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, metadata.PackageNotFoundError, subprocess.SubprocessError) as exc:
        raise ToolError(f"agnix could not run: {exc}") from exc
    if done.returncode not in (0, 1):
        raise ToolError(f"agnix exited with code {done.returncode}")
    if not done.stdout.strip():
        raise ToolError(
            f"agnix returned an empty report (exit {done.returncode}): {done.stderr.strip()[:500] or 'no diagnostic'}"
        )
    data = _json(done.stdout, "agnix")
    if (
        not isinstance(data, dict)
        or type(data.get("files_checked")) is not int
        or data["files_checked"] < 1
    ):
        raise ToolError("agnix did not report any checked files")
    diagnostics = _list(data.get("diagnostics"), "agnix")
    has_errors = any(item.get("level") == "error" for item in diagnostics)
    if (done.returncode == 1) != has_errors:
        raise ToolError("agnix exit code disagrees with its diagnostics")
    for item in diagnostics:
        path, rule, message, level = (item.get(key) for key in ("file", "rule", "message", "level"))
        if (
            not isinstance(path, str)
            or not isinstance(rule, str)
            or not isinstance(message, str)
            or not isinstance(level, str)
        ):
            raise ToolError("agnix printed a diagnostic without file, rule, level or message")
        resolved = (ctx.root / path).resolve()
        if not resolved.is_relative_to(ctx.root):
            raise ToolError("agnix reported a file outside the selected repository")
        line, column = item.get("line"), item.get("column")
        if line is not None and (type(line) is not int or line < 1):
            raise ToolError("agnix reported an invalid line")
        if column is not None and (type(column) is not int or column < 1):
            raise ToolError("agnix reported an invalid column")
        ctx.findings.report(
            ids.AGNIX,
            resolved.relative_to(ctx.root).as_posix(),
            f"{rule} ({level}): {message}",
            "off",
            line,
            column,
        )


ADAPTERS: dict[str, Callable[[Context, str, list[str]], None]] = {
    ids.MARKDOWNLINT: markdownlint,
    ids.EXTERNAL_LINKS: external_links,
    ids.AGNIX: agnix,
}


def runtime_files(ctx: Context) -> list[str]:
    """The Markdown files these rules check: the runtime files of each skill in scope."""
    try:
        return [path.as_posix() for path in links.select_files(ctx.root, ctx.target)]
    except ValueError:
        return []


def check_external(ctx: Context) -> None:
    """Run each managed rule that a setting has turned on for some file."""
    files = runtime_files(ctx)
    for rule_id, adapter in ADAPTERS.items():
        rule = registry.by_id()[rule_id]
        wanted = [
            path for path in files if ctx.findings.severity(rule_id, path, rule.severity) != "off"
        ]
        if not wanted:
            continue
        try:
            adapter(ctx, "", wanted)
        except ToolError as exc:
            ctx.findings.fail(
                ids.DEPENDENCY, rule_id, f"The {rule_id} rule could not complete: {exc}"
            )
