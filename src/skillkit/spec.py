"""Agent Skills specification checks for SKILL.md, standard library only.

Implements the rules of the Agent Skills reference validator: required `name`
and `description`, name format and folder match, length limits and the closed
set of frontmatter fields. Frontmatter is read with a strict YAML subset
parser: block mappings, one level of nested mapping or list, plain/quoted
scalars, folded and literal block scalars and comments. Everything else
(flow collections, anchors, tags, duplicate keys, tabs, `: ` inside a plain
scalar) is rejected so that a skill never depends on a lenient YAML reader.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

MAX_SKILL_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
ALLOWED_FIELDS = frozenset(
    {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
)

KEY = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.\- ]*?)[ \t]*:(?:[ \t]+(.*?))?[ \t]*$")
BLOCK_HEADER = re.compile(r"^([|>])([+-]?)(?:[ \t]+#.*)?$")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "/": "/", "0": "\0", " ": " "}


class SpecError(ValueError):
    """The frontmatter cannot be read or violates the format."""


def _indent(line: str) -> int:
    stripped = line.lstrip(" ")
    if stripped.startswith("\t") and not stripped.strip():
        return len(line)
    if "\t" in line[: len(line) - len(stripped)] or stripped.startswith("\t"):
        raise SpecError("tabs are not allowed for indentation")
    return len(line) - len(stripped)


def _blank(line: str) -> bool:
    return not line.strip() or line.lstrip().startswith("#")


def _strip_comment(text: str) -> str:
    return re.sub(r"[ \t]+#.*$", "", text).strip()


def _double_quoted(text: str, lines: list[str], i: int) -> tuple[str, int]:
    """Read a double-quoted scalar that may continue on following lines."""
    out, rest = [], text[1:]
    while True:
        j = 0
        while j < len(rest):
            char = rest[j]
            if char == "\\":
                if j + 1 >= len(rest):
                    raise SpecError("line continuation escapes are not supported")
                code = rest[j + 1]
                if code in ESCAPES:
                    out.append(ESCAPES[code])
                    j += 2
                elif code in "xuU":
                    width = {"x": 2, "u": 4, "U": 8}[code]
                    digits = rest[j + 2 : j + 2 + width]
                    if len(digits) != width or not re.fullmatch(r"[0-9A-Fa-f]+", digits):
                        raise SpecError("invalid unicode escape in quoted value")
                    out.append(chr(int(digits, 16)))
                    j += 2 + width
                else:
                    raise SpecError(f"unsupported escape \\{code} in quoted value")
            elif char == '"':
                trailing = _strip_comment(rest[j + 1 :])
                if trailing:
                    raise SpecError("unexpected text after closing quote")
                return "".join(out), i
            else:
                out.append(char)
                j += 1
        i += 1
        if i >= len(lines):
            raise SpecError("unterminated double-quoted value")
        out.append(" ")
        rest = lines[i].strip()


def _single_quoted(text: str, lines: list[str], i: int) -> tuple[str, int]:
    out, rest = [], text[1:]
    while True:
        j = 0
        while j < len(rest):
            if rest[j] == "'":
                if rest[j + 1 : j + 2] == "'":
                    out.append("'")
                    j += 2
                    continue
                if _strip_comment(rest[j + 1 :]):
                    raise SpecError("unexpected text after closing quote")
                return "".join(out), i
            out.append(rest[j])
            j += 1
        i += 1
        if i >= len(lines):
            raise SpecError("unterminated single-quoted value")
        out.append(" ")
        rest = lines[i].strip()


def _block_scalar(
    lines: list[str], i: int, parent_indent: int, style: str, chomp: str
) -> tuple[str, int]:
    """Read a folded (>) or literal (|) block starting after line i."""
    block, j, block_indent = [], i + 1, None
    while j < len(lines):
        line = lines[j]
        if line.strip():
            indent = _indent(line)
            if indent <= parent_indent:
                break
            if block_indent is None:
                block_indent = indent
            if indent < block_indent:
                break
            block.append(line[block_indent:])
        else:
            block.append("")
        j += 1
    trailing = 0
    while block and not block[-1]:
        block.pop()
        trailing += 1
    if style == "|":
        text = "\n".join(block)
    else:
        parts, previous_blank = [], True
        for line in block:
            if not line:
                parts.append("\n")
                previous_blank = True
            else:
                if not previous_blank and parts and parts[-1] != "\n":
                    parts.append(" ")
                elif not previous_blank and parts and parts[-1] == "\n":
                    pass
                parts.append(line)
                previous_blank = False
        text = "".join(parts)
    if block:
        if chomp == "":
            text += "\n"
        elif chomp == "+":
            text += "\n" * (trailing + 1)
    return text, j - 1


def _scalar(text: str, lines: list[str], i: int, indent: int) -> tuple[str, int]:
    """Parse the inline value of `key: value`; return (value, last_line_index)."""
    if text.startswith('"'):
        return _double_quoted(text, lines, i)
    if text.startswith("'"):
        return _single_quoted(text, lines, i)
    if text[0] in "{[":
        raise SpecError("flow-style collections are not supported; use block style")
    if text[0] in "&*!%@`":
        raise SpecError(f"unsupported YAML syntax: {text[0]}")
    header = BLOCK_HEADER.match(text)
    if header:
        return _block_scalar(lines, i, indent, header.group(1), header.group(2))
    value = _strip_comment(text)
    if ": " in value or value.endswith(":"):
        raise SpecError("a plain value cannot contain ': '; quote the value")
    last = i
    j = i + 1
    while j < len(lines) and (not lines[j].strip() or _indent(lines[j]) > indent):
        if lines[j].strip():
            if lines[j].lstrip().startswith("#"):
                j += 1
                continue
            piece = _strip_comment(lines[j].strip())
            if ": " in piece or piece.endswith(":"):
                raise SpecError("a plain value cannot contain ': '; quote the value")
            value += " " + piece
            last = j
        j += 1
    return value, last


def _parse_map(lines: list[str], i: int, indent: int) -> tuple[dict[str, Any], int]:
    result = {}
    while i < len(lines):
        line = lines[i]
        if _blank(line):
            i += 1
            continue
        current = _indent(line)
        if current < indent:
            break
        if current > indent:
            raise SpecError(f"unexpected indentation at frontmatter line {i + 1}")
        text = line[current:]
        match = KEY.match(text)
        if not match:
            raise SpecError(f"cannot read frontmatter line {i + 1}: {text.strip()[:40]!r}")
        key, inline = match.group(1), match.group(2)
        if key in result:
            raise SpecError(f"duplicate key in frontmatter: {key}")
        if inline is not None and inline.startswith("#"):
            inline = ""
        inline = (
            _strip_comment(inline)
            if inline is not None and not inline.startswith(('"', "'", "|", ">"))
            else inline
        )
        if inline:
            value, i = _scalar(inline, lines, i, indent)
            result[key] = value
            i += 1
            continue
        j = i + 1
        while j < len(lines) and _blank(lines[j]):
            j += 1
        if j < len(lines) and _indent(lines[j]) > indent:
            child = _indent(lines[j])
            if lines[j][child:].startswith("- ") or lines[j][child:] == "-":
                nested: Any
                nested, i = _parse_list(lines, j, child)
            else:
                nested, i = _parse_map(lines, j, child)
            result[key] = nested
        else:
            result[key] = ""
            i += 1
    return result, i


def _parse_list(lines: list[str], i: int, indent: int) -> tuple[list[str], int]:
    items = []
    while i < len(lines):
        line = lines[i]
        if _blank(line):
            i += 1
            continue
        current = _indent(line)
        if current < indent:
            break
        text = line[current:]
        if current != indent or not (text.startswith("- ") or text == "-"):
            raise SpecError(f"unexpected content in list at frontmatter line {i + 1}")
        item = text[1:].strip()
        if not item:
            raise SpecError("empty list items are not supported")
        if KEY.match(item) and not item.startswith(('"', "'")):
            raise SpecError("mappings inside lists are not supported")
        value, i = _scalar(item, lines, i, indent)
        items.append(value)
        i += 1
    return items, i


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Return (metadata dict, body) for SKILL.md content."""
    lines = content.replace("\r\n", "\n").replace("\r", "\n").lstrip("﻿").split("\n")
    if not lines or lines[0].rstrip() != "---":
        raise SpecError("SKILL.md must start with YAML frontmatter (---)")
    end = next((n for n in range(1, len(lines)) if lines[n].rstrip() == "---"), None)
    if end is None:
        raise SpecError("SKILL.md frontmatter not properly closed with ---")
    block = lines[1:end]
    if not any(not _blank(line) for line in block):
        raise SpecError("SKILL.md frontmatter must be a YAML mapping")
    metadata, _ = _parse_map(block, 0, 0)
    return metadata, "\n".join(lines[end + 1 :]).strip()


