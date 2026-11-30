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

Start with a recurring user goal, not a list of skills to cover. Collect a
realistic request, relevant context, existing work and desired result. Inspect
nearby skills and prompts: explain what this prompt contributes beyond routing.
Let the task determine its structure; a teaching conversation, security audit
and engineering migration need different decisions and outputs.

Write a coherent request someone could send: state the outcome and the context
needed to pursue it. For substantial work describe the consequential approach,
checks, decisions, communication and recovery; keep a simple task simple.
Specify observable actions and evidence, not a private reasoning transcript.
Do not turn every task into a fixed lifecycle or impose a universal output shape.
Show examples when helpful. Do not present an authored preview as an actual run.

Add only arguments needed to customize the task. Every declared argument needs
a supplied string at render time; optional context can stay in the request.
Declare only capabilities that serve the journey. Every declared skill or MCP
reference must be named in a body instruction explaining its role. Integrate
it where the work calls for it, and describe a useful fallback when needed.
References do not install, invoke, or authorize capabilities.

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
meaningfully covers a capability.

Validate the package separately from capability availability, behavior, and
security. Use `skillkit prompt` with a trusted, version-pinned reference
validator. A valid package does not establish client behavior or quality.
Compare the original natural request, the previous prompt, and the candidate
against the same realistic fixture and capabilities where comparison is useful.
Inspect actual outcomes and traces. Include failure, missing-capability,
interaction or multi-turn cases when they matter; record which were run and
which remain only planned. Use the existing evaluation workflow rather than
creating a separate execution framework.
