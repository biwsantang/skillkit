"""Findings reported by marketplace rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .severity import Resolver
    from .suppress import Baseline, Suppressor


@dataclass(frozen=True)
class Finding:
    """One problem (or advisory warning) located at a path."""

    rule: str
    path: str
    message: str
    line: int | None = (
        None  # only rules that read a position, such as externally backed ones, set these
    )
    column: int | None = None

    def as_dict(self) -> dict[str, Any]:
        found: dict[str, Any] = {"rule": self.rule, "path": self.path, "message": self.message}
        if self.line is not None:
            found["line"] = self.line
        if self.column is not None:
            found["column"] = self.column
        return found


@dataclass
class Findings:
    """Collects findings while rules run.

    A rule reports through `fail`, `warn` or `advise`, which name its default severity. With a
    resolver set, the severity comes from the policy and the command line instead, and the finding
    lands in one list by that severity: `errors` for an error, `notes` for info, and for a warning
    `advisories` when the rule belongs to the cross-skill check or `warnings` otherwise. Without a
    resolver the call decides the list, as before.
    """

    errors: list[Finding] = field(default_factory=list)
    warnings: list[Finding] = field(default_factory=list)
    advisories: list[Finding] = field(default_factory=list)
    notes: list[Finding] = field(default_factory=list)
    resolver: Resolver | None = None
    suppressor: Suppressor | None = None
    baseline: Baseline | None = None
    suppressed: int = 0
    baselined: int = 0

    def _report(
        self,
        rule: str,
        path: object,
        message: str,
        default: str,
        legacy: list[Finding],
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        finding = Finding(rule, str(path), message, line, column)
        severity = (
            default
            if self.resolver is None
            else self.resolver.resolve(rule, finding.path, default)[0]
        )
        if severity == "off":
            return
        settable = self.resolver is None or rule not in self.resolver.locked
        if (
            settable
            and self.suppressor is not None
            and self.suppressor.suppresses(rule, finding.path)
        ):
            self.suppressed += 1
            return
        if settable and severity in ("error", "warn") and self.baseline is not None:
            if self.baseline.recording:
                self.baseline.record(rule, finding.path)
            elif self.baseline.covers(rule, finding.path):
                self.baselined += 1
                return
        if self.resolver is None:
            legacy.append(finding)
            return
        if severity == "error":
            self.errors.append(finding)
        elif severity == "info":
            self.notes.append(finding)
        elif self.resolver.check_of(rule) == "cross_skill":
            self.advisories.append(finding)
        else:
            self.warnings.append(finding)

    def severity(self, rule: str, path: object, default: str) -> str:
        """The severity `rule` would report at `path`, from the settings (`default` without any)."""
        return (
            default if self.resolver is None else self.resolver.resolve(rule, str(path), default)[0]
        )

    def report(
        self,
        rule: str,
        path: object,
        message: str,
        default: str,
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        """Report at the rule's registry default, which is `off` for a rule that needs an external program.

        Such a rule reports only when a setting turns it on, so the call states the default rather than
        a severity. `line` and `column` are 1-based, for rules that know where the problem is.
        """
        self._report(rule, path, message, default, self.warnings, line, column)

    def fail(self, rule: str, path: object, message: str) -> None:
        self._report(rule, path, message, "error", self.errors)

    def warn(self, rule: str, path: object, message: str) -> None:
        self._report(rule, path, message, "warn", self.warnings)

    def advise(self, rule: str, path: object, message: str) -> None:
        """Record a heuristic observation. It is neither an error nor a size warning."""
        self._report(rule, path, message, "warn", self.advisories)


@dataclass
class Result:
    """Outcome of a marketplace check."""

    findings: Findings
    passed: int = 0

    def as_dict(self) -> dict[str, object]:
        return {
            "errors": [f.as_dict() for f in self.findings.errors],
            "warnings": [f.as_dict() for f in self.findings.warnings],
            "advisories": [f.as_dict() for f in self.findings.advisories],
            "notes": [f.as_dict() for f in self.findings.notes],
            "suppressed": self.findings.suppressed,
            "baselined": self.findings.baselined,
            "passed": self.passed,
        }
