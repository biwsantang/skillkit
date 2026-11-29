"""Rule-driven prose linting for skill Markdown, standard library only.

A small Vale-style engine. Rules are JSON files grouped into styles
(`styles/<Style>/<Rule>.json`). Each rule has a type, a scope, a message and a
level (`suggestion`, `warning` or `error`):

- `existence`   flag any of `tokens` (plain words/phrases, or regexes with `"raw": true`)
- `substitution` flag each key of `swap` and suggest its value
- `occurrence`  flag a `unit` (sentence or paragraph) with more than `max` matches of `token`
- `repetition`  flag a word repeated back to back
- `required`    flag a scope that matches none of `tokens`

Scopes: `text` (paragraphs, list items, table cells), `heading`, `description`
(the SKILL.md frontmatter description). Fenced code, inline code, link targets,
URLs, HTML and comments are never linted. Turn linting off for a region with
`<!-- prose-lint off -->` / `<!-- prose-lint on -->`, or for one rule with
`<!-- prose-lint off Skill.Filler -->`.

Project configuration lives in the `prose` object of `.skillkit.json`:
`styles`, `styles-path`, `disable`, `levels` (rule -> level override),
`vocabulary` (`accept` words are never flagged, `reject` words are errors).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from . import policy, spec

LEVELS = {"suggestion": 0, "warning": 1, "error": 2}
SCOPES = ("text", "heading", "description")
TYPES = {
    "existence": {"tokens", "raw", "ignorecase"},
    "substitution": {"swap", "raw", "ignorecase"},
    "occurrence": {"token", "max", "unit"},
    "repetition": {"ignorecase"},
    "required": {"tokens"},
}
COMMON = {"extends", "message", "level", "scope", "description"}
CONFIG_KEYS = {"styles", "styles-path", "disable", "levels", "vocabulary"}
BUILTIN_STYLES = Path(__file__).resolve().parent / "data" / "styles"

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
LIST_MARKER = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])[ \t]+")
QUOTE_MARKER = re.compile(r"^(\s*>+[ \t]?)")
TABLE_RULE = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$")
DIRECTIVE = re.compile(r"<!--\s*prose-lint\s+(off|on)(?:\s+([\w.,\s-]+?))?\s*-->")
COMMENT = re.compile(r"<!--.*?-->")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
MULTILINE_CODE_SPAN = re.compile(r"(`+)(?:(?!\1)[\s\S])+?\1")
LINK_TARGET = re.compile(r'(\]\()[^)\s]*(?:\s+"[^"]*")?(\))')
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*\S+")
URL = re.compile(r"(?:https?|ftp)://[^\s)>\]]+|<[A-Za-z][^>\n]*>")
ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "cf.", "approx.", "no.")


class ConfigError(ValueError):
    """A rule file or the project configuration is invalid."""


def _blank(match: re.Match[str]) -> str:
    return " " * len(match.group(0))


def _mask_links(line: str) -> str:
    line = LINK_TARGET.sub(lambda m: m.group(1) + " " * (len(m.group(0)) - 3) + m.group(2), line)
    return URL.sub(_blank, line)


def mask_inline(line: str) -> str:
    """Blank out inline code, link targets, URLs and tags, keeping columns stable."""
    return _mask_links(CODE_SPAN.sub(_blank, line))


def _mask_paragraph(lines: list[str]) -> list[str]:
    """Like `mask_inline`, but a code span may continue across a line break."""
    joined = MULTILINE_CODE_SPAN.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), "\n".join(lines))
    return [_mask_links(line) for line in joined.split("\n")]


class Unit:
    """A run of prose in one scope; `lines` holds (line number, masked text)."""

    def __init__(self, scope: str, lines: list[tuple[int, str]]) -> None:
        self.scope, self.lines = scope, lines
        self.text = "\n".join(text for _, text in lines)
        self.starts = []
        offset = 0
        for _, text in lines:
            self.starts.append(offset)
            offset += len(text) + 1

    def position(self, offset: int) -> tuple[int, int]:
        index = max(i for i, start in enumerate(self.starts) if start <= offset)
        return self.lines[index][0], offset - self.starts[index] + 1


Switches = dict[int, tuple[bool, frozenset[str]]]


def _description_unit(lines: list[str]) -> tuple[Unit | None, int]:
    """Return the frontmatter description as a unit (if any) and the first body line index."""
    if not lines or lines[0].rstrip() != "---":
        return None, 0
    end = next((n for n in range(1, len(lines)) if lines[n].rstrip() == "---"), None)
    if end is None:
        return None, 0
    try:
        metadata, _ = spec.parse_frontmatter("\n".join(lines))
    except spec.SpecError:
        try:
            from .hooks import _skill_frontmatter

            _, compatible = _skill_frontmatter("\n".join(lines))
            metadata, _ = spec.parse_frontmatter(compatible)
        except ValueError:
            return None, end + 1
    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip():
        return None, end + 1
    row = next((n for n in range(1, end) if lines[n].startswith("description:")), 1)
    return Unit(
        "description", [(row + 1, mask_inline(description.strip().replace("\n", " ")))]
    ), end + 1


class _UnitReader:
    """Reads Markdown line by line, tracking fences, comments and lint on/off switches."""

    def __init__(self) -> None:
        self.units: list[Unit] = []
        self.switches: Switches = {}
        self._paragraph: list[tuple[int, str]] = []
        self._fence: tuple[str, int] | None = None
        self._in_comment = False
        self._all_off = False
        self._rules_off: set[str] = set()

    def flush(self) -> None:
        if self._paragraph:
            numbers = [number for number, _ in self._paragraph]
            masked = _mask_paragraph([text for _, text in self._paragraph])
            self.units.append(Unit("text", list(zip(numbers, masked, strict=True))))
            self._paragraph.clear()

    def read(self, lineno: int, raw: str) -> None:
        self.switches[lineno] = (self._all_off, frozenset(self._rules_off))
        if self._consume_fence(raw) or self._consume_directive(lineno, raw):
            return
        cleaned = self._strip_comments(raw)
        if cleaned is None:
            return
        if not cleaned.strip() or REFERENCE_DEFINITION.match(cleaned) or TABLE_RULE.match(cleaned):
            self.flush()
            return
        heading = HEADING.match(cleaned)
        if heading:
            self._add_heading(lineno, cleaned, heading.group(1))
            return
        cleaned = self._strip_markers(cleaned)
        if "|" in cleaned and cleaned.strip().startswith("|"):
            self._add_table_row(lineno, cleaned)
            return
        self._paragraph.append((lineno, cleaned))
        if cleaned.rstrip().endswith("  "):
            self.flush()

    def _consume_fence(self, raw: str) -> bool:
        match = FENCE.match(raw)
        if self._fence is None:
            if not match:
                return False
            self.flush()
            self._fence = (match.group(1)[0], len(match.group(1)))
            return True
        marker, length = self._fence
        if (
            match
            and match.group(1)[0] == marker
            and len(match.group(1)) >= length
            and not raw.strip().strip(marker)
        ):
            self._fence = None
        return True

    def _consume_directive(self, lineno: int, raw: str) -> bool:
        directive = DIRECTIVE.search(raw)
        if not directive:
            return False
        self.flush()
        names = {n for n in re.split(r"[\s,]+", directive.group(2) or "") if n}
        if directive.group(1) == "off":
            self._rules_off |= names
            self._all_off = self._all_off or not names
        else:
            self._rules_off -= names
            if not names:
                self._rules_off.clear()
                self._all_off = False
        self.switches[lineno] = (self._all_off, frozenset(self._rules_off))
        return True

    def _strip_comments(self, raw: str) -> str | None:
        """Blank HTML comments; None means the whole line is inside a multi-line comment."""
        if self._in_comment:
            if "-->" in raw:
                self._in_comment = False
            return None
        raw = COMMENT.sub(_blank, raw)
        if "<!--" in raw:
            raw = raw[: raw.index("<!--")]
            self._in_comment = True
        return raw

    def _add_heading(self, lineno: int, raw: str, text: str) -> None:
        self.flush()
        column = raw.index(text) if text else 0
        self.units.append(Unit("heading", [(lineno, " " * column + mask_inline(text))]))

    def _strip_markers(self, raw: str) -> str:
        """Blank blockquote and list markers, starting a new paragraph at each list item."""
        quote = QUOTE_MARKER.match(raw)
        if quote:
            raw = " " * len(quote.group(1)) + raw[len(quote.group(1)) :]
        item = LIST_MARKER.match(raw)
        if item:
            self.flush()
            raw = " " * len(item.group(0)) + raw[len(item.group(0)) :]
        return raw

    def _add_table_row(self, lineno: int, raw: str) -> None:
        self.flush()
        for cell in re.finditer(r"[^|]+", raw):
            if cell.group(0).strip():
                self.units.append(
                    Unit("text", [(lineno, " " * cell.start() + mask_inline(cell.group(0)))])
                )


def extract_units(content: str) -> tuple[list[Unit], Switches]:
    """Split a Markdown document into lintable units plus per-line switches."""
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    description, body_start = _description_unit(lines)
    reader = _UnitReader()
    if description is not None:
        reader.units.append(description)
    for number in range(body_start, len(lines)):
        reader.read(number + 1, lines[number])
    reader.flush()
    return reader.units, reader.switches


def sentences(text: str) -> Iterator[tuple[int, str]]:
    """Yield (offset, sentence) pairs, treating common abbreviations as non-terminal."""
    start = 0
    for match in re.finditer(r'[.!?]+(?=\s+[A-Z0-9"\'(\[])|\n{2,}', text):
        before = text[: match.end()].lower()
        if any(before.endswith(a) for a in ABBREVIATIONS):
            continue
        yield start, text[start : match.end()]
        start = match.end()
    if text[start:].strip():
        yield start, text[start:]


def _compile(tokens: list[str], raw: bool, ignorecase: bool) -> re.Pattern[str]:
    parts = list(tokens) if raw else [re.escape(t) for t in tokens]
    flags = re.IGNORECASE if ignorecase else 0
    if raw:
        return re.compile("|".join(f"(?:{p})" for p in parts), flags)
    return re.compile(r"(?<![\w-])(?:" + "|".join(parts) + r")(?![\w-])", flags)


class Rule:
    name: str
    source: str
    kind: str
    message: str
    level: str
    scope: str
    pattern: re.Pattern[str]
    swap: dict[str, str]
    ignorecase: bool
    max: int
    unit: str

    def __init__(self, name: str, data: dict[str, Any], source: str = "rule") -> None:
        self.name, self.source = name, source
        kind = data.get("extends")
        if kind not in TYPES:
            raise ConfigError(f"{source}: extends must be one of {sorted(TYPES)}")
        unknown = set(data) - COMMON - TYPES[kind]
        if unknown:
            raise ConfigError(f"{source}: unknown keys {sorted(unknown)}")
        message = data.get("message")
        if not isinstance(message, str) or not message:
            raise ConfigError(f"{source}: message is required")
        self.kind, self.message = kind, message
        self.level, self.scope = data.get("level", "warning"), data.get("scope", "text")
        if self.level not in LEVELS:
            raise ConfigError(f"{source}: level must be one of {sorted(LEVELS)}")
        if self.scope not in SCOPES:
            raise ConfigError(f"{source}: scope must be one of {list(SCOPES)}")
        ignorecase, raw = data.get("ignorecase", True), data.get("raw", False)
        try:
            if kind in ("existence", "required"):
                tokens = data.get("tokens")
                if (
                    not isinstance(tokens, list)
                    or not tokens
                    or not all(isinstance(t, str) and t for t in tokens)
                ):
                    raise ConfigError(f"{source}: tokens must be a nonempty list of strings")
                self.pattern = _compile(
                    tokens, raw or kind == "required", ignorecase if kind == "existence" else True
                )
            elif kind == "substitution":
                swap = data.get("swap")
                if (
                    not isinstance(swap, dict)
                    or not swap
                    or not all(isinstance(k, str) and isinstance(v, str) for k, v in swap.items())
                ):
                    raise ConfigError(f"{source}: swap must be a nonempty mapping of strings")
                self.swap = {k.lower(): v for k, v in swap.items()} if ignorecase else dict(swap)
                self.ignorecase = ignorecase
                self.pattern = _compile(list(swap), raw, ignorecase)
            elif kind == "occurrence":
                if (
                    not isinstance(data.get("token"), str)
                    or type(data.get("max")) is not int
                    or data.get("unit", "sentence") not in ("sentence", "paragraph")
                ):
                    raise ConfigError(
                        f"{source}: occurrence needs token, integer max and unit sentence|paragraph"
                    )
                self.pattern, self.max, self.unit = (
                    re.compile(data["token"]),
                    data["max"],
                    data.get("unit", "sentence"),
                )
            else:
                self.pattern = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE if ignorecase else 0)
        except re.error as exc:
            raise ConfigError(f"{source}: invalid pattern: {exc}") from exc

    def apply(self, unit: Unit) -> list[tuple[int, str, str]]:
        """Return (offset, matched text, message) tuples for one unit."""
        text = unit.text
        if self.kind == "existence":
            return [
                (
                    m.start(),
                    m.group(0),
                    self.message % m.group(0) if "%s" in self.message else self.message,
                )
                for m in self.pattern.finditer(text)
            ]
        if self.kind == "substitution":
            out = []
            for m in self.pattern.finditer(text):
                found = m.group(0)
                replacement = self.swap[found.lower() if self.ignorecase else found]
                out.append(
                    (
                        m.start(),
                        found,
                        self.message % (replacement, found)
                        if self.message.count("%s") == 2
                        else self.message,
                    )
                )
            return out
        if self.kind == "repetition":
            return [
                (
                    m.start(),
                    m.group(0),
                    self.message % m.group(1) if "%s" in self.message else self.message,
                )
                for m in self.pattern.finditer(text)
            ]
        if self.kind == "required":
            return [] if self.pattern.search(text) else [(0, text[:30].strip(), self.message)]
        out = []
        parts = sentences(text) if self.unit == "sentence" else [(0, text)]
        for offset, part in parts:
            count = len(self.pattern.findall(part))
            if count > self.max:
                lead = len(part) - len(part.lstrip())
                out.append(
                    (
                        offset + lead,
                        part.strip()[:30],
                        self.message % (count, self.max)
                        if self.message.count("%") == 2
                        else self.message,
                    )
                )
        return out


def load_style(directory: str | Path) -> dict[str, Rule]:
    rules = {}
    for path in sorted(Path(directory).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigError(f"{path}: {exc}") from exc
        name = f"{Path(directory).name}.{path.stem}"
        rules[name] = Rule(name, data, str(path))
    if not rules:
        raise ConfigError(f"no rules found in style directory {directory}")
    return rules


def load_config(root: str | Path) -> dict[str, Any]:
    """Read the project configuration's prose section."""
    path = Path(root) / ".skillkit.json"
    if not path.is_file():
        return {}
    try:
        project = policy.read_project(path)
    except policy.PolicyError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    data = project.get("prose", {})
    if not isinstance(data, dict) or set(data) - CONFIG_KEYS:
        raise ConfigError(f"{path}: expected an object with keys from {sorted(CONFIG_KEYS)}")
    for key in ("styles", "styles-path", "disable"):
        if key in data and not (
            isinstance(data[key], list) and all(isinstance(v, str) for v in data[key])
        ):
            raise ConfigError(f"{path}: {key} must be a list of strings")
    if "levels" in data and not (
        isinstance(data["levels"], dict) and all(v in LEVELS for v in data["levels"].values())
    ):
        raise ConfigError(f"{path}: levels must map rule names to {sorted(LEVELS)}")
    vocabulary = data.get("vocabulary", {})
    if (
        not isinstance(vocabulary, dict)
        or set(vocabulary) - {"accept", "reject"}
        or not all(
            isinstance(v, list) and all(isinstance(w, str) for w in v) for v in vocabulary.values()
        )
    ):
        raise ConfigError(f"{path}: vocabulary takes accept and reject lists of strings")
    return data