def find_skill_md(skill_dir: str | Path) -> Path | None:
    for name in ("SKILL.md", "skill.md"):
        path = Path(skill_dir) / name
        if path.exists():
            return path
    return None


def _validate_name(name: Any, skill_dir: str | Path | None) -> list[str]:
    if not isinstance(name, str) or not name.strip():
        return ["Field 'name' must be a non-empty string"]
    errors = []
    name = unicodedata.normalize("NFKC", name.strip())
    if len(name) > MAX_SKILL_NAME_LENGTH:
        errors.append(
            f"Skill name '{name}' exceeds {MAX_SKILL_NAME_LENGTH} character limit ({len(name)} chars)"
        )
    if name != name.lower():
        errors.append(f"Skill name '{name}' must be lowercase")
    if name.startswith("-") or name.endswith("-"):
        errors.append("Skill name cannot start or end with a hyphen")
    if "--" in name:
        errors.append("Skill name cannot contain consecutive hyphens")
    if not all(c.isalnum() or c == "-" for c in name):
        errors.append(
            f"Skill name '{name}' contains invalid characters. Only letters, digits, and hyphens are allowed."
        )
    if skill_dir is not None:
        directory = unicodedata.normalize("NFKC", Path(skill_dir).name)
        if directory != name:
            errors.append(f"Directory name '{Path(skill_dir).name}' must match skill name '{name}'")
    return errors


