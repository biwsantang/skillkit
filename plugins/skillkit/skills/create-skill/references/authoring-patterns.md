# Choose an authoring pattern

Start from the user's intention, observable outcome and trigger. Profiles are design aids, not required sections or a score. A skill can combine them; do not infer missing behavior solely from a missing heading.

| Pattern | Useful when | Evidence to check |
| --- | --- | --- |
| Guidance | Judgment and principles matter more than a fixed sequence | A concrete request and a nearby non-trigger |
| Workflow | Steps or gates have material consequences | Completion and failure scenarios |
| Reference-backed | Domain detail is needed only for certain cases | Entry point identifies when to read each reference |
| Executable | Repeated operations need deterministic code | Inputs, side effects, errors and recovery; run the script |
| Artifact-backed | A reusable template or example clarifies the output | Real output and whether the format is necessary |
| Router | Related operations share substantial context | Accurate selection, direct route, unknown operation and no loops |
| Stateful | Work must survive interruption or participants | State owner, stale writes, recovery and explicit persistence |
| Interaction | Discussion, questions or agreement are central | Partial information, correction and non-task conversation |
| Verification | A result requires evidence before completion | Observable checks, failures, freshness and unverified cases |

Choose independently discoverable entries when user intentions, triggers or contracts meaningfully differ. Consolidate procedures when operations share ownership and context, but preserve their distinct preconditions and side effects. Composition is justified by evidence, not a target skill count. Do not require a workspace, state, transcript capture or a decision record for ordinary discussion.

Use the shortest entry point that makes the responsibility and selection clear. Keep conditional details and examples in same-skill references. Use deterministic scripts only when they improve reliability; test their behavior and preserve authorization and recovery boundaries. For a change, compare no skill, the existing skill and the candidate where evaluation is warranted. Report model runs, provenance and untested cases honestly.

When execution, integrations, or durable settings matter, determine the environments and people the skill is intended for from the request and existing context. Distinguish a local coding agent, a managed web or cloud session, and a cloud agent with a bridge to local files; identify the capabilities the task actually needs instead of assuming them from the product name. Check script execution, dependencies, host versus session filesystem, persistent writable storage, network versus connector access, authentication, hooks, and output delivery only when relevant. A web search tool does not imply direct script network access; local-file access does not prove host-shell access. Record supported targets, prerequisites, and what remains unverified in the skill's instructions or compatibility metadata. If the target is genuinely unresolved and changes the design, ask one focused question; otherwise state the assumption and proceed.

Choose settings from the user's perspective. On a persistent local host an external user or project configuration file may be appropriate; use XDG locations only when supported or explicitly chosen, allow an explicit path, and do not store user data in the replaceable installed skill. In a web or managed session, use an available project file, authorized connector, or explicit import/export when durable storage is needed; otherwise apply the setting for this task and say it was not saved. Do not assume the sandbox home is the user's desktop or persists. For example, “HTML this time” is a task choice; “always use HTML” authorizes a lasting preference when an appropriate writable store exists. Explain where settings live and how users change or reset them; avoid creating a settings system for a skill that does not need one.

Separate validated script configuration from advisory learned preferences, task progress, and secrets. Resolve an explicit task request first among preferences, then applicable task, project, and user settings, then documented defaults; respect higher-priority instructions and access restrictions independently. Use an existing memory or knowledge store for learned preferences where available rather than inventing another one. Report the source of an effective setting when useful and avoid claiming that a connector, persistence, or execution capability works until verified.

## Choose output behavior

Select the result and its consumer from the request: conversation or structured response; a directly authored or template-backed artifact; a scaffold the agent edits; script-generated output; a source rendered into another format; schema-constrained data; a validated artifact; an externally published resource; adaptive delivery; or an existing stateful artifact. These patterns compose and do not require separate skills or fixed headings.

For each material output, specify its destination, generation method, verification, and delivery. When multiple representations contain the same content, identify the canonical source and validate the derived representation as appropriate. Specify update, recovery, and authorization boundaries for persistent or published results. Avoid creating files or publishing when the task calls for a conversation. A simple skill needs no output contract or supporting scripts.

An optional maintainer-only `authoring/specs/<plugin>/<skill>.output.json` can document declared delivery targets and their local resources for the experimental `output-contract` static check. See the repository's output-contract documentation when using it. It is a Skillkit pilot, not an agent runtime instruction or an Agent Skills standard; keep actual behavior in the skill. Do not duplicate plugin-wide handoffs from `authoring/specs/<plugin>/composition.json`.