def build_rules(root: str | Path, config: dict[str, Any]) -> dict[str, Rule]:
    search = [BUILTIN_STYLES] + [(Path(root) / p) for p in config.get("styles-path", [])]
    rules = {}
    for style in config.get("styles", ["Skill"]):
        directory = next(
            (base / style for base in reversed(search) if (base / style).is_dir()), None
        )
        if directory is None:
            raise ConfigError(f"style not found: {style}")
        rules.update(load_style(directory))
    for name in config.get("disable", []):
        rules.pop(name, None)
    for name, level in config.get("levels", {}).items():
        if name not in rules:
            raise ConfigError(f"levels names unknown rule: {name}")
        rules[name].level = level
    reject = config.get("vocabulary", {}).get("reject", [])
    if reject:
        rules["Vocabulary.Reject"] = Rule(
            "Vocabulary.Reject",
            {
                "extends": "existence",
                "message": "Avoid the term '%s'.",
                "level": "error",
                "tokens": reject,
            },
            "vocabulary",
        )
    return rules


def lint_text(
    content: str, rules: dict[str, Rule], accept: Iterable[str] = ()
) -> list[dict[str, Any]]:
    """Lint one document; return findings sorted by position."""
    units, switches = extract_units(content)
    accepted = {w.lower() for w in accept}
    findings = []
    for unit in units:
        for rule in rules.values():
            if rule.scope != unit.scope:
                continue
            for offset, matched, message in rule.apply(unit):
                if matched.lower() in accepted and rule.name != "Vocabulary.Reject":
                    continue
                line, column = unit.position(min(offset, max(len(unit.text) - 1, 0)))
                off_all, off_rules = switches.get(line, (False, frozenset()))
                if off_all or rule.name in off_rules:
                    continue
                findings.append(
                    {
                        "line": line,
                        "column": column,
                        "rule": rule.name,
                        "level": rule.level,
                        "message": message,
                        "match": matched,
                    }
                )
    findings.sort(key=lambda f: (f["line"], f["column"], f["rule"]))
    return findings


