# Compose Skills in a Plugin

Use this guide when a plugin has two or more skills, or when a request needs several
skills to finish one job. A plugin is a package of capabilities. It is not a workflow
engine. Compose skills so each one has a clear job, hands off small verifiable results,
and supports its declared installation boundary.

For substantial design or review, use [visual design](visual-design.md) to show
the journey and capability ownership in the smallest useful form.

## Review the Affected Journey Before Changing a Skill

Start with a real request and the result the user needs. Map each material
capability to an owner. For a new plugin, use representative journeys. For
one changed skill, inspect its closest neighbors, shared references, and known
callers. Compare skill descriptions and methods against the same request:
check the trigger, inputs, result, evidence, and side effects. Inspect a
consumer when its input or a shared rule changes. Review adjacent plugins when
the journey crosses the package boundary.

| Change | Question to answer | Evidence to verify |
| --- | --- | --- |
| Add | Which request would this skill serve, and who handles it today? | A real request that needs the method and a nearby request that should stay with its current owner. |
| Update | Does the edit change routing, outputs, access, shared knowledge, or a handoff? | The changed case and an adjacent case or consumer that should still work. Pure wording changes need only targeted checks. |
| Merge, rename, or remove | Where does each useful behavior, resource, and explicit invocation go? | Map to a surviving owner or an explicit retirement. Check prompts, package declarations, handoffs, and known callers. Re-run a request that relied on the old route. |

A compact table in existing maintainer evidence is enough when it clarifies the
decision. Repository checks can flag similar descriptions or drifted copies.
Use the actual methods and expected results to decide ownership.

## Draw Boundaries by Capability

| What the comparison shows | What to change |
| --- | --- |
| Same request, method, and result | Flatten to one public owner. Carry over useful rules and supported outcomes. If results differ, clarify which request goes to each owner. |
| Shared knowledge, distinct tasks | Level out the shared definitions and evidence rules. Preserve the specialists' methods and output contracts. |
| Broad workflow and focused specialist overlap | Give the broad route the overall result and the specialist its focused method and checkable finding. Keep direct requests to the specialist viable. |
| Missing work between skills | Fix the artifact or handoff in the closest owner first. Add a skill in between when people can ask for it independently and its distinct method produces a useful result on its own. |
| Existing methods cover the job, with a recurring combined request | Use an [Agent Prompt](agent-prompts.md) for the request and the handoff. Use a workflow skill when a repeatable coordination method owns decisions, recovery, or completion. |

Ask what would be lost if each route disappeared. A small internal operation
belongs with its owner as guidance, a reference, or a script. Use
[`justify-and-prune.md`](justify-and-prune.md) to test a proposed new method and
[`restructure-or-retire-plugin.md`](restructure-or-retire-plugin.md) for a change
to plugin boundaries.

## Name an Owner for Each Concern

| Concern | Owner |
| --- | --- |
| Whether a skill activates | The host's routing, guided by the skill's description |
| How one capability is done well | That capability's skill |
| Whether the whole objective is finished | Whoever owns the end-to-end job: the user's request or a workflow skill |
| Approval before a high-impact change | The host's permissions and the skill that performs the change |
| Terms and result shapes several skills share | The plugin's maintainer guide, with a local copy in each skill that needs it |

A skill must not decide that the whole job is finished unless it owns the whole job. An
investigation skill that found a cause has not fixed anything. A verify skill does not
update a tracker or merge a change unless that is its stated job. Write each skill's
completion test for its own outcome only.

## Hand Off Safely

An optional peer may be unavailable even when a host can read the plugin.
Verify the fallback at the intended installation boundary.

- Keep handoffs optional and generic. Name a sibling skill only when correctness needs
  it. Say in plain text what to do when it is absent: do the step inline in a minimal
  form, or report the missing step as a limitation. Use a capability handoff
  for another skill's work. Follow the package reference rules below for shared guidance.
- Pass a small structured result, not a transcript. The producing skill ends with the
  result in a fixed shape. The receiving skill states the shape it accepts and what it
  does when a field is missing.
