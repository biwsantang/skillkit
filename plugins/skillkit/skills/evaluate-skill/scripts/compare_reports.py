#!/usr/bin/env python3
"""Compare observed artifact outcomes without inferring causation.

    compare_reports.py NEW_REPORT [--previous OLD_REPORT] [--allow-removed]

Both files are the `report.json` that `skillkit eval` writes. The check looks for:

- a candidate result that was PASS in the previous report and is FAIL now;
- a case in the previous report that is missing from the new one (a dropped case hides a
  failure, so it counts unless `--allow-removed` is given);
- a candidate that is worse than its own baseline in the new report: the baseline passed
  and the candidate failed. Missing or invalid results remain inconclusive.

These are observed outcome changes, not proof that a skill caused a regression or improvement.
It makes no claim about variance: one run per case cannot show it. Exit status is 0 for no regressions, 1 for
regressions and 2 for unreadable input or inconclusive comparisons.
"""

import argparse
import json
import sys
from pathlib import Path


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or data.get("version") not in (1, 2)
        or not isinstance(data.get("results"), list)
    ):
        raise ValueError(f"{path}: not a supported evaluation report")
    table = {}
    for row in data["results"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("case"), str)
            or row.get("condition") not in ("candidate", "baseline")
        ):
            raise ValueError(f"{path}: a result lacks a case or a candidate/baseline condition")
        key = (row["case"], row["condition"])
        if key in table:
            raise ValueError(f"{path}: duplicate result for {key}")
        table[key] = row.get("status", "UNKNOWN")
    return table


def compare(new, previous=None, allow_removed=False):
    regressions, improvements, added, inconclusive = [], [], [], []
    for case in sorted({case for case, _ in new}):
        candidate, baseline = new.get((case, "candidate")), new.get((case, "baseline"))
        if baseline == "PASS" and candidate == "FAIL":
            regressions.append(f"{case}: candidate is {candidate} but its baseline passed")
        elif baseline == "PASS" and candidate != "PASS":
            inconclusive.append(f"{case}: candidate is {candidate or 'missing'}; baseline passed")
        elif candidate not in ("PASS", "FAIL"):
            inconclusive.append(f"{case}: candidate is {candidate or 'missing'}")
        elif (case, "baseline") in new and baseline not in ("PASS", "FAIL"):
            inconclusive.append(f"{case}: baseline is {baseline or 'missing'}")
    if previous is not None:
        for case in sorted({case for case, _ in previous}):
            before, after = previous.get((case, "candidate")), new.get((case, "candidate"))
            if after is None:
                if not allow_removed:
                    regressions.append(f"{case}: present in the previous report and missing now")
            elif before == "PASS" and after == "FAIL":
                regressions.append(f"{case}: candidate went from PASS to {after}")
            elif before == "FAIL" and after == "PASS":
                improvements.append(f"{case}: candidate went from {before} to PASS")
            elif before not in ("PASS", "FAIL") and after in ("PASS", "FAIL"):
                inconclusive.append(f"{case}: previous candidate is {before or 'missing'}")
        added = sorted({case for case, _ in new} - {case for case, _ in previous})
    return {
        "regressions": regressions,
        "improvements": improvements,
        "added": added,
        "inconclusive": inconclusive,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("new", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--allow-removed", action="store_true")
    args = parser.parse_args(argv)
    try:
        new = load(args.new)
        previous = load(args.previous) if args.previous else None
        if (
            args.previous
            and json.loads(args.new.read_text())["version"]
            != json.loads(args.previous.read_text())["version"]
        ):
            raise ValueError("cannot compare reports with different status semantics")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = compare(new, previous, args.allow_removed)
    for label in ("regressions", "improvements"):
        for line in result[label]:
            print(f"observed {label[:-1]}: {line}")
    for case in result["added"]:
        print(f"added: {case}")
    for case in result["inconclusive"]:
        print(f"inconclusive: {case}")
    print(
        f"{len(result['regressions'])} regression(s), {len(result['improvements'])} improvement(s), {len(result['added'])} added"
    )
    return 1 if result["regressions"] else 2 if result["inconclusive"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
