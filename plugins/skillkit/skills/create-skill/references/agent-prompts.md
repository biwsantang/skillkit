# Reusable task prompts

Agent Prompts is an independent draft format for reusable task packages. Choose
a prompt, skill, or both by purpose and ownership. Both may contain procedures
and supporting files. Do not assume native discovery, execution, permission, or
installation from a reference. Consult the selected specification and its
prompt-creator skill when available. Check `AGENT_PROMPTS_CLI`, repository
instructions, and the relevant local workspace for a trusted validator and
specification before calling them unavailable. Report unresolved sources rather
than inventing requirements.

## Design from a real request

Start with a real request, the evidence available, and the result the user needs.
Inspect nearby prompts and skills before adding either. Choose by what should
remain reusable:

| Need | Authoring choice |
| --- | --- |
| A repeatable request with variable inputs or a specific deliverable | Use a prompt. Add skills only where reusable expertise improves the result. |
| A repeatable workflow or decision rule for many different requests | Use a skill. An ordinary request can be enough to use it. |
| A recurring task that needs both a user-facing contract and reusable expertise | Put the inputs, scope, audience, and requested result in the prompt. Keep workflow, tools, evidence, and failure handling in the owning skills. |

Write the request in the user's language. Include only the consequential
decisions, checks, communication, and recovery the task needs. Describe
observable outcomes and let simple tasks stay simple. Every declared argument
needs a supplied string at render time; optional context can stay in the
request.

A prompt can reuse a skill across audiences or coordinate several skills in
one task. Give each reference a distinct responsibility and explain when to
use it. Where one skill depends on another, name what it should receive, such
as a shortlist, a proposed decision, or a verified finding. Distinguish
required steps, conditional specialists, and alternatives or fallbacks. For
example, a direction-setting prompt can use `thinkkit:decide` to compare real
choices and `thinkkit:challenge` to stress-test the assumption most likely to
reverse the recommendation. Use the result to qualify or revise the choice.
Respect the user's authorization and the client's permissions.

Every declared skill or MCP reference must be named in a body instruction
that explains its role. When one is unavailable, make the missing capability
visible, continue using a bounded fallback where the evidence allows, or state
the blocker. References do not install, invoke, or authorize capabilities.

## Review and evaluate

Read the rendered prompt as a person: is the task recognizable, the desired
result useful, and the approach suited to this situation? Can the agent
continue after a recoverable failure, distinguish a blocker, and communicate
material decisions when the work warrants it? Would it add value beyond the
referenced skill? Avoid generic routing-only wrappers, repetitive fallback
boilerplate, invented context, and over-prescriptive scripts.

For example, “Use the review skill on {{change}}” only routes a capability.
A more useful request names the outcome and evidence: “Review {{change}} for
correctness and regressions. Inspect the affected behavior and tests; explain
actionable findings with locations and disclose what you could not verify. Use
`engkit:review` when available.” A teaching request needs a different shape:
establish the learner's starting point, explain one idea, ask a question and
adapt to the answer. Neither example is a mandatory template or a recorded run.

An example is a response that a reader can inspect. Give it a descriptive
filename under `examples/` so a package can contain multiple examples. Supply
argument values in frontmatter when needed; the Markdown body is the response
itself. Do not add context, simulated workflow, or result-wrapper headings
unless they are part of the response. Responses can use whatever structure the
task calls for, including links to relevant supporting artifacts under `assets/`.
Keep links inside the package and use actual artifacts where an example claims
they were produced. Put run provenance in maintainer records, not the response;
an authored preview is not evidence of an actual execution. Do not duplicate a
separately maintained rendering of the canonical prompt. Examples, assets and
evaluation cases are optional, and serve different purposes.

Review examples for task-specific substance and coherence, not just valid
frontmatter. Treat format validation, natural-language review, and observed
behavior as separate evidence. A catalog reference is not proof that the prompt
meaningfully covers a capability. When `lint.require-prompt-coverage` is enabled,
`skillkit check` requires each skill to be declared by two distinct packages
under `prompts/`. Use a real request and a distinct contribution in each package.

Validate the package separately from capability availability, behavior, and
security. Use `skillkit prompt` with a trusted, version-pinned reference
validator. A valid package does not establish client behavior or quality.
Compare the original natural request, the previous prompt, and the candidate
against the same realistic fixture and capabilities where comparison is useful.
For a combined workflow, check the result and the decision or evidence that
passed between roles. A list of skill names or an invocation on its own
does not establish contribution. Inspect the response, artifacts, and trace
for appropriate skill selection, permission boundaries, and useful recovery
when a needed skill or input is missing. Include adjacent negatives and
interaction or multi-turn cases when they matter. Record which were run and
which remain planned. Use the existing evaluation workflow for these checks.
