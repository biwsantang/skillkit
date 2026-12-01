# Workflow Skill Patterns

Use this reference when a skill's main value is an ordered agent process: deciding what to inspect, sequencing work, avoiding premature completion, and proving the outcome.

## Core Shape

Use ordered steps only where sequence matters: a state transition, dependency,
approval, handoff, or known premature-completion failure. For exploratory
review, describe the evidence to gather, decisions to make, and finish
criteria without forcing a fixed itinerary. Keep always-needed invariants in
`SKILL.md`; route selective detail to local references. The following are
possible sections, not required headings:

1. `Overview`: durable outcome and workflow boundary.
2. `When To Use` / `When Not To Use`: only for post-trigger boundaries; trigger-critical wording belongs in the description.
3. `Process`: ordered gates when order matters; otherwise a decision map.
4. `Verification`: commands, inspections, artifacts, or review gates that prove the workflow is done.
5. `Red Flags`: signs the agent is guessing, skipping evidence, over-scoping, or finishing early.
6. `References`: directly routed references for source-heavy branches, examples, rubrics, or templates.

For a domain-specific workflow, the overview/process must also teach the
operator the meanings and relationships behind material decisions. Explain how
to choose controlled values, who owns the choice, and how to proceed when a
value is unknown. Do not reduce the guide to a field ID, a copied enum snapshot,
or a generic instruction to query metadata.

## Domain review workflows

For a specialist review, name the user's task and the relationships the reviewer
must inspect. Teach how to identify candidates, distinguish intentional cases,
choose evidence, and explain impact. A list of concepts such as “balance” or
“alignment” is not itself a review method. Route conditional techniques and a
concrete defect plus intentional exception to a focused runtime reference when
they add value. Scripts can measure supplied relationships; state who identifies
them and what the measurements cannot decide. Verify the complete final artifact,
including regressions, not only the issue named by a test prompt.

## Stateful Lifecycle Variant

Use this variant when the workflow maintains an object across delivery phases or
changes its status. Add an always-read lifecycle map that names the phase,
required evidence, handoff, and closure condition. Where a standard status route
is source-proven, write it as a directed path and identify the expected next
status at every stage; do not make a knowledgeable operator rediscover the
normal route from live metadata. Distinguish that route from a mere sampled
vocabulary and label uncertain rework/cancel branches honestly.

Before any transition, inspect the target's live available transitions. The live
read validates the known next step for this exact object and exposes a workflow
divergence; it does not replace the route in the guide. Where a tool can mutate
but cannot list transitions safely, prohibit probing and require a preview plus
confirmation of the live action.

Every state-changing workflow must separate read-only inspection from one
approved mutation, preserve parent/child/linked-object context, and re-fetch the
target after writing. Never silently transition related objects or turn a
request to assess state into a state change.

## Detailed Anatomies Under This Type

| Detailed anatomy | Use inside workflow type when |
| --- | --- |
| Workflow skill | The agent follows a sequence of discovery, action, review, and completion. |
| Discipline/compliance skill | The workflow exists to prevent rationalized shortcuts or unsafe process skips. |
| Stateful skill | The workflow resumes across sessions or writes durable project state. |
| Agent/persona spec | The user asks for a role to spawn; keep persona separate from ordinary workflow instructions. |
| Router plugin bundle | The plugin routes a family of workflow skills with clear ownership boundaries. |

## SOTA Pattern Rules

- Put the hard rule near the top when a workflow exists to prevent a known failure mode.
- Give each mandatory gate observable evidence; do not invent gates for flexible judgment work.
- Preserve source invariants exactly when an upstream requires citations, review axes, rollback, or validation before completion.
- Keep handoffs optional and generic unless correctness needs a named sibling skill. For a plugin with several skills, see [`../../plugin-composition.md`](../../plugin-composition.md).
- Do not add scripts just to look deterministic; add scripts only when repeated execution or evidence collection should not be improvised.
- For large/source-heavy workflows, route worker packets through
  `references/plugin-skill-workflow/subagents/skillkit-subagent-packets.md`; the lead still owns final
  edits and validation.

## Upstream Signals

- `obra/superpowers`: strong discipline workflows use core principles, common rationalizations, and pressure tests.
- `addyosmani/agent-skills`: workflow skills benefit from process, checklists, red flags, and definition-of-done references.
- `mattpocock/skills`: engineering workflows separate diagnosis, implementation, TDD, and architecture critique into clear processes.
- `msitarzewski/agency-agents`: role/persona specs are useful, but should not be mixed into procedural skills by default.
- Coordinator research: source-heavy workflow upgrades need bounded scout, overlap, critique, and forward-test packets.

## Eval Prompts

| Prompt | Expected behavior |
| --- | --- |
| "Create a workflow skill for incident triage" | Chooses workflow type, writes ordered evidence-gathering and verification steps, and adds red flags for shallow diagnosis. |
| "Create a multi-step skill for reviewing PRs against product requirements" | Requires requirement source reading, PR inspection, finding severity, verification, and completion criteria. |
| "Make a persona for an expert reviewer" | Chooses agent/persona spec only if the desired output is a role; otherwise keeps the workflow procedural. |
