#!/usr/bin/env python3
"""Report explicitly mapped behavior, runtime files, cases, and observed outcomes.

Usage: python3 coverage_report.py MAP.json [--root REPO] [--report REPORT.json]
Paths in the map are relative to the root (default: map directory); no files are edited.
A file or passing check does not establish that a behavior is useful or complete.
"""

import argparse
import json
import sys
from pathlib import Path


def local_file(root, name):
    if not isinstance(name, str) or not name:
        raise ValueError("paths must be nonempty strings")
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path escapes mapping directory: {name}")
    return path


def build(mapping, root, report=None, suite=None):
    if not isinstance(mapping, dict) or not isinstance(mapping.get("behaviors"), list):
        raise ValueError("expected a behaviors array")
    case_ids = None
    if suite is not None:
        if not isinstance(suite, dict) or not isinstance(suite.get("cases"), list):
            raise ValueError("expected an evaluation suite with cases")
        case_ids = set()
        for case in suite["cases"]:
            if not isinstance(case, dict) or not isinstance(case.get("id"), str) or not case["id"]:
                raise ValueError("suite cases need nonempty string ids")
            if case["id"] in case_ids:
                raise ValueError(f"duplicate suite case: {case['id']}")
            case_ids.add(case["id"])
    observed = {}
    comparisons = {}
    if report is not None:
        if not isinstance(report, dict) or not isinstance(report.get("results"), list):
            raise ValueError("expected an evaluation report with results")
        for row in report["results"]:
            key = (row.get("case"), row.get("condition"))
            if key in observed:
                raise ValueError(f"duplicate evaluation result: {key}")
            observed[key] = row.get("status", "UNKNOWN")
        for comparison in report.get("comparisons", []):
            case = comparison.get("case")
            if case in comparisons:
                raise ValueError(f"duplicate comparison: {case}")
            comparisons[case] = {
                "status": comparison.get("status", "UNKNOWN"),
                "reasons": comparison.get("reasons", []),
            }
    result = []
    ids = set()
    contract = mapping.get("contract")
    contract_file = (
        {"path": contract, "exists": local_file(root, contract).is_file()}
        if contract is not None
        else None
    )
    for item in mapping["behaviors"]:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise ValueError("every behavior needs a nonempty id")
        if item["id"] in ids:
            raise ValueError(f"duplicate behavior: {item['id']}")
        ids.add(item["id"])
        runtime = item.get("runtime", [])
        cases = item.get("cases", [])
        if not isinstance(runtime, list) or not isinstance(cases, list):
            raise ValueError("runtime and cases must be arrays")
        if not all(isinstance(case, str) and case for case in cases):
            raise ValueError("case ids must be nonempty strings")
        files = [{"path": name, "exists": local_file(root, name).is_file()} for name in runtime]
        results = [
            {
                "case": case,
                "declared": case in case_ids if case_ids is not None else None,
                "candidate": observed.get((case, "candidate"), "NOT_RUN"),
                "baseline": observed.get((case, "baseline"), "NOT_RUN"),
                "comparison": comparisons.get(case, {"status": "NOT_ASSESSED", "reasons": []}),
            }
            for case in cases
        ]
        result.append(
            {
                "id": item["id"],
                "runtime_status": "NOT_MAPPED"
                if not files
                else "MISSING"
                if any(not f["exists"] for f in files)
                else "MAPPED",
                "case_status": "NOT_MAPPED" if not cases else "MAPPED",
                "runtime": files,
                "cases": results,
            }
        )
    return {
        "contract": contract_file,
        "behaviors": result,
        "limitations": [
            "Paths and case mappings are author declarations, not proof of runtime routing or skill quality.",
            "Statuses are reported as recorded; a passing check is not a complete behavior or visual review.",
            "Case ids absent from the supplied report are not run; no baseline or comparability is inferred.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("--root", type=Path, help="Directory containing mapped runtime files")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--suite", type=Path, help="Evaluation suite containing declared case IDs")
    args = parser.parse_args()
    try:
        path = args.mapping.resolve()
        mapping = json.loads(path.read_text(encoding="utf-8"))
        report = json.loads(args.report.read_text(encoding="utf-8")) if args.report else None
        suite = json.loads(args.suite.read_text(encoding="utf-8")) if args.suite else None
        result = build(mapping, args.root.resolve() if args.root else path.parent, report, suite)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