def lint_files(
    root: str | Path,
    files: Iterable[str | Path],
    config: dict[str, Any] | None = None,
    min_level: str = "suggestion",
) -> dict[str, Any]:
    """Lint repository-relative files. Returns {'findings': {file: [...]}, counts...}."""
    root, files = Path(root), list(files)
    config = load_config(root) if config is None else config
    rules = build_rules(root, config)
    accept = config.get("vocabulary", {}).get("accept", [])
    result, counts = {}, {"error": 0, "warning": 0, "suggestion": 0}
    for relative in files:
        try:
            content = (root / relative).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        found = [
            f for f in lint_text(content, rules, accept) if LEVELS[f["level"]] >= LEVELS[min_level]
        ]
        if found:
            result[str(relative)] = found
        for finding in found:
            counts[finding["level"]] += 1
    return {"files": len(files), "counts": counts, "findings": result}


def render(report: dict[str, Any]) -> str:
    lines = []
    for file, findings in report["findings"].items():
        lines.append(file)
        for f in findings:
            lines.append(
                f"  {f['line']}:{f['column']}  {f['level']:<10} {f['message']}  {f['rule']}"
            )
    c = report["counts"]
    lines.append(
        f"{c['error']} errors, {c['warning']} warnings, {c['suggestion']} suggestions in {report['files']} files"
    )
    return "\n".join(lines)
