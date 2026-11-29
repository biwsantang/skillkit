#!/usr/bin/env python3
"""Turn the acceptance scenarios in a skill behavior contract into draft eval cases.

The contract is `repository skill contract`. Its `## Acceptance scenarios` section
holds scenarios in this format; fences and prose between scenarios are ignored:

    Scenario: Failed run with complete evidence [normal]
    Given a failed CI run with a trace available
    When the user asks why it failed
    Then the agent reports the cause with evidence
    And it does not treat downstream errors as separate causes

The tag is required and is `normal`, `exception` or `no-activation`. An indented line
continues the clause above it. `And` and `But` extend the previous Given, When or Then.

The output is a draft. A maintainer writes the literal user prompt, the fixture and the
deterministic checks before the suite can run, so a `suite` draft is marked
`review_required` and `skillkit eval` refuses it, as it does for migrated legacy cases.
"""

import argparse
import json
import re
import sys
from pathlib import Path

KINDS = ("normal", "exception", "no-activation")
SCENARIO = re.compile(r"^\s*Scenario:\s*(?P<name>.+?)\s*\[(?P<kind>[a-z-]+)\]\s*$")
CLAUSE = re.compile(r"^\s*(?P<keyword>Given|When|Then|And|But)\s+(?P<text>\S.*?)\s*$")
HEADING = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<title>.+?)\s*$")


def section_lines(text):
    """Return (line number, line) pairs inside the Acceptance scenarios section."""
    lines = text.splitlines()
    start = level = None
    for number, line in enumerate(lines):
        heading = HEADING.match(line)
        if heading and heading["title"].lower() == "acceptance scenarios":
            start, level = number + 1, len(heading["hashes"])
            break
    if start is None:
        raise ValueError('contract has no "Acceptance scenarios" heading')
    found = []
    for number in range(start, len(lines)):
        heading = HEADING.match(lines[number])
        if heading and len(heading["hashes"]) <= level:
            break
        if not lines[number].lstrip().startswith("```"):
            found.append((number + 1, lines[number]))
    return found


def parse_scenarios(text):
    scenarios = []
    current = clauses = None
    for number, line in section_lines(text):
        if re.match(r"^\s*Scenario:", line):
            match = SCENARIO.match(line)
            if not match or match["kind"] not in KINDS:
                raise ValueError(
                    f"line {number}: a scenario needs a tag, one of [{'|'.join(KINDS)}]"
                )
            current = {
                "name": match["name"],
                "kind": match["kind"],
                "given": [],
                "when": [],
                "then": [],
            }
            scenarios.append(current)
            clauses = None
            continue
        clause = CLAUSE.match(line)
        if clause and current is not None:
            keyword = clause["keyword"].lower()
            if keyword in ("and", "but"):
                if clauses is None:
                    raise ValueError(
                        f"line {number}: {clause['keyword']} needs a Given, When or Then before it"
                    )
            else:
                clauses = current[keyword]
            clauses.append(clause["text"])
        elif line.startswith((" ", "\t")) and line.strip() and clauses:
            clauses[-1] += " " + line.strip()
    if not scenarios:
        raise ValueError("the Acceptance scenarios section has no scenarios")
    for scenario in scenarios:
        missing = [part for part in ("given", "when", "then") if not scenario[part]]
        if missing:
            raise ValueError(f'scenario "{scenario["name"]}" is missing: {", ".join(missing)}')
    return scenarios


def coverage_warnings(scenarios):
    present = {scenario["kind"] for scenario in scenarios}
    return [f"no {kind} scenario" for kind in KINDS if kind not in present]


def slug(name, used):
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "scenario"
    candidate, count = base, 2
    while candidate in used:
        candidate, count = f"{base}-{count}", count + 1
    used.add(candidate)
    return candidate


def to_cases(scenarios):
    used = set()
    cases = []
    for scenario in scenarios:
        cases.append(
            {
                "id": slug(scenario["name"], used),
                "prompt": " ".join(scenario["when"]),
                "expected_output": " ".join(scenario["then"]),
                "activation": "forbidden" if scenario["kind"] == "no-activation" else "required",
                "legacy": {
                    "scenario": scenario["name"],
                    "kind": scenario["kind"],
                    "given": scenario["given"],
                },
                "review_required": True,
            }
        )
    return cases


def convert(text, skill_name, output_format):
    cases = to_cases(parse_scenarios(text))
    if output_format == "evals":
        evals = [
            {"id": index, "prompt": c["prompt"], "expected_output": c["expected_output"]}
            for index, c in enumerate(cases, 1)
        ]
        return {"skill_name": skill_name, "evals": evals}
    return {"version": 1, "review_required": True, "skill_name": skill_name, "cases": cases}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("contract", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--skill-name", required=True)
    parser.add_argument(
        "--format",
        choices=("suite", "evals"),
        default="suite",
        help="draft runner suite, or human-graded evals.json cases",
    )
    args = parser.parse_args(argv)
    try:
        text = args.contract.read_text(encoding="utf-8")
        warnings = coverage_warnings(parse_scenarios(text))
        data = convert(text, args.skill_name, args.format)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    with args.destination.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
