# Skill Audit Flow

Use this guide when auditing a plugin or bundled skill. It covers
structure, discovery, provenance, and task behavior; use `review-security`
separately for marketplace prepublish security behavior. For a plugin, read
its manifests and package maintainer guide (when present), map every child
skill and shared runtime surface, and test whether membership, default prompts,
marketplace listing, permissions, and child boundaries agree. For a child
skill, focus on its own runtime and maintainer evidence.

For repository-wide reviews or cross-plugin changes, read
[ecosystem design](ecosystem-design.md) and map domain ownership, integration
contracts and affected journeys before assessing individual packages.

## Audit Steps

1. `Scope`: name the target plugin/skill, current branch, touched files, and
   whether the request is audit-only or audit-plus-bounded-fix.
2. `Discovery`: inspect `SKILL.md` description, plugin `agents/openai.yaml`,
   prompt-library entries when present, README rows, and
   `authoring/docs/<plugin>/<skill>.md` when present.
3. `Type`: for a child skill, classify with `skill-design/skill-types/type-decision-matrix.md`,
   then read the matching top-level pattern. Read
   `skill-design/skill-types/skill-anatomy-patterns.md` only when the target's
   second-level anatomy is non-default or unclear.
4. `Shape`: check whether `SKILL.md` is a compact operational guide with
   directly routed references, scripts, assets, examples, and validation. For
   domain workflows, test whether a capable newcomer can explain the outcome,
   relationships, material fields/decisions, valid-value selection, unknown
   handling, and verification path from the runtime surface alone. Raw IDs,
   option snapshots, or “check metadata” are not a substitute for this guide.
   Verify that any always-needed stable organization identity (such as a squad
   catalogue and aliases) is complete and runtime-reachable, not reduced to a
   few examples or hidden in maintainer evidence. Distinguish it from dynamic
   values that must be validated live.
5. `Target reality`: for a skill that acts on or explains a concrete resource,
   follow [`resource-reality.md`](resource-reality.md). Compare the runtime
   contract with a representative authorized object and current read-only
   schema or workflow when available. Distinguish live-object evidence from
   documentation, fixtures, and unverified claims; do not invent a match when
   the connector or permission is missing.
6. `Artifacts`: inventory references, scripts, assets, templates, fixtures,
   generated outputs, and whether each is reachable from the runtime flow.
7. `Eval`: inspect `authoring/evals/<plugin>/<skill>/evals.json` when present for realistic cases and
   input fixtures; check discovery, adjacent-negative, and artifact-loss
   coverage as relevant. Distinguish cases authored from clean baseline/current
   runs actually graded, and check rollback notes.
8. `Warranted`: for each child skill, ask whether it still beats working without it,
   using [`justify-and-prune.md`](justify-and-prune.md). Note whether a recorded baseline
   or a `authoring/specs/<plugin>/<skill>.md` exists. A skill with no evidence either way is a finding to
   verify, not proof that it is useless. A missing contract is only informational for
   a skill written before contracts were used.
9. `Composition`: for a plugin with two or more skills, read
   [`plugin-composition.md`](plugin-composition.md). Run `skillkit check` with the
   `composition-checks` policy setting on when the repository has it. Otherwise look by hand
   for sibling descriptions that overlap, copies of one reference file that differ, and
   handoffs that name a skill that does not exist. If the plugin has a
   `authoring/specs/<plugin>/composition.json`, check that it matches what the skills say.
10. `Provenance`: verify every external or prior-internal basis is represented
    in the owning `authoring/docs/<plugin>/<skill>.md` with exact refs where practical.
11. `Security handoff`: if hooks, MCP, installers, broad permissions, scripts,
    external execution, or credential-adjacent behavior are in scope, run or
    require `review-security`.
12. `Decision`: record bounded fixes now, deferred fleet-audit items, and
    validation commands needed before merge.

Do not rewrite the target while auditing unless the user asked for
implementation. Even then, keep fixes bounded to findings from the table.

## Audit Output Table

| Target skill | Current → intended type | Target evidence | Issue | Severity | Bounded fix | Eval/validation needed |
| --- | --- | --- | --- | --- | --- | --- |
| `<plugin>/<skill>` | `workflow`, `tool/action`, or `knowledge/reference/asset` → intended type | Live object / authoritative contract / fixture only / unverified / not applicable | Clear finding with file or line evidence when useful. | Critical/High/Medium/Low/Info | Smallest safe edit or defer. | Prompt, command, or review gate. |

Severity guidance:

- `Critical`: hidden unsafe runtime behavior, destructive mutation risk, or
  canonical routing that sends users to the wrong owner for high-impact work.
- `High`: wrong top-level type, missing security handoff, unreviewed external
  source basis, or artifact loss that breaks core behavior.
- `Medium`: crowded discovery, oversized `SKILL.md`, missing eval coverage, or
  scripts/assets not reachable from the main flow. Also overlapping sibling descriptions,
  drifted copies of a shared reference, a handoff to a skill that does not exist, and a
  skill with no evidence that it beats working without it.
- `Low`: readability, naming, cross-link, or optional documentation hardening.
- `Info`: no action needed, useful note for later repo-wide audit.

## Fixed Now Vs Later

Use `Fixed in this pass` for issues that are narrow, local, and needed for the
current change to be coherent.

Use `Deferred to later audit-all plan` for fleet-wide consistency, broad
renames, large body splits outside the current target, or improvements that need
their own discovery/eval batch.

## Manual Scenarios

- "Audit this skill with Skillkit" should load this flow and produce findings
  before edits.
- "Audit Skillkit with Skillkit" should use this same general flow, then read
  [`self-change.md`](self-change.md) for the additional self-change boundary.
- "Audit all skills in the repo" may produce a bounded, complete read-only
  inventory with evidence levels and prioritized follow-ups. It must not imply
  live verification for inaccessible systems or rewrite the fleet in one pass.
