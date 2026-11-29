"""Merge complementary quality reports from the same CI checkout."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

LEVELS = ("specification", "writing", "prose", "cross_skill", "links", "behavior", "security")
STATUSES = {"PASS", "WARNING", "FAIL", "ERROR", "INCONCLUSIVE", "NOT_RUN"}


def merge(reports: list[dict[str, Any]]) -> dict[str, Any]:
    if not reports:
        raise ValueError("No quality reports provided")
    first = reports[0]
    if not isinstance(first, dict):
        raise ValueError("Quality report must be an object")
    scope, targets = first.get("scope"), first.get("targets")
    if scope not in ("marketplace", "targeted"):
        raise ValueError("Unsupported report scope")
    merged = {
        name: {"name": name, "status": "NOT_RUN", "detail": "No report supplied this check."}
        for name in LEVELS
    }
    provided = set()
    for report in reports:
        if (
            not isinstance(report, dict)
            or report.get("version") != 1
            or report.get("command") != "check"
            or report.get("scope") != scope
            or report.get("targets") != targets
            or not isinstance(report.get("checks"), list)
        ):
            raise ValueError("Report version, command, or scope differs")
        seen = set()
        for check in report["checks"]:
            if (
                not isinstance(check, dict)
                or check.get("name") not in LEVELS
                or check.get("status") not in STATUSES
                or check["name"] in seen
            ):
                raise ValueError("Invalid or duplicate check")
            name, status = check["name"], check["status"]
            seen.add(name)
            if status != "NOT_RUN":
                if name in provided:
                    raise ValueError(f"Multiple results for {name}; resolve explicitly")
                merged[name] = check
                provided.add(name)
            elif name not in provided:
                merged[name] = check
    return {
        "version": 1,
        "command": "check",
        "scope": scope,
        "targets": targets,
        "scope_reason": "Combined complementary checks from the same CI checkout.",
        "checks": list(merged.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        result = merge([json.loads(path.read_text(encoding="utf-8")) for path in args.reports])
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
