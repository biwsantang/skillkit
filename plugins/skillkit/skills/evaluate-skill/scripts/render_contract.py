#!/usr/bin/env python3
"""Render a skill behavior contract as one Markdown page a user can review.

    render_contract.py CONTRACT [DESTINATION]

The page has the purpose and scope, a Mermaid behavior map and a table built from the
acceptance scenarios, the example result, the exceptions and the open decisions. It
needs no tooling: the Mermaid block shows as a diagram where the host renders it, and the
table says the same thing in plain text. Sections the contract lacks are listed under
Gaps and are not filled in. The page opens with a notice that the behavior is proposed.

It reads these `##` headings from the contract, all optional except the scenarios:
Purpose, Scope, Activation, Expected behavior, Expected result, Exceptions, Acceptance
scenarios and Open decisions. A leading number such as `3.` is ignored. The scenario
format is the one `contract_to_evals.py` reads. Each scenario gets a stable node id taken
from its name, so a correction can point at one branch.

It writes to the destination, which must not exist, or to standard output.
"""

import argparse
import re
import sys
from pathlib import Path

from contract_to_evals import HEADING, parse_scenarios, slug

NOTICE = "> Proposed behavior for review. Nothing here is an existing capability."
VERBATIM = ("Purpose", "Scope", "Activation", "Expected behavior")
TRAILING = ("Exceptions", "Open decisions")
EXPECTED = (
    "Purpose",
    "Scope",
    "Activation",
    "Expected behavior",
    "Expected result",
    "Exceptions",
    "Open decisions",
)
LABEL_LIMIT = 70


def section(text, name):
    """Return the body under a `##` heading, or None when the heading is absent."""
    lines = text.splitlines()
    for start, line in enumerate(lines):
        heading = HEADING.match(line)
        if not heading:
            continue
        title = re.sub(r"^\d+[.)]\s*", "", heading["title"]).strip().lower()
        if title == name.lower():
            level = len(heading["hashes"])
            body = []
            for following in lines[start + 1 :]:
                other = HEADING.match(following)
                if other and len(other["hashes"]) <= level:
                    break
                body.append(following)
            return "\n".join(body).strip() or None
    return None


def label(text):
    """A short label that is safe inside a quoted Mermaid node."""
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace('"', "'").replace("`", "'").replace("<", "#60;").replace(">", "#62;")
    return text if len(text) <= LABEL_LIMIT else text[: LABEL_LIMIT - 1].rstrip() + "…"


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")


def behavior_map(scenarios):
    lines = ["```mermaid", "flowchart LR", '  request(["User request"])']
    used = set()
    for scenario in scenarios:
        node = "s_" + slug(scenario["name"], used).replace("-", "_")
        given = label("Given " + " and ".join(scenario["given"]))
        then = label("Then " + " and ".join(scenario["then"]))
        when = label(" and ".join(scenario["when"]))
        lines.append(f'  request -->|"{when}"| {node}["{given}"]')
        if scenario["kind"] == "no-activation":
            lines.append(f'  {node} --> {node}_out(["{then}"]):::noact')
            lines.append(f"  class {node} noact")
        elif scenario["kind"] == "exception":
            lines.append(f'  {node} --> {node}_out{{{{"{then}"}}}}:::exception')
            lines.append(f"  class {node} exception")
        else:
            lines.append(f'  {node} --> {node}_out["{then}"]')
    lines += [
        "  classDef exception stroke-dasharray: 4 3",
        "  classDef noact stroke-dasharray: 1 3",
        "```",
    ]
    return "\n".join(lines)


def scenario_table(scenarios):
    rows = ["| Tag | Name | Given | When | Then |", "| --- | --- | --- | --- | --- |"]
    for s in scenarios:
        columns = (
            s["kind"],
            s["name"],
            " and ".join(s["given"]),
            " and ".join(s["when"]),
            " and ".join(s["then"]),
        )
        rows.append("| " + " | ".join(cell(value) for value in columns) + " |")
    return "\n".join(rows)


def render(text):
    scenarios = parse_scenarios(text)
    title = next(
        (m["title"] for m in map(HEADING.match, text.splitlines()) if m and len(m["hashes"]) == 1),
        "Skill contract",
    )
    parts = [f"# {title}", "", NOTICE, ""]
    bodies = {name: section(text, name) for name in EXPECTED}
    for name in VERBATIM:
        if bodies[name]:
            parts += [f"## {name}", "", bodies[name], ""]
    parts += [
        "## Behavior map",
        "",
        behavior_map(scenarios),
        "",
        "## Scenarios",
        "",
        scenario_table(scenarios),
        "",
    ]
    if bodies["Expected result"]:
        quoted = "\n".join(
            "> " + line if line else ">" for line in bodies["Expected result"].splitlines()
        )
        parts += [
            "## Example result",
            "",
            "_An example of the expected output, not a real result._",
            "",
            quoted,
            "",
        ]
    for name in TRAILING:
        if bodies[name]:
            parts += [f"## {name}", "", bodies[name], ""]
    missing = [name for name in EXPECTED if not bodies[name]]
    if missing:
        parts += [
            "## Gaps",
            "",
            "The contract has no content under: " + ", ".join(missing) + ".",
            "",
        ]
    return "\n".join(parts).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("contract", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args(argv)
    try:
        page = render(args.contract.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.destination:
        with args.destination.open("x", encoding="utf-8") as stream:
            stream.write(page)
    else:
        sys.stdout.write(page)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
