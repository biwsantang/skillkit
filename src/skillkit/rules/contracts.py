"""Validate a plugin's optional composition file, `maintainer/composition.json`.

The file declares what each skill accepts and produces and which named workflows chain
the skills. It is maintainer evidence: nothing routes to it at runtime and no host runs
it. Writing one is the author's choice, so a mistake in it is an error. The file is read
only when the policy turns `composition-checks` on.

    {
      "version": 1,
      "artifacts": {"skill-change": {}, "source-refs": {"external": true}},
      "skills": {"make": {"accepts": ["source-refs"], "produces": ["skill-change"], "effects": "writes"}},
      "workflows": {"build": {"owner": "make", "steps": [
        {"id": "make", "skill": "make"},
        {"id": "test", "skill": "evaluate", "after": ["make"], "retry": {"to": "make", "limit": 2}}
      ]}}
    }
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import ids, schemas
from .context import Context

FILE = "maintainer/composition.json"
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
EFFECTS = ("read-only", "writes")
OWNER_REQUEST = "request"
MAX_RETRY = 10
TOP_KEYS = {"version", "artifacts", "skills", "workflows"}
SKILL_KEYS = {"accepts", "produces", "effects"}
STEP_KEYS = {"id", "skill", "after", "when", "retry"}
WORKFLOW_KEYS = {"owner", "steps", "description"}
RETRY_KEYS = {"to", "limit", "when"}


class _Errors:
    def __init__(self, ctx: Context, path: str) -> None:
        self.ctx, self.path = ctx, path
        self.count = 0

    def __call__(self, message: str) -> None:
        self.count += 1
        self.ctx.findings.fail(ids.COMPOSITION_CONTRACT, self.path, message)


def _names(value: Any) -> list[str] | None:
    return (
        value if isinstance(value, list) and all(isinstance(item, str) for item in value) else None
    )


def check_contracts(ctx: Context, skills: list[Path]) -> None:
    """Validate the composition file of every plugin that has one."""
    plugins: dict[str, set[str]] = {}
    for skill_file in skills:
        plugin = ctx.relative(skill_file).split("/skills/", 1)[0]
        plugins.setdefault(plugin, set()).add(skill_file.parent.name)
    for plugin, members in sorted(plugins.items()):
        place = ctx.places(ctx.root / plugin).spec
        path = ctx.root / (place or "")
        if path.is_file():
            report_path = f"{plugin}/{FILE}" if ctx.layout == "inline" else plugin
            data = _check_file(ctx, report_path, path, members)
            if data is not None:
                schemas.check_composition(ctx, report_path, data)
                _check_coverage(ctx, plugin, data)


def _check_file(
    ctx: Context, relative: str, path: Path, members: set[str]
) -> dict[str, Any] | None:
    fail = _Errors(ctx, relative)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        fail(f"Cannot read the composition file: {exc}")
        return None
    if not isinstance(data, dict) or data.get("version") != 1:
        fail('The composition file must be an object with "version": 1')
        return None
    for key in sorted(set(data) - TOP_KEYS):
        fail(f'Unknown key "{key}"')
    artifacts = _artifacts(data.get("artifacts", {}), fail)
    declared = _skills(data.get("skills", {}), artifacts, members, fail)
    _flow_coverage(artifacts, declared, fail)
    workflows = data.get("workflows", {})
    if not isinstance(workflows, dict):
        fail('"workflows" must be an object')
        return None
    for name, workflow in sorted(workflows.items()):
        _workflow(name, workflow, artifacts, declared, members, fail)
    return data if fail.count == 0 else None


def _artifacts(value: Any, fail: _Errors) -> dict[str, bool]:
    """Return artifact name -> whether it comes from outside the plugin."""
    if not isinstance(value, dict):
        fail('"artifacts" must be an object of names')
        return {}
    found: dict[str, bool] = {}
    for name, meta in value.items():
        if not NAME.fullmatch(name):
            fail(f'Artifact name "{name}" must be lowercase words joined by hyphens')
        elif (
            not isinstance(meta, dict)
            or set(meta) - {"description", "external"}
            or not isinstance(meta.get("external", False), bool)
        ):
            fail(f'Artifact "{name}" may only have "description" and a boolean "external"')
        else:
            found[name] = bool(meta.get("external", False))
    return found


def _skills(
    value: Any, artifacts: dict[str, bool], members: set[str], fail: _Errors
) -> dict[str, dict[str, list[str]]]:
    if not isinstance(value, dict):
        fail('"skills" must be an object keyed by skill name')
        return {}
    found: dict[str, dict[str, list[str]]] = {}
    for name, spec in sorted(value.items()):
        if name not in members:
            fail(f'"{name}" is not a skill in this plugin')
            continue
        if not isinstance(spec, dict) or set(spec) - SKILL_KEYS:
            fail(f'Skill "{name}" may only have accepts, produces and effects')
            continue
        if spec.get("effects", "read-only") not in EFFECTS:
            fail(f'Skill "{name}": effects must be one of {", ".join(EFFECTS)}')
        entry: dict[str, list[str]] = {}
        for key in ("accepts", "produces"):
            listed = _names(spec.get(key, []))
            if listed is None:
                fail(f'Skill "{name}": {key} must be a list of artifact names')
                listed = []
            for artifact in listed:
                if artifact not in artifacts:
                    fail(
                        f'Skill "{name}" {key} "{artifact}", which is not declared under artifacts'
                    )
            entry[key] = [a for a in listed if a in artifacts]
        for artifact in sorted(set(entry["accepts"]) & set(entry["produces"])):
            fail(f'Skill "{name}" both accepts and produces "{artifact}"')
        found[name] = entry
    return found


def _flow_coverage(
    artifacts: dict[str, bool], skills: dict[str, dict[str, list[str]]], fail: _Errors
) -> None:
    produced = {a for entry in skills.values() for a in entry["produces"]}
    for name, entry in sorted(skills.items()):
        for artifact in entry["accepts"]:
            if artifact not in produced and not artifacts[artifact]:
                fail(
                    f'Skill "{name}" accepts "{artifact}", but no skill produces it and it is not marked external'
                )


def _workflow(
    name: str,
    workflow: Any,
    artifacts: dict[str, bool],
    skills: dict[str, dict[str, list[str]]],
    members: set[str],
    fail: _Errors,
) -> None:
    where = f'Workflow "{name}"'
    if not isinstance(workflow, dict) or set(workflow) - WORKFLOW_KEYS:
        fail(f"{where} may only have owner, steps and description")
        return
    if workflow.get("owner") != OWNER_REQUEST and workflow.get("owner") not in members:
        fail(f'{where}: owner must be "{OWNER_REQUEST}" or a skill in this plugin')
    steps = workflow.get("steps")
    if (
        not isinstance(steps, list)
        or not steps
        or not all(isinstance(step, dict) for step in steps)
    ):
        fail(f"{where} needs a nonempty list of steps")
        return
    by_id: dict[str, dict[str, Any]] = {}
    for step in steps:
        step_id = step.get("id")
        if set(step) - STEP_KEYS or not isinstance(step_id, str) or not NAME.fullmatch(step_id):
            fail(f"{where}: a step needs a hyphenated id and only id, skill, after, when and retry")
        elif step_id in by_id:
            fail(f'{where}: duplicate step id "{step_id}"')
        else:
            by_id[step_id] = step
    for step_id, step in by_id.items():
        if step.get("skill") not in members:
            fail(f'{where}, step "{step_id}": skill "{step.get("skill")}" is not in this plugin')
        after = _names(step.get("after", []))
        if after is None or any(a not in by_id for a in after):
            fail(f'{where}, step "{step_id}": after must list ids of other steps')
    graph = {
        step_id: [a for a in (_names(step.get("after", [])) or []) if a in by_id]
        for step_id, step in by_id.items()
    }
    if _has_cycle(graph):
        fail(f"{where} has a cycle; express a loop as a retry with a limit")
        return
    for step_id, step in by_id.items():
        _step_inputs(where, step_id, step, graph, by_id, artifacts, skills, fail)
        _retry(where, step_id, step, graph, by_id, fail)


def _has_cycle(graph: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        if any(visit(parent) for parent in graph[node]):
            return True
        state[node] = 2
        return False

    return any(visit(node) for node in graph)


def _step_inputs(
    where: str,
    step_id: str,
    step: dict[str, Any],
    graph: dict[str, list[str]],
    by_id: dict[str, dict[str, Any]],
    artifacts: dict[str, bool],
    skills: dict[str, dict[str, list[str]]],
    fail: _Errors,
) -> None:
    accepts = skills.get(step.get("skill", ""), {}).get("accepts", [])
    available = {
        a
        for parent in graph[step_id]
        for a in skills.get(by_id[parent].get("skill", ""), {}).get("produces", [])
    }
    external = {a for a in accepts if artifacts.get(a)}
    if graph[step_id] and accepts and not (set(accepts) & (available | external)):
        fail(
            f'{where}, step "{step_id}": it accepts {sorted(accepts)}, but its earlier steps produce {sorted(available) or "nothing"}'
        )
    if not graph[step_id]:
        for artifact in accepts:
            if not artifacts.get(artifact):
                fail(
                    f'{where}, first step "{step_id}" accepts "{artifact}", which nothing earlier produces and is not external'
                )


def _retry(
    where: str,
    step_id: str,
    step: dict[str, Any],
    graph: dict[str, list[str]],
    by_id: dict[str, dict[str, Any]],
    fail: _Errors,
) -> None:
    retry = step.get("retry")
    if retry is None:
        return
    if not isinstance(retry, dict) or set(retry) - RETRY_KEYS or retry.get("to") not in by_id:
        fail(
            f'{where}, step "{step_id}": retry needs "to" (a step id) and "limit", and may add "when"'
        )
        return
    limit = retry.get("limit")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_RETRY:
        fail(f'{where}, step "{step_id}": retry limit must be a whole number from 1 to {MAX_RETRY}')
    seen: set[str] = set()
    pending = [step_id]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(graph[node])
    if retry["to"] not in seen:
        fail(f'{where}, step "{step_id}": a retry must go back to this step or one before it')


def _case_ids(plugin_dir: Path) -> set[str]:
    """Every eval case id in the plugin's `maintainer/evals/*.json`, as strings."""
    found: set[str] = set()
    for path in sorted((plugin_dir / "maintainer" / "evals").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key in ("evals", "cases"):
            rows = data.get(key) if isinstance(data, dict) else None
            found.update(
                str(row["id"]) for row in rows or [] if isinstance(row, dict) and "id" in row
            )
    return found


def _case_ids_in(path: Path) -> set[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    if not isinstance(data, dict):
        return set()
    found: set[str] = set()
    for key in ("evals", "cases"):
        rows = data.get(key)
        if isinstance(rows, list):
            found.update(str(row["id"]) for row in rows if isinstance(row, dict) and "id" in row)
    return found


def _needed_kinds(workflow: dict[str, Any]) -> list[str]:
    steps = workflow["steps"]
    kinds = ["end-to-end"]
    if len(steps) > 1:
        kinds.append("order")
    if any(step.get("after") for step in steps):
        kinds += ["handoff", "peer-missing"]
    if any(step.get("when") for step in steps):
        kinds += ["runs", "skipped"]
    if any(step.get("retry") for step in steps):
        kinds.append("retry-limit")
    return kinds


def _check_coverage(ctx: Context, plugin: str, data: dict[str, Any]) -> None:
    """Advise when a declared workflow has no composition eval case of a kind it needs.

    A case counts when its id starts with the workflow name and names the kind as a hyphenated
    word, for example `build-handoff-test`. `composition_to_evals.py` writes ids that way.
    """
    if ctx.layout == "inline":
        cases = _case_ids(ctx.root / plugin)
    else:
        cases = _case_ids_in(ctx.root / (ctx.places(ctx.root / plugin).evals or ""))
    for name, workflow in sorted(data.get("workflows", {}).items()):
        own = [case for case in cases if case.startswith(f"{name}-")]
        missing = [
            kind
            for kind in _needed_kinds(workflow)
            if not any(re.search(rf"(^|-){kind}(-|$)", case[len(name) + 1 :]) for case in own)
        ]
        if missing:
            ctx.findings.advise(
                ids.COMPOSITION_COVERAGE,
                f"{plugin}/{FILE}" if ctx.layout == "inline" else plugin,
                f'Workflow "{name}" has no composition eval case for: {", ".join(missing)}',
            )
