#!/usr/bin/env python3
"""Render a plugin's composition file as one Markdown page for review.

    render_workflow.py COMPOSITION [DESTINATION]

COMPOSITION is a plugin composition specification. Each workflow gets a Mermaid
flowchart and a step table. An edge is labelled with the artifacts the earlier step
produces that the later step accepts. A retry is a dashed edge back, labelled with its
limit. A skill with no declared contract and a workflow with no owner are listed as gaps.
The table says the same thing as the diagram, so the page reads where Mermaid does not
render. It shows what the file declares, which is a plan and not behavior any host runs.

It does not validate the file; `skillkit check` with `composition-checks` does.
It writes to the destination, which must not exist, or to standard output.
"""

import argparse
import json
import sys
from pathlib import Path

from render_contract import cell, label

NOTICE = "> Declared composition for review. No host runs this file, and nothing here is verified behavior."


def load(text):
    data = json.loads(text)
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("workflows"), dict)
        or not data["workflows"]
    ):
        raise ValueError("expected a version 1 composition file with at least one workflow")
    return data


def step_edges(steps, skills):
    by_id = {step["id"]: step for step in steps}
    edges = []
    for step in steps:
        accepts = set(skills.get(step["skill"], {}).get("accepts", []))
        for parent in step.get("after", []):
            produced = (
                skills.get(by_id[parent]["skill"], {}).get("produces", [])
                if parent in by_id
                else []
            )
            shared = [a for a in produced if a in accepts]
            edges.append((parent, step["id"], ", ".join(shared)))
    return edges


def diagram(steps, skills):
    lines = ["```mermaid", "flowchart LR"]
    for step in steps:
        lines.append(
            f'  {step["id"].replace("-", "_")}["{label(step["id"] + ": " + step["skill"])}"]'
        )
    for parent, child, artifacts in step_edges(steps, skills):
        arrow = f' -->|"{label(artifacts)}"| ' if artifacts else " --> "
        lines.append(f"  {parent.replace('-', '_')}{arrow}{child.replace('-', '_')}")
    for step in steps:
        retry = step.get("retry")
        if retry:
            text = label(
                f"retry up to {retry['limit']}"
                + (f": {retry['when']}" if retry.get("when") else "")
            )
            lines.append(
                f'  {step["id"].replace("-", "_")} -.->|"{text}"| {retry["to"].replace("-", "_")}'
            )
    lines.append("```")
    return "\n".join(lines)


def table(steps, skills):
    rows = [
        "| Step | Skill | After | Accepts | Produces | Effects | When |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for step in steps:
        spec = skills.get(step["skill"], {})
        columns = (
            step["id"],
            step["skill"],
            ", ".join(step.get("after", [])) or "start",
            ", ".join(spec.get("accepts", [])) or "none",
            ", ".join(spec.get("produces", [])) or "none",
            spec.get("effects", "read-only") if spec else "undeclared",
            step.get("when", ""),
        )
        rows.append("| " + " | ".join(cell(str(value)) for value in columns) + " |")
    return "\n".join(rows)


def render(text):
    data = load(text)
    skills = data.get("skills", {})
    parts = ["# Plugin composition", "", NOTICE, ""]
    gaps = []
    external = sorted(
        name for name, meta in data.get("artifacts", {}).items() if meta.get("external")
    )
    if external:
        parts += ["Supplied from outside the plugin: " + ", ".join(external) + ".", ""]
    for name, workflow in sorted(data["workflows"].items()):
        steps = workflow.get("steps", [])
        owner = workflow.get("owner")
        parts += [
            f"## Workflow: {name}",
            "",
            f"Owner of the whole job: {owner or 'not declared'}.",
            "",
        ]
        if workflow.get("description"):
            parts += [workflow["description"], ""]
        parts += [diagram(steps, skills), "", table(steps, skills), ""]
        if not owner:
            gaps.append(f"Workflow {name} names no owner.")
        gaps += [
            f"Skill {step['skill']} (workflow {name}) has no declared contract."
            for step in steps
            if step["skill"] not in skills
        ]
    gaps = list(dict.fromkeys(gaps))
    if gaps:
        parts += ["## Gaps", ""] + [f"- {gap}" for gap in gaps] + [""]
    return "\n".join(parts).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("composition", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args(argv)
    try:
        page = render(args.composition.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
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