def _validate_description(description: Any) -> list[str]:
    if not isinstance(description, str) or not description.strip():
        return ["Field 'description' must be a non-empty string"]
    if len(description) > MAX_DESCRIPTION_LENGTH:
        return [
            f"Description exceeds {MAX_DESCRIPTION_LENGTH} character limit ({len(description)} chars)"
        ]
    return []


def _validate_compatibility(compatibility: Any) -> list[str]:
    if not isinstance(compatibility, str):
        return ["Field 'compatibility' must be a string"]
    if len(compatibility) > MAX_COMPATIBILITY_LENGTH:
        return [
            f"Compatibility exceeds {MAX_COMPATIBILITY_LENGTH} character limit ({len(compatibility)} chars)"
        ]
    return []


def validate_metadata(metadata: dict[str, Any], skill_dir: str | Path | None = None) -> list[str]:
    """Return error messages for parsed frontmatter; an empty list means valid."""
    errors = []
    extra = set(metadata) - ALLOWED_FIELDS
    if extra:
        errors.append(
            f"Unexpected fields in frontmatter: {', '.join(sorted(extra))}. Only {sorted(ALLOWED_FIELDS)} are allowed."
        )
    for field, check in (
        ("name", lambda v: _validate_name(v, skill_dir)),
        ("description", _validate_description),
    ):
        if field not in metadata:
            errors.append(f"Missing required field in frontmatter: {field}")
        else:
            errors.extend(check(metadata[field]))
    if "compatibility" in metadata:
        errors.extend(_validate_compatibility(metadata["compatibility"]))
    for field in ("license", "allowed-tools"):
        if field in metadata and not isinstance(metadata[field], str):
            errors.append(f"Field '{field}' must be a string")
    if "metadata" in metadata:
        value = metadata["metadata"]
        if value == "":
            pass
        elif not isinstance(value, dict) or not all(isinstance(v, str) for v in value.values()):
            errors.append("Field 'metadata' must be a mapping of strings")
    return errors


def validate(skill_dir: str | Path, *, claude_hooks: bool = False) -> list[str]:
    """Validate a skill directory; return error messages (empty means valid)."""
    skill_dir = Path(skill_dir)
    if not skill_dir.exists():
        return [f"Path does not exist: {skill_dir}"]
    if not skill_dir.is_dir():
        return [f"Not a directory: {skill_dir}"]
    skill_md = find_skill_md(skill_dir)
    if skill_md is None:
        return ["Missing required file: SKILL.md"]
    try:
        content = skill_md.read_text(encoding="utf-8")
        if claude_hooks:
            from .hooks import _skill_frontmatter

            _, content = _skill_frontmatter(content.lstrip("\ufeff"))
        metadata, _ = parse_frontmatter(content)
    except (ValueError, UnicodeError, OSError) as exc:
        return [str(exc)]
    return validate_metadata(metadata, skill_dir)


def read_properties(skill_dir: str | Path) -> dict[str, Any]:
    """Return the frontmatter of a valid-enough skill, or raise SpecError."""
    skill_md = find_skill_md(skill_dir)
    if skill_md is None:
        raise SpecError(f"SKILL.md not found in {skill_dir}")
    try:
        metadata, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except (UnicodeError, OSError) as exc:
        raise SpecError(str(exc)) from exc
    for field in ("name", "description"):
        if field not in metadata:
            raise SpecError(f"Missing required field in frontmatter: {field}")
        if not isinstance(metadata[field], str) or not metadata[field].strip():
            raise SpecError(f"Field '{field}' must be a non-empty string")
    return metadata