- Link to evidence instead of copying it. Raw logs and long traces stay at their source.
- Give every result a status: `completed`, `partial`, `blocked`, or `failed`. A receiver
  uses a `partial` or `blocked` result only when its own instructions say it may.
- Bound every loop. A fix-and-verify cycle needs a stated limit and a stop condition, such
  as reporting what remains after the limit instead of trying again.
- Run steps in parallel only when they are independent and do not write the same files.
  Say how conflicting results are reconciled.

A result shape small enough to restate in both skills:

```text
status: completed | partial | blocked | failed
summary: one or two sentences
evidence: links to the sources, not copies
limitations: what was not checked
next: which follow-up steps this result allows
```

## Use a Workflow Skill for a Repeatable Job

A named, repeatable job, such as investigate then fix then verify, may get a workflow
skill. It is an ordinary skill. It names the capabilities it needs in plain text, orders
them, states the conditions between them, and owns the completion test for the whole job.
Requests that need only one capability stay with that capability's skill.

Do not add agents or orchestration layers by default. Add one only when a baseline run of
a single capable agent with the same tools shows a gap the layer closes.

## Share Knowledge at the Installation Boundary

For a skill distributed independently, keep all required references inside
that skill. Use one authoring source and maintain local distribution copies
when several independent skills need the same knowledge. See
[`skill-design/generated-skill-output-rules.md`](skill-design/generated-skill-output-rules.md).

When the whole plugin is the installable unit, use shared references inside
that bundle if repository policy allows them. Skillkit uses
`allow-plugin-references` for its own packaged authoring guidance. Check that
every required target ships and can be read under the intended host setup.
Cross-plugin work uses a skill handoff or an explicit fallback. A marketplace that runs
`skillkit check` can turn on its `composition-checks` setting to get a warning when copies
drift apart, when two descriptions overlap, or when a handoff names a skill that is gone.

## Declare the Composition (Optional)

A plugin with a named workflow may keep a `authoring/specs/<plugin>/composition.json`. It records, as data,
what each skill accepts and produces and which steps chain them. No host runs it, and it
never ships as runtime guidance. Its value is that a checker can read it and a reviewer
can see it.

```json
{
  "version": 1,
  "artifacts": {"skill-request": {"external": true}, "skill-change": {}},
  "skills": {"make": {"accepts": ["skill-request"], "produces": ["skill-change"], "effects": "writes"}},
  "workflows": {"build": {"owner": "make", "steps": [
    {"id": "make", "skill": "make"},
    {"id": "test", "skill": "evaluate", "after": ["make"], "retry": {"to": "make", "limit": 2}}
  ]}}
}
```

An artifact is a name, marked `external` when it comes from outside the plugin, such as the
user's request. A step must accept something its earlier steps produce or something
external. A loop is a `retry` with a limit from 1 to 10, because a workflow cannot contain
a cycle any other way. Each workflow names its owner, a skill or `request`.

With `composition-checks` on, `skillkit check` validates the file and reports
mistakes as errors. Run `evaluate-skill/scripts/render_workflow.py` on it to get a
page with a diagram and a table to show the user before changing a workflow. Without that
skill, list the steps in a table by hand: step, skill, what it follows, what it accepts and
produces.

## Prove the Composition

Passing skills one by one does not show the plugin works. For each material plugin design or composition change, define at least one
representative end-to-end journey and an applicable failure, interruption, or
recovery case against expectations independent of the instructions. Run them
in an isolated fixture where applicable; record evidence or explicitly mark
them unrun or inconclusive. Add cases to the plugin's maintainer evals for:

- the right skills are selected, and unneeded ones are not;
- the order and the conditions between steps hold;
- the receiving skill gets the result's essentials without the full transcript;
- a skill still works when its peer is not installed;
- the end-to-end outcome, measured against a single agent without the composition.

With a composition file, `evaluate-skill/scripts/composition_to_evals.py` drafts these
cases (without that skill, write one case per item above by hand), and `skillkit check`
with `composition-checks` advises when a workflow lacks one.
Today a reviewer grades them from the traces, because the runner records selection as an
unordered set and cannot yet compare against a single agent. See
[`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md).
