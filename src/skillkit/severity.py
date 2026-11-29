"""Per-rule severity: the `rules` and `overrides` policy settings and the `--rule` option.

A rule's severity starts at its default from the registry. Three layers then change it, and a
later layer wins over an earlier one:

1. the policy `rules` map, applied in the order written;
2. each policy `overrides` entry whose `files` match the finding's path, in the order listed;
3. the command line, `--rule id=severity`.

A rule key is an exact id or a pattern (`composition-*`, `Skill.*`). Severities are `off`,
`info`, `warn` and `error`. Setup rules (see the registry) report that a check could not run,
so no layer can change them.

Each rule has a scope (`repo`, `plugin` or `skill`) and a setting may not come from a narrower
scope than the rule's own. The top-level `rules` map and `--rule` are repository-wide. An
`overrides` entry is as wide as its `files` globs: a glob that covers a whole plugin
(`plugins/<p>/**`) or more can set plugin-scope rules, and only repository-wide settings can
set repository-scope rules. Naming a rule from a narrower scope is a configuration error. A
pattern that also matches wider rules is allowed and simply skips them.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from fnmatch import fnmatchcase
from typing import Any, NamedTuple

SEVERITIES = ("off", "info", "warn", "error")
OVERRIDE_KEYS = {"files", "rules"}
SCOPES = ("skill", "plugin", "repo")  # narrowest first; the index is the breadth
REPO = SCOPES.index("repo")
WILD = re.compile(r"\*+")


class SeverityError(ValueError):
    """The rule configuration is not valid."""


def _matches(pattern: str, rule: str) -> bool:
    return pattern == rule or fnmatchcase(rule, pattern)


def glob_breadth(pattern: str) -> int:
    """How much of the repository a `files` glob covers: 0 skill, 1 plugin, 2 the repository.

    A glob that ends in a wildcard covers the whole directory it names. `plugins/<p>/**`
    covers a plugin and `plugins/**` or `*` cover every plugin. Anything deeper, anything that
    does not end in a wildcard and anything with a wildcard folder before its end is treated as
    skill-level, because it may not cover a whole plugin.
    """
    parts = pattern.split("/")
    covers = False
    while parts and WILD.fullmatch(parts[-1]):
        parts.pop()
        covers = True
    if parts and not covers and parts[-1].endswith("*"):
        covers = True
    if not covers or any(WILD.fullmatch(part) for part in parts):
        return 0
    return {0: 2, 1: 2, 2: 1}.get(len(parts), 0)


def _check_rules(
    rules: Any,
    known: Iterable[str],
    locked: frozenset[str],
    where: str,
    scopes: dict[str, str] | None = None,
    breadth: int = REPO,
    source: str = "",
) -> dict[str, str]:
    if not isinstance(rules, dict):
        raise SeverityError(f"{where} must be an object of rule id to severity")
    known_ids = list(known)
    for key, value in rules.items():
        if value not in SEVERITIES:
            raise SeverityError(f'{where}: "{key}" must be one of {", ".join(SEVERITIES)}')
        matched = [rule for rule in known_ids if _matches(key, rule)]
        if not matched:
            raise SeverityError(f'{where}: "{key}" matches no rule')
        if all(rule in locked for rule in matched):
            raise SeverityError(f'{where}: "{key}" is a setup rule, whose severity cannot change')
        settable = [rule for rule in matched if rule not in locked]
        if scopes is not None and all(
            SCOPES.index(scopes.get(rule, "skill")) > breadth for rule in settable
        ):
            wide = scopes.get(settable[0], "skill")
            raise SeverityError(
                f'{where}: "{key}" is a {wide}-scope rule and {source or "this setting"} only reaches {SCOPES[breadth]} scope; '
                f"set it from {'the top-level rules' if wide == 'repo' else 'the top-level rules or an override that covers a whole plugin'}"
            )
    return dict(rules)


def parse_cli(values: Iterable[str]) -> dict[str, str]:
    """Turn `id=severity` strings into a rules map."""
    found: dict[str, str] = {}
    for value in values:
        rule, separator, severity = value.partition("=")
        if not separator or not rule:
            raise SeverityError(f'--rule needs id=severity, not "{value}"')
        found[rule] = severity
    return found


class Step(NamedTuple):
    """One setting that matched a rule and path, in the order it applied."""

    layer: str  # 'rules', 'overrides' or '--rule'
    position: int | None  # index in the merged `overrides` list
    pattern: str
    severity: str
    files: tuple[str, ...] = ()


class Resolver:
    """Resolves the severity of one finding from the three layers."""

    def __init__(
        self,
        rules: dict[str, str] | None = None,
        overrides: list[dict[str, Any]] | None = None,
        cli: dict[str, str] | None = None,
        *,
        known: Iterable[str] = (),
        checks: dict[str, str] | None = None,
        locked: Iterable[str] = (),
        scopes: dict[str, str] | None = None,
    ) -> None:
        known_ids = list(known)
        self.locked = frozenset(locked)
        self.scopes = dict(scopes) if scopes is not None else None
        self.checks = dict(checks or {})
        self.rules = _check_rules(rules or {}, known_ids, self.locked, "rules", self.scopes)
        self.cli = _check_rules(cli or {}, known_ids, self.locked, "--rule", self.scopes)
        self.overrides: list[tuple[list[str], dict[str, str], int]] = []
        for index, entry in enumerate(overrides or []):
            where = f"overrides[{index}]"
            if (
                not isinstance(entry, dict)
                or set(entry) - OVERRIDE_KEYS
                or set(OVERRIDE_KEYS) - set(entry)
            ):
                raise SeverityError(f'{where} needs exactly "files" and "rules"')
            files = entry["files"]
            if (
                not isinstance(files, list)
                or not files
                or not all(isinstance(g, str) and g for g in files)
            ):
                raise SeverityError(f'{where}: "files" must be a nonempty list of patterns')
            breadth = min(
                1, *(glob_breadth(pattern) for pattern in files)
            )  # no override reaches repository scope
            checked = _check_rules(
                entry["rules"],
                known_ids,
                self.locked,
                f"{where}.rules",
                self.scopes,
                breadth,
                f'its "files" ({", ".join(files)})',
            )
            self.overrides.append((files, checked, breadth))

    def trace(self, rule: str, path: str) -> list[Step]:
        """Every setting that applies to `rule` at `path`, in order; the last one decides."""
        if rule in self.locked:
            return []
        layers: list[tuple[str, int | None, dict[str, str], int, tuple[str, ...]]] = [
            ("rules", None, self.rules, REPO, ())
        ]
        for number, (globs, settings, reach) in enumerate(self.overrides):
            if any(fnmatchcase(path, pattern) for pattern in globs):
                layers.append(("overrides", number, settings, reach, tuple(globs)))
        layers.append(("--rule", None, self.cli, REPO, ()))
        rule_breadth = (
            SCOPES.index(self.scopes.get(rule, "skill")) if self.scopes is not None else 0
        )
        steps = []
        for layer, position, settings, breadth, files in layers:
            if rule_breadth > breadth:
                continue
            steps += [
                Step(layer, position, pattern, value, files)
                for pattern, value in settings.items()
                if _matches(pattern, rule)
            ]
        return steps

    def resolve(self, rule: str, path: str, default: str) -> tuple[str, bool]:
        """Return the severity and whether a layer set it explicitly."""
        steps = self.trace(rule, path)
        return (steps[-1].severity, True) if steps else (default, False)

    def check_of(self, rule: str) -> str | None:
        return self.checks.get(rule)
