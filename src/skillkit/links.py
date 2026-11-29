#!/usr/bin/env python3
"""Offline Markdown link check for published skill entry points and references.

The check uses the managed CommonMark parser. It verifies that
relative links resolve to files or directories and that `#fragment` links name
a heading or explicit anchor in Markdown targets. External URLs are counted
and excluded: this scan never touches the network.

"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import unicodedata
from collections.abc import Iterable, Iterator
from typing import Any
from urllib.parse import unquote

from markdown_it import MarkdownIt

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_LINK = re.compile(
    r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(<[^>\n]*>|[^\s()]*(?:\([^\s()]*\)[^\s()]*)*)"
)
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>\n]*>|\S+)")
HTML_ANCHOR = re.compile(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""")
ATX_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
SETEXT_UNDERLINE = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")


def select_files(
    repository_root: str | pathlib.Path, target_name: str | None = None
) -> list[pathlib.Path]:
    """Return the runtime Markdown files in one scope, relative to the root."""
    root = pathlib.Path(repository_root).resolve()
    base = os.environ.get("MARKETPLACE_PLUGIN_DIRECTORY", "plugins")
    plugins = root / base
    if not plugins.is_dir():
        raise ValueError(f"repository root must contain a {base} directory")
    if target_name:
        target = (root / target_name).resolve()
        try:
            parts = target.relative_to(root).parts
        except ValueError:
            raise ValueError("target must be inside the repository") from None
        if not target.is_dir() or not (
            (len(parts) == 2 and parts[0] == base)
            or (len(parts) == 4 and parts[0] == base and parts[2] == "skills")
        ):
            raise ValueError("target must be a plugin or skill directory")
        skills = (
            [target / "SKILL.md"]
            if len(parts) == 4
            else sorted((target / "skills").glob("*/SKILL.md"))
        )
    else:
        skills = sorted(plugins.glob("*/skills/*/SKILL.md"))
    files = []
    for skill in skills:
        if skill.is_symlink() or not skill.is_file() or not skill.resolve().is_relative_to(root):
            continue
        files.append(skill.relative_to(root))
        refs = skill.parent / "references"
        if refs.is_dir():
            files.extend(
                p.relative_to(root)
                for p in sorted(refs.rglob("*.md"))
                if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root)
            )
    if not files:
        raise ValueError("No runtime Markdown files found for the link check.")
    return files


def _lines_with_code_flag(text: str) -> Iterator[tuple[str, bool]]:
    """Yield (line, in_fenced_code) for each line of a Markdown document."""
    fence = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence is None and match:
            fence = (match.group(1)[0], len(match.group(1)))
            yield line, True
        elif fence is not None:
            yield line, True
            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= fence[1]
                and not line.strip().strip(fence[0])
            ):
                fence = None
        else:
            yield line, False


def _heading_text(markup: str) -> str:
    """Reduce heading markup to the text a GitHub anchor is built from."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", markup)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"`([^`]*)`", r"\1", text).strip()


def slugify(heading: str) -> str:
    """GitHub-style heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = unicodedata.normalize("NFC", heading).lower()
    kept = [c for c in text if c in " -_" or unicodedata.category(c)[0] in "LNM"]
    return "".join(kept).replace(" ", "-")


def _document(text: str) -> tuple[list[Any], dict[str, Any]]:
    """Parse CommonMark once for a single document operation."""
    environment: dict[str, Any] = {}
    tokens = MarkdownIt("commonmark", {"store_labels": True}).parse(text, environment)
    return tokens, environment


def anchors(text: str) -> set[str]:
    """Return GitHub-style fragments from headings and explicit HTML anchors."""
    tokens, _ = _document(text)
    found: set[str] = set()
    counts: dict[str, int] = {}
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and index + 1 < len(tokens):
            base = slugify(_heading_text(tokens[index + 1].content))
            seen = counts.get(base, 0)
            counts[base] = seen + 1
            found.add(base if seen == 0 else f"{base}-{seen}")
        if token.type == "html_block":
            found.update(HTML_ANCHOR.findall(token.content))
        for child in token.children or ():
            if child.type == "html_inline":
                found.update(HTML_ANCHOR.findall(child.content))
    return found


def links(text: str) -> list[str]:
    """Return Markdown links and reference definitions, excluding code examples."""
    tokens, environment = _document(text)
    found: list[tuple[int, int, str]] = []
    order = 0
    for token in tokens:
        line = token.map[0] if token.map else 0
        for child in token.children or ():
            if child.type == "link_open" and not child.meta.get("label"):
                destination = child.attrGet("href")
            elif child.type == "image" and not child.meta.get("label"):
                destination = child.attrGet("src")
            else:
                continue
            if destination:
                found.append((line, order, _decode_path(destination)))
                order += 1
    for reference in environment.get("references", {}).values():
        destination = reference.get("href")
        if destination:
            found.append((reference.get("map", [0])[0], order, _decode_path(destination)))
            order += 1
    return [destination for _, _, destination in sorted(found)]


def _decode_path(destination: str) -> str:
    """Decode the path once while preserving encoded query and fragment delimiters."""
    if SCHEME.match(destination) or destination.startswith("//"):
        return destination
    base, fragment_mark, fragment = destination.partition("#")
    path, query_mark, query = base.partition("?")
    return unquote(path) + query_mark + query + fragment_mark + fragment


def check_files(
    repository_root: str | pathlib.Path, files: Iterable[str | pathlib.Path]
) -> dict[str, Any]:
    """Check links in the given repository-relative Markdown files."""
    root = pathlib.Path(repository_root).resolve()
    cache: dict[pathlib.Path, str | None] = {}

    def read(path: pathlib.Path) -> str | None:
        if path not in cache:
            try:
                cache[path] = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                cache[path] = None
        return cache[path]

    total = excluded = errors = 0
    error_map: dict[str, list[dict[str, Any]]] = {}
    for relative in files:
        source = root / relative
        text = read(source)
        if text is None:
            continue
        for destination in links(text):
            total += 1
            if SCHEME.match(destination) or destination.startswith("//"):
                excluded += 1
                continue
            path_part, _, fragment = destination.partition("#")
            path_part = path_part.split("?", 1)[0]
            fragment = unquote(fragment)
            if not path_part:
                target = source
            elif path_part.startswith("/"):
                target = root / path_part.lstrip("/")
            else:
                target = source.parent / path_part
            target = pathlib.Path(os.path.normpath(target))
            status: str | None = None
            if not target.resolve().is_relative_to(root):
                status = "Link escapes repository"
            elif not target.exists():
                status = "Cannot find file"
            elif (
                fragment
                and target.is_file()
                and target.suffix.lower() in (".md", ".markdown")
                and target.resolve().is_relative_to(root)
                and fragment.lower() not in {a.lower() for a in anchors(read(target) or "")}
            ):
                status = "Cannot find fragment"
            if status:
                errors += 1
                error_map.setdefault(str(relative), []).append(
                    {"url": destination, "status": {"text": status}}
                )
    return {"errors": errors, "total": total, "excludes": excluded, "error_map": error_map}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository_root", type=pathlib.Path)
    parser.add_argument("--target", help="Repository-relative plugin or skill directory")
    args = parser.parse_args()
    try:
        report = check_files(args.repository_root, select_files(args.repository_root, args.target))
        json.dump(report, sys.stdout)
        sys.stdout.write("\n")
        return 2 if report["errors"] else 0
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
