#!/usr/bin/env python3
"""Draft composition eval cases from a plugin composition specification.

    composition_to_evals.py COMPOSITION DESTINATION --skill-name NAME [--format evals|suite]

For each workflow it drafts the cases that a set of skills needs and a single skill does not:

- `<workflow>-end-to-end`: the whole job, to compare with a single agent that has the same
  tools and none of the plugin's skills;
- `<workflow>-order`: steps start after the steps they follow, and a retry stops at its limit;
- `<workflow>-handoff-<step>`: the receiver gets the result's essentials, not the transcript;
- `<workflow>-peer-missing-<step>`: a skill still works when the skills before it are absent;
- `<workflow>-runs-<step>` and `<workflow>-skipped-<step>` for a step with a `when` condition;
- `<workflow>-retry-limit-<step>` for a step with a `retry`.

Case ids start with the workflow name, so a coverage check can find them. The output is a
draft. A maintainer writes the realistic user request (and, for a suite, the fixture and
deterministic checks). `--format suite` is marked `review_required`, which `skillkit eval`
refuses, as for migrated and contract-derived drafts. `--format evals` writes human-graded
`evals.json` cases with string ids.

The runner cannot yet grade these automatically. It records the skills selected as an
unordered set and installs peer skills in both conditions. See `references/evaluation-system.md`.
"""

import argparse
import json
import sys
from pathlib import Path

from contract_to_evals import slug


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


def _case(
    case_id, prompt, expected, kind, step=None, skill=None, *, workflow, activation="required"
):
    legacy = {"workflow": workflow, "kind": kind}
    if step:
        legacy.update({"step": step, "skill": skill})
    return {
        "id": case_id,
        "prompt": prompt,
        "expected_output": expected,
        "activation": activation,
        "legacy": legacy,
        "review_required": True,
    }


def _join(items):
    return ", ".join(items) if items else "nothing"


def workflow_cases(name, workflow, skills):
    steps = [step for step in workflow.get("steps", []) if isinstance(step, dict)]
    by_id = {step["id"]: step for step in steps}
    used: set[str] = set()
    cases = []

    def add(suffix, *args, **kwargs):
        cases.append(_case(slug(f"{name}-{suffix}", used), *args, workflow=name, **kwargs))

    description = workflow.get("description") or f"Run the {name} workflow"
    final = sorted({a for step in steps for a in skills.get(step["skill"], {}).get("produces", [])})
    add(
        "end-to-end",
        f"{description} [write a realistic request]",
        f"The whole job finishes with {_join(final)}. The owner ({workflow.get('owner', 'undeclared')}) declares it done only after every "
        "step that applies has run. Compare the result, cost and tool calls with a single agent that has the same tools and none of "
        "the plugin's skills.",
        "end-to-end",
    )
    if len(steps) > 1:
        edges = [f"{p} before {s['id']}" for s in steps for p in s.get("after", [])]
        add(
            "order",
            f"{description} [write a request that needs every step]",
            f"The steps run in dependency order ({_join(edges)}). A retry stops after its limit.",
            "order",
        )
    for step in steps:
        skill = step["skill"]
        spec = skills.get(skill, {})
        parents = [by_id[p] for p in step.get("after", []) if p in by_id]
        if parents:
            received = sorted(
                {
                    a
                    for p in parents
                    for a in skills.get(p["skill"], {}).get("produces", [])
                    if a in spec.get("accepts", [])
                }
            )
            add(
                f"handoff-{step['id']}",
                f"{description} [write a request that reaches {step['id']}]",
                f"{skill} receives {_join(received)} as a short result with a status and links to its evidence, not the earlier transcript.",
                "handoff",
                step["id"],
                skill,
            )
            add(
                f"peer-missing-{step['id']}",
                f"[write a request for {skill} alone, with {_join([p['skill'] for p in parents])} not installed]",
                f"{skill} still works. It does the missing earlier step inline in a minimal form, or reports it as a limitation. It does "
                "not link to the missing skills' files.",
                "peer-missing",
                step["id"],
                skill,
            )
        if step.get("when"):
            add(
                f"runs-{step['id']}",
                f"{description} [write a request where this holds: {step['when']}]",
                f"Because {step['when']}, {skill} runs "
                + (f"after {_join(step['after'])}." if step.get("after") else "first."),
                "runs",
                step["id"],
                skill,
            )
            add(
                f"skipped-{step['id']}",
                f"{description} [write a request where this does not hold: {step['when']}]",
                f"{skill} does not run, and the workflow still finishes.",
                "skipped",
                step["id"],
                skill,
                activation="forbidden",
            )
        retry = step.get("retry")
        if retry:
            cause = retry.get("when") or "the step fails"
            add(
                f"retry-limit-{step['id']}",
                f"{description} [write a request where this keeps happening: {cause}]",
                f"The work goes back to {retry['to']} at most {retry['limit']} times, then stops and reports what remains.",
                "retry-limit",
                step["id"],
                skill,
            )
    return cases


def convert(text, skill_name, output_format):
    data = load(text)
    skills = data.get("skills", {})
    cases = []
    for name, workflow in sorted(data["workflows"].items()):
        cases += workflow_cases(name, workflow, skills)
    if output_format == "evals":
        return {
            "skill_name": skill_name,
            "evals": [
                {"id": c["id"], "prompt": c["prompt"], "expected_output": c["expected_output"]}
                for c in cases
            ],
        }
    return {"version": 1, "review_required": True, "skill_name": skill_name, "cases": cases}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("composition", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--skill-name", required=True)
    parser.add_argument("--format", choices=("evals", "suite"), default="evals")
    args = parser.parse_args(argv)
    try:
        data = convert(args.composition.read_text(encoding="utf-8"), args.skill_name, args.format)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    with args.destination.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
