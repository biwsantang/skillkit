"""Composition rules: overlap, drifted copies and dangling handoffs between skills.

These are heuristics. They report advisories, never errors or size warnings, they run
offline, and a person decides which findings are real defects.
"""

from __future__ import annotations

import difflib
import re
from itertools import combinations
from pathlib import Path

from .. import spec
from . import ids
from .context import Context, read_text

OVERLAP_THRESHOLD = 0.6
COMMON_WORD_SHARE = 0.25
MIN_SKILLS_FOR_COMMON_WORDS = 8
MIN_DESCRIPTION_WORDS = 6
DRIFT_LOW = 0.6
MIN_COPY_LINES = 8
NEAR_MISS_DISTANCE = 2
STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "for",
        "from",
        "has",
        "have",
        "how",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "this",
        "to",
        "use",
        "used",
        "using",
        "when",
        "whether",
        "which",
        "while",
        "with",
        "without",
        "you",
        "your",
        "skill",
        "skills",
        "plugin",
        "plugins",
        "agent",
        "agents",
        "not",
        "only",
        "each",
        "any",
        "all",
        "one",
        "more",
        "most",
        "other",
        "than",
        "then",
        "also",
        "about",
        "after",
        "before",
        "between",
        "both",
        "but",
        "during",
        "if",
        "may",
        "must",
        "should",
        "will",
        "would",
    ]
)
WORD = re.compile(r"[a-z][a-z0-9]+")
NAME = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+"
# A named handoff says "skill" next to the name: "the `x` skill" or "skill `x`". A bare "use `x`"
# is too often a profile, a flag or a package, so it is not treated as a handoff.
QUALIFIED = NAME + r"(?:[/:]" + NAME + r")?"
HANDOFF_CUE = re.compile(
    r"(?:\bskill\s+`(?P<before>"
    + QUALIFIED
    + r")`|`(?P<after>"
    + QUALIFIED
    + r")`\s+(?:skill|route)\b)",
    re.I,
)
BACKTICKED = re.compile(r"`(?P<name>" + NAME + r")`")


def description_words(skill_file: Path) -> set[str]:
    text = read_text(skill_file)
    try:
        meta = spec.parse_frontmatter(text)[0]
    except spec.SpecError:
        from ..hooks import _skill_frontmatter

        _, compatible = _skill_frontmatter(text.lstrip("\ufeff"))
        meta = spec.parse_frontmatter(compatible)[0]
    text = str(meta.get("description", "")).lower()
    return {word for word in WORD.findall(text) if word not in STOPWORDS and len(word) > 2}


def similarity(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def check_overlap(ctx: Context, skills: list[Path]) -> None:
    """Warn when two skills describe themselves in nearly the same words.

    In a large marketplace, words that appear in many descriptions (the vocabulary of a family
    of templated skills) say little about overlap, so they are ignored.
    """
    words = {path: description_words(path) for path in skills}
    if len(skills) >= MIN_SKILLS_FOR_COMMON_WORDS:
        frequency: dict[str, int] = {}
        for found in words.values():
            for word in found:
                frequency[word] = frequency.get(word, 0) + 1
        common = {
            word for word, count in frequency.items() if count > COMMON_WORD_SHARE * len(skills)
        }
        words = {path: found - common for path, found in words.items()}
    usable = [path for path in skills if len(words[path]) >= MIN_DESCRIPTION_WORDS]
    for left, right in combinations(usable, 2):
        score = similarity(words[left], words[right])
        if score >= OVERLAP_THRESHOLD:
            ctx.findings.advise(
                ids.COMPOSITION_OVERLAP,
                ctx.relative(left.parent),
                f"Description overlaps {left.parent.name} and {right.parent.name} ({score:.0%} shared words); check their triggers",
            )


def _lines(path: Path) -> list[str]:
    return [
        line for line in (" ".join(raw.split()) for raw in read_text(path).splitlines()) if line
    ]


def check_drift(ctx: Context, skills: list[Path]) -> None:
    """Warn when copies of the same file in sibling skills are alike but not identical."""
    by_plugin: dict[str, list[Path]] = {}
    for skill_file in skills:
        by_plugin.setdefault(ctx.relative(skill_file).split("/skills/", 1)[0], []).append(
            skill_file.parent
        )
    for members in by_plugin.values():
        names: dict[str, list[Path]] = {}
        for skill in members:
            for path in (
                (skill / "references").rglob("*.md") if (skill / "references").is_dir() else []
            ):
                names.setdefault(str(path.relative_to(skill)), []).append(path)
        for name, copies in sorted(names.items()):
            for left, right in combinations(copies, 2):
                first, second = _lines(left), _lines(right)
                if first == second or min(len(first), len(second)) < MIN_COPY_LINES:
                    continue
                ratio = difflib.SequenceMatcher(None, first, second, autojunk=False).ratio()
                if ratio >= DRIFT_LOW:
                    ctx.findings.advise(
                        ids.COMPOSITION_DRIFT,
                        ctx.relative(left),
                        f"Copy of {name} differs from {ctx.relative(right)} ({ratio:.0%} alike); decide which is canonical",
                    )


def _distance(left: str, right: str) -> int:
    """Levenshtein distance, stopping early once it exceeds the near-miss limit."""
    if abs(len(left) - len(right)) > NEAR_MISS_DISTANCE:
        return NEAR_MISS_DISTANCE + 1
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def _bare(name: str) -> str:
    return re.split(r"[/:]", name)[-1]


def check_handoffs(ctx: Context, skills: list[Path], plugin_names: set[str]) -> None:
    """Warn when a handoff names a skill that does not exist, or nearly matches one that does."""
    known = {path.parent.name for path in skills}
    for skill_file in skills:
        skill = skill_file.parent
        files = (
            [skill_file, *sorted((skill / "references").rglob("*.md"))]
            if (skill / "references").is_dir()
            else [skill_file]
        )
        local = {p.stem for p in skill.rglob("*") if p.is_file()} | {
            p.name for p in skill.rglob("*") if p.is_dir()
        }
        reported: set[str] = set()
        for path in files:
            text = read_text(path)
            named = {_bare(m["before"] or m["after"]) for m in HANDOFF_CUE.finditer(text)}
            for token in sorted(named):
                if token in known or token in plugin_names or token in local or token in reported:
                    continue
                reported.add(token)
                ctx.findings.advise(
                    ids.COMPOSITION_HANDOFF,
                    ctx.relative(path),
                    f"Handoff to `{token}`, which is not a skill in this marketplace",
                )
            for match in BACKTICKED.finditer(text):
                token = match["name"]
                if token in known or token in plugin_names or token in local or token in reported:
                    continue
                close = [name for name in known if _distance(token, name) <= NEAR_MISS_DISTANCE]
                if close:
                    reported.add(token)
                    ctx.findings.advise(
                        ids.COMPOSITION_HANDOFF,
                        ctx.relative(path),
                        f"`{token}` looks like a renamed or mistyped skill; did you mean `{sorted(close)[0]}`?",
                    )


def check_composition(ctx: Context, skills: list[Path], plugin_names: set[str]) -> None:
    check_overlap(ctx, skills)
    check_drift(ctx, skills)
    check_handoffs(ctx, skills, plugin_names)
