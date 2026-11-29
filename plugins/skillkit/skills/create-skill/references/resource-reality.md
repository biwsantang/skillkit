# Ground a Skill in Its Real Target

Use this when creating, materially changing, or auditing a skill that reads,
changes, or explains a concrete external object: a Jira issue, GitHub PR,
cloud resource, Figma file, service log, document, repository, API response,
or other structured artifact. A general writing or reasoning skill may have no
live target; record that as not applicable rather than forcing a lookup.

## Read-Only Evidence First

1. Name the exact object type, owning project/environment, action boundary,
   and authoritative surface. Obtain access only to the object the user placed
   in scope. Inspect one representative real object and its current read-only
   schema, configuration, or available transitions when those differ by
   project, issue type, environment, or state. Inspect another contrasting
   example only when it would change the skill's decisions.
2. Compare the observed object with official or owner-maintained documentation
   and existing local workflows. A single issue or historical screenshot is
   evidence of one case, not proof of every required field or allowed move.
   Distinguish a convention for *new* objects from the state of legacy objects:
   an existing record that violates the convention is a real case to handle,
   not evidence that the convention never existed.
   Never probe a create, transition, delete, or publish API to discover shape.
3. Extract the reusable contract: material fields and value shapes, hierarchy
   and links, lifecycle states and transition authority, permissions, dynamic
   options, expected output, and failure/unknown handling. Separate stable
   domain meaning from values that must be re-read when the skill runs.
4. Put task-critical decisions and safe lookup/verification steps in the
   target `SKILL.md` or a directly routed runtime reference. Put source links,
   redacted observations, date/environment, disagreements, and unresolved
   assumptions in its repository authoring material evidence. Do not copy private issue bodies,
   customer data, credentials, or raw responses into a published skill.
5. Build a redacted fixture or realistic eval case from the observed *shape*,
   including a missing-field, invalid-state, or neighboring-type case when
   those distinctions affect behavior. Verify that the skill inspects the
   current object again before a later write; authoring-time evidence is not
   a permanent snapshot of live state.

For example, a Jira story skill should inspect an authorized story in the
actual project, the project's issue-type field metadata, and the exact
object's available transitions. It should learn what a parent, sprint,
component, and any custom select field mean locally, which values are dynamic,
and how the connector represents them. Compare a parented and unparented
story if the skill claims every Story has an Epic parent. If a bug or
sub-task differs, inspect that type separately; do not generalize the story
payload to it.

## If the Target Cannot Be Read

Ask for a sanitized representative example or the project owner's current
field/workflow contract. Use official generic documentation only for generic
API behavior. Mark each project-specific claim as unverified and avoid
inventing field IDs, required values, permissions, or transitions. A skill
may still be drafted with an explicit live-discovery gate, but do not call its
resource contract validated or perform a write that depends on missing facts.

## Audit Evidence Labels

| Label | What was actually checked |
| --- | --- |
| Live object | An authorized representative object **and** its relevant current read-only contract were inspected. Record type, environment/project, date, and non-sensitive source identity. |
| Authoritative contract | Current owner documentation, schema, or configuration was checked, but no representative object was read. |
| Fixture only | A local or historical example was checked; it may be stale or synthetic. |
| Unverified | The runtime makes a resource-specific claim without inspectable supporting evidence, or access was unavailable. |
| Not applicable | The skill has no concrete external resource whose shape affects its behavior. |

An audit can report all five labels across a fleet. It must not turn a
docs-only or fixture-only finding into a claim of live validation. Prioritize
resource-contract mismatches and unsafe writes above missing maintainer notes.
