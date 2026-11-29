#!/usr/bin/env python3
"""Check Markdown links in agent skills, offline, with the standard library only.

Usage: check_skill_links.py [--json] PATH [PATH ...]

Each PATH is a skill directory (contains SKILL.md), a plugin directory (contains
skills/*/SKILL.md), or a Markdown file. For a skill, SKILL.md and every Markdown
file under references/ are scanned. A link is reported when:

- a relative file or directory target does not exist,
- a `#fragment` names no heading or explicit anchor in a Markdown target, or
- the target resolves outside the skill directory (skills must be self-contained).

External URLs (any `scheme:` or `//host`) are counted and never fetched.
Exit status is 0 when clean, 1 when links are broken, 2 on usage errors.
"""

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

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


def _lines_with_code_flag(text):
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


def _heading_text(markup):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", markup)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"`([^`]*)`", r"\1", text).strip()


def slugify(heading):
    """GitHub-style anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = unicodedata.normalize("NFC", heading).lower()
    kept = [c for c in text if c in " -_" or unicodedata.category(c)[0] in "LNM"]
    return "".join(kept).replace(" ", "-")


def anchors(text):
    """Return the fragments a Markdown document defines."""
    found, counts, previous = set(), {}, ""
    for line, in_code in _lines_with_code_flag(text):
        if in_code:
            previous = ""
            continue
        heading = None
        atx = ATX_HEADING.match(line)
        if atx:
            heading = atx.group(1) or ""
        elif (
            SETEXT_UNDERLINE.match(line)
            and previous.strip()
            and not previous.lstrip().startswith(("#", ">", "-", "*", "+"))
        ):
            heading = previous
        previous = line
        if heading is not None:
            base = slugify(_heading_text(heading))
            seen = counts.get(base, 0)
            counts[base] = seen + 1
            found.add(base if seen == 0 else f"{base}-{seen}")
        found.update(HTML_ANCHOR.findall(line))
    return found


def links(text):
    """Return link destinations found outside code."""
    found = []
    for line, in_code in _lines_with_code_flag(text):
        if in_code:
            continue
        stripped = CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)
        definition = REFERENCE_DEFINITION.match(stripped)
        raw = [definition.group(1)] if definition else INLINE_LINK.findall(stripped)
        for destination in raw:
            destination = destination.strip()
            if destination.startswith("<") and destination.endswith(">"):
                destination = destination[1:-1].strip()
            if destination:
                found.append(destination)
    return found


def skill_directories(path):
    """Return (skill_dir, files) pairs for a skill, plugin, or Markdown file."""
    path = Path(path)
    if path.is_file():
        owner = next(
            (p for p in path.resolve().parents if (p / "SKILL.md").is_file()), path.resolve().parent
        )
        return [(owner, [path.resolve()])]
    if (path / "SKILL.md").is_file():
        skills = [path]
    elif (path / "skills").is_dir():
        skills = sorted(p.parent for p in (path / "skills").glob("*/SKILL.md"))
    else:
        raise ValueError(f"not a skill, plugin, or Markdown file: {path}")
    result = []
    for skill in skills:
        skill = skill.resolve()
        files = [skill / "SKILL.md"]
        references = skill / "references"
        if references.is_dir():
            files += [
                p for p in sorted(references.rglob("*.md")) if p.is_file() and not p.is_symlink()
            ]
        result.append((skill, files))
    return result


def check(path, allow_plugin_references=False):
    """Check one path. Returns {'errors', 'total', 'excludes', 'findings': [...]}."""
    total = excluded = 0
    findings = []
    cache = {}

    def read(file):
        if file not in cache:
            try:
                cache[file] = file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                cache[file] = None
        return cache[file]

    for skill, files in skill_directories(path):
        plugin = skill.parent.parent
        plugin_boundary = skill.parent.name == "skills" and any(
            (plugin / name / "plugin.json").is_file()
            for name in (".codex-plugin", ".claude-plugin")
        )
        boundary = plugin if allow_plugin_references and plugin_boundary else skill
        for source in files:
            text = read(source)
            if text is None:
                continue
            for destination in links(text):
                total += 1
                if SCHEME.match(destination) or destination.startswith("//"):
                    excluded += 1
                    continue
                path_part, _, fragment = destination.partition("#")
                path_part = unquote(path_part.split("?", 1)[0])
                fragment = unquote(fragment)
                target = (
                    source if not path_part else Path(os.path.normpath(source.parent / path_part))
                )
                problem = None
                if path_part.startswith("/") or not target.resolve().is_relative_to(boundary):
                    problem = "escapes the skill directory"
                elif not target.exists():
                    problem = "target not found"
                elif (
                    fragment
                    and target.is_file()
                    and target.suffix.lower() in (".md", ".markdown")
                    and fragment.lower()
                    not in {a.lower() for a in anchors(read(target.resolve()) or "")}
                ):
                    problem = "fragment not found"
                if problem:
                    findings.append(
                        {
                            "file": str(source.relative_to(skill.parent)),
                            "link": destination,
                            "problem": problem,
                        }
                    )
    return {"errors": len(findings), "total": total, "excludes": excluded, "findings": findings}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="+", metavar="PATH")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument(
        "--allow-plugin-references",
        action="store_true",
        help="allow references within the owning plugin",
    )
    args = parser.parse_args(argv)
    report = {"errors": 0, "total": 0, "excludes": 0, "findings": []}
    try:
        for path in args.paths:
            part = check(path, allow_plugin_references=args.allow_plugin_references)
            for key in ("errors", "total", "excludes"):
                report[key] += part[key]
            report["findings"] += part["findings"]
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in report["findings"]:
            print(f"{item['file']}: {item['link']} - {item['problem']}")
        print(
            f"{report['total']} links checked, {report['excludes']} external skipped, {report['errors']} broken"
        )
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
