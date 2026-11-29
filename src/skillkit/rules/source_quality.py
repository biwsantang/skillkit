"""Measurable instruction budgets and dangerous bidirectional controls."""

from __future__ import annotations

import ast
import json
from collections import deque
from pathlib import Path

from markdown_it import MarkdownIt

from .. import links, prose, spec
from . import ids
from .context import Context, read_text, split_frontmatter
from .skills import in_scope

# Directional embedding/override and isolate controls can conceal displayed order.
# Ordinary multilingual text and joiners are not flagged.
BIDI_CONTROLS = frozenset(chr(n) for n in (*range(0x202A, 0x202F), *range(0x2066, 0x206A)))


def _safe_skill(ctx: Context, path: Path) -> bool:
    try:
        return not path.is_symlink() and path.resolve().is_relative_to(ctx.root)
    except (OSError, RuntimeError):
        return False


def _read_for_analysis(ctx: Context, path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        ctx.findings.fail(
            ids.DEPENDENCY, ctx.relative(path), f"Cannot inspect source for the enabled rule: {exc}"
        )
        return None


def _metadata_for_analysis(ctx: Context, path: Path, text: str) -> tuple[dict, str] | None:
    try:
        if ctx.runtime == "claude":
            from ..hooks import _skill_frontmatter

            _, text = _skill_frontmatter(text.lstrip("\ufeff"))
        return spec.parse_frontmatter(text)
    except ValueError as exc:
        name = ctx.relative(path)
        message = f"Cannot inspect metadata for the enabled comparison: {exc}"
        if not any(
            f.rule == ids.DEPENDENCY and f.path == name and f.message == message
            for f in ctx.findings.errors
        ):
            ctx.findings.fail(ids.DEPENDENCY, name, message)
        return None


def check_instruction_budgets(ctx: Context, skill_files: list[Path]) -> None:
    """Measure the body and fenced examples without treating examples as code to execute."""
    parser = MarkdownIt("commonmark")
    for path in skill_files:
        if not _safe_skill(ctx, path) or not in_scope(ctx, path.parent):
            continue
        text = read_text(path)
        front, body = split_frontmatter(text.lstrip("\ufeff"))
        body_start = len(front.splitlines()) + 3
        relative = ctx.relative(path)
        count = len(body.splitlines())
        maximum = ctx.cfg.get("max-body-lines", 500)
        if count > maximum:
            ctx.findings.report(
                ids.BODY_LINES,
                relative,
                f"Instruction body has {count} lines; budget is {maximum}.",
                "warn",
                body_start,
                1,
            )
        block_limit = ctx.cfg.get("max-code-block-lines", 50)
        tokens = parser.parse(body)
        if any(
            ctx.findings.severity(rule, relative, "off") != "off"
            for rule in (ids.LIST_DEPTH, ids.DUPLICATE_PARAGRAPH, ids.DUPLICATE_CODE_BLOCK)
        ):
            _check_structure(ctx, relative, tokens, body_start)
        if ctx.findings.severity(ids.PARAGRAPH_WORDS, relative, "off") != "off":
            _check_prose_budget(ctx, relative, text)
        for token in tokens:
            if token.type != "fence" or token.map is None:
                continue
            lines = len(token.content.splitlines())
            if lines > block_limit:
                ctx.findings.report(
                    ids.CODE_BLOCK_LINES,
                    relative,
                    f"Fenced block has {lines} lines; budget is {block_limit}.",
                    "warn",
                    body_start + token.map[0],
                    1,
                )
            _check_example(ctx, relative, token.info, token.content, body_start + token.map[0])


def _check_structure(ctx: Context, path: str, tokens: list, body_start: int) -> None:
    depth = 0
    seen: dict[str, int] = {}
    code: dict[tuple[str, str], int] = {}
    for index, token in enumerate(tokens):
        if token.type in ("bullet_list_open", "ordered_list_open"):
            depth += 1
            limit = ctx.cfg.get("max-list-depth", 3)
            if depth == limit + 1 and token.map is not None:
                ctx.findings.report(
                    ids.LIST_DEPTH,
                    path,
                    f"List nesting exceeds depth {limit}.",
                    "off",
                    body_start + token.map[0],
                    1,
                )
        elif token.type in ("bullet_list_close", "ordered_list_close"):
            depth -= 1
        elif token.type == "paragraph_open" and token.map is not None and index + 1 < len(tokens):
            paragraph = " ".join(tokens[index + 1].content.split())
            if not paragraph:
                continue
            line = body_start + token.map[0]
            if paragraph in seen:
                ctx.findings.report(
                    ids.DUPLICATE_PARAGRAPH,
                    path,
                    f"Paragraph matches line {seen[paragraph]} after whitespace normalization.",
                    "off",
                    line,
                    1,
                )
            else:
                seen[paragraph] = line
        elif (
            token.type == "fence" and token.map is not None and len(token.content.splitlines()) >= 3
        ):
            language = token.info.split()[0].lower() if token.info.split() else ""
            key = (language, token.content)
            line = body_start + token.map[0]
            if key in code:
                ctx.findings.report(
                    ids.DUPLICATE_CODE_BLOCK,
                    path,
                    f"Fenced block exactly matches line {code[key]}.",
                    "off",
                    line,
                    1,
                )
            else:
                code[key] = line


def _check_prose_budget(ctx: Context, path: str, content: str) -> None:
    units, _ = prose.extract_units(content)
    maximum = ctx.cfg.get("max-paragraph-words", 120)
    for unit in units:
        if unit.scope != "text":
            continue
        count = len(unit.text.split())
        if count > maximum:
            line, column = unit.position(0)
            ctx.findings.report(
                ids.PARAGRAPH_WORDS,
                path,
                f"Prose unit has {count} words; budget is {maximum}.",
                "off",
                line,
                column,
            )


def _check_example(ctx: Context, path: str, info: str, content: str, fence_line: int) -> None:
    """Parse examples only when explicitly labeled valid and the rule is enabled."""
    parts = info.split()
    if not parts or "example=valid" not in parts[1:]:
        return
    language = parts[0].lower()
    rule = {
        "python": ids.EXAMPLE_PYTHON_SYNTAX,
        "py": ids.EXAMPLE_PYTHON_SYNTAX,
        "json": ids.EXAMPLE_JSON_SYNTAX,
    }.get(language)
    if not rule or ctx.findings.severity(rule, path, "off") == "off":
        return
    try:
        if language in ("python", "py"):
            ast.parse(content)
        else:
            json.loads(content, parse_constant=_reject_json_constant)
    except (SyntaxError, json.JSONDecodeError) as exc:
        ctx.findings.report(
            rule,
            path,
            f"Invalid {language} example: {exc.msg}",
            "off",
            fence_line + (exc.lineno or 1),
            exc.offset or 1 if isinstance(exc, SyntaxError) else exc.colno,
        )
    except (ValueError, RecursionError) as exc:
        ctx.findings.report(
            rule, path, f"Invalid {language} example: {exc}", "off", fence_line + 1, 1
        )


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant {value}")


def check_bidi_controls(ctx: Context) -> None:
    """Locate bidi control code points in runtime Markdown, including examples."""
    try:
        files = links.select_files(ctx.root, ctx.target)
    except ValueError:
        return
    for relative in files:
        path = ctx.root / relative
        text = read_text(path)
        for line, content in enumerate(text.splitlines(), 1):
            for column, char in enumerate(content, 1):
                if char in BIDI_CONTROLS:
                    ctx.findings.report(
                        ids.BIDI_CONTROL,
                        relative.as_posix(),
                        f"Bidirectional control U+{ord(char):04X} changes display order.",
                        "warn",
                        line,
                        column,
                    )


def check_source_integrity(ctx: Context) -> None:
    """Inspect raw runtime Markdown bytes before newline normalization.

    These checks report representation facts, including inside code examples.
    A CRLF-only or LF-only file is consistent; lone CR is not called LF.
    """
    try:
        files = links.select_files(ctx.root, ctx.target)
    except ValueError:
        return
    rules = (ids.SOURCE_BOM, ids.SOURCE_NULL_BYTE, ids.MIXED_LINE_ENDINGS)
    for relative in files:
        name = relative.as_posix()
        if all(ctx.findings.severity(rule, name, "off") == "off" for rule in rules):
            continue
        try:
            data = (ctx.root / relative).read_bytes()
        except OSError as exc:
            ctx.findings.fail(ids.DEPENDENCY, name, f"Cannot inspect source bytes: {exc}")
            continue
        if data.startswith(b"\xef\xbb\xbf"):
            ctx.findings.report(
                ids.SOURCE_BOM, name, "File starts with a UTF-8 byte-order mark.", "off", 1, 1
            )
        offset = data.find(b"\x00")
        if offset >= 0:
            before = data[:offset]
            line = before.count(b"\n") + 1
            column = len(before.rsplit(b"\n", 1)[-1].decode("utf-8", errors="replace")) + 1
            ctx.findings.report(
                ids.SOURCE_NULL_BYTE, name, "File contains a null byte.", "off", line, column
            )
        if b"\r\n" in data and b"\n" in data.replace(b"\r\n", b""):
            ctx.findings.report(
                ids.MIXED_LINE_ENDINGS, name, "File mixes CRLF and LF line endings.", "off", 1, 1
            )


def check_reference_depth(ctx: Context, skill_files: list[Path]) -> None:
    """Report reachable Markdown files whose shortest path exceeds the budget.

    Breadth-first traversal terminates on cycles. Broken or out-of-bound links
    are owned by the existing link and boundary checks, not this metric.
    """
    for skill_file in skill_files:
        if not _safe_skill(ctx, skill_file) or not in_scope(ctx, skill_file.parent):
            continue
        relative = ctx.relative(skill_file)
        if ctx.findings.severity(ids.REFERENCE_DEPTH, relative, "off") == "off":
            continue
        skill = skill_file.parent.resolve()
        if not skill.is_relative_to(ctx.root):
            continue
        plugin = skill.parent.parent
        boundary = plugin if ctx.cfg.get("allow-plugin-references") else skill
        limit = ctx.cfg.get("max-reference-depth", 1)
        pending = deque([(skill_file.resolve(), 0)])
        seen = {skill_file.resolve()}
        while pending:
            document, depth = pending.popleft()
            text = _read_for_analysis(ctx, document)
            if text is None:
                continue
            for destination in links.links(text):
                if links.SCHEME.match(destination) or destination.startswith("//"):
                    continue
                part = destination.split("#", 1)[0].split("?", 1)[0]
                if not part or part.startswith("/"):
                    continue
                try:
                    target = (document.parent / part).resolve()
                except (OSError, RuntimeError):
                    continue
                if (
                    not target.is_relative_to(boundary)
                    or not target.is_relative_to(ctx.root)
                    or target in seen
                    or not target.is_file()
                    or target.suffix.lower() not in (".md", ".markdown")
                ):
                    continue
                if any(
                    part in (".git", "maintainer") for part in target.relative_to(boundary).parts
                ):
                    continue
                seen.add(target)
                next_depth = depth + 1
                if next_depth > limit:
                    ctx.findings.report(
                        ids.REFERENCE_DEPTH,
                        relative,
                        f"{ctx.relative(target)} is {next_depth} reference hops from SKILL.md; budget is {limit}.",
                        "off",
                        1,
                        1,
                    )
                pending.append((target, next_depth))


def check_cross_skill_duplicates(ctx: Context, skill_files: list[Path]) -> None:
    """Find exact, whitespace-normalized entry-point paragraphs in multiple skills."""
    skill_files = _comparison_files(ctx, skill_files)
    selected = [p for p in skill_files if in_scope(ctx, p.parent)]
    if not any(
        ctx.findings.severity(ids.CROSS_SKILL_DUPLICATE_BLOCK, ctx.relative(p), "off") != "off"
        for p in selected
    ):
        return
    parser = MarkdownIt("commonmark")
    minimum = ctx.cfg.get("duplicate-block-min-words", 20)
    paragraphs: dict[tuple[str, str], dict[Path, int]] = {}
    for path in skill_files:
        text = _read_for_analysis(ctx, path)
        if text is None:
            continue
        parsed = _metadata_for_analysis(ctx, path, text)
        if parsed is None:
            continue
        front, body = split_frontmatter(text.lstrip("\ufeff"))
        start = len(front.splitlines()) + 3
        tokens = parser.parse(body)
        for index, token in enumerate(tokens):
            if token.type != "paragraph_open" or token.map is None or index + 1 >= len(tokens):
                continue
            text = " ".join(tokens[index + 1].content.split())
            if len(text.split()) < minimum:
                continue
            group = _duplicate_group(ctx, path)
            paragraphs.setdefault((group, text), {}).setdefault(path, start + token.map[0])
    for owners in paragraphs.values():
        _report_duplicate_owners(
            ctx, owners, ids.CROSS_SKILL_DUPLICATE_BLOCK, f"Paragraph of at least {minimum} words"
        )


def check_duplicate_descriptions(ctx: Context, skill_files: list[Path]) -> None:
    """Report identical discovery descriptions within the configured scope."""
    skill_files = _comparison_files(ctx, skill_files)
    selected = [p for p in skill_files if in_scope(ctx, p.parent)]
    if not any(
        ctx.findings.severity(ids.DUPLICATE_DESCRIPTION, ctx.relative(p), "off") != "off"
        for p in selected
    ):
        return
    descriptions: dict[tuple[str, str], dict[Path, int]] = {}
    for path in skill_files:
        text = _read_for_analysis(ctx, path)
        if text is None:
            continue
        parsed = _metadata_for_analysis(ctx, path, text)
        if parsed is None:
            continue
        metadata, _ = parsed
        value = metadata.get("description")
        if not isinstance(value, str) or not value.strip():
            continue
        group = _duplicate_group(ctx, path)
        line = next(
            (n for n, raw in enumerate(text.splitlines(), 1) if raw.startswith("description:")), 1
        )
        descriptions.setdefault((group, " ".join(value.split())), {}).setdefault(path, line)
    for owners in descriptions.values():
        _report_duplicate_owners(ctx, owners, ids.DUPLICATE_DESCRIPTION, "Description")


def _comparison_files(ctx: Context, skill_files: list[Path]) -> list[Path]:
    safe = [p for p in skill_files if _safe_skill(ctx, p)]
    if ctx.target and ctx.cfg.get("duplicate-scope", "plugin") == "plugin":
        plugin = ctx.target.split("/")[1]
        return [p for p in safe if ctx.relative(p).split("/")[1] == plugin]
    return safe


def _duplicate_group(ctx: Context, path: Path) -> str:
    return (
        ""
        if ctx.cfg.get("duplicate-scope", "plugin") == "marketplace"
        else ctx.relative(path).split("/")[1]
    )


def _report_duplicate_owners(ctx: Context, owners: dict[Path, int], rule: str, label: str) -> None:
    if len(owners) < 2:
        return
    paths = sorted(owners)
    for index, path in enumerate(paths):
        if not in_scope(ctx, path.parent) or (ctx.target is None and index == 0):
            continue
        peer = next(other for other in paths if other != path)
        ctx.findings.report(
            rule,
            ctx.relative(path),
            f"{label} matches {ctx.relative(peer)}:{owners[peer]} after whitespace normalization.",
            "off",
            owners[path],
            1,
        )
