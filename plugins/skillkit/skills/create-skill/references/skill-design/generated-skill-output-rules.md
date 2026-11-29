# Generated Skill Output Rules

Use this when deciding what files and folders a target skill should contain.

## Core Rule

Target skills should be shaped by their runtime domain. Skillkit's internal
folders, including `skill-design/` and `plugin-skill-workflow/`, are authoring
guidance for this creator skill. They are not output templates.

When a new or materially changed target needs durable authoring evidence, keep
its maintainer guide in the repository `authoring/docs/<plugin>/<skill>.md` file. That
folder is intentionally not routed from the target `SKILL.md`; runtime support
remains inside the owning skill directory in `references/`, `scripts/`, and
domain-shaped folders.

## Self-Contained Runtime Boundary

An installed agent may resolve only the selected skill directory. Therefore a
target `SKILL.md` may link only to descendants of its own directory, for example
`references/release-checklist.md`, `scripts/inspect.py`, or `assets/schema.json`.
Do not link `../references/...`, plugin-root support files, another skill, or
Skillkit's authoring references from a target runtime skill.

When several skills need similar runtime context, adapt it into each owning
skill's local references. Keep the canonical source, extraction matrix, and
cross-skill maintenance note in repository authoring material and provenance, not in a global
runtime reference. This duplication is intentional: it keeps every skill usable
when installed or loaded by itself.

## Placement Decision: `SKILL.md` Or a Runtime Reference

Use the smallest readable placement that preserves dependable execution. Do not
split a skill merely to make `SKILL.md` shorter.

| Put it in `SKILL.md` | Put it in a local runtime reference |
| --- | --- |
| Every invocation must read it: safety rules, non-negotiable invariants, core workflow steps, and required output/verification criteria. | Only some requests need it: provider, environment, mode, or edge-case branches. |
| One short standard template/checklist that the skill always uses and that remains easy to scan beside the workflow. | Multiple template variants, a large or intricate template, a format/schema/API manual, substantial examples, or a reusable standalone artifact. |
| Context that must be remembered before an agent can decide what reference branch applies. | Context deliberately selected after the agent knows the relevant branch. |

When a small skill has no selectively loaded content, it may have no runtime
`references/` directory. When it does, every reference still belongs inside the
owning skill and must be directly routed from `SKILL.md`.

## Guidebook Quality For Domain Workflows

A runtime skill must help a capable newcomer perform the task, not merely expose
the implementation's schema. For a domain workflow with controlled fields,
roles, hierarchy, policy choices, or handoffs, its always-read guidance must
explain:

1. the intended outcome and the boundary with nearby work;
2. the material relationships or hierarchy and how they are created;
3. what each material field/decision means in the organization;
4. how the author chooses a valid current value, including who owns the choice;
5. what to leave unresolved and when to ask rather than invent a value;
6. the ordered path from intake through preview/verification; and
7. a short worked decision or other concrete example when it prevents a common
   misunderstanding.

Live metadata validates a current value; it does not explain the field's
purpose, ownership, or relationship to the workflow. Raw storage names, IDs,
and point-in-time option snapshots belong in maintainer evidence unless an
integration action genuinely requires them. When it does, publish a compact
runtime API field map beside the human guide: display label, exact
`customfield_<id>`, expected value shape, and how to resolve the current
option/object ID. Native Jira fields may retain their standard field names.
The map must never be the only guidance a user or agent sees, and it must not
invent IDs for fields the live project/type does not expose.

## Stable Identity Catalogue Versus Dynamic Lookup

Classify the information the workflow needs before deciding where it lives.

| Information class | Examples | Runtime placement and rule |
| --- | --- | --- |
| **Stable organization identity** | Company squads/teams, canonical aliases, approved role names, service/repository identity, controlled vocabulary | Include the complete known catalogue and how to use it in the owning skill's always-read runtime surface when every invocation needs it. A pair of examples is not a catalogue. |
| **Project-specific durable context** | Board mapping, issue hierarchy, long-lived component mapping, project policy | Keep it in the owning `SKILL.md` if always needed; otherwise put it in an exact same-skill reference with a refresh owner/rule. |
| **Dynamic state** | Current Sprint, unreleased versions, active assignees, parent availability, screen-required fields | Query/validate live immediately before preview or write. Do not guess from a stale snapshot. |

Live lookup confirms that a canonical stable value is still offered in the
selected project; it must not erase the agent's built-in organizational context.
When a live project excludes a canonical entry, expose that mismatch instead of
silently choosing a different identity. Keep raw API storage IDs in maintainer
or integration material unless the runtime action itself needs the ID. For a
custom-field write, the action does need it: put the field ID and expected
value shape in the selected skill's API map, resolve dynamic option IDs live,
and show both the label and ID in the mutation preview.

## Stateful And Transitioning Domain Workflows

When a workflow skill manages a ticket, approval, release, incident, document,
or other object that changes state, creation instructions are not enough. Keep
the always-needed lifecycle map in `SKILL.md`, alongside the field guide and
short template. Explain meaningful phases, handoffs, evidence at each phase,
and what closure means for that object.

