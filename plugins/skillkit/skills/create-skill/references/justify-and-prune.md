# Justify, Tighten, and Prune a Skill

Use this guide to decide whether a skill is the right fix, how tightly to prescribe
behavior, and which instructions to remove. A skill earns its place only when it improves
a capable agent's decisions or results over what the agent does without it.

## Is a Skill the Right Fix?

This is step 2 of the preflight in [`behavior-alignment.md`](behavior-alignment.md). Take the
tasks to test from the request and the examples gathered in its first step, and scale the
check to the same ceremony:

| Ceremony | Baseline |
| --- | --- |
| Skip | None |
| Checkpoint | Reason from the failure the request describes and mark the gap a hypothesis. Run nothing. |
| Review gate | Run two or three representative tasks without the skill, taken from the user's examples |

First decide what needs to be reused. An ordinary request is enough if it
already works. An Agent Prompt packages a request, inputs, scope, and result,
and can hand evidence between existing skills. A skill teaches a reusable
method, such as a judgment rule, an inspection technique, or a reliable
sequence. Put the method in the closest existing skill when it owns the job.
Propose a new skill when the method has a distinct boundary and evidence of
value across real requests. A memorable name or several steps can fit either
form. Use both when the user-facing request and the method are useful
independently. See [Agent Prompts guidance](agent-prompts.md) for packaging.

When you run tasks, note what goes wrong more than once. Match the failure to
the mechanism:

| Repeated failure | Better fix |
| --- | --- |
| Missing domain knowledge or a house convention | A skill reference, or repository docs for a rule that applies everywhere |
| Steps skipped or done in the wrong order | A skill workflow written as conditions, not a long checklist |
| A capability the agent lacks, such as an API or a parser | A script, tool, or MCP server, with a skill that routes to it |
| Something that must never happen, such as a secret leak or a destructive command | A host permission, hook, or CI check. Instructions alone do not enforce it. |
| An exact computation that must repeat | A script with its own test |

If the baseline shows no repeated failure, do not create the skill. Record the gap you
found in the contract's purpose and in the skill's `authoring/docs/<plugin>/<skill>.md`. Mark a gap
you could not measure as a hypothesis.

## Set the Level of Control

Match the detail to the risk and fragility of the step, not to how important it feels.

| Level | Use when | Example |
| --- | --- | --- |
| Outcome | The agent can choose a sound approach on its own | Produce a clear root-cause analysis |
| Heuristic | Domain judgment helps | Prefer the earliest verified causal event |
| Decision rule | A branch changes what happens next | If the trace is missing, gather it before naming a cause |
| Invariant | A condition must always hold | Never name a root cause without supporting evidence |
| Deterministic operation | Exact execution matters | Parse a known trace format with a tested script |

Write most steps at the first three levels. Keep invariants few and explicit. Move a
fragile operation into a script instead of describing it in prose.

## Leave Out What the Agent Already Does

Instructions that add no measurable value cost context and hide the ones that matter.
Drop these unless a baseline run shows the agent needs them:

- A persona such as "act as a senior engineer".
- "Think carefully", "be thorough", or "double-check everything".
- "Always make a plan first" for a task that needs none.
- A restated tool manual or a general coding or safety rule.
- A fixed ten-step checklist where two conditions would do.

Keep what the agent cannot recover alone: your house conventions, the order of a
dependent or fragile operation, evidence rules for your domain, and stop conditions.

## Prune and Re-evaluate

Re-evaluate a skill when any of these happens:

- A supported host or model changes materially.
- The skill fails repeatedly on real tasks.
- The workflow, a dependency, or an external system it describes changes.
- The skill has no recorded evidence that it helps.

To test one instruction, ablate it:

1. Choose one rule or section. Change only that.
2. Run the same cases with the original skill, the ablated skill, and no skill, in clean
   contexts. Use the runner in `evaluate-skill`.
3. Compare outcome and process checks, not only the final text. Read the traces.
4. If the ablated skill passes the same checks and the trace shows no needed step
   skipped, propose removing the rule. If a check fails, keep it and record why.
5. Confirm with a held-out case when there are enough cases. One run per case cannot
   show variance, so do not claim a small difference.

Never remove a safety or approval invariant on the strength of a passing ablation. Ask
the owner, because a missing failure in a few runs is weak evidence for a rule that guards
a rare harm.

When no-skill runs now pass the same checks at lower cost, simplify the skill or retire
it. Retire one skill with the section in [`maintain-skill.md`](maintain-skill.md), and a
whole plugin with [`restructure-or-retire-plugin.md`](restructure-or-retire-plugin.md).
Record the decision and the evidence under Review Status in the maintainer guide.

This guide removes redundant generic instructions on evidence. The rule in
[`plugin-skill-workflow/synthesis/anti-overcompression.md`](plugin-skill-workflow/synthesis/anti-overcompression.md)
still applies when you condense source material: preserve its behavior, not its bulk.
