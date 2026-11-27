# Subagent Patterns

Use this reference to decide whether the target skill should use subagents, and
what kind. Subagents are optional execution support. They are not a fourth skill
type and they are not a generated-folder template.

Classify the target skill first with
`references/skill-design/skill-types/type-decision-matrix.md`, then use this
file only if independent workers would improve evidence, validation, breadth, or
review quality.

## Upstream Signals

- Ultracode-style skills separate small direct work from workflow and delegated
  modes. They delegate only independent packets while the lead owns integration
  and verification.
- Internal research on agent-coordinated skill creation emphasizes lead
  ownership, packet contracts, source extraction, critique, isolated validation,
  and final verification barriers.
- Anthropic multi-agent guidance supports orchestrator-worker systems for broad
  independent search, but coordination, evaluation, reliability, and cost become
  first-order constraints.
- General agent orchestration frameworks such as AutoGen reinforce explicit
  roles, message boundaries, and integration control.

## Pattern Choice

| Pattern | Use when | Target skill output |
| --- | --- | --- |
| No subagent | The task is narrow, tightly coupled, or one pass can preserve behavior safely. | No subagent reference file. |
| Dynamic delegation | Runtime task shape is uncertain; the agent should choose direct, workflow, or delegated mode based on scope. | A concise decision section in `SKILL.md`, or a domain reference if the rules are long. |
| Fixed packet delegation | The same independent packets repeat across runs. | A domain packet file, usually `references/subagents/<domain>-subagent-packets.md`. |
| Role-based domain coordination | The domain has stable specialist roles. | Domain roles and packet contracts, such as scene scout, material reviewer, render validator, or export QA. |
| Adversarial critic | The skill benefits from an opposing reviewer, risk lens, or challenge pass. | A critic packet with clear scope and no write authority. |
| Isolated evaluator | The skill must validate behavior without leaking the expected answer or proposed fix. | Eval packet instructions that receive raw artifacts and user-style prompts only. |
| Security/provenance reviewer | The target touches scripts, hooks, MCP/tools, credentials, external sources, or provenance-sensitive claims. | Security/provenance packet or handoff rules, with exact file and evidence requirements. |

## Lead Ownership

The lead agent owns:

- scope, pattern choice, packetization, and stop conditions.
- final edits, final artifact changes, conflict resolution, and provenance.
- user-facing answer, validation summary, and rollback notes.

Workers may scout, map, critique, inspect, test, or verify. Workers do not own
canonical skill files, final `.blend` files, production artifacts, merge
decisions, or final synthesis unless the target skill explicitly gives them a
bounded, reversible tool action.

## Packet Contract

Every subagent packet should state:

- input paths, URLs, refs, screenshots, assets, or artifacts.
- allowed actions and explicit exclusions.
- output shape, including required evidence fields.
- stop condition and time or scope boundary.
- leak boundary: isolated evaluators do not receive the expected answer,
  suspected defect, or proposed fix.

For Skillkit's own large source-heavy work, use the domain-specific packet file
`references/plugin-skill-workflow/subagents/skillkit-subagent-packets.md` after
reading this general guidance.

## Target Output Rules

- Do not create Skillkit internal folders in target skills.
- Do not add a subagent reference just because the skill is large; add one when
  workers have separable, repeatable responsibilities.
- If a target needs subagents, name the support file from the domain:
  `blender-subagent-packets.md`, `research-subagent-packets.md`,
  `security-review-packets.md`, or similar.
- Keep packet instructions compact and operational. Put stable role details,
  evidence contracts, and validation boundaries in the packet file.

## Blender Example

For a Blender product-render skill, subagents are useful only for separable broad
work:

- scene setup scout: inspect objects, scale, cameras, and missing assets.
- material reviewer: critique material assignments and texture issues.
- lighting reviewer: inspect light placement, exposure, and shadow quality.
- render validator: compare preview renders against the brief.
- export QA: inspect GLB/USDZ export, file size, naming, and asset references.

The lead owns final scene edits, final render/export decisions, and final user
answer. Workers inspect, critique, or validate; they do not overwrite canonical
`.blend` files.