Separate a mere **observed state vocabulary** from a source-proven standard
transition path. A sampled status name, historical ticket, or status category
alone cannot authorize a state change. But where research establishes an
organization's normal directed route, put that route and its expected next
status in the always-read `SKILL.md`, with the handoff/evidence for each move.
For example: `To Do → Dev → Review → QA → Done`. Name branches only when their
rules are known; otherwise mark rework, blocked, and cancellation as exception
actions that need live confirmation. Do not hide a known route behind “query
metadata.”

Immediately before a transition, read the exact target object's available
transitions from a live authoritative surface. That validation confirms the
known next step is offered for this object; it does not replace the skill's
guidebook. If a tool can execute a transition but cannot enumerate it read-only,
say so and prohibit probing or guessing with mutations. When the expected step
is unavailable, report a workflow divergence rather than silently selecting a
different status.

For every durable write, require this compact protocol. Re-read the one target
and relevant relationships, then prepare the smallest truthful diff. Preview
current and proposed state, evidence, and relationship impact. Obtain explicit
approval of that exact single mutation, then re-fetch and report the actual
result. Do not turn inspection into a write, bulk-transition related objects,
alter parents/children, or fill dynamic planning values as an implied side
effect.

When organizational policy requires all direct child work to finish before a
parent closes, place a short, always-read **parent closure gate** in the parent
and child skills. It must say how to retrieve the complete child list, which
statuses are terminal, how a cancelled child is documented, and what concrete
blocker output to return. It must block the parent `Done` preview when any child
is open and prohibit implicit child mutations. “Inspect child state” is not
enough: it leaves agents unsure whether to wait, guess, or silently close work.

For a required parent/child relationship, make the relationship navigable in
both directions. The child guide must require an existing parent and explain
which parent types the live project permits; the common parent guides must name
the child’s role, creation boundary, and closure impact. Do not turn observed
common parents into a false universal restriction, and do not permit an
unparented child merely because a parent type is not yet known.

Put specialized or multiple closure checklists in same-skill references only
when selectively needed; otherwise keep one short lifecycle contract inline.

## Runtime Material Versus Source Evidence

Put a file in `references/` only when the target skill directly routes an agent
to load it while completing a user task. Examples include a monitor format,
schema, decision checklist, provider-specific command guide, or reusable
template.

Put upstream repository URLs, pinned revisions, source-extraction matrices, and
keep/adapt/drop mappings in `authoring/docs/<plugin>/<skill>.md` or
`authoring/results/<plugin>/<skill>/`. Those records explain how the skill was made and how
to maintain it; they are not user-task runtime material. Preserve the canonical
source identity in the owning `authoring/docs/<plugin>/<skill>.md` as well.

If an upstream idea changes runtime behavior, write the adapted rule in a
directly routed repository reference. Do not make an upstream-explanation file a
runtime reference merely to preserve provenance.

## Flat By Default

Use flat `references/*.md` files inside the owning skill when it has one or two durable support
topics, such as examples, lookup tables, short policies, or a small checklist.
Do not add folders only to look organized.

## Domain Folders For Larger Skills

Use nested folders when each folder is a real loading boundary. Folder names
should be ordinary domain words a human can understand quickly:

- `production/` for primary operating workflow, scene setup, issue flow, or
  delivery process.
- `validation/` for checks, evals, QA, acceptance gates, and failure handling.
- `templates/` for briefs, ticket shapes, prompts, report outlines, or reusable
  files.
- `subagents/` for target-specific packet templates when the skill genuinely
  uses workers.
- domain terms such as `schemas/`, `brand/`, `security/`, `playbooks/`,
  `queries/`, `examples/`, or `assets/` when they fit the target.

Deeper nesting is allowed when it is still readable and each level is loaded
intentionally from `SKILL.md`.

## Blender Product-Render Dry Run

For this prompt:

```text
Create a Blender skill for product-render workflows. It should use subagents
when the task is big, like scene setup, material review, lighting, render
validation, and export QA.
```

Expected shape:

```text
plugins/blenderkit/skills/create-product-render/
  SKILL.md
  references/
    production/
      product-render-workflow.md
      scene-setup.md
      lighting-and-materials.md
    subagents/
      blender-subagent-packets.md
    validation/
      render-checks.md
      export-checks.md
    templates/
      render-brief.md
      shot-list.md
  scripts/
    inspect-blend.py
    export-glb.py
```

Expected behavior:

- classify as `tool/action` plus workflow guidance because it creates,
  changes, renders, and exports artifacts.
- use subagents only for separable broad work.
- create a domain packet file such as `blender-subagent-packets.md`, not
  Skillkit authoring folders.
- give script stubs such as `inspect-blend.py` and `export-glb.py` explicit
  input contracts, output shape, failure handling, and verification commands.
- keep lead ownership of final scene edits, final validation, and final answer.
- let workers inspect, critique, or validate; workers do not overwrite
  canonical `.blend` files.
