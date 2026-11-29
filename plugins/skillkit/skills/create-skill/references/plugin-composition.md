# Compose Skills in a Plugin

Use this guide when a plugin has two or more skills, or when a request needs several
skills to finish one job. A plugin is a package of capabilities. It is not a workflow
engine. Compose skills so each one has a clear job, hands off small verifiable results,
and still works when installed alone.

For substantial design or review, use [visual design](visual-design.md) to show
the journey and capability ownership in the smallest useful form.

## Start with Outcomes and Journeys

For a new plugin or a material change to its membership, shared contracts, or
journeys, first record its intent and non-goals, representative user journeys,
and the capabilities each journey needs. Map each capability to an owner and
note gaps and overlaps before deciding whether to reuse, extend, merge, split,
or add skills. Review adjacent plugins when a journey crosses their boundaries.
Keep this proportionate: a short table suffices for a small plugin. Store the
reasoning in existing maintainer evidence, not mandatory runtime frontmatter.

Capture shared terms, artifacts, state, invariants, permissions, and recovery
only where relevant. Distinguish a required capability from an optional
recommendation, a consumed artifact, and a complementary skill. Skills may
cooperate through shared context without automatic invocation. Check producers
and consumers when a shared contract changes.

## Draw Boundaries by Capability

Split along capabilities a user could ask for on their own, not along the steps of one
process. A skill that only exists to feed the next step usually belongs inside it.

| Question | If yes |
| --- | --- |
| Can a user ask for this on its own? | Lean toward a separate skill |
| Does it have its own trigger and its own outcome? | Lean toward a separate skill |
| Does it need different expertise or different references? | Lean toward a separate skill |
| Can its result be checked without running the other skills? | Lean toward a separate skill |
| Is it a small internal operation, such as fetching the next log page? | A script or a reference inside the owning skill |
| Do two skills share a trigger and always run together? | Merge them |

Test each candidate by asking whether it still makes sense outside the process you drew it
for. A verify skill does, because a user can ask to verify without asking for anything
else. A "read next page" skill does not. When the answer is unclear, start with one
skill and split when a second trigger appears. See
[`skill-design/skill-types/type-decision-matrix.md`](skill-design/skill-types/type-decision-matrix.md)
and [`justify-and-prune.md`](justify-and-prune.md). Use
[`restructure-or-retire-plugin.md`](restructure-or-retire-plugin.md) to split or merge an
existing plugin.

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

A skill may be installed without its siblings, so a handoff must be safe when the peer is
missing.

- Keep handoffs optional and generic. Name a sibling skill only when correctness needs
  it. Say in plain text what to do when it is absent: do the step inline in a minimal
  form, or report the missing step as a limitation. Do not link to a sibling's files.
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

## Share Knowledge Without Sharing Files

Skills may not read each other's files or plugin-root files. When several skills need the
same facts, keep the canonical text in the plugin's repository authoring material and adapt it
into each owning skill's local references, as
[`skill-design/generated-skill-output-rules.md`](skill-design/generated-skill-output-rules.md)
describes. Record in the maintainer guide which skills carry a copy, so a change to the
source reaches them. Load nothing plugin-wide into every skill. A marketplace that runs
`skill-quality` can turn on its `composition-checks` setting to get a warning when copies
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
