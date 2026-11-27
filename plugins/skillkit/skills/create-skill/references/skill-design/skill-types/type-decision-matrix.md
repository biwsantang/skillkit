# Type Decision Matrix

Use this reference before the detailed pattern files. It gives a fast first
classification for any skill creation, improvement, or audit.

## First Question

What is the skill's main runtime value?

| If the skill mainly... | Classify as | Then read |
| --- | --- | --- |
| Sequences investigation, review, planning, handoff, decision-making, or quality gates. | `workflow` | `references/skill-design/skill-types/workflow-skill-patterns.md` |
| Runs commands, scripts, MCP calls, hooks, file edits, external-state actions, or creates/changes artifacts. | `tool/action` | `references/skill-design/skill-types/tool-action-skill-patterns.md` |
| Anchors durable context, schemas, source maps, lookup tables, brand identity, or reusable reference assets. | `knowledge/reference/asset` | `references/skill-design/skill-types/knowledge-asset-skill-patterns.md` |

After choosing the top-level type, read
`references/skill-design/skill-types/skill-anatomy-patterns.md` only for the second-level
anatomy and supporting structure.

## After Type: Optional Support Patterns

After type and anatomy are clear, read
`references/skill-design/subagents/subagent-patterns.md` only when the target
skill may need subagents, independent reviewers, isolated evaluators,
adversarial critics, or role-based domain workers. These are execution-support
patterns, not a fourth type and not default generated folders.

## Ambiguous Cases

| Situation | Default choice | Why |
| --- | --- | --- |
| A PPTX/deck/report/calculator/image skill creates a durable output. | `tool/action` | The runtime value is artifact generation; brand or template references are support. |
| A brand, mascot, employee, schema, or vocabulary skill stores reusable truth. | `knowledge/reference/asset` | The runtime value is identity or context, not execution. |
| A review skill uses scripts for evidence collection. | `workflow` | The runtime value is ordered judgment; scripts are supporting tools. |
| A query/login/debugging skill uses references. | `tool/action` | The runtime value is command or external-system execution; references support correctness. |
| A plugin groups several skills without ambient behavior. | choose by dominant bundled value | Use `workflow` for routers, `tool/action` for execution bundles, and `knowledge/reference/asset` for reference packs. |

## Naming Check

- Workflow and tool/action skills usually use action-object names:
  `review-pull-request`, `create-pull-request`, `run-test`.
- Use a short object/domain name when the plugin namespace already names the
  domain and the skill is the user-facing command surface over that object,
  such as `wiki`, `dreaming`, `learn-repo`, or `repo-security`.
- A deliberately routed ticket-lifecycle family may use the narrow,
  user-requested `<ticket-type>-ticket` command form (`story-ticket`,
  `bug-ticket`) when each type has distinct lifecycle behavior. Record it as a
  validator exception; it is not a generic suffix convention.
- Knowledge/reference/asset skills usually use noun-category names:
  `backend-db-schema`, `brand-reference`.
- Keep an organisation name in a skill name only when it identifies the specific
  asset, brand, or domain meaning, not merely ownership.

## Description Check

Descriptions are for discovery. They should trigger loading the skill without
summarizing enough workflow that an agent might skip the body.

- Prefer concrete user situations, domains, tools, file types, and symptoms.
- Include adjacent negatives only when they prevent a likely wrong trigger.
- Avoid process summaries such as "runs step A then step B then validates" when
  those steps belong in `SKILL.md`.
