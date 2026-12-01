# Add or Create a Skill in an Existing Plugin

Use this guide to design a new bundled skill. Adding it changes plugin
membership, so also read `maintain-plugin.md` for package discovery and
maintainer updates. For a change confined to an existing child skill, use
`maintain-skill.md`.

## Start

1. Work in a feature/fix/chore source worktree; read repository instructions
   and confirm directory, branch, and status.
2. Find the closest existing owner and adjacent routes. Improve it unless the
   requested user need is genuinely new.
3. Run the preflight in [`behavior-alignment.md`](behavior-alignment.md) before drafting
   files: discover, check a skill is the right fix, write the contract, get agreement.
4. Choose the primary runtime value.

| Main value | Read |
| --- | --- |
| Ordered investigation, review, planning, handoff, or quality gate | [`skill-design/skill-types/workflow-skill-patterns.md`](skill-design/skill-types/workflow-skill-patterns.md) |
| Command, script, MCP/hook, file edit, external action, or durable generated artifact | [`skill-design/skill-types/tool-action-skill-patterns.md`](skill-design/skill-types/tool-action-skill-patterns.md) |
| Durable context, schema, lookup table, brand identity, or reusable reference asset | [`skill-design/skill-types/knowledge-asset-skill-patterns.md`](skill-design/skill-types/knowledge-asset-skill-patterns.md) |

Use [`skill-design/skill-types/type-decision-matrix.md`](skill-design/skill-types/type-decision-matrix.md)
only when the primary value is ambiguous. Use
[`skill-design/skill-types/skill-anatomy-patterns.md`](skill-design/skill-types/skill-anatomy-patterns.md)
only for a non-default or unclear second-level shape.

## Scaffold the chosen shape

After the behavior and primary type are established, the existing scaffold accepts
`--type workflow`, `--type tool`, or `--type knowledge`; add `--support knowledge`, `--support tool`, or `--support verification` when useful.
`--knowledge` also selects the routed domain reference. Preview with `--dry-run`. Replace every
`TODO(skillkit)` marker with task-specific decisions and examples before publishing.
Use `check-skill <plugin>/<skill> --ready` to reject remaining scaffold markers.
New skills use the repository license from `.skillkit.json`, the same default
as generated plugin manifests. The starter is not a finished skill or a
required set of headings. Existing skills
are not overwritten; review and edit their established design instead.

```sh
python3 <create-skill-dir>/scripts/plugin_skills_scaffold.py skill <plugin> <name> \
  --description "<task and trigger>" --type workflow \
  --support knowledge --support verification --dry-run
```

Resolve `<create-skill-dir>` from the loaded skill. Remove `--dry-run` only after
checking the proposed paths, and choose the type and support for the real task.

## Inspect the Target Before Encoding It

When the new skill will read, change, or advise on a concrete resource, follow
[`resource-reality.md`](resource-reality.md) before drafting its field map,
state flow, commands, or examples. Inspect the actual resource and current
read-only metadata in the authorized project or environment; do not treat a
generic API schema or one historical example as the whole local workflow.
For a Jira skill, this means a representative issue of the intended project
and issue type plus its current fields and transitions, not just the word
“Jira” or a copied ticket template. If access is missing, ask for a sanitized
sample or authoritative project-specific contract and label unverified parts.

## Build the Runtime Path First

Write a `SKILL.md` that gives a future agent the outcome, boundary, relevant
decisions, and completion test. Order steps only where order protects a
dependency, approval, or fragile operation. A knowledge skill may instead
route to the right reference; a review skill may give evidence standards and
judgment criteria.

Keep always-needed safety rules, task-specific decisions, and completion
criteria in `SKILL.md`. Include a short template there only when every use
needs that exact shape. Use a direct descendant reference for selective,
variant, reusable, or substantial detail.

| Change or uncertainty | Read only when needed |
| --- | --- |
| Plugin ownership, manifest, marketplace entry, naming, or repository-layout question | [`plugin-skill-workflow/repo/repo-conventions.md`](plugin-skill-workflow/repo/repo-conventions.md) |
| New or changed description, public trigger, default prompt, prompt-library route, or overlap | [`plugin-skill-workflow/discovery/discovery-audit.md`](plugin-skill-workflow/discovery/discovery-audit.md) |
| Support-file placement or domain-shaped folder choice is unclear | [`skill-design/generated-skill-output-rules.md`](skill-design/generated-skill-output-rules.md) |
| Independent workers would add real evidence or validation value | [`skill-design/subagents/subagent-patterns.md`](skill-design/subagents/subagent-patterns.md) |
| Scripts, hooks, MCP, permissions, external execution, credentials, provenance, or external sources are added or changed | `review-security` before publishing |

Use `scripts/` only for deterministic repeatable operations with explicit
input, output, and verification. Keep runtime files inside the owning skill;
keep provenance, extraction matrices, discovery evidence, and maintenance notes
in repository authoring material.

## Finish

For material behavior, prove the new skill with
[`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md),
comparing against no skill. Update `authoring/docs/<plugin>/<skill>.md` for material
behavior, safety, runtime-support, discovery, or source changes. Record which
target objects or authoritative schemas were inspected, what was generalized,
and what remains unverified without copying sensitive object content. Run
repository validation separately.
