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
